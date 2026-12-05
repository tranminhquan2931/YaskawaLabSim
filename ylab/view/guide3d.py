"""Trợ giúp nhìn độ cao: chấm chiếu thẳng đứng từ nam châm (hoặc đáy vật đang giữ) xuống mặt bên dưới,
vạch dọc nối hai điểm, bóng mờ hình vật, và chữ khoảng cách (mm). Có thể bật bóng đổ thật của VTK.
"""
import numpy as np
import pyvista as pv

from ..core import kinematics as K
from ..plant import layout as L

NEAR, MID = 5.0, 20.0                  # mm: đỏ < 5, vàng < 20, xanh còn lại
RED, YELLOW, GREEN = (0.90, 0.15, 0.12), (0.98, 0.78, 0.10), (0.20, 0.80, 0.35)


def _col(d):
    return RED if d < NEAR else (YELLOW if d < MID else GREEN)


class DropGuide:
    def __init__(self, scene):
        self.s = scene
        p = scene.p
        # vạch dọc: trụ mảnh cao 1 mm, kéo dài bằng ma trận (không dùng đường kẻ để đổ bóng được)
        self.a_line = p.add_mesh(pv.Cylinder(center=(0, 0, 0.5), direction=(0, 0, 1), radius=0.9, height=1.0,
                                             resolution=10), color=GREEN, ambient=1.0, diffuse=0.0, specular=0.0)
        self.a_dot = p.add_mesh(pv.Disc(inner=0, outer=4.5, c_res=24), color=GREEN, ambient=1.0, diffuse=0.0, specular=0.0)
        self.a_ring = p.add_mesh(pv.Disc(inner=11, outer=13, c_res=40), color=GREEN, ambient=1.0, diffuse=0.0, specular=0.0)
        h = L.PIECE / 2
        self.a_shadow = p.add_mesh(pv.Plane(i_size=2 * h, j_size=2 * h), color=(0.05, 0.05, 0.05),
                                   opacity=0.35, ambient=1.0, diffuse=0.0, specular=0.0)
        self.a_text = p.add_text("", position="upper_left", font_size=11, color="white", shadow=True)
        self.acts = [self.a_line, self.a_dot, self.a_ring, self.a_shadow, self.a_text]
        self.on = True
        self.shadows = False
        self.last = None

    # ----------------------------------------------------------------
    def set_visible(self, on):
        self.on = bool(on)
        for a in self.acts:
            a.SetVisibility(self.on)

    def set_shadows(self, on):
        """bóng đổ thật: đèn chiếu thẳng từ trên xuống nên bóng nằm đúng dưới vật."""
        p = self.s.p
        on = bool(on)
        if on == self.shadows:
            return
        self.shadows = on
        p.remove_all_lights()
        # VTK chỉ đổ bóng được khi mọi actor đều bật chiếu sáng: actor tắt chiếu sáng thì cho chiếu sáng
        # nhưng ambient = 1 (trông như cũ)
        for a in p.renderer.GetActors():
            pr = a.GetProperty()
            if not pr.GetLighting():
                pr.SetLighting(True)
                pr.SetAmbient(1.0)
                pr.SetDiffuse(0.0)
                pr.SetSpecular(0.0)
        if on:
            top = pv.Light(position=(150, 0, 2000), focal_point=(150, 0, 0), light_type="scene light",
                           intensity=0.75)
            top.positional = True
            top.cone_angle = 35
            p.add_light(top)
            fill = pv.Light(light_type="headlight", intensity=0.45)
            fill.SetShadowAttenuation(0.0)                         # đèn phụ không tạo bóng
            p.add_light(fill)
            p.enable_shadows()
        else:
            p.disable_shadows()
            p.enable_lightkit()

    # ----------------------------------------------------------------
    def update(self, st):
        if not self.on:
            return
        y = st.yrc
        T = K.fk(y.q, y.tool)
        x, yy, z = (float(v) for v in T[:3, 3])
        held = st.plant.holding("robot")
        what = "nam cham"
        if held:
            z = min(z, min(p.z for p in held))
            what = f"day vat #{held[0].id}"
        zs, sname = st.coll.surface_under(x, yy, z)
        d = z - zs
        c = _col(d)
        Ml = np.diag([1.0, 1.0, max(z - zs - 0.6, 0.01), 1.0])
        Ml[:3, 3] = (x, yy, zs + 0.6)
        self.a_line.user_matrix = Ml
        M = np.eye(4)
        M[:3, 3] = (x, yy, zs + 0.7)
        for a in (self.a_dot, self.a_ring):
            a.user_matrix = M
            a.GetProperty().SetColor(c)
        self.a_line.GetProperty().SetColor(c)
        if held:
            p = held[0]
            Ms = np.eye(4)
            a = np.radians(p.yaw)
            Ms[:3, :3] = [[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]
            Ms[:3, 3] = (p.x, p.y, zs + 0.5)
            self.a_shadow.user_matrix = Ms
            self.a_shadow.SetVisibility(True)
        else:
            self.a_shadow.SetVisibility(False)
        txt = f"{what}: cach {sname} {d:6.1f} mm  (Z mat = {zs:.1f})"
        if txt != self.last:
            self.a_text.SetText(2, txt)
            self.a_text.GetTextProperty().SetColor(c)
            self.last = txt
        return d, sname
