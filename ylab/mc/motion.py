"""Trục servo SVC (A1 mâm xoay, B1 thanh trượt ngang, C1 thanh trượt đứng) và chương trình Motion của MP3300.

Đơn vị tham chiếu (reference unit) = 10^-số_chữ_số_thập_phân đơn vị người dùng: decimals = 1 -> 0.1 độ / 0.1 mm,
nên MOV [A1]900 là quay 90 độ. Tốc độ: reference unit/s, gia tốc: reference unit/s².

Chương trình Motion (giống MPE720, mỗi câu kết thúc bằng ';', chú thích //):
    VAR;  Ten : DIA_CHI;  END_VAR;            biến cục bộ (vd. YeuCau : MB000301;)
    ABS;  INC;                                 toạ độ tuyệt đối / tương đối
    ZRN [A1]0 [B1]0;                           về zero (kiểu 19: chỉ dùng tín hiệu Input Signal)
    MOV [A1]900 [B1]-100;                      định vị, các trục bắt đầu cùng lúc
    MVS [A1]900 [B1]-100 F6000;                nội suy thẳng, bắt đầu và kết thúc cùng lúc (F: ref unit/phút)
    IOW MB000301 == 1;                         chờ điều kiện
    TIM1MS T250;  (hoặc TIM T25 = 250 ms)      chờ
    WHILE SB000004 == 1; ... WEND;
    IF dk; ... ELSE; ... IEND;
    Bien = bieu_thuc;                          gán (vd. Mag2 = 1; MW00010 = MW00010 + 1;)
    END;
"""
import math
import re

from .regs import Addr, AddrError
from .expr import Expr, ExprError
from .symbols import SymbolError, STRUCTS, AXES, AXIS_BASE, AXIS_FIELDS, axis_addr

# mã alarm trục (IL04) - đặt cho mô phỏng
AL_POS_SOFT, AL_NEG_SOFT, AL_OT, AL_COLLIDE, AL_SERVO_OFF, AL_ZRN = 0x08, 0x10, 0x20, 0x40, 0x100, 0x200
AL_TEXT = {AL_POS_SOFT: "vuot gioi han mem duong", AL_NEG_SOFT: "vuot gioi han mem am",
           AL_OT: "cham cu chan hanh trinh (overtravel)", AL_COLLIDE: "va cham co khi",
           AL_SERVO_OFF: "lenh di chuyen khi servo OFF", AL_ZRN: "kieu ve zero khong ho tro"}
# mã alarm chương trình Motion (MSEE_DATA.AlarmCode)
PA_SERVO, PA_AXIS_ALARM, PA_SOFT, PA_ZRN_KIND, PA_EXPR = 1, 2, 3, 4, 5
PA_TEXT = {PA_SERVO: "truc chua bat servo", PA_AXIS_ALARM: "truc dang co alarm", PA_SOFT: "dich vuot gioi han mem",
           PA_ZRN_KIND: "kieu ve zero khong ho tro (chi co kieu 19)", PA_EXPR: "loi tinh toan"}

