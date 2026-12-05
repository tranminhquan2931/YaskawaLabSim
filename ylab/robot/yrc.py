"""Tủ điều khiển YRC1000micro ảo + bộ lập trình (programming pendant).

Theo Bài 1:
  Mode Switch   TEACH (dạy học, điều khiển tay, TEST START, FWD/BWD) | PLAY (START / HOLD) | REMOTE (lệnh ngoài).
  Servo         TEACH: nhấn SERVO ON READY -> đèn SERVO ON nhấp nháy; đè nhẹ và giữ Enable Switch -> servo ON
                (đèn sáng đều); buông hoặc đè mạnh Enable -> servo OFF (đèn lại nhấp nháy, đè lại là ON).
                PLAY / REMOTE: nhấn SERVO ON READY -> servo ON ngay.
  E-STOP        ngắt servo ngay; xoay nhả rồi SERVO ON READY lại.
  Jog           [COORD] JOINT -> CARTESIAN -> TOOL -> USER; [MANUAL SPEED] INCH/LOW/MED/HIGH; [HIGH SPEED] khi giữ.
  Biến          B I D R, biến vị trí P000-P127 (kiểu ROBOT: X Y Z Rx Ry Rz hệ đế + tư thế khớp lúc dạy).
  I/O           IN#(1..64), OT#(1..64); OT#1 = nam châm dụng cụ.
"""
import numpy as np

from ..core import kinematics as K
from ..core.mathx import hom, hinv, pose_to_T, T_to_pose, rpy_to_R
from ..core.motion import MotionController, MotionError, plan_joint, plan_linear, plan_circle
from . import inform

MODES = ("TEACH", "PLAY", "REMOTE")
COORDS = ("JOINT", "CARTESIAN", "TOOL", "USER")
SPEEDS = ("INCH", "LOW", "MED", "HIGH")
JOG_JOINT = {"LOW": 5.0, "MED": 20.0, "HIGH": 50.0}                   # độ/s
JOG_CART = {"LOW": (10.0, 5.0), "MED": (50.0, 20.0), "HIGH": (120.0, 45.0)}   # (mm/s, độ/s)
HIGH_SPEED_FACTOR = 2.0
INCH_STEP = (0.1, 0.1)                                               # mm, độ mỗi lần nhấn
FWD_VJ = {"INCH": 0.02, "LOW": 0.05, "MED": 0.15, "HIGH": 0.3}         # FWD / BWD / về home
FWD_V = {"INCH": 5.0, "LOW": 25.0, "MED": 80.0, "HIGH": 200.0}
TEACH_V_MAX = 250.0                                                  # giới hạn tốc độ khi TEST START (mm/s)
N_IO = inform.N_IO
HOME = np.zeros(6)
SECOND_HOME = np.array([0.0, 0.0, 0.0, 0.0, 90.0, 0.0])


class YRCError(Exception):
    pass


