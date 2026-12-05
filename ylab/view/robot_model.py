"""Hình 3D cánh tay MotoMINI dựng từ khối cơ bản (đúng kích thước động học).

Mỗi khâu là danh sách hình trong HỆ TOẠ ĐỘ CỦA KHÂU (khung trả về bởi kinematics.link_frames).
Muốn hình giống thật hơn: tải model CAD MotoMINI (STEP) từ trang Yaskawa, xuất từng khâu ra STL
(FreeCAD) rồi đặt vào assets/motomini/<khâu>.stl (base, S, L, U, R, B, T) - chương trình sẽ dùng STL
thay cho khối cơ bản. File STL phải có gốc toạ độ tại tâm khớp của khâu, đơn vị mm.
"""
import os

import numpy as np
import pyvista as pv

from ..core.kinematics import D1, A1, A2, D4, D6

WHITE = (0.93, 0.94, 0.96)
BLUE = (0.05, 0.30, 0.62)
DARK = (0.20, 0.21, 0.24)
STEEL = (0.60, 0.62, 0.66)
ASSET_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "assets", "motomini")


def _cyl(center, direction, radius, height, res=40):
    return pv.Cylinder(center=center, direction=direction, radius=radius, height=height, resolution=res)


def _box(lo, hi):
    return pv.Box(bounds=(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))


def link_shapes(tool_len=45.0):
    """{khâu: [(mesh, màu)]}."""
    S = {}
    S["base"] = [(_box((-70, -60, 0), (70, 60, 55)), DARK),
                 (_cyl((0, 0, 58), (0, 0, 1), 58, 6), STEEL)]
    S["S"] = [(_cyl((0, 0, 75), (0, 0, 1), 52, 30), WHITE),
              (_box((-35, -42, 85), (A1 + 25, 42, D1 + 20)), WHITE),
              (_cyl((A1, -44, D1), (0, 1, 0), 30, 6), BLUE),
              (_cyl((A1, 44, D1), (0, 1, 0), 30, 6), BLUE)]
    S["L"] = [(_cyl((0, 0, 0), (0, 1, 0), 30, 70), WHITE),
              (_box((-24, -30, 0), (24, 30, A2)), WHITE),
              (_box((-25, -31, 25), (-18, 31, A2 - 25)), BLUE),
              (_cyl((0, 0, A2), (0, 1, 0), 26, 64), WHITE)]
    S["U"] = [(_cyl((0, 0, 0), (0, 1, 0), 28, 56), WHITE),
              (_box((-35, -26, -24), (D4 * 0.45, 26, 28)), WHITE),
              (_cyl((0, 31, 0), (0, 1, 0), 22, 4), BLUE)]
    S["R"] = [(_cyl((D4 * 0.70, 0, 0), (1, 0, 0), 22, D4 * 0.55), WHITE),
              (_cyl((D4 * 0.47, 0, 0), (1, 0, 0), 25, 8), BLUE)]
    S["B"] = [(_cyl((0, 0, 0), (0, 1, 0), 20, 40), WHITE),
              (_cyl((D6 * 0.45, 0, 0), (1, 0, 0), 16, D6 * 0.6), WHITE)]
    # khâu T: khung mặt bích, Z ra khỏi bích
    S["T"] = [(_cyl((0, 0, -3), (0, 0, 1), 16, 6), STEEL),
              (_cyl((0, 0, tool_len * 0.4), (0, 0, 1), 11, tool_len * 0.8), DARK),
              (_cyl((0, 0, tool_len * 0.9), (0, 0, 1), 13, tool_len * 0.2), STEEL)]
    for k in list(S):
        f = os.path.join(ASSET_DIR, f"{k}.stl")
        if os.path.exists(f):
            S[k] = [(pv.read(f), WHITE)]
    return S


def magnet_tip(tool_len=45.0):
    return _cyl((0, 0, tool_len - 1), (0, 0, 1), 13.5, 2.5)