DEFAULT_AXES = {
    "A1": {"unit": "deg", "decimals": 1, "infinite": True, "rotary_max": 360.0,
           "travel_per_rev": 360.0, "motor_gear": 10, "machine_gear": 1, "rated_rpm": 3000,
           "soft_on": False, "soft_pos": 0.0, "soft_neg": 0.0, "encoder": "incremental",
           "speed": 50.0, "accel": 200.0, "creep": 50.0, "zrn_type": 19, "zrn_travel": 360.0, "zrn_dir": 1,
           "jog": 10.0},
    "B1": {"unit": "mm", "decimals": 1, "infinite": False, "rotary_max": 0.0,
           "travel_per_rev": 10.0, "motor_gear": 1, "machine_gear": 1, "rated_rpm": 3000,
           "soft_on": False, "soft_pos": 1.0, "soft_neg": -280.0, "encoder": "incremental",
           "speed": 20.0, "accel": 100.0, "creep": 20.0, "zrn_type": 19, "zrn_travel": 0.0, "zrn_dir": 1,
           "jog": 10.0},
    "C1": {"unit": "mm", "decimals": 1, "infinite": False, "rotary_max": 0.0,
           "travel_per_rev": 10.0, "motor_gear": 1, "machine_gear": 1, "rated_rpm": 3000,
           "soft_on": False, "soft_pos": 1.0, "soft_neg": -60.0, "encoder": "incremental",
           "speed": 20.0, "accel": 100.0, "creep": 20.0, "zrn_type": 19, "zrn_travel": 0.0, "zrn_dir": 1,
           "jog": 10.0},
}
PARAM_DOC = {
    "unit": "Reference unit selection (deg / mm)", "decimals": "Number of digits below decimal point",
    "infinite": "Axis type: infinite length (mâm xoay)", "rotary_max": "Maximum value of rotary counter (deg)",
    "travel_per_rev": "Travel distance per machine rotation", "motor_gear": "Servo motor gear ratio",
    "machine_gear": "Machine gear ratio", "rated_rpm": "Rated motor speed (min-1)",
    "soft_on": "Software limit enable", "soft_pos": "Positive software limit value", "soft_neg": "Negative software limit value",
    "encoder": "Encoder selection", "speed": "Speed reference (/s)", "accel": "Acceleration / deceleration (/s²)",
    "creep": "Creep speed (về zero, /s)", "zrn_type": "Zero point return method (19 = chỉ dùng Input Signal)",
    "zrn_travel": "Zero point return travel distance", "zrn_dir": "Zero point return direction (+1 / -1)",
    "jog": "Jog speed (Test Run, /s)",
}
FIXED = ("unit", "decimals", "infinite", "rotary_max", "travel_per_rev", "motor_gear", "machine_gear", "rated_rpm",
         "soft_on", "soft_pos", "soft_neg", "encoder")
SETTING = ("speed", "accel", "creep", "zrn_type", "zrn_travel", "zrn_dir", "jog")


