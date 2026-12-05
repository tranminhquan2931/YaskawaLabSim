"""Bộ nội suy chuyển động của tủ YRC1000micro ảo.

- MOVJ: nội suy khớp, mọi khớp bắt đầu và kết thúc cùng lúc, VJ = % tốc độ tối đa khớp.
- MOVL: TCP đi thẳng, hướng xoay đều (slerp), V = mm/s (hoặc VR = độ/s cho phần xoay).
- MOVC: cung tròn qua 3 điểm.
Đường đi được LẬP TRƯỚC thành lưới góc khớp (kiểm tra tầm với, giới hạn khớp, đổi tư thế tay trước
khi robot nhúc nhích), rồi phát theo profile hình thang (tăng tốc - đều - giảm tốc).
HOLD: giảm tốc dọc đường đi và dừng; tiếp tục thì chạy tiếp đúng đường cũ.
Mất servo giữa chừng: robot phanh tại chỗ, lệnh được đánh dấu "bị ngắt" để trình chạy JOB
lập lại đường từ vị trí hiện tại tới đúng đích cũ khi chạy tiếp (như tủ thật).
"""
import math

import numpy as np

from . import kinematics as K
from .mathx import R_to_q, q_to_R, slerp, hom, angle_between_R, axis_angle_R

ACC_TIME = 0.2                    # thời gian tăng / giảm tốc (s) ở tốc độ tối đa
HOLD_DECEL = 0.3                  # thời gian giảm tốc khi HOLD (s)


class MotionError(Exception):
    pass


def trapezoid_duration(length, vmax, t_acc=ACC_TIME):
    """thời gian đi hết quãng `length` với vận tốc đỉnh vmax và thời gian tăng tốc t_acc."""
    if length <= 1e-12:
        return 0.0
    if length >= vmax * t_acc:
        return length / vmax + t_acc
    return 2.0 * math.sqrt(length * t_acc / vmax)


def trapezoid_s(t, T, t_acc):
    """vị trí chuẩn hoá s(t) trong [0, 1] của profile hình thang tổng thời gian T."""
    if T <= 0:
        return 1.0
    ta = min(t_acc, T / 2)
    v = 1.0 / (T - ta)                 # vận tốc đều (chuẩn hoá)
    a = v / ta if ta > 0 else 0
    if t <= 0:
        return 0.0
    if t >= T:
        return 1.0
    if t < ta:
        return 0.5 * a * t * t
    if t <= T - ta:
        return 0.5 * a * ta * ta + v * (t - ta)
    r = T - t
    return 1.0 - 0.5 * a * r * r


class Move:
    """một chuyển động đã lập: lưới khớp theo s, tổng thời gian."""

    def __init__(self, kind, grid, duration, target_T=None, target_q=None, token=0):
        self.kind = kind
        self.grid = np.asarray(grid, float)            # (N, 6)
        self.T = max(duration, 1e-3)
        self.t_acc = min(ACC_TIME, self.T / 2)
        self.t = 0.0
        self.target_T = target_T
        self.target_q = target_q
        self.token = token

    @property
    def done(self):
        return self.t >= self.T

    def q_now(self):
        s = trapezoid_s(self.t, self.T, self.t_acc)
        x = s * (len(self.grid) - 1)
        i = min(int(x), len(self.grid) - 2)
        f = x - i
        return self.grid[i] * (1 - f) + self.grid[i + 1] * f


def plan_joint(q0, q1, vj_frac, kind="MOVJ"):
    q0, q1 = np.asarray(q0, float), np.asarray(q1, float)
    k = K.first_violation(q1)
    if k >= 0:
        raise MotionError(f"diem dich vuot gioi han truc {K.NAMES[k]} ({q1[k]:.1f} do)")
    vj = max(1e-4, min(1.0, vj_frac))
    dur = max(trapezoid_duration(abs(q1[i] - q0[i]), vj * K.VMAX[i], ACC_TIME) for i in range(6))
    n = max(2, int(np.max(np.abs(q1 - q0)) / 0.5) + 2)
    grid = [q0 + (q1 - q0) * u for u in np.linspace(0, 1, n)]
    return Move(kind, grid, dur, target_q=q1)


