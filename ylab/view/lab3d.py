"""Vẽ 3D thiết bị phòng lab: palette (ô A1 A2 A3 B C), băng tải, mâm xoay, hệ thanh trượt, khay, vật."""
import math

import numpy as np
import pyvista as pv

from ..plant import layout as L
from ..plant import collision as C
from ..core.mathx import rotz

PAL_COL = (0.86, 0.86, 0.84)
LINE_COL = (0.15, 0.15, 0.15)
FRAME_COL = (0.55, 0.58, 0.62)
BELT_COL = (0.12, 0.12, 0.13)
ROT_COL = (0.25, 0.45, 0.75)
ORANGE = (0.95, 0.55, 0.12)
PIECE_COL = (0.70, 0.72, 0.75)
STICK = [((0.85, 0.1, 0.1), (1.0, 0.85, 0.1)), ((0.97, 0.97, 0.97), (0.85, 0.1, 0.1))]   # (nền, hình) cờ / chấm đỏ


def _box(c, s):
    return pv.Box(bounds=(c[0] - s[0] / 2, c[0] + s[0] / 2, c[1] - s[1] / 2, c[1] + s[1] / 2, c[2] - s[2] / 2, c[2] + s[2] / 2))


def _M(x=0, y=0, z=0, yaw=0):
    M = np.eye(4)
    M[:3, :3] = rotz(yaw)
    M[:3, 3] = (x, y, z)
    return M


def _outline(pts, z, w):
    """viền ô dạng dải phẳng (đa giác, không dùng đường kẻ: VTK đổ bóng được)."""
    verts, faces = [], []
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.array(b, float) - a
        n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9) * w / 2
        k = len(verts)
        verts += [(*(a - n), z), (*(b - n), z), (*(b + n), z), (*(a + n), z)]
        faces += [4, k, k + 1, k + 2, k + 3]
    return pv.PolyData(np.array(verts, float), faces=np.array(faces))


