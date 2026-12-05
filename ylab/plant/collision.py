"""Va chạm: robot (các khâu là hình trụ bo tròn + dụng cụ là tập điểm) với thiết bị, vật và mặt bàn.

Dùng khoảng cách có dấu (âm = bên trong) tới hộp có xoay quanh Z và hình trụ đứng.
"""
import math

import numpy as np

from . import layout as L
from ..core import kinematics as K

TOL = 2.5          # mm xuyên vào được phép (mặt nam châm ép nhẹ lên vật)


class Box:
    def __init__(self, name, c, size, yaw=0.0):
        self.name = name
        self.c = np.array(c, float)
        self.h = np.array(size, float) / 2
        a = math.radians(yaw)
        self.R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])

    def sd(self, P):
        loc = (P - self.c) @ self.R
        d = np.abs(loc) - self.h
        out = np.linalg.norm(np.maximum(d, 0), axis=1)
        ins = np.minimum(np.max(d, axis=1), 0)
        return out + ins


class Cyl:
    def __init__(self, name, cxy, r, z0, z1):
        self.name = name
        self.cxy, self.r, self.z0, self.z1 = np.array(cxy, float), r, z0, z1

    def sd(self, P):
        dr = np.linalg.norm(P[:, :2] - self.cxy, axis=1) - self.r
        dz = np.maximum(self.z0 - P[:, 2], P[:, 2] - self.z1)
        return np.minimum(np.maximum(dr, dz), 0) + np.hypot(np.maximum(dr, 0), np.maximum(dz, 0))


class Floor:
    name = "mat ban"

    def sd(self, P):
        return P[:, 2]


def static_obstacles():
    obs = [Floor(),
           Box("palette", (L.PAL_CX, L.PAL_CY, L.PAL_H / 2), (L.PAL_SX, L.PAL_SY, L.PAL_H)),
           Box("bang tai", ((L.CONV_X0 + L.CONV_X1) / 2, L.CONV_Y, L.CONV_TOP / 2),
               (L.CONV_X1 - L.CONV_X0, L.CONV_W + 16, L.CONV_TOP)),
           Box("chan bang tai", (L.CONV_X1 + 4, L.CONV_Y, L.CONV_TOP + 12), (8, L.CONV_W + 16, 24)),
           Cyl("mam xoay", L.ROT_C, L.ROT_R, 0, L.ROT_TOP),
           Box("khay ra", (L.TRAY_C[0], L.TRAY_C[1], L.TRAY_TOP / 2), (L.TRAY_SX, L.TRAY_SY, L.TRAY_TOP))]
    obs += gantry_frame()
    return obs


GANTRY_RAIL_Z = L.GANTRY_Z0 + 105.0
GANTRY_POSTS = (L.ROT_C[0] + L.ROT_R + 25.0, L.TRAY_C[0] - 70.0)
GANTRY_BACK = L.GANTRY_Y - 60.0
C_ROD_UP = 90.0          # khi C = 0, đầu trên trục C cao hơn ray B 90 mm (hành trình C xuống tới khoảng -80 mm)


def gantry_frame():
    x0, x1 = GANTRY_POSTS
    return [Box("cot thanh truot", (x0, GANTRY_BACK, GANTRY_RAIL_Z / 2), (22, 22, GANTRY_RAIL_Z)),
            Box("cot thanh truot", (x1, GANTRY_BACK, GANTRY_RAIL_Z / 2), (22, 22, GANTRY_RAIL_Z)),
            Box("ray truc B", ((x0 + x1) / 2, GANTRY_BACK + 20, GANTRY_RAIL_Z + 15), (x0 - x1 + 22, 26, 22))]


