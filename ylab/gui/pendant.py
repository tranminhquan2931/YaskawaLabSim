"""Bộ lập trình (programming pendant) dạng màn hình: các nút theo Bảng 2 Bài 1."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QGridLayout, QHBoxLayout, QVBoxLayout, QPushButton, QLabel, QGroupBox,
                               QButtonGroup, QRadioButton, QComboBox, QSizePolicy)

from ..core.kinematics import NAMES

CART_NAMES = ("X", "Y", "Z", "Rx", "Ry", "Rz")


def hold_button(text, on_press, on_release, style=""):
    b = QPushButton(text)
    b.setAutoRepeat(False)
    b.pressed.connect(on_press)
    b.released.connect(on_release)
    if style:
        b.setStyleSheet(style)
    return b


class Lamp(QLabel):
    def __init__(self, text):
        super().__init__(text)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumWidth(80)
        self.set("off")

    def set(self, st):
        col = {"off": "#3a3a3a", "on": "#2ecc40", "blink": "#9be7a6", "red": "#e53935", "amber": "#ffb300"}[st]
        fg = "#111" if st in ("on", "blink", "amber") else "#ddd"
        self.setStyleSheet(f"background:{col}; color:{fg}; border-radius:4px; padding:3px; font-weight:bold")


class Pendant(QWidget):
    """phát lệnh qua hàm act(tên, *tham số) do cửa sổ chính cung cấp."""

    def __init__(self, act):
        super().__init__()
        self.act = act
        v = QVBoxLayout(self)
        # ---- trạng thái
        st = QHBoxLayout()
        self.l_servo, self.l_run, self.l_hold, self.l_alarm = Lamp("SERVO ON"), Lamp("START"), Lamp("HOLD"), Lamp("ALARM")
        for w in (self.l_servo, self.l_run, self.l_hold, self.l_alarm):
            st.addWidget(w)
        v.addLayout(st)
        # ---- Mode Switch
        g = QGroupBox("Mode Switch")
        h = QHBoxLayout(g)
        self.mode_grp = QButtonGroup(self)
        for m in ("TEACH", "PLAY", "REMOTE"):
            r = QRadioButton(m)
            r.setChecked(m == "TEACH")
            r.toggled.connect(lambda on, m=m: on and act("set_mode", m))
            self.mode_grp.addButton(r)
            h.addWidget(r)
        v.addWidget(g)
        # ---- nút vận hành
        g = QGroupBox("Vận hành")
        gl = QGridLayout(g)
        gl.addWidget(QPushButton("START", clicked=lambda: act("start_play")), 0, 0)
        gl.addWidget(QPushButton("HOLD", clicked=lambda: act("hold")), 0, 1)
        estop = QPushButton("EMERGENCY STOP", clicked=lambda: act("toggle_estop"))
        estop.setStyleSheet("background:#c62828; color:white; font-weight:bold")
        gl.addWidget(estop, 0, 2)
        gl.addWidget(QPushButton("SERVO ON READY", clicked=lambda: act("servo_on_ready")), 1, 0)
        self.b_enable = hold_button("Enable Switch (giữ / phím SPACE)", lambda: act("enable", True),
                                    lambda: act("enable", False), "background:#fff3c4")
        gl.addWidget(self.b_enable, 1, 1, 1, 2)
        gl.addWidget(QPushButton("RESET alarm", clicked=lambda: act("reset_alarm")), 2, 0)
        gl.addWidget(hold_button("Work Home (giữ FWD)", lambda: act("work_home"), lambda: act("release_manual")), 2, 1)
        gl.addWidget(hold_button("Second Home (giữ)", lambda: act("second_home"), lambda: act("release_manual")), 2, 2)
        v.addWidget(g)
        # ---- COORD / MANUAL SPEED
        g = QGroupBox("[COORD]  và  [MANUAL SPEED]")
        gl = QGridLayout(g)
        self.coord_grp = QButtonGroup(self)
        for i, c in enumerate(("JOINT", "CARTESIAN", "TOOL", "USER")):
            r = QRadioButton(c)
            r.setChecked(c == "JOINT")
            r.toggled.connect(lambda on, c=c: on and act("set_coord", c))
            self.coord_grp.addButton(r)
            gl.addWidget(r, 0, i)
        self.uf = QComboBox()
        self.uf.addItems(["UF1"])
        self.uf.currentTextChanged.connect(lambda t: t and act("set_uf", int(t[2:])))
        gl.addWidget(self.uf, 0, 4)
        self.speed_grp = QButtonGroup(self)
        for i, s in enumerate(("INCH", "LOW", "MED", "HIGH")):
            r = QRadioButton(s)
            r.setChecked(s == "MED")
            r.toggled.connect(lambda on, s=s: on and act("set_speed", s))
            self.speed_grp.addButton(r)
            gl.addWidget(r, 1, i)
        gl.addWidget(hold_button("HIGH SPEED", lambda: act("high_speed", True), lambda: act("high_speed", False)), 1, 4)
        v.addWidget(g)
        # ---- phím trục
        g = QGroupBox("[Axis Key] - giữ để chạy (bàn phím: Q/A W/S E/D R/F T/G Y/H)")
        gl = QGridLayout(g)
        self.axis_lbl = []
        for i in range(6):
            lbl = QLabel(NAMES[i])
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setMinimumWidth(40)
            self.axis_lbl.append(lbl)
            gl.addWidget(hold_button("−", lambda i=i: act("jog", i, -1), lambda: act("jog", 0, 0)), i, 0)
            gl.addWidget(lbl, i, 1)
            gl.addWidget(hold_button("+", lambda i=i: act("jog", i, 1), lambda: act("jog", 0, 0)), i, 2)
        self.pos_lbl = QLabel()
        self.pos_lbl.setStyleSheet("font-family: Consolas, 'DejaVu Sans Mono'; font-size: 11px")
        self.pos_lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        gl.addWidget(self.pos_lbl, 0, 3, 6, 1)
        v.addWidget(g)
        # ---- dụng cụ
        g = QGroupBox("Dụng cụ / I/O robot (INTERLOCK + SELECT)")
        h = QHBoxLayout(g)
        h.addWidget(QPushButton("OT#1 nam châm ON/OFF", clicked=lambda: act("toggle_out", 1)))
        self.io_lbl = QLabel()
        self.io_lbl.setStyleSheet("font-family: Consolas, 'DejaVu Sans Mono'")
        h.addWidget(self.io_lbl)
        v.addWidget(g)
        v.addStretch(1)

    @staticmethod
    def _sync(grp, text):
        for b in grp.buttons():
            if b.text() == text and not b.isChecked():
                b.blockSignals(True)
                b.setChecked(True)
                b.blockSignals(False)

    def refresh(self, s):
        self._sync(self.mode_grp, s["mode"])
        self._sync(self.coord_grp, s["coord"])
        self._sync(self.speed_grp, s["speed"])
        blink = (int(s["t"] * 4) % 2) == 0
        if s["servo"]:
            self.l_servo.set("on")
        elif s["ready"] and s["mode"] == "TEACH":
            self.l_servo.set("blink" if blink else "off")
        else:
            self.l_servo.set("off")
        self.l_run.set("on" if s["state"] == "RUN" else "off")
        self.l_hold.set("amber" if s["state"] == "HOLD" else "off")
        self.l_alarm.set("red" if (s["alarm"] or s["estop"]) else "off")
        cart = s["coord"] != "JOINT"
        for i, l in enumerate(self.axis_lbl):
            l.setText(CART_NAMES[i] if cart else NAMES[i])
        q, p, pu = s["q"], s["pose"], s["pulse"]
        txt = ["Khớp (độ)        Xung"]
        txt += [f"{NAMES[i]}: {q[i]:9.3f}   {pu[i]:9d}" for i in range(6)]
        txt += ["", "TCP hệ đế (mm, độ)"]
        txt += [f"{CART_NAMES[i]:>2}: {p[i]:9.3f}" for i in range(6)]
        if s["coord"] == "USER":
            txt += ["", f"TCP hệ USER {s['uf']}"] + [f"{CART_NAMES[i]:>2}: {s['pose_user'][i]:9.3f}" for i in range(6)]
        if s["singular"]:
            txt += ["", "⚠ cổ tay gần điểm kỳ dị (B ≈ 0)"]
        self.pos_lbl.setText("\n".join(txt))
        self.io_lbl.setText("OT#1-8: " + "".join("■" if v else "□" for v in s["OT"][:8]) +
                            "   IN#1-8: " + "".join("■" if v else "□" for v in s["IN"][:8]))