class YRC1000:
    def __init__(self, log=print, tool_len=45.0, dt=0.02):
        self.log = log
        self.mc = MotionController(HOME, dt)
        self.dt = dt
        self.t = 0.0
        # ---- dụng cụ & hệ toạ độ
        self.tools = {0: {"name": "NAM CHAM", "T": hom(None, [0, 0, tool_len])}}
        self.tool_no = 0
        self.user_frames = {1: {"name": "UF1", "T": np.eye(4)}}
        self.uf_no = 1
        # ---- bộ lập trình
        self.mode = "TEACH"
        self.coord = "JOINT"
        self.speed = "MED"
        self.high_speed = False
        self.ready = False              # SERVO ON READY đã nhấn (TEACH: đèn nhấp nháy)
        self.enable = False             # Enable Switch đang được đè nhẹ
        self.servo = False
        self.estop = False
        self.alarm = ""
        self.alarm_code = 0
        # ---- dữ liệu
        self.vars = {"B": [0] * inform.N_VAR, "I": [0] * inform.N_VAR, "D": [0] * inform.N_VAR, "R": [0.0] * inform.N_VAR}
        self.pvars = {}                 # n -> {"v": [6], "q": [6] | None}
        self.IN = [0] * (N_IO + 1)
        self.OT = [0] * (N_IO + 1)
        self._pulses = {}
        self.jobs = {"MAIN": "NOP\nEND"}
        self.job_sel = "MAIN"           # JOB chạy bằng START (PLAY) / Ethernet
        self.cursor = ("MAIN", 0)       # con trỏ trên JOB đang mở (TEST START, FWD / BWD)
        self.cycle = "AUTO"             # STEP | 1CYCLE | AUTO
        self.speed_default = {"VJ": "25.00", "V": "100.0"}
        # ---- chạy JOB
        self.state = "STOP"             # STOP | RUN | HOLD
        self.run_kind = None            # 'play' | 'test' | 'remote' | 'manual'
        self.exe = None
        self.hold_btn = False
        self.pause_reason = ""
        self.collision_check = None     # hàm(q0, q1) -> (q_dừng, mô tả) | None, do trạm gắn vào

    # =============================================================== tiện ích
    @property
    def q(self):
        return self.mc.q

    @property
    def tool(self):
        return self.tools[self.tool_no]["T"]

    def tcp(self):
        return K.fk(self.mc.q, self.tool)

    def pose(self):
        return T_to_pose(self.tcp())

    def user_frame(self):
        return self.user_frames[self.uf_no]["T"]

    def pose_in_user(self):
        return T_to_pose(hinv(self.user_frame()) @ self.tcp())

    def _need(self, cond, msg):
        if not cond:
            raise YRCError(msg)

    # =============================================================== chế độ & servo
    def set_mode(self, m):
        m = m.upper()
        self._need(m in MODES, f"che do {m} khong co")
        if m == self.mode:
            return
        if self.state in ("RUN", "HOLD"):
            self._stop_job("doi che do")
        self._servo_off()
        self.ready = False
        self.mode = m
        self.log(f"[YRC] Mode Switch -> {m} (servo OFF)")

    def servo_on_ready(self):
        self._need(not self.estop, "Dang dung khan cap - xoay nha nut E-STOP truoc")
        self._need(not self.alarm, "Dang co ALARM - nhan RESET truoc")
        if self.mode == "TEACH":
            self.ready = True
            if self.enable and not self.servo:
                self._servo_on()
            else:
                self.log("[YRC] SERVO ON READY: den SERVO ON nhap nhay - de nhe va giu Enable Switch")
        else:
            self.ready = True
            self._servo_on()

    def set_enable(self, on):
        """Enable Switch 3 vị trí: on=True là đè nhẹ (vị trí giữa); False là buông hoặc đè mạnh."""
        on = bool(on)
        if on == self.enable:
            return
        self.enable = on
        if self.mode != "TEACH":
            return
        if on and self.ready and not self.servo and not self.estop and not self.alarm:
            self._servo_on()
        elif not on and self.servo:
            self._servo_off()
            self.log("[YRC] buong Enable Switch - servo OFF (den nhap nhay, de lai de bat)")

    def _servo_on(self):
        self.servo = True
        self.log("[YRC] SERVO ON")

    def _servo_off(self):
        if self.servo:
            self.mc.brake()
        self.servo = False
        if self.state == "RUN":
            self._pause("servo OFF")

    def servo_off(self):
        """tắt servo từ lệnh ngoài (Ethernet)."""
        self._servo_off()
        self.ready = False

    def set_estop(self, on):
        if on and not self.estop:
            self.estop = True
            self._servo_off()
            self.ready = False
            self.log("[YRC] EMERGENCY STOP - ngat nguon servo", )
        elif not on and self.estop:
            self.estop = False
            self.log("[YRC] nha E-STOP - nhan SERVO ON READY de bat lai servo")

    def raise_alarm(self, msg, code=4000):
        self.alarm, self.alarm_code = msg, code
        self.mc.brake()
        self._servo_off()
        self.ready = False
        if self.state in ("RUN", "HOLD"):
            self.state = "HOLD"
        self.log(f"[ALARM {code}] {msg}")

    def reset_alarm(self):
        if self.alarm:
            self.log("[YRC] RESET alarm")
        self.alarm, self.alarm_code = "", 0

    # =============================================================== điều khiển tay
    def _manual_ok(self, what):
        self._need(self.mode == "TEACH", f"{what}: chi dung o che do TEACH")
        self._need(self.state != "RUN", f"{what}: dang chay chuong trinh")
        self._need(self.servo, f"{what}: servo OFF - nhan SERVO ON READY roi de giu Enable Switch")

    def _jog_frame(self):
        return {"CARTESIAN": np.eye(4), "TOOL": None, "USER": self.user_frame()}[self.coord]

    def jog(self, axis, direction):
        """giữ phím trục: direction +1/-1, nhả: 0."""
        if direction == 0:
            self.mc.set_jog("joint", 0, 0, 0)
            return
        self._manual_ok("Jog")
        kind = "joint" if self.coord == "JOINT" else "cart"
        if self.speed == "INCH" and not self.high_speed:
            try:
                self.mc.jog_step(kind, axis, direction, INCH_STEP, self.tool, self._jog_frame() if kind == "cart" else None)
            except MotionError as e:
                self.log(f"[jog] {e}")
            return
        lvl = "HIGH" if self.speed == "INCH" else self.speed
        f = HIGH_SPEED_FACTOR if self.high_speed else 1.0
        if kind == "joint":
            v = min(JOG_JOINT[lvl] * f, K.VMAX[axis] * 0.25)
        else:
            v = (JOG_CART[lvl][0] * f, JOG_CART[lvl][1] * f)
        self.mc.set_jog(kind, axis, direction, v, self.tool, self._jog_frame() if kind == "cart" else None)
        self.run_kind = "manual"

    def _manual_move(self, m):
        self.mc.start(m)
        self.run_kind = "manual"

    def goto_joint(self, q):
        self._manual_ok("FWD")
        self._manual_move(plan_joint(self.mc.q, q, FWD_VJ[self.speed]))

    def work_home(self):
        self.goto_joint(HOME)

    def second_home(self):
        self.goto_joint(SECOND_HOME)

    def release_manual(self):
        """nhả FWD / BWD / Work Home: dừng ngay."""
        if self.run_kind == "manual" and self.mc.move is not None:
            self.mc.cancel()

    def toggle_out(self, n):
        self.OT[n] = 0 if self.OT[n] else 1

    # =============================================================== biến vị trí / hệ toạ độ
    def pvar_get(self, n):
        d = self.pvars.get(n)
        return None if d is None else list(d["v"])

    def pvar_set(self, n, v, q=None):
        self.pvars[n] = {"v": [float(x) for x in v], "q": None if q is None else [float(x) for x in q]}

    def pvar_modify(self, n):
        """[MODIFY] + [ENTER]: ghi vị trí hiện tại vào Pn."""
        self.pvars[n] = {"v": self.pose(), "q": [float(x) for x in self.mc.q]}
        self.log(f"[day diem] P{n:03d} = " + "  ".join(f"{x:.3f}" for x in self.pvars[n]["v"]))

    def pvar_clear(self, n):
        self.pvars.pop(n, None)

    def pvar_target(self, n):
        d = self.pvars.get(n)
        if d is None:
            raise MotionError(f"P{n:03d} chua duoc day")
        return pose_to_T(d["v"]), (None if d["q"] is None else np.array(d["q"]))

    def pvar_goto(self, n):
        """[FWD] trên màn hình biến vị trí: tới điểm Pn bằng nội suy khớp, tốc độ tay đang chọn."""
        self._manual_ok("FWD")
        self._manual_move(self._plan_to_p("MOVJ", n, FWD_VJ[self.speed] * 100, None))

    def teach_user_frame(self, no, p_org, p_xx, p_xy, name=None):
        """định nghĩa hệ USER từ 3 điểm (ORG, XX trên trục X, XY trong mặt phẳng XY)."""
        o, x, y = (np.array(self.pvar_get(p)[:3]) for p in (p_org, p_xx, p_xy))
        ex = (x - o) / np.linalg.norm(x - o)
        ez = np.cross(ex, y - o)
        ez /= np.linalg.norm(ez)
        ey = np.cross(ez, ex)
        self.user_frames[no] = {"name": name or f"UF{no}", "T": hom(np.column_stack([ex, ey, ez]), o)}
        self.log(f"[YRC] da day he USER {no}")

    # =============================================================== lập đường đi
    def _plan_to_p(self, op, p, speed, arc, limit=False):
        T, q_taught = self.pvar_target(p)
        if op == "MOVJ":
            vj = speed / 100.0
            if q_taught is not None and np.allclose(K.fk(q_taught, self.tool), T, atol=1e-3):
                q1 = q_taught                              # đúng tư thế tay đã dạy
            else:
                try:
                    q1 = K.tcp_ik(T, self.tool, self.mc.q)
                except K.IKError as e:
                    raise MotionError(f"P{p:03d} khong toi duoc: {e}")
            return plan_joint(self.mc.q, q1, vj)
        v = speed
        if limit:
            v = min(v, TEACH_V_MAX)
        if op == "MOVC" and arc is not None:
            T2, _ = self.pvar_target(arc)
            return plan_circle(self.mc.q, T, T2, self.tool, v)
        return plan_linear(self.mc.q, T, self.tool, v, kind=op)

    # ---- port cho trình chạy INFORM
    def _tag(self, tags, k):
        v = tags.get(k)
        if v is None:
            return None
        return float(self.vars[v[0]][int(v[1:])]) if v[0].isalpha() else float(v)

    def start_move(self, op, p, tags, arc=None):
        self._need(self.servo, "servo OFF")
        test = self.run_kind == "test"
        if op == "MOVJ":
            vj = self._tag(tags, "VJ") or float(self.speed_default.get("VJ", 25))
            m = self._plan_to_p("MOVJ", p, vj, None)
        else:
            v = self._tag(tags, "V")
            if v is None:
                vr = self._tag(tags, "VR")
                v = float(self.speed_default.get("V", 100)) if vr is None else 1000.0
            m = self._plan_to_p(op, p, v, arc, limit=test)
        return self.mc.start(m)

    def move_state(self, token):
        return self.mc.state_of(token)

    def stop_motion(self):
        self.mc.cancel()

    def now(self):
        return self.t

    def var_get(self, t, i):
        return self.vars[t][i]

    def var_set(self, t, i, v):
        self.vars[t][i] = float(v) if t == "R" else int(v)

    def io_get(self, kind, n):
        if kind == "IN":
            return self.IN[n]
        if kind == "OT":
            return self.OT[n]
        bank = self.IN if kind == "IG" else self.OT          # nhóm 8 bit
        base = (n - 1) * 8
        return sum((1 << k) for k in range(8) if base + k + 1 <= N_IO and bank[base + k + 1])

    def io_set(self, kind, n, v):
        if kind == "OT":
            self.OT[n] = 1 if v else 0
        elif kind == "OG":
            base = (n - 1) * 8
            for k in range(8):
                if base + k + 1 <= N_IO:
                    self.OT[base + k + 1] = (int(v) >> k) & 1
        else:
            raise ValueError("chi ghi duoc OT# / OG#")

    def pulse(self, n, t):
        self.OT[n] = 1
        self._pulses[n] = self.t + t

    # =============================================================== chạy JOB
    def program(self):
        return inform.Program(self.jobs)

    def check_jobs(self):
        return self.program().errors

    def start(self, kind, job=None, addr=None):
        """kind: 'play' (START ở PLAY) | 'test' (INTERLOCK + TEST START ở TEACH) | 'remote' (Ethernet)."""
        self._need(not self.alarm, "Dang co ALARM - RESET truoc")
        want = {"play": "PLAY", "test": "TEACH", "remote": "REMOTE"}[kind]
        self._need(self.mode == want, f"Lenh nay chi dung o che do {want} (dang {self.mode})")
        self._need(self.servo, "Servo OFF" + (" - de giu Enable Switch" if kind == "test" else " - nhan SERVO ON READY"))
        if self.state == "HOLD" and self.exe is not None and kind == self.run_kind:
            self.state = "RUN"
            self.mc.hold = False
            self.pause_reason = ""
            self.log("[YRC] chay tiep")
            return
        if self.state == "RUN":
            return
        prog = self.program()
        if not prog.ok:
            j, a, msg = prog.errors[0]
            raise YRCError(f"JOB {j} dong {a:04d}: {msg}")
        if kind == "test":
            job, a0 = self.cursor
        else:
            job, a0 = self.job_sel, 0
        job = (job or self.job_sel).upper()
        self._need(job in prog.jobs, f"khong co JOB {job}")
        self.exe = inform.Executor(prog, job, addr if addr is not None else a0)
        self.run_kind = kind
        self.state = "RUN"
        self.mc.hold = False
        self.log(f"[YRC] {'TEST START' if kind == 'test' else 'START'} JOB {job}")

    def hold(self, on=True):
        """[HOLD]: tạm dừng (giảm tốc dọc đường). on=False: nhả HOLD (Ethernet)."""
        if on and self.state == "RUN":
            self._pause("HOLD")
        self.hold_btn = bool(on)

    def test_release(self):
        """nhả TEST START: dừng ngay."""
        if self.run_kind == "test" and self.state == "RUN":
            self._pause("nha TEST START")

    def _pause(self, why):
        self.state = "HOLD"
        self.mc.hold = True
        self.pause_reason = why
        self.log(f"[YRC] tam dung ({why})")

    def _stop_job(self, why=""):
        self.exe = None
        self.state = "STOP"
        self.mc.hold = False
        self.mc.cancel()
        if why:
            self.log(f"[YRC] huy chay JOB ({why})")

    def abort(self):
        self._stop_job("huy")

    # ---- FWD / BWD trên JOB (TEACH)
    def step_line(self, direction):
        """giữ [FWD] (+1) / [BWD] (-1): tới điểm của dòng MOV tại con trỏ; dòng khác thì chỉ dời con trỏ."""
        self._manual_ok("FWD/BWD")
        job, a = self.cursor
        prog = self.program()
        j = prog.jobs.get(job.upper())
        self._need(j is not None, f"khong co JOB {job}")
        if direction < 0:
            a = max(0, a - 1)
            while a > 0 and j.ins[a][0] not in inform.MOVES:
                a -= 1
        op, arg = j.ins[min(a, len(j.ins) - 1)]
        if op in inform.MOVES:
            kind = "MOVJ" if op == "MOVJ" else "MOVL"
            spd = FWD_VJ[self.speed] * 100 if kind == "MOVJ" else FWD_V[self.speed]
            self._manual_move(self._plan_to_p(kind, arg["p"], spd, None))
            self._fwd_next = (job, a + 1 if direction > 0 else a)
        else:
            self.cursor = (job, min(len(j.ins) - 1, a + 1))

    # =============================================================== chu kỳ
    def tick(self):
        self.t += self.dt
        for n, te in list(self._pulses.items()):
            if self.t >= te:
                self.OT[n] = 0
                del self._pulses[n]
        if self.state == "RUN" and self.exe is not None:
            if self.run_kind == "test" and not (self.mode == "TEACH" and self.servo):
                self._pause("servo OFF")
            else:
                try:
                    r = self.exe.step(self)
                except (inform.InformError, MotionError, YRCError) as e:
                    self._stop_job()
                    self.raise_alarm(str(e), 4100)
                    r = None
                if r == "end":
                    self.cursor = (self.exe.job.name, 0) if self.exe else self.cursor
                    if self.run_kind == "play" and self.cycle == "AUTO":
                        self.exe = inform.Executor(self.exe.prog, self.job_sel, 0)
                    else:
                        self.exe = None
                        self.state = "STOP"
                        self.log("[YRC] JOB ket thuc")
                elif r == "pause":
                    self._pause("PAUSE")
                elif r == "run" and self.cycle == "STEP" and self.run_kind == "play":
                    pass
                if self.exe is not None:
                    self.cursor = self.exe.where
        q0 = self.mc.q.copy()
        msg = self.mc.tick() if self.servo else None
        if msg:
            self.log(f"[jog] {msg}")
        if self.collision_check is not None and not np.array_equal(q0, self.mc.q):
            hit = self.collision_check(q0, self.mc.q.copy())
            if hit is not None:
                q_stop, what = hit
                self.mc.q = q_stop
                self.mc.cancel()
                if self.state == "RUN":
                    self.raise_alarm(f"PHAT HIEN VA CHAM: {what}", 4315)
                else:
                    self.log(f"[va cham] {what} - robot dung, jog nguoc lai de ra")
        if self.run_kind == "manual" and self.mc.move is None and self.mc.jog is None:
            nxt = getattr(self, "_fwd_next", None)
            if nxt is not None:
                self.cursor = nxt
                self._fwd_next = None
            self.run_kind = None

    # =============================================================== hiển thị / lưu
    def status_bits(self):
        return {"mode": self.mode, "servo": self.servo, "ready": self.ready, "enable": self.enable,
                "estop": self.estop, "state": self.state, "alarm": self.alarm, "cycle": self.cycle}

    def snapshot(self):
        q = self.mc.q
        return {**self.status_bits(), "coord": self.coord, "speed": self.speed, "high_speed": self.high_speed,
                "tool": self.tool_no, "uf": self.uf_no, "q": [float(x) for x in q],
                "pulse": [int(x) for x in K.to_pulse(q)], "pose": self.pose(), "pose_user": self.pose_in_user(),
                "IN": self.IN[1:17], "OT": self.OT[1:17], "cursor": self.cursor, "job_sel": self.job_sel,
                "run_kind": self.run_kind, "pause": self.pause_reason, "singular": K.is_singular(q)}

    def to_dict(self):
        return {"jobs": self.jobs, "job_sel": self.job_sel, "pvars": {str(k): v for k, v in self.pvars.items()},
                "vars": self.vars, "user_frames": {str(k): {"name": v["name"], "T": v["T"].tolist()}
                                                   for k, v in self.user_frames.items()},
                "tool_len": float(self.tools[0]["T"][2, 3])}

    def from_dict(self, d):
        self.jobs = dict(d.get("jobs", self.jobs))
        self.job_sel = d.get("job_sel", next(iter(self.jobs)))
        self.pvars = {int(k): v for k, v in d.get("pvars", {}).items()}
        for t, arr in d.get("vars", {}).items():
            self.vars[t] = list(arr)[:inform.N_VAR] + [0] * max(0, inform.N_VAR - len(arr))
        for k, v in d.get("user_frames", {}).items():
            self.user_frames[int(k)] = {"name": v["name"], "T": np.array(v["T"], float)}
        self.cursor = (self.job_sel, 0)
