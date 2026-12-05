"""Trạm thí nghiệm: robot YRC1000micro + thiết bị + Control Panel / I/O Box + (GĐ3) machine controller MP3300.

Nối dây (Bài 1, Bảng 1 Bài 2):
  Robot IN#5..8  <- công tắc I4..I7 Control Panel        Robot OT#5..8 -> đèn Q4..Q7 Control Panel
  Robot IN#1..4  <- MC DO_01..04                          Robot OT#3    -> MC DI_12
  Robot OT#1     -> nam châm trên tay robot
  MC DI_00..03 <- nút START STOP Servo_ON Robot_ON        MC DI_04..11 <- cảm biến POT/NOT/HOME B, C, HOME_A, băng tải
  MC DI_16..23 <- công tắc I0..I7 Control Panel           MC DI_24..31 <- công tắc I0..I7 I/O Box
  MC DO_00 -> biến tần băng tải   MC DO_05 -> nam châm MAG2   MC DO_16..23 -> đèn Control Panel   DO_24..31 -> đèn I/O Box
Chu kỳ 20 ms: Ethernet -> MC -> robot (+ kiểm va chạm) -> thiết bị.
"""
import numpy as np

from .core import kinematics as K
from .plant import layout as L
from .plant.plant import Plant
from .plant.collision import Collider, TOL
from .robot.yrc import YRC1000
from .robot.hse import HSEServer
from .mc.mp3300 import MP3300, ROBOT_IP, ROBOT_PORT, MECH0
from .mc.motion import AL_OT, AL_COLLIDE, MotionEngine
from .robot.yrc import HOME

DT = 0.02


class ManualDevices:
    """băng tải / MAG2 điều khiển bằng nút khi MP3300 STOP (trục A B C là servo của MP3300: dùng Test Run)."""

    def __init__(self):
        self.conv = False
        self.mag2 = False


def _cross(a, b, levels):
    """mức cảm biến cuối cùng bị vượt khi đi từ a tới b (vượt theo chiều dương)."""
    hits = [v for v in levels if min(a, b) - 1e-9 <= v <= max(a, b) + 1e-9]
    if not hits:
        return None
    return max(hits) if b >= a else min(hits)