def _cart_grid(poses, q0, tool, what):
    """poses: danh sách 4x4 TCP dày đặc -> lưới khớp liên tục."""
    grid = [np.asarray(q0, float)]
    q = grid[0]
    for i, T in enumerate(poses[1:], 1):
        try:
            q = K.tcp_ik(T, tool, q, max_jump=12.0)
        except K.IKError as e:
            p = T[:3, 3]
            raise MotionError(f"{what}: diem ({p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f}) khong toi duoc - {e}")
        if K.is_singular(q) and i not in (0, len(poses) - 1):
            raise MotionError(f"{what}: duong di qua diem ky di co tay (B = 0) - dung MOVJ")
        grid.append(q)
    return grid


def plan_linear(q0, T_target, tool, v_mm, vr_deg=None, kind="MOVL"):
    T0 = K.fk(q0, tool)
    p0, p1 = T0[:3, 3], T_target[:3, 3]
    L = float(np.linalg.norm(p1 - p0))
    ang = angle_between_R(T0[:3, :3], T_target[:3, :3])
    n = max(2, int(max(L / 1.0, ang / 1.0)) + 2)
    q0q, q1q = R_to_q(T0[:3, :3]), R_to_q(T_target[:3, :3])
    poses = [hom(q_to_R(slerp(q0q, q1q, u)), p0 + (p1 - p0) * u) for u in np.linspace(0, 1, n)]
    grid = _cart_grid(poses, q0, tool, kind)
    dur = trapezoid_duration(L, max(0.1, v_mm))
    if vr_deg:
        dur = max(dur, trapezoid_duration(ang, vr_deg))
    else:
        dur = max(dur, trapezoid_duration(ang, 180.0))
    # không vượt tốc độ khớp
    dq = np.max(np.abs(np.diff(np.array(grid), axis=0)), axis=0).sum() if len(grid) > 1 else 0
    jt = max(trapezoid_duration(float(np.sum(np.abs(np.diff(np.array(grid)[:, i])))), K.VMAX[i]) for i in range(6))
    dur = max(dur, jt) if dq else dur
    return Move(kind, grid, dur, target_T=T_target)


def plan_circle(q0, T_mid, T_end, tool, v_mm, kind="MOVC"):
    T0 = K.fk(q0, tool)
    a, b, c = T0[:3, 3], T_mid[:3, 3], T_end[:3, 3]
    ab, ac = b - a, c - a
    nrm = np.cross(ab, ac)
    if np.linalg.norm(nrm) < 1e-6:
        return plan_linear(q0, T_end, tool, v_mm, kind=kind)
    # tâm đường tròn ngoại tiếp
    n2 = np.dot(nrm, nrm)
    ctr = a + (np.dot(ac, ac) * np.cross(nrm, ab) + np.dot(ab, ab) * np.cross(ac, nrm)) / (2 * n2)
    r = np.linalg.norm(a - ctr)
    axis = nrm / np.linalg.norm(nrm)
    u0 = (a - ctr) / r
    v0 = np.cross(axis, u0)

    def ang_of(p):
        d = (p - ctr) / r
        return math.atan2(np.dot(d, v0), np.dot(d, u0)) % (2 * math.pi)

    th_end = ang_of(c)
    L = r * th_end
    n = max(3, int(L / 1.0) + 2)
    q0q, q2q = R_to_q(T0[:3, :3]), R_to_q(T_end[:3, :3])
    poses = []
    for u in np.linspace(0, 1, n):
        th = th_end * u
        p = ctr + r * (math.cos(th) * u0 + math.sin(th) * v0)
        poses.append(hom(q_to_R(slerp(q0q, q2q, u)), p))
    grid = _cart_grid(poses, q0, tool, kind)
    return Move(kind, grid, trapezoid_duration(L, max(0.1, v_mm)), target_T=T_end)