def gantry_parts(b, c):
    """hình của cụm trục C + nam châm theo vị trí B, C (để vẽ và kiểm va chạm)."""
    gx = L.GANTRY_X0 + b
    face = L.GANTRY_Z0 + c
    return [Box("xe truc B", (gx, GANTRY_BACK + 22, GANTRY_RAIL_Z), (50, 34, 40)),
            Box("tay truc C", (gx, (GANTRY_BACK + L.GANTRY_Y) / 2 + 8, GANTRY_RAIL_Z - 8), (26, 50, 16)),
            Box("ong dan truc C", (gx, L.GANTRY_Y, GANTRY_RAIL_Z - 4), (32, 32, 28)),
            # trục C là thanh trượt xuyên qua ống dẫn: đủ dài để ở C thấp nhất đầu trên vẫn còn trong ống dẫn
            Box("truc C", (gx, L.GANTRY_Y, (face + 20 + GANTRY_RAIL_Z + C_ROD_UP + c) / 2),
                (22, 22, GANTRY_RAIL_Z + C_ROD_UP - L.GANTRY_Z0 - 20)),
            Cyl("nam cham MAG2", (gx, L.GANTRY_Y), 16, face, face + 20)]


def piece_obstacles(plant, exclude=()):
    return [Box(f"vat #{p.id}", (p.x, p.y, p.z + L.PIECE_H / 2), (L.PIECE, L.PIECE, L.PIECE_H), p.yaw)
            for p in plant.pieces if p.holder is None and p.id not in exclude]


# ------------------------------------------------------------------ robot
CAPS = [("tay duoi", "L", (0, 0, 10), (0, 0, K.A2 - 10), 28),
        ("tay tren", "U", (-25, 0, 0), (K.D4 * 0.45, 0, 0), 26),
        ("co tay", "R", (K.D4 * 0.45, 0, 0), (K.D4 - 15, 0, 0), 22),
        ("co tay B", "B", (0, 0, 0), (K.D6 * 0.75, 0, 0), 18)]


def _seg_pts(F, a, b, n=8):
    a = F[:3, :3] @ np.array(a, float) + F[:3, 3]
    b = F[:3, :3] @ np.array(b, float) + F[:3, 3]
    return a + (b - a) * np.linspace(0, 1, n)[:, None]


def _held_T(p, F, tool_T):
    """vị trí vật đang giữ ứng với tư thế q đang xét (không dùng vị trí của chu kỳ trước)."""
    if p.rel is None:
        return p.T()
    return F["T"] @ tool_T @ p.rel


def robot_points(q, tool_len, held, tool_T=None):
    """[(tên, điểm Nx3, bán kính)]."""
    F = K.link_frames(q)
    tool_T = _tool(tool_len) if tool_T is None else tool_T
    out = [(nm, _seg_pts(F[k], a, b), r) for nm, k, a, b, r in CAPS]
    T = F["T"]
    ring = []
    for z in (tool_len * 0.35, tool_len * 0.7, tool_len):
        for k in range(8):
            ang = 2 * math.pi * k / 8
            ring.append((12 * math.cos(ang), 12 * math.sin(ang), z))
    ring.append((0, 0, tool_len))
    P = np.array(ring) @ T[:3, :3].T + T[:3, 3]
    out.append(("nam cham", P, 0.0))
    for p in held:
        M = _held_T(p, F, tool_T)
        h = L.PIECE / 2 - 1
        loc = np.array([(sx * h, sy * h, z) for sx in (-1, 0, 1) for sy in (-1, 0, 1) for z in (0.5, L.PIECE_H - 0.5)])
        out.append((f"vat #{p.id} dang giu", loc @ M[:3, :3].T + M[:3, 3], 0.0))
    return out


# ------------------------------------------------------------------ tự va chạm
class LinkBox:
    """hộp gắn vào khâu (toạ độ trong khung khâu)."""

    def __init__(self, name, frame, lo, hi):
        self.name, self.frame = name, frame
        self.c = (np.array(lo, float) + hi) / 2
        self.h = (np.array(hi, float) - lo) / 2

    def sd_local(self, P):
        d = np.abs(P - self.c) - self.h
        return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(np.max(d, axis=1), 0)