# =================================================================== trục
class Axis:
    def __init__(self, name, p, mech0):
        self.name, self.p = name, p
        self.mech = mech0              # vị trí cơ khí (độ / mm), do thiết bị dùng
        self.offset = mech0            # toạ độ trục = mech - offset (bộ mã hoá tương đối: bật điện là 0)
        self.v = 0.0                   # đơn vị người dùng / s
        self.servo = False
        self.t_on = 0.0
        self.alarm = 0
        self.warning = 0
        self.zrn_done = False
        self.mode = None               # None | 'pos' | 'zrn' | 'jog'
        self.tgt = 0.0                 # đích (toạ độ cơ khí)
        self.vmax = 0.0
        self.acc = 0.0
        self.zrn = None
        self.jog_dir = 0
        self.prev_in = 0
        self.prev_clear = 0
        self.latch = None              # hàm(từ, tới) -> vị trí cạnh lên của cảm biến zero (chốt cứng như servopack)

    # ------------------------------------------------------------ đơn vị
    @property
    def scale(self):
        return 10.0 ** int(self.p["decimals"])

    def pos(self):
        u = self.mech - self.offset
        if self.p["infinite"] and self.p["rotary_max"] > 0:
            u %= self.p["rotary_max"]
        return u

    def max_speed(self):
        p = self.p
        return p["rated_rpm"] / 60.0 * p["travel_per_rev"] * p["machine_gear"] / max(p["motor_gear"], 1e-9)

    def busy(self):
        return self.mode is not None

    # ------------------------------------------------------------ lệnh
    def start_pos(self, target_user, speed_user, acc_user=None, relative=False):
        """target theo toạ độ trục (đơn vị người dùng). Trả mã alarm chương trình hoặc 0."""
        if self.alarm:
            return PA_AXIS_ALARM
        if not self.servo:
            self.warning |= AL_SERVO_OFF
            return PA_SERVO
        p = self.p
        if relative:
            tgt = self.mech + target_user
        elif p["infinite"] and p["rotary_max"] > 0:
            cur = self.pos()
            d = (target_user - cur) % p["rotary_max"]
            if d > p["rotary_max"] / 2:
                d -= p["rotary_max"]
            tgt = self.mech + d
        else:
            tgt = self.offset + target_user
        code = 0
        if p["soft_on"] and self.zrn_done and not p["infinite"]:
            u = tgt - self.offset
            if u > p["soft_pos"]:
                tgt, code = self.offset + p["soft_pos"], AL_POS_SOFT
            elif u < p["soft_neg"]:
                tgt, code = self.offset + p["soft_neg"], AL_NEG_SOFT
        self.mode = "pos"
        self.tgt = tgt
        self.vmax = min(abs(speed_user), self.max_speed())
        self.acc = acc_user or p["accel"]
        self._soft_pending = code
        return 0

    def start_zrn(self):
        if self.alarm:
            return PA_AXIS_ALARM
        if not self.servo:
            self.warning |= AL_SERVO_OFF
            return PA_SERVO
        if int(self.p["zrn_type"]) != 19:
            self.alarm |= AL_ZRN
            return PA_ZRN_KIND
        self.mode = "zrn"
        self.zrn = {"phase": "seek", "dir": 1 if self.p["zrn_dir"] >= 0 else -1, "first": True, "from": self.mech}
        self.zrn_done = False
        return 0

    def stop(self):
        """giảm tốc dừng."""
        if self.mode in ("pos", "zrn", "jog"):
            stop_d = self.v * self.v / (2 * max(self.p["accel"], 1e-6))
            self.mode = "pos"
            self.tgt = self.mech + math.copysign(stop_d, self.v) if abs(self.v) > 1e-9 else self.mech
            self.vmax = abs(self.v)
            self.acc = self.p["accel"]
            self._soft_pending = 0
            self.zrn = None

    def halt(self):
        self.mode, self.v, self.zrn = None, 0.0, None

    # ------------------------------------------------------------ chu kỳ
    def tick(self, dt, servo_cmd, zin, clear):
        p = self.p
        if clear and not self.prev_clear:
            self.alarm = 0
            self.warning = 0
        self.prev_clear = clear
        if servo_cmd and not self.alarm & (AL_OT | AL_COLLIDE):
            self.t_on = min(self.t_on + dt, 1.0)
            self.servo = self.t_on >= 0.1
        else:
            self.servo, self.t_on = False, 0.0
        if not self.servo:
            self.halt()
        rising = zin and not self.prev_in
        falling = self.prev_in and not zin
        self.prev_in = zin
        if self.mode == "zrn":
            z = self.zrn
            cs = p["creep"]
            if z["phase"] == "seek":
                if z["first"] and zin:                 # đang ở trong vùng tín hiệu: lùi ra trước
                    z["phase"] = "back"
                z["first"] = False
            if z["phase"] == "back":
                self._run_vel(-z["dir"] * cs, dt)
                if falling or not zin:
                    z["phase"] = "seek"
                    z["from"] = self.mech
                    self.v = 0.0
                return
            if z["phase"] == "seek":
                if rising:
                    edge = self.mech
                    if self.latch is not None:
                        e = self.latch(z.get("from", self.mech), self.mech)
                        if e is not None:
                            edge = e
                    z["phase"] = "travel"
                    self.tgt = edge + z["dir"] * p["zrn_travel"]
                    self.vmax = p["speed"]
                    self.acc = p["accel"]
                else:
                    self._run_vel(z["dir"] * cs, dt)
                    return
            if z["phase"] == "travel":
                if self._run_pos(dt):
                    self.offset = self.tgt
                    self.mech = self.tgt
                    self.zrn_done = True
                    self.mode, self.zrn = None, None
            return
        if self.mode == "pos":
            if self._run_pos(dt):
                self.mode = None
                if getattr(self, "_soft_pending", 0):
                    self.alarm |= self._soft_pending
                    self._soft_pending = 0
            return
        if self.mode == "jog":
            v = self.jog_dir * p["jog"]
            if p["soft_on"] and self.zrn_done and not p["infinite"]:
                u = self.mech - self.offset
                if (v > 0 and u >= p["soft_pos"]) or (v < 0 and u <= p["soft_neg"]):
                    v = 0.0
            self._run_vel(v, dt)
            if self.jog_dir == 0 and abs(self.v) < 1e-6:
                self.mode = None
            return
        self.v = 0.0

    def _run_vel(self, v_des, dt):
        a = self.p["accel"]
        dv = max(-a * dt, min(a * dt, v_des - self.v))
        self.v += dv
        self.mech += self.v * dt

    def _run_pos(self, dt):
        d = self.tgt - self.mech
        if abs(d) < 1e-6 and abs(self.v) < 1e-3:
            self.mech, self.v = self.tgt, 0.0
            return True
        a = max(self.acc, 1e-6)
        v_lim = math.sqrt(2 * a * abs(d))
        v_des = math.copysign(min(self.vmax, v_lim), d)
        dv = max(-a * dt, min(a * dt, v_des - self.v))
        self.v += dv
        step = self.v * dt
        if abs(step) >= abs(d) or (d > 0) != (step > 0) and abs(d) < 0.05:
            self.mech, self.v = self.tgt, 0.0
            return True
        self.mech += step
        return False

    def collide(self, prev_mech, code):
        self.mech = prev_mech
        self.halt()
        self.alarm |= code
        self.servo, self.t_on = False, 0.0