class MotionController:
    """trạng thái chuyển động của cánh tay: vị trí khớp, chuyển động đang chạy, jog."""

    def __init__(self, q0=None, dt=0.02):
        self.q = np.zeros(6) if q0 is None else np.array(q0, float)
        self.dt = dt
        self.move = None
        self.jog = None                  # dict
        self.hold = False
        self._rate = 1.0                 # 0..1 hệ số tốc độ khi HOLD giảm tốc
        self.override = 1.0
        self._token = 0
        self.last_done = 0               # token của chuyển động kết thúc bình thường gần nhất
        self.interrupted = 0             # token bị ngắt (mất servo / dừng khẩn)
        self.msg = ""

    # ---------------------------------------------------------- lệnh
    def start(self, m):
        self._token += 1
        m.token = self._token
        self.move = m
        self.jog = None
        self._rate = 0.0 if self.hold else 1.0
        return m.token

    def brake(self):
        """dừng tức thì (mất servo / E-STOP / va chạm). Chuyển động đang chạy bị đánh dấu ngắt."""
        if self.move is not None:
            self.interrupted = self.move.token
        self.move = None
        self.jog = None

    def cancel(self):
        self.move = None
        self.jog = None

    def busy(self):
        return self.move is not None

    def state_of(self, token):
        """'run' | 'done' | 'interrupted'."""
        if self.move is not None and self.move.token == token:
            return "run"
        if self.last_done == token:
            return "done"
        return "interrupted"

    # ---------------------------------------------------------- jog
    def set_jog(self, kind, axis, direction, v, tool=None, frame=None):
        """kind 'joint' (v độ/s) | 'cart' (v = (mm/s, độ/s)); frame: None = hệ dụng cụ, 4x4 = hệ đế/user."""
        if direction == 0:
            self.jog = None
            return
        self.move = None
        self.jog = {"kind": kind, "axis": axis, "dir": direction, "v": v, "tool": tool, "frame": frame}

    def jog_step(self, kind, axis, direction, step, tool=None, frame=None):
        """một bước nhích (INCH)."""
        q = self.q.copy()
        if kind == "joint":
            q[axis] += direction * step[1]
            if K.first_violation(q) >= 0:
                raise MotionError(f"Truc {K.NAMES[axis]} cham gioi han")
            self.q = q
            return
        self.q = self._cart_target(axis, direction, step[0], step[1], tool, frame)

    def _cart_target(self, axis, d, dl, da, tool, frame):
        T = K.fk(self.q, tool)
        F = frame if frame is not None else T
        a = F[:3, axis % 3]
        T2 = T.copy()
        if axis < 3:
            T2[:3, 3] += d * dl * a
        else:
            T2[:3, :3] = axis_angle_R(a, d * da) @ T[:3, :3]
        try:
            q = K.tcp_ik(T2, tool, self.q, max_jump=5.0)
        except K.IKError as e:
            raise MotionError(f"Jog dung: {e}")
        return q

    # ---------------------------------------------------------- chu kỳ
    def tick(self):
        dt = self.dt
        target = 0.0 if self.hold else 1.0
        if self._rate != target:
            step = dt / HOLD_DECEL
            self._rate = min(target, self._rate + step) if self._rate < target else max(target, self._rate - step)
        if self.move is not None:
            self.move.t += dt * self._rate * self.override
            self.q = self.move.q_now()
            if self.move.done:
                self.q = self.move.grid[-1].copy()
                self.last_done = self.move.token
                self.move = None
            return None
        if self.jog is not None:
            j = self.jog
            try:
                if j["kind"] == "joint":
                    q = self.q.copy()
                    q[j["axis"]] += j["dir"] * j["v"] * dt * self.override
                    k = K.first_violation(q)
                    if k >= 0:
                        self.jog = None
                        return f"Truc {K.NAMES[k]} cham gioi han ({K.LIMITS[k][0]:.0f}..{K.LIMITS[k][1]:.0f} do)"
                    self.q = q
                else:
                    vl, va = j["v"]
                    self.q = self._cart_target(j["axis"], j["dir"], vl * dt * self.override, va * dt * self.override,
                                               j["tool"], j["frame"])
            except MotionError as e:
                self.jog = None
                return str(e)
        return None

    @property
    def stopped(self):
        return self.move is None or self._rate == 0.0