class LinkCyl:
    """hình trụ gắn vào khâu, trục theo trục axis (0=x, 1=y, 2=z) của khung khâu."""

    def __init__(self, name, frame, axis, r, a0, a1, center=(0, 0, 0)):
        self.name, self.frame, self.axis, self.r, self.a0, self.a1 = name, frame, axis, r, a0, a1
        self.center = np.array(center, float)

    def sd_local(self, P):
        P = P - self.center
        others = [i for i in range(3) if i != self.axis]
        dr = np.linalg.norm(P[:, others], axis=1) - self.r
        da = np.maximum(self.a0 - P[:, self.axis], P[:, self.axis] - self.a1)
        return np.minimum(np.maximum(dr, da), 0) + np.hypot(np.maximum(dr, 0), np.maximum(da, 0))


# các khâu phía trước cổ tay B (khớp với hình trong view/robot_model.py)
SELF_BODIES = [LinkBox("de robot", "base", (-70, -60, 0), (70, 60, 64)),
               LinkCyl("than xoay S", "S", 2, 52, 60, 90),
               LinkBox("than xoay S", "S", (-35, -42, 85), (K.A1 + 25, 42, K.D1 + 20)),
               LinkBox("tay duoi", "L", (-24, -30, 0), (24, 30, K.A2)),
               LinkCyl("khop L", "L", 1, 30, -35, 35),
               LinkCyl("khop U", "L", 1, 26, -32, 32, center=(0, 0, K.A2)),
               LinkBox("tay tren", "U", (-35, -26, -24), (K.D4 * 0.45, 26, 28)),
               LinkCyl("tay tren (truc R)", "R", 0, 22, K.D4 * 0.43, K.D4 - 7)]


def self_points(q, tool_len, held, F=None, tool_T=None):
    """điểm của phần sau khớp B: mặt bích, nam châm, vật đang giữ (toạ độ đế)."""
    F = K.link_frames(q) if F is None else F
    tool_T = _tool(tool_len) if tool_T is None else tool_T
    T = F["T"]
    loc = []
    for z, r in ((0.0, 16.0), (tool_len * 0.35, 11.0), (tool_len * 0.7, 11.0), (tool_len, 13.0)):
        for k in range(12):
            a = 2 * math.pi * k / 12
            loc.append((r * math.cos(a), r * math.sin(a), z))
    groups = [("mat bich / nam cham", np.array(loc) @ T[:3, :3].T + T[:3, 3])]
    for p in held:
        M = _held_T(p, F, tool_T)
        h = L.PIECE / 2
        pts = np.array([(sx * h, sy * h, z) for sx in (-1, 0, 1) for sy in (-1, 0, 1) for z in (0.0, L.PIECE_H)])
        groups.append((f"vat #{p.id} dang giu", pts @ M[:3, :3].T + M[:3, 3]))
    return groups


def _tool(tool_len):
    T = np.eye(4)
    T[2, 3] = tool_len
    return T


def self_penetration(q, tool_len, held=(), total=False, tool_T=None):
    """(độ lún lớn nhất mm, mô tả); total=True: cộng độ lún mọi điểm (để biết đang đi ra hay đi vào)."""
    F = K.link_frames(q)
    worst, desc, tot = 0.0, "", 0.0
    for nm, P in self_points(q, tool_len, held, F, tool_T):
        for b in SELF_BODIES:
            Fr = F[b.frame]
            d = -b.sd_local((P - Fr[:3, 3]) @ Fr[:3, :3])
            tot += float(np.sum(np.maximum(d, 0)))
            pen = float(np.max(d))
            if pen > worst:
                worst, desc = pen, f"{nm} cham {b.name} (tu va cham)"
    return tot if total else (worst, desc)


def penetration_total(groups, obstacles):
    return sum(float(np.sum(np.maximum(r - o.sd(P), 0))) for _, P, r in groups for o in obstacles)


def penetration(groups, obstacles):
    worst, desc = 0.0, ""
    for nm, P, r in groups:
        for o in obstacles:
            pen = float(np.max(r - o.sd(P)))
            if pen > worst:
                worst, desc = pen, f"{nm} cham {o.name}"
    return worst, desc