class Station:
    def __init__(self, log=print, lan=False, tool_len=45.0):
        self.log = log
        self.yrc = YRC1000(log=log, tool_len=tool_len, dt=DT)
        self.plant = Plant()
        self.coll = Collider(self.plant, tool_len)
        self.coll.tool_T = lambda: self.yrc.tool
        self.yrc.collision_check = self.coll.check_robot
        self.hse = HSEServer(self.yrc, log=log, host="0.0.0.0" if lan else "127.0.0.1")
        self.panel = {"btn": [0] * 4, "sw": [0] * 8, "box": [0] * 8}
        self.mc_do = [0] * 32          # đầu ra MC (DO_00..31)
        self.mc_di = [0] * 32
        self.mc = MP3300(log=log)
        self.mc.send = self._mc_send
        self._attach_latches()
        self.dev = ManualDevices()
        self.layout = "A1A2"           # cách bày vật của bài đang làm (để Reset hệ thống bày lại)
        self.t = 0.0
        self.contact = ""

    def _attach_latches(self):
        # chốt vị trí cạnh lên của cảm biến zero (servopack chốt bằng phần cứng, không trễ theo chu kỳ quét)
        ax = self.mc.motion.axes
        ax["B1"].latch = lambda a, b: _cross(a, b, [L.B_HOME])
        ax["C1"].latch = lambda a, b: _cross(a, b, [L.C_HOME])
        ax["A1"].latch = lambda a, b: _cross(a, b, [L.HOME_A_ANG + 360.0 * k
                                                    for k in range(int(min(a, b) // 360) - 1, int(max(a, b) // 360) + 2)])

    # ------------------------------------------------------------ đèn
    def panel_lamps(self):
        y = self.yrc
        return [1 if (self.mc_do[16 + i] or (i >= 4 and y.OT[i + 1])) else 0 for i in range(8)]

    def box_lamps(self):
        return [self.mc_do[24 + i] for i in range(8)]

    # ------------------------------------------------------------ chu kỳ
    def tick(self):
        self.t += DT
        y, pl = self.yrc, self.plant
        self.hse.poll()
        # ---- đầu vào robot
        for i in range(4):
            y.IN[1 + i] = self.mc_do[1 + i]
            y.IN[5 + i] = self.panel["sw"][4 + i]
        # ---- machine controller (GĐ3)
        s = pl.sensors()
        di = [0] * 32
        for i in range(4):
            di[i] = self.panel["btn"][i]
        for i, k in enumerate(("pot_b", "not_b", "home_b", "pot_c", "not_c", "home_c", "home_a", "conv")):
            di[4 + i] = int(s[k])
        di[12] = y.OT[3]
        for i in range(8):
            di[16 + i] = self.panel["sw"][i]
            di[24 + i] = self.panel["box"][i]
        self.mc_di = di
        ax = self.mc.motion.axes
        pb, pc = ax["B1"].mech, ax["C1"].mech
        self.mc_do = self.mc.scan(DT, di)
        d = self.dev
        # cữ chặn cơ khí và va chạm của thanh trượt
        for n, lo_hi, prev in (("B1", L.B_MECH, pb), ("C1", L.C_MECH, pc)):
            if not lo_hi[0] <= ax[n].mech <= lo_hi[1]:
                ax[n].collide(min(max(ax[n].mech, lo_hi[0]), lo_hi[1]), AL_OT)
                self.log(f"[MP3300] truc {n} cham cu chan co khi (overtravel) - servo OFF, alarm")
        if self.coll.gantry_pen(ax["B1"].mech, ax["C1"].mech)[0] > TOL:
            what = self.coll.gantry_pen(ax["B1"].mech, ax["C1"].mech)[1]
            for n, prev in (("B1", pb), ("C1", pc)):
                if abs(ax[n].mech - prev) > 1e-9:
                    ax[n].collide(prev, AL_COLLIDE)
            self.log(f"[MP3300] thanh truot va cham: {what} - dung truc, alarm")
        a, b, c = ax["A1"].mech, ax["B1"].mech, ax["C1"].mech
        if self.mc.running:                          # MC RUN: băng tải theo DO_00 (biến tần S1), MAG2 theo DO_05
            conv, mag2 = bool(self.mc_do[0]), bool(self.mc_do[5])
        else:
            conv, mag2 = d.conv, d.mag2
        # ---- robot
        y.tick()
        # ---- thiết bị
        pl.conv_on = conv
        pl.update(DT, K.fk(y.q, y.tool), bool(y.OT[1]), mag2, a, b, c)
        for ev in pl.events:
            if ev[0] == "grab":
                self.log(f"[thiet bi] {'robot' if ev[1] == 'robot' else 'thanh truot'} hut vat #{ev[2]}")
            elif ev[0] == "drop":
                self.log(f"[thiet bi] {'robot' if ev[1] == 'robot' else 'thanh truot'} tha vat #{ev[2]} -> {ev[3]}")

    def _mc_send(self, ip, port, data):
        """MP3300 gửi UDP qua 218IFD: chỉ robot (ROBOT_IP:10040) trả lời."""
        if ip.strip() != ROBOT_IP or int(port) != ROBOT_PORT:
            return None
        return self.hse.handle(bytes(data), src=f"MP3300 {self.mc.cfg['ip']}")

    # ------------------------------------------------------------ bày bài
    def setup(self, name):
        pl = self.plant
        pl.remove(lambda p: p.holder is None)
        self.layout = name
        if name == "CONV":
            pl.add_on_conveyor()
        if name == "A1A2":
            pl.add_on_cell("A1", 0)
            pl.add_on_cell("A2", 1)
        elif name == "A1A2A3":
            for k, c in enumerate(("A1", "A2", "A3")):
                pl.add_on_cell(c, k % 2)
        self.log(f"[phong lab] bay vat: {name}")

    def reset_system(self):
        """đưa cả trạm về như lúc vừa bật / vừa nạp code: robot về 0 (servo OFF, hết alarm, I/O = 0),
        bày lại vật theo bài đang làm, mâm xoay / thanh trượt về vị trí lúc bật máy, MP3300 STOP.
        Giữ nguyên JOB, biến vị trí P, biến B I D R, ladder / Motion / thông số trục và thanh ghi C."""
        y = self.yrc
        y.abort()
        y._servo_off()
        y.ready = y.enable = y.estop = y.hold_btn = False
        y.reset_alarm()
        y.mc.hold = False
        y.mc.jog = None
        y.mc.q = HOME.copy()
        y.IN = [0] * len(y.IN)
        y.OT = [0] * len(y.OT)
        y._pulses = {}
        y.state, y.run_kind, y.pause_reason = "STOP", None, ""
        y.cursor = (y.job_sel, 0)
        # ---- MP3300: STOP, xoá thanh ghi (trừ C), trục servo như vừa bật nguồn (chưa về zero)
        mc = self.mc
        mc.stop()
        mc.regs.clear(("S", "M", "G", "I", "O", "D", "X"))
        mc.timers, mc.counters, mc._msg = {}, {}, {}
        compiled = mc.compiled
        mc.motion = MotionEngine(mc, MECH0)
        self._attach_latches()
        if compiled:
            mc.compiled = False
            mc.compile()
        # ---- thiết bị, bảng điều khiển
        self.dev = ManualDevices()
        self.panel = {"btn": [0] * 4, "sw": [0] * 8, "box": [0] * 8}
        self.mc_do, self.mc_di = [0] * 32, [0] * 32
        self.contact = ""
        pl = self.plant
        pl.clear()
        pl.conv_on = False
        self.setup(self.layout)
        self.log("[phong lab] RESET he thong: robot ve 0, servo OFF, bay lai vat, MP3300 STOP, truc ve vi tri bat may")

    def to_dict(self):
        return {"robot": self.yrc.to_dict(), "mc": self.mc.to_dict()}

    def from_dict(self, d):
        self.yrc.from_dict(d.get("robot", {}))
        if "mc" in d:
            self.mc.from_dict(d["mc"])