# =================================================================== chương trình Motion
class MotionError(ValueError):
    pass


AXIS_ARG_RE = re.compile(r"\[\s*([A-Za-z]\w*)\s*\]\s*([^\[]+)")


class MotionProgram:
    def __init__(self, name, src, sym):
        self.name, self.src = name, src
        self.errors, self.st = [], []
        self.local = {}
        self._compile(sym)

    def _resolve(self, sym):
        def r(tok):
            if tok in self.local:
                return self.local[tok]
            return sym.resolve(tok)
        return r

    def _compile(self, sym):
        # tách câu theo ';', giữ số dòng
        text = self.src
        stmts = []
        line = 1
        buf, start = "", 1
        i = 0
        while i < len(text):
            ch = text[i]
            if text.startswith("//", i):
                j = text.find("\n", i)
                i = len(text) if j < 0 else j
                continue
            if ch == ";":
                if buf.strip():
                    stmts.append((start, buf.strip()))
                buf = ""
                i += 1
                continue
            if ch == "\n":
                line += 1
            if not buf.strip():
                start = line
            buf += ch
            i += 1
        if buf.strip():
            self.errors.append(f"{self.name} dong {start}: thieu dau ';' sau '{buf.strip()[:30]}'")
        res = self._resolve(sym)
        in_var = False
        stack = []
        for ln, s in stmts:
            u = s.upper()
            try:
                if u == "VAR":
                    in_var = True
                    continue
                if u == "END_VAR":
                    in_var = False
                    continue
                if in_var:
                    m = re.match(r"^([A-Za-z_]\w*)\s*:\s*(\S+)$", s)
                    if not m:
                        raise MotionError(f"khai bao bien: Ten : DIA_CHI (vd. YeuCau : MB000301)")
                    self.local[m.group(1)] = sym.resolve(m.group(2))
                    continue
                op = u.split()[0] if u.split() else ""
                rest = s[len(op):].strip()
                if op in ("ABS", "INC", "END"):
                    self.st.append([op, ln])
                elif op in ("MOV", "MVS", "ZRN", "POS"):
                    feed = None
                    m = re.search(r"\s+F\s*=?\s*(\S+)\s*$", rest)
                    if op == "MVS" and m:
                        feed = Expr(m.group(1), res)
                        rest = rest[:m.start()].strip()
                    args = []
                    for am in AXIS_ARG_RE.finditer(rest):
                        ax = am.group(1).upper()
                        if ax not in AXES:
                            raise MotionError(f"truc '{am.group(1)}' khong co (A1 B1 C1)")
                        val = am.group(2).strip()
                        if op == "ZRN" and val != "0":
                            raise MotionError("ZRN: gia tri sau ten truc phai la 0 (vd. ZRN [A1]0;)")
                        args.append((ax, Expr(val, res)))
                    if not args:
                        raise MotionError(f"{op} can it nhat mot truc, vd. {op} [A1]900;")
                    self.st.append([op, ln, args, feed])
                elif op == "IOW":
                    self.st.append([op, ln, Expr(rest, res)])
                elif op in ("TIM1MS", "TIM"):
                    m = re.match(r"^T\s*=?\s*(.+)$", rest, re.I)
                    if not m:
                        raise MotionError(f"{op} T<thoi gian>, vd. {op} T250;")
                    self.st.append([op, ln, Expr(m.group(1), res), 0.001 if op == "TIM1MS" else 0.01])
                elif op == "WHILE":
                    stack.append(("WHILE", len(self.st)))
                    self.st.append(["WHILE", ln, Expr(rest, res), None])
                elif op == "WEND":
                    if not stack or stack[-1][0] != "WHILE":
                        raise MotionError("WEND khong co WHILE")
                    _, k = stack.pop()
                    self.st.append(["WEND", ln, k])
                    self.st[k][3] = len(self.st)
                elif op == "IF":
                    stack.append(("IF", len(self.st)))
                    self.st.append(["IF", ln, Expr(rest, res), None])
                elif op == "ELSE":
                    if not stack or stack[-1][0] != "IF":
                        raise MotionError("ELSE khong co IF")
                    _, k = stack.pop()
                    stack.append(("ELSE", len(self.st)))
                    self.st.append(["ELSE", ln, None])
                    self.st[k][3] = len(self.st)
                elif op in ("IEND", "ENDIF", "END_IF"):
                    if not stack or stack[-1][0] not in ("IF", "ELSE"):
                        raise MotionError("IEND khong co IF")
                    kind, k = stack.pop()
                    if kind == "IF":
                        self.st[k][3] = len(self.st)
                    else:
                        self.st[k][2] = len(self.st)
                elif "=" in s and not re.match(r"^[^=]*[<>!]=", s):
                    lhs, rhs = s.split("=", 1)
                    a = res(lhs.strip())
                    self.st.append(["SET", ln, a, Expr(rhs, res)])
                else:
                    raise MotionError(f"cau lenh khong hieu: '{s[:40]}'")
            except (MotionError, ExprError, SymbolError, AddrError) as e:
                self.errors.append(f"{self.name} dong {ln}: {e}")
        for kind, k in stack:
            self.errors.append(f"{self.name} dong {self.st[k][1]}: {kind} chua dong (WEND / IEND)")
        if not self.st or self.st[-1][0] != "END":
            self.st.append(["END", 0])


