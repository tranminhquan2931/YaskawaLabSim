"""Thiết bị và vật trong phòng thí nghiệm (mô hình vật lý đơn giản, đơn vị mm, độ).

- Vật: tấm thép vuông PIECE x PIECE x PIECE_H, có vị trí (x, y, z đáy) và góc quay quanh Z.
- Nam châm robot (OT#1) / nam châm thanh trượt (MAG2): bật khi mặt nam châm nằm sát mặt trên vật
  (khe hở -2..+4 mm, lệch ngang < 15 mm, dụng cụ chúc xuống nghiêng < 15 độ) thì vật bị hút, đi theo nam châm.
  Tắt thì vật rơi thẳng xuống mặt đỡ cao nhất bên dưới (mặt bàn, palette, băng tải, mâm, khay, vật khác) -> xếp chồng.
- Băng tải: khi chạy, vật trên băng đi theo +X tới chặn cuối; cảm biến cuối băng.
- Mâm xoay: vật nằm trên mâm quay theo mâm. Thanh trượt B / C: vị trí cơ khí do machine controller đặt.
- Khay ra: vật nằm trên khay TRAY_LIFE giây thì trượt xuống thùng (biến mất).
"""
import math

import numpy as np

from . import layout as L
from ..core.mathx import rotz


class Piece:
    _n = 0

    def __init__(self, x, y, z, yaw=0.0, kind=0):
        Piece._n += 1
        self.id = Piece._n
        self.x, self.y, self.z, self.yaw = float(x), float(y), float(z), float(yaw)
        self.kind = kind                      # 0: hình ngôi sao, 1: hình tròn (chỉ để vẽ)
        self.holder = None                    # None | 'robot' | 'gantry'
        self.rel = None                       # 4x4 vật trong hệ nam châm khi đang bị giữ
        self.on = None                        # mặt đỡ: 'ban' 'palette' 'bang tai' 'mam' 'khay' | Piece
        self.tray_t = 0.0

    @property
    def top(self):
        return self.z + L.PIECE_H

    def T(self):
        M = np.eye(4)
        M[:3, :3] = rotz(self.yaw)
        M[:3, 3] = (self.x, self.y, self.z)
        return M

    def contains(self, x, y, margin=0.0):
        c, s = math.cos(math.radians(-self.yaw)), math.sin(math.radians(-self.yaw))
        dx, dy = x - self.x, y - self.y
        u, v = c * dx - s * dy, s * dx + c * dy
        h = L.PIECE / 2 + margin
        return abs(u) <= h and abs(v) <= h


def _in_rect(x, y, cx, cy, sx, sy):
    return abs(x - cx) <= sx / 2 and abs(y - cy) <= sy / 2


