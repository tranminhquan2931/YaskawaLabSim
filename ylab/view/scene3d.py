"""Khung nhìn 3D (PyVista / VTK nhúng trong Qt): robot + bàn thí nghiệm + thiết bị.

Cảnh gồm các "actor" gắn với một khung (4x4). Mỗi chu kỳ chỉ cập nhật ma trận của actor, không dựng lại lưới.
"""
import numpy as np
import pyvista as pv

from ..core import kinematics as K
from .robot_model import link_shapes, magnet_tip, STEEL

TABLE_TOP = 0.0           # mặt bàn = mặt đế robot (z = 0)


class Scene3D:
    def __init__(self, plotter, tool_len=45.0):
        self.p = plotter
        self.p.set_background("#2b2f36", top="#5d6673")
        self.tool_len = tool_len
        self.robot = {}
        for link, shapes in link_shapes(tool_len).items():
            acts = []
            for mesh, color in shapes:
                a = self.p.add_mesh(mesh, color=color, smooth_shading=True, specular=0.4, specular_power=20)
                acts.append(a)
            self.robot[link] = acts
        self.tip = self.p.add_mesh(magnet_tip(tool_len), color=(0.85, 0.1, 0.1), smooth_shading=True)
        self.tip.SetVisibility(False)
        self.static = []
        self._floor()
        self.tcp_axes = self._axes(30)
        self.uf_axes = None
        self.p.add_axes(line_width=2, labels_off=False)
        self.set_view("iso")
        self.update_robot(np.zeros(6))

    def _floor(self):
        top = pv.Box(bounds=(-260, 520, -420, 420, -30, TABLE_TOP))
        self.p.add_mesh(top, color=(0.78, 0.74, 0.66), smooth_shading=False)
        grid = pv.Plane(center=(130, 0, TABLE_TOP + 0.3), direction=(0, 0, 1), i_size=780, j_size=840,
                        i_resolution=26, j_resolution=28)
        self.p.add_mesh(grid, style="wireframe", color=(0.62, 0.58, 0.5), line_width=1, opacity=0.35)

    def _axes(self, L):
        acts = []
        for i, c in enumerate(("red", "green", "blue")):
            d = np.zeros(3)
            d[i] = 1
            arrow = pv.Arrow(start=(0, 0, 0), direction=d, scale=L, tip_length=0.25, shaft_radius=0.04)
            acts.append(self.p.add_mesh(arrow, color=c))
        return acts

    @staticmethod
    def _set(actor, M):
        actor.user_matrix = M

    def update_robot(self, q, magnet_on=False):
        F = K.link_frames(q)
        for link, acts in self.robot.items():
            for a in acts:
                self._set(a, F[link])
        tcp = F["T"].copy()
        tcp[:3, 3] += tcp[:3, 2] * self.tool_len
        self._set(self.tip, F["T"])
        self.tip.SetVisibility(bool(magnet_on))
        for a in self.tcp_axes:
            self._set(a, tcp)

    def add_static(self, mesh, color, opacity=1.0, M=None):
        a = self.p.add_mesh(mesh, color=color, smooth_shading=True, opacity=opacity)
        if M is not None:
            self._set(a, M)
        self.static.append(a)
        return a

    def show_user_frame(self, T):
        if self.uf_axes is None:
            self.uf_axes = self._axes(45)
        for a in self.uf_axes:
            self._set(a, T)

    def set_view(self, name):
        cams = {
            "iso": [(1050, 520, 720), (110, -30, 60), (0, 0, 1)],
            "front": [(900, 0, 220), (150, 0, 150), (0, 0, 1)],
            "side": [(150, -900, 220), (150, 0, 150), (0, 0, 1)],
            "top": [(150, 0, 1100), (150, 0, 0), (1, 0, 0)],
        }
        self.p.camera_position = cams[name]

    def render(self):
        self.p.render()