class Runner:
    """một lần chạy chương trình Motion, gắn với struct MSEE_DATA."""

    def __init__(self, prog):
        self.prog = prog
        self.reset()

    def reset(self):
        self.pc = 0
        self.inc = False
        self.wait = None
        self.running = False
        self.paused = False
        self.ended = False
        self.alarm = 0
        self.syspause = False
        self.moving = []


class MotionEngine:
    def __init__(self, mc, mech0):
        self.mc = mc
        self.axes = {n: Axis(n, mc.cfg["axes"][n], mech0[n]) for n in AXES}
        self.progs = {}
        self.runners = {}               # tên struct MSEE -> Runner
        self.errors = []
        self.test_run = False           # Test Run giữ trục (bỏ qua lệnh ServoOn của ladder)
        self.test_servo = {n: False for n in AXES}
        self.prev_ctl = {}

    # ------------------------------------------------------------ dịch
    def compile(self, motions, sym):
        self.progs, errs = {}, []
        for m in motions:
            mp = MotionProgram(m["name"], m["src"], sym)
            errs += mp.errors
            self.progs[m["name"].upper()] = mp
        for k, r in list(self.runners.items()):
            if r.prog.name.upper() in self.progs:
                r.prog = self.progs[r.prog.name.upper()]
            r.reset()
        self.errors = errs
        return errs

    # ------------------------------------------------------------ trục
    def tick(self, dt):
        regs = self.mc.regs
        for n, ax in self.axes.items():
            ax.p = self.mc.cfg["axes"][n]
            if self.test_run:
                servo = self.test_servo[n]
                zin = 0
                clear = 0
            else:
                servo = regs.get(axis_addr(n, "ServoOn")) if self.mc.running else 0
                zin = regs.get(axis_addr(n, "ZeroPointReturn.InputSignal")) if self.mc.running else 0
                clear = regs.get(axis_addr(n, "AlarmClear")) if self.mc.running else 0
            ax.tick(dt, servo, zin, clear)
            sc = ax.scale
            regs.set(axis_addr(n, "Ready"), 1)
            regs.set(axis_addr(n, "Running"), 1 if ax.servo else 0)
            regs.set(axis_addr(n, "Warning"), ax.warning)
            regs.set(axis_addr(n, "Alarm"), ax.alarm)
            regs.set(axis_addr(n, "Busy"), 1 if ax.busy() else 0)
            regs.set(axis_addr(n, "PositioningCompleted"), 0 if ax.busy() else 1)
            regs.set(axis_addr(n, "ZeroPointReturnCompleted"), 1 if ax.zrn_done else 0)
            regs.set(axis_addr(n, "Position"), int(round(ax.pos() * sc)))
            regs.set(axis_addr(n, "CommandPosition"),
                     int(round(((ax.tgt - ax.offset) if ax.mode == "pos" else ax.pos()) * sc)))
            regs.set(axis_addr(n, "Speed"), int(round(ax.v * sc)))

    def power_cycle(self):
        """tắt / bật nguồn: bộ mã hoá tương đối mất gốc toạ độ."""
        for ax in self.axes.values():
            ax.offset = ax.mech
            ax.zrn_done = False
            ax.halt()

    # ------------------------------------------------------------ MSEE
    def msee(self, ins):
        name, data_name = ins.arg
        regs = self.mc.regs
        base = ins.a
        f = {k: Addr(base.area, t, base.word + off, bit) for k, (t, off, bit) in STRUCTS["MSEE_DATA"].items()}
        prog = self.progs.get(name)
        r = self.runners.get(data_name)
        if r is None or (prog is not None and r.prog is not prog):
            if prog is None:
                return
            r = self.runners[data_name] = Runner(prog)
        prev = self.prev_ctl.get(data_name, 0)
        ctl = regs.get(f["Control"]) & 0xF
        self.prev_ctl[data_name] = ctl
        rise = ctl & ~prev
        if rise & 0x8:                                   # AlarmReset
            r.alarm, r.syspause = 0, False
            if not r.running:
                r.pc = 0
        if rise & 0x4 and r.running:                     # Stop: buộc dừng
            for ax in r.moving:
                self.axes[ax].stop()
            r.running = False
            r.syspause = True
            r.wait = None
            r.moving = []
            r.pc = 0
        if rise & 0x1 and not r.running and not r.alarm:  # Run
            r.reset()
            r.running = True
        r.paused = bool(ctl & 0x2) and r.running
        if r.running and not r.paused and not r.alarm:
            self._step(r, self.mc.cfg["h_ms"] / 1000.0)
        st = (1 if r.running else 0) | (2 if r.paused else 0) | (4 if not r.running else 0) \
            | (8 if r.alarm else 0) | (16 if r.syspause else 0)
        regs.set(f["Status"], st)
        regs.set(f["AlarmCode"], r.alarm)
        regs.set(f["Line"], r.prog.st[min(r.pc, len(r.prog.st) - 1)][1] if r.prog.st else 0)

    def _fail(self, r, code, ln):
        r.alarm = code
        r.running = False
        for ax in r.moving:
            self.axes[ax].stop()
        r.moving = []
        self.mc.log(f"[MP3300] {r.prog.name} dong {ln}: ALARM {code} - {PA_TEXT.get(code, '')}")

    def _step(self, r, dt):
        regs = self.mc.regs
        st = r.prog.st
        for _ in range(500):
            if r.pc >= len(st):
                r.running, r.ended = False, True
                return
            s = st[r.pc]
            op = s[0]
            try:
                if r.wait is not None:
                    kind = r.wait[0]
                    if kind == "axes":
                        for n in r.wait[1]:
                            if self.axes[n].alarm:
                                self._fail(r, PA_SOFT if self.axes[n].alarm & (AL_POS_SOFT | AL_NEG_SOFT)
                                           else PA_AXIS_ALARM, s[1])
                                return
                        if any(self.axes[n].busy() for n in r.wait[1]):
                            return
                        if any(not self.axes[n].servo for n in r.wait[1]):
                            self._fail(r, PA_SERVO, s[1])
                            return
                        r.moving = []
                    elif kind == "time":
                        r.wait[1] -= dt
                        if r.wait[1] > 1e-9:
                            return
                    elif kind == "iow":
                        if not s[2].eval(regs):
                            return
                    r.wait = None
                    r.pc += 1
                    continue
                if op == "END":
                    r.running, r.ended = False, True
                    return
                if op == "ABS":
                    r.inc = False
                elif op == "INC":
                    r.inc = True
                elif op in ("MOV", "MVS", "POS"):
                    args = [(n, float(e.eval(regs))) for n, e in s[2]]
                    if op == "MVS":
                        dists = []
                        for n, v in args:
                            ax = self.axes[n]
                            u = v / ax.scale
                            d = u if r.inc else (u - (ax.mech - ax.offset))
                            dists.append(abs(d))
                        L = math.sqrt(sum(d * d for d in dists)) or 1.0
                        if s[3] is not None:
                            feed = float(s[3].eval(regs)) / 60.0 / self.axes[args[0][0]].scale
                        else:
                            feed = self.axes[args[0][0]].p["speed"]
                        speeds = [max(feed * d / L, 1e-6) for d in dists]
                        accs = [self.axes[n].p["accel"] * d / L or self.axes[n].p["accel"]
                                for (n, _), d in zip(args, dists)]
                    else:
                        speeds = [self.axes[n].p["speed"] for n, _ in args]
                        accs = [None] * len(args)
                    for (n, v), sp, ac in zip(args, speeds, accs):
                        ax = self.axes[n]
                        code = ax.start_pos(v / ax.scale, sp, ac, relative=r.inc)
                        if code:
                            self._fail(r, code, s[1])
                            return
                    r.moving = [n for n, _ in args]
                    r.wait = ["axes", r.moving]
                    continue
                elif op == "ZRN":
                    for n, _ in s[2]:
                        code = self.axes[n].start_zrn()
                        if code:
                            self._fail(r, code, s[1])
                            return
                    r.moving = [n for n, _ in s[2]]
                    r.wait = ["axes", r.moving]
                    continue
                elif op == "IOW":
                    if not s[2].eval(regs):
                        r.wait = ["iow"]
                        return
                elif op in ("TIM1MS", "TIM"):
                    r.wait = ["time", float(s[2].eval(regs)) * s[3]]
                    continue
                elif op == "WHILE":
                    if not s[2].eval(regs):
                        r.pc = s[3]
                        continue
                elif op == "WEND":
                    r.pc = s[2]
                    continue
                elif op == "IF":
                    if not s[2].eval(regs):
                        r.pc = s[3]
                        continue
                elif op == "ELSE":
                    r.pc = s[2]
                    continue
                elif op == "SET":
                    v = s[3].eval(regs)
                    regs.set(s[2], int(v) if s[2].typ in ("B", "W", "L", "Q") else float(v))
                r.pc += 1
            except (ExprError, AddrError, ValueError, ZeroDivisionError):
                self._fail(r, PA_EXPR, s[1])
                return
        # quá 500 câu trong một lần quét (vòng lặp không chờ): để lần quét sau chạy tiếp