class Plant:
    def __init__(self):
        self.pieces = []
        self.conv_on = False
        self.a_deg = 0.0                      # góc cơ khí mâm xoay
        self.b_mm = 0.0                       # vị trí cơ khí trục B, C
        self.c_mm = 0.0
        self.events = []
        self.t = 0.0

    # ---------------------------------------------------------- bày vật
    def clear(self):
        self.pieces = []

    def add_piece(self, x, y, yaw=0.0, kind=0):
        z, on = self.support_at(x, y, None)
        p = Piece(x, y, z, yaw, kind)
        p.on = on
        self.pieces.append(p)
        return p

    def add_on_cell(self, cell, kind=0):
        x, y, ang, _, _ = L.CELLS[cell]
        return self.add_piece(x, y, ang, kind)

    def add_on_conveyor(self):
        x = L.CONV_X0 + L.PIECE / 2 + 5
        for p in self.pieces:
            if p.holder is None and p.on == "bang tai" and abs(p.x - x) < L.PIECE + 5:
                return None
        return self.add_piece(x, L.CONV_Y, 0.0, len(self.pieces) % 2)

    def remove(self, pred):
        gone = [p for p in self.pieces if pred(p)]
        ids = {p.id for p in gone}
        self.pieces = [p for p in self.pieces if p.id not in ids]
        for p in self.pieces:                 # vật đang nằm trên vật bị lấy đi thì rơi xuống
            if isinstance(p.on, Piece) and p.on.id in ids:
                self._drop(p)
        return len(gone)

    # ---------------------------------------------------------- mặt đỡ
    def support_at(self, x, y, me):
        """(z mặt đỡ cao nhất tại (x, y), tên) bỏ qua vật `me` và vật đang bị giữ."""
        best, name = 0.0, "ban"

        def take(z, n):
            nonlocal best, name
            if z > best:
                best, name = z, n

        if _in_rect(x, y, L.PAL_CX, L.PAL_CY, L.PAL_SX, L.PAL_SY):
            take(L.PAL_TOP, "palette")
        if L.CONV_X0 <= x <= L.CONV_X1 and abs(y - L.CONV_Y) <= L.CONV_W / 2:
            take(L.CONV_TOP, "bang tai")
        if math.hypot(x - L.ROT_C[0], y - L.ROT_C[1]) <= L.ROT_R:
            take(L.ROT_TOP, "mam")
        if _in_rect(x, y, L.TRAY_C[0], L.TRAY_C[1], L.TRAY_SX, L.TRAY_SY):
            take(L.TRAY_TOP, "khay")
        for p in self.pieces:
            if p is me or p.holder is not None:
                continue
            if p.contains(x, y, margin=-3.0):
                if p.top > best:
                    best, name = p.top, p
        return best, name

    def _drop(self, p):
        z, on = self.support_at(p.x, p.y, p)
        p.z, p.on = z, on
        p.tray_t = 0.0
        return on

    def root(self, p, depth=0):
        if isinstance(p.on, Piece) and depth < 20:
            return self.root(p.on, depth + 1)
        return p.on

    # ---------------------------------------------------------- nam châm
    def gantry_face(self):
        """mặt nam châm MAG2 (x, y, z) theo vị trí cơ khí B, C."""
        return L.GANTRY_X0 + self.b_mm, L.GANTRY_Y, L.GANTRY_Z0 + self.c_mm

    def _try_grab(self, who, T_face):
        z_axis = T_face[:3, 2]
        if who == "robot" and z_axis[2] > -math.cos(math.radians(15)):
            return None                       # dụng cụ không chúc xuống
        if self.holding(who):
            return None                       # mỗi nam châm chỉ giữ 1 vật
        fx, fy, fz = T_face[:3, 3]
        best, key = None, None
        for p in self.pieces:
            if p.holder is not None:
                continue
            gap = fz - p.top
            r = math.hypot(p.x - fx, p.y - fy)
            if -2.0 <= gap <= 4.0 and r < 15.0:
                k = (-p.top, r)               # vật cao nhất, rồi vật gần tâm nam châm nhất
                if best is None or k < key:
                    best, key = p, k
        if best is None:
            return None
        for q in self.pieces:                 # vật nằm trên vật bị hút -> không hút được (đã chọn vật cao nhất)
            if q.on is best:
                return None
        best.holder = who
        best.on = None
        best.z = fz - L.PIECE_H if abs(fz - best.top) < 4 else best.z
        best.rel = np.linalg.inv(T_face) @ best.T()
        self.events.append(("grab", who, best.id))
        return best

    def _release(self, who):
        for p in self.pieces:
            if p.holder == who:
                p.holder, p.rel = None, None
                on = self._drop(p)
                self.events.append(("drop", who, p.id, on.__class__.__name__ if isinstance(on, Piece) else on))

    def _follow(self, p, T_face):
        M = T_face @ p.rel
        p.x, p.y = float(M[0, 3]), float(M[1, 3])
        p.z = float(M[2, 3])
        p.yaw = math.degrees(math.atan2(M[1, 0], M[0, 0]))

    def holding(self, who):
        return [p for p in self.pieces if p.holder == who]

    # ---------------------------------------------------------- chu kỳ
    def update(self, dt, T_tool_face, robot_mag, gantry_mag, a_deg, b_mm, c_mm):
        self.t += dt
        self.events = []
        # mâm xoay: vật trên mâm (và vật chồng lên) quay theo
        da = a_deg - self.a_deg
        self.a_deg = a_deg
        if abs(da) > 1e-9:
            c, s = math.cos(math.radians(da)), math.sin(math.radians(da))
            for p in self.pieces:
                if p.holder is None and self.root(p) == "mam":
                    dx, dy = p.x - L.ROT_C[0], p.y - L.ROT_C[1]
                    p.x, p.y = L.ROT_C[0] + c * dx - s * dy, L.ROT_C[1] + s * dx + c * dy
                    p.yaw += da
        self.b_mm, self.c_mm = b_mm, c_mm
        # băng tải
        if self.conv_on:
            on_belt = sorted((p for p in self.pieces if p.holder is None and p.on == "bang tai"), key=lambda p: -p.x)
            front = L.CONV_X1
            for p in on_belt:
                lim = front - L.PIECE / 2
                p.x = min(p.x + L.CONV_SPEED * dt, lim) if p.x < lim else p.x
                front = p.x - L.PIECE / 2 - 1.0
                for q in self.pieces:          # vật chồng trên vật đang chạy đi theo
                    if q.on is p:
                        q.x, q.y = p.x, p.y
        # nam châm robot
        if robot_mag and not self.holding("robot") and T_tool_face is not None:
            self._try_grab("robot", T_tool_face)
        elif not robot_mag and self.holding("robot"):
            self._release("robot")
        for p in self.holding("robot"):
            self._follow(p, T_tool_face)
        # nam châm thanh trượt
        gx, gy, gz = self.gantry_face()
        Tg = np.eye(4)
        Tg[:3, :3] = np.diag([1.0, -1.0, -1.0])     # mặt nam châm chúc xuống
        Tg[:3, 3] = (gx, gy, gz)
        if gantry_mag and not self.holding("gantry"):
            self._try_grab("gantry", Tg)
        elif not gantry_mag and self.holding("gantry"):
            self._release("gantry")
        for p in self.holding("gantry"):
            self._follow(p, Tg)
        # khay ra
        gone = []
        for p in self.pieces:
            if p.holder is None and self.root(p) == "khay":
                p.tray_t += dt
                if p.tray_t >= L.TRAY_LIFE:
                    gone.append(p.id)
        if gone:
            self.remove(lambda p: p.id in gone)
            self.events.append(("tray", len(gone)))

    # ---------------------------------------------------------- cảm biến
    def sensors(self):
        b, c = self.b_mm, self.c_mm
        a = self.a_deg % 360.0
        conv = any(p.holder is None and p.on == "bang tai" and abs(p.x - L.CONV_SENSOR_X) < L.PIECE / 2
                   for p in self.pieces)
        return {"pot_b": b >= L.B_POT, "not_b": b <= L.B_NOT, "home_b": b >= L.B_HOME,
                "pot_c": c >= L.C_POT, "not_c": c <= L.C_NOT, "home_c": c >= L.C_HOME,
                "home_a": (a - L.HOME_A_ANG) % 360.0 < 6.0, "conv": conv}

    # ---------------------------------------------------------- tổng hợp
    def count_on(self, where):
        """số vật (không bị giữ) có gốc đỡ là `where` (palette / mam / khay / bang tai) hoặc nằm trong ô palette."""
        if where in L.CELLS:
            x, y, ang, sx, sy = L.CELLS[where]
            c, s = math.cos(math.radians(-ang)), math.sin(math.radians(-ang))
            n = 0
            for p in self.pieces:
                if p.holder is None:
                    dx, dy = p.x - x, p.y - y
                    if abs(c * dx - s * dy) <= sx / 2 and abs(s * dx + c * dy) <= sy / 2:
                        n += 1
            return n
        return sum(1 for p in self.pieces if p.holder is None and self.root(p) == where)