class Lab3D:
    def __init__(self, scene):
        self.s = scene
        p = scene.p
        # ---- palette + ô
        p.add_mesh(_box((L.PAL_CX, L.PAL_CY, L.PAL_H / 2), (L.PAL_SX, L.PAL_SY, L.PAL_H)), color=PAL_COL)
        for name, (x, y, ang, sx, sy) in L.CELLS.items():
            pts = np.array([(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2), (-sx / 2, -sy / 2)])
            R = rotz(ang)[:2, :2]
            pts = pts @ R.T + (x, y)
            p.add_mesh(_outline(pts, L.PAL_TOP + 0.4, 1.6), color=LINE_COL, ambient=0.6)
            p.add_point_labels([(x - (sx / 2 + 12 if name.startswith("A") else -0) , y, L.PAL_TOP + 1)], [name],
                               font_size=11, point_size=0, shape=None, text_color="black", always_visible=True,
                               show_points=False)
        # ---- băng tải
        cx = (L.CONV_X0 + L.CONV_X1) / 2
        p.add_mesh(_box((cx, L.CONV_Y, (L.CONV_TOP - 4) / 2), (L.CONV_X1 - L.CONV_X0, L.CONV_W + 16, L.CONV_TOP - 4)),
                   color=FRAME_COL)
        p.add_mesh(_box((cx, L.CONV_Y, L.CONV_TOP - 2), (L.CONV_X1 - L.CONV_X0 - 4, L.CONV_W, 4)), color=BELT_COL)
        p.add_mesh(_box((L.CONV_X1 + 4, L.CONV_Y, L.CONV_TOP + 12), (8, L.CONV_W + 16, 24)), color=ORANGE)
        p.add_mesh(_box((L.CONV_SENSOR_X, L.CONV_Y + L.CONV_W / 2 + 14, L.CONV_TOP + 15), (12, 12, 30)), color=(0.2, 0.2, 0.2))
        self.conv_lamp = p.add_mesh(pv.Sphere(radius=5, center=(L.CONV_SENSOR_X, L.CONV_Y + L.CONV_W / 2 + 14, L.CONV_TOP + 34)),
                                    color=(0.2, 0.9, 0.2))
        self.stripes = []
        for k in range(10):
            a = p.add_mesh(_box((0, 0, 0), (6, L.CONV_W - 6, 0.6)), color=(0.35, 0.35, 0.36))
            self.stripes.append(a)
        self.belt_off = 0.0
        # ---- mâm xoay
        p.add_mesh(pv.Cylinder(center=(L.ROT_C[0], L.ROT_C[1], (L.ROT_TOP - 6) / 2), direction=(0, 0, 1), radius=40,
                               height=L.ROT_TOP - 6), color=FRAME_COL)
        disk = pv.Cylinder(center=(0, 0, L.ROT_TOP - 3), direction=(0, 0, 1), radius=L.ROT_R, height=6, resolution=60)
        self.rot = [p.add_mesh(disk, color=ROT_COL, smooth_shading=True)]
        for k in range(4):
            ang = math.radians(L.NEST_ANG0 + 90 * k)
            ring = pv.Disc(center=(L.NEST_R * math.cos(ang), L.NEST_R * math.sin(ang), L.ROT_TOP + 0.3), inner=17, outer=22,
                           normal=(0, 0, 1), c_res=30)
            self.rot.append(p.add_mesh(ring, color="white"))
        self.rot.append(p.add_mesh(_box((L.ROT_R - 6, 0, L.ROT_TOP - 3), (8, 8, 7)), color=ORANGE))   # mấu zero
        # ---- khay ra
        p.add_mesh(_box((L.TRAY_C[0], L.TRAY_C[1], L.TRAY_TOP / 2), (L.TRAY_SX, L.TRAY_SY, L.TRAY_TOP)), color=(0.3, 0.5, 0.3))
        # ---- hệ thanh trượt (khung đứng yên)
        for o in C.gantry_frame():
            p.add_mesh(_box(o.c, o.h * 2), color=FRAME_COL)
        self.gantry = []
        for o in C.gantry_parts(0.0, 0.0):
            if isinstance(o, C.Box):
                mesh = _box(o.c - (L.GANTRY_X0, 0, 0), o.h * 2)
            else:
                mesh = pv.Cylinder(center=(o.cxy[0] - L.GANTRY_X0, o.cxy[1], (o.z0 + o.z1) / 2), direction=(0, 0, 1),
                                   radius=o.r, height=o.z1 - o.z0)
            moves_c = o.name in ("truc C", "nam cham MAG2")
            col = (0.25, 0.25, 0.27) if o.name == "nam cham MAG2" else (0.82, 0.83, 0.86)
            self.gantry.append((p.add_mesh(mesh, color=col, smooth_shading=True), moves_c))
        self.mag2_lamp = p.add_mesh(pv.Cylinder(center=(0, L.GANTRY_Y, L.GANTRY_Z0 - 1), direction=(0, 0, 1), radius=16.5,
                                                height=2.5), color=(0.85, 0.1, 0.1))
        # ---- vật
        self.pieces = {}

    def _piece_actors(self, kind):
        p = self.s.p
        base = p.add_mesh(_box((0, 0, L.PIECE_H / 2), (L.PIECE, L.PIECE, L.PIECE_H)), color=PIECE_COL, smooth_shading=True)
        bg, fg = STICK[kind % 2]
        st = p.add_mesh(_box((0, 0, L.PIECE_H + 0.3), (L.PIECE - 6, L.PIECE - 6, 0.6)), color=bg)
        if kind % 2 == 0:
            r1, r2 = 12, 5
            pts = [(r1 * math.cos(math.radians(90 + 36 * k)) if k % 2 == 0 else r2 * math.cos(math.radians(90 + 36 * k)),
                    r1 * math.sin(math.radians(90 + 36 * k)) if k % 2 == 0 else r2 * math.sin(math.radians(90 + 36 * k)),
                    L.PIECE_H + 0.8) for k in range(10)]
            faces = [10] + list(range(10))
            sym = pv.PolyData(np.array(pts), faces=faces).triangulate()
        else:
            sym = pv.Disc(center=(0, 0, L.PIECE_H + 0.8), inner=0, outer=10, normal=(0, 0, 1), c_res=30)
        sm = p.add_mesh(sym, color=fg)
        return [base, st, sm]

    def update(self, plant, conv_on, mag2_on):
        a = plant.a_deg
        Mr = _M(L.ROT_C[0], L.ROT_C[1], 0, a)
        for act in self.rot:
            act.user_matrix = Mr
        gx, gy, gz = plant.gantry_face()
        for act, moves_c in self.gantry:
            act.user_matrix = _M(gx, 0, plant.c_mm if moves_c else 0)
        self.mag2_lamp.user_matrix = _M(gx, 0, plant.c_mm)
        self.mag2_lamp.SetVisibility(bool(mag2_on))
        if conv_on:
            self.belt_off = (self.belt_off + L.CONV_SPEED * 0.04) % 52.0
        for k, act in enumerate(self.stripes):
            x = L.CONV_X0 + 10 + (k * 52.0 + self.belt_off) % (L.CONV_X1 - L.CONV_X0 - 20)
            act.user_matrix = _M(x, L.CONV_Y, L.CONV_TOP + 0.4)
        self.conv_lamp.SetVisibility(bool(plant.sensors()["conv"]))
        alive = set()
        for pc in plant.pieces:
            alive.add(pc.id)
            if pc.id not in self.pieces:
                self.pieces[pc.id] = self._piece_actors(pc.kind)
            M = pc.T()
            for act in self.pieces[pc.id]:
                act.user_matrix = M
        for pid in list(self.pieces):
            if pid not in alive:
                for act in self.pieces.pop(pid):
                    self.s.p.remove_actor(act, render=False)