# ------------------------------------------------------------ Test Run (MPE720 → Start → Test Run)
# giữ trục khi MP3300 STOP: bật servo từng trục, jog, đi tới vị trí

def test_begin(self):
    if self.mc.running and any(p.get("enabled", True) for p in self.mc.programs):
        return False                     # như MPE720: phải Disable các bản vẽ ladder trước
    self.test_run = True
    return True


def test_end(self):
    self.test_run = False
    for n in AXES:
        self.test_servo[n] = False
        self.axes[n].jog_dir = 0


def test_set_servo(self, n, on):
    if self.test_begin():
        self.test_servo[n] = bool(on)


def test_jog(self, n, direction):
    ax = self.axes[n]
    if not self.test_run or not ax.servo:
        return False
    ax.jog_dir = direction
    if direction:
        ax.mode = "jog"
    return True


def test_move_mech(self, n, mech_target, speed=None):
    """đi tới vị trí cơ khí (dùng cho nút thử ở tab Thiết bị và kiểm thử)."""
    if not self.test_begin():
        return False
    self.test_servo[n] = True
    ax = self.axes[n]
    ax.servo, ax.t_on = True, 1.0
    return ax.start_pos(mech_target - ax.mech, speed or ax.p["speed"] * 3, relative=True) == 0


MotionEngine.test_begin = test_begin
MotionEngine.test_end = test_end
MotionEngine.test_set_servo = test_set_servo
MotionEngine.test_jog = test_jog
MotionEngine.test_move_mech = test_move_mech