class Collider:
    def __init__(self, plant, tool_len=45.0):
        self.plant = plant
        self.tool_len = tool_len
        self.static = static_obstacles()
        self.tool_T = lambda: _tool(tool_len)      # trạm gắn vào yrc.tool (dụng cụ đang chọn)

    def _obs(self):
        pl = self.plant
        held = pl.holding("robot")
        return self.static + gantry_parts(pl.b_mm, pl.c_mm) + \
            piece_obstacles(pl, exclude={p.id for p in held}), held

    def robot_pen(self, q):
        obs, held = self._obs()
        tT = self.tool_T()
        env = penetration(robot_points(q, self.tool_len, held, tT), obs)
        own = self_penetration(q, self.tool_len, held, tool_T=tT)
        return own if own[0] > env[0] else env

    def surface_under(self, x, y, z_from):
        """mặt (bàn, palette, vật, thiết bị) ngay dưới (x, y): (z, tên). Bỏ qua vật robot đang giữ."""
        obs, _ = self._obs()
        return surface_below(obs, x, y, z_from)

    def robot_depth(self, q):
        """tổng độ lún mọi điểm (giảm dần khi robot đi ra khỏi chỗ kẹt)."""
        obs, held = self._obs()
        tT = self.tool_T()
        return penetration_total(robot_points(q, self.tool_len, held, tT), obs) + \
            self_penetration(q, self.tool_len, held, total=True, tool_T=tT)

    def check_robot(self, q0, q1):
        """dùng cho YRC1000.collision_check: trả None hoặc (q dừng, mô tả)."""
        pen1, what = self.robot_pen(q1)
        if pen1 <= TOL:
            return None
        pen0 = self.robot_pen(q0)[0]
        if pen0 > TOL and self.robot_depth(q1) <= self.robot_depth(q0) + 1e-6:
            return None                       # đang kẹt mà đi ra: cho đi
        lo, hi = 0.0, 1.0
        if pen0 <= TOL:
            for _ in range(10):
                m = (lo + hi) / 2
                if self.robot_pen(q0 + (q1 - q0) * m)[0] <= TOL:
                    lo = m
                else:
                    hi = m
        return q0 + (q1 - q0) * lo, what

    def gantry_pen(self, b, c):
        pl = self.plant
        held = pl.holding("gantry")
        parts = gantry_parts(b, c)
        gx, gy, gz = L.GANTRY_X0 + b, L.GANTRY_Y, L.GANTRY_Z0 + c
        pts = np.array([(gx + 15 * math.cos(a), gy + 15 * math.sin(a), gz) for a in np.linspace(0, 2 * math.pi, 9)])
        groups = [("nam cham MAG2", pts, 0.0)]
        for p in held:
            h = L.PIECE / 2 - 1
            groups.append((f"vat #{p.id}", np.array([(gx + sx * h, gy + sy * h, gz - L.PIECE_H + 0.5)
                                                    for sx in (-1, 1) for sy in (-1, 1)]), 0.0))
        obs = [o for o in self.static if o.name not in ("cot thanh truot", "ray truc B")] + \
            piece_obstacles(pl, exclude={p.id for p in held})
        del parts
        return penetration(groups, obs)


# ------------------------------------------------------------------ mặt phía dưới một điểm
def _top_under(o, x, y):
    """độ cao mặt trên của vật cản o tại (x, y); None nếu (x, y) nằm ngoài nó."""
    if isinstance(o, Floor):
        return 0.0
    if isinstance(o, Box):
        loc = (np.array([x, y, 0.0]) - o.c) @ o.R
        if abs(loc[0]) <= o.h[0] and abs(loc[1]) <= o.h[1]:
            return float(o.c[2] + o.h[2])
        return None
    if isinstance(o, Cyl):
        if math.hypot(x - o.cxy[0], y - o.cxy[1]) <= o.r:
            return float(o.z1)
        return None
    return None


def surface_below(obstacles, x, y, z_from):
    """mặt cao nhất nằm dưới điểm (x, y, z_from): (z, tên)."""
    best, name = 0.0, "mat ban"
    for o in obstacles:
        z = _top_under(o, x, y)
        if z is not None and z <= z_from + TOL and z > best:
            best, name = z, o.name
    return best, name
