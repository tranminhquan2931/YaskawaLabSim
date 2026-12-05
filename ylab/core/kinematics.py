"""Động học cánh tay MotoMINI (6 khớp S L U R B T) - thuận và nghịch GIẢI TÍCH.

Kích thước (mm, theo bản vẽ MotoMINI, tầm với tới tâm cổ tay 350 mm = 20 + 165 + 165):
    D1 = 103  độ cao trục L so với mặt đế          A1 = 20   lệch trước của trục L so với trục S
    A2 = 165  tay dưới (L -> U)                     D4 = 165  tay trên (U -> tâm cổ tay, trục B)
    D6 = 40   tâm cổ tay -> mặt bích

Tư thế 0 (mọi khớp = 0, như Hình 11 Bài 1): tay dưới thẳng đứng, tay trên nằm ngang hướng +X,
mặt bích hướng +X. Chiều dương (đọc từ Hình 2 Bài 1 và tầm chuyển động Bảng 1):
    S+ quay ngược chiều kim đồng hồ nhìn từ trên    L+ tay dưới ngả về phía trước
    U+ tay trên ngẩng lên                           B+ cổ tay gập xuống (B = 90: mặt bích chúc xuống)
    R+, T+ theo quy tắc bàn tay phải quanh trục tay trên / trục mặt bích.
Nếu chiều trên robot thật khác, đổi JOINT_SIGN (không phải sửa công thức).

Hệ mặt bích (theo Yaskawa): Z ra khỏi mặt bích. Khi dụng cụ chúc thẳng xuống, X dụng cụ hướng +X đế
=> hướng (Rx, Ry, Rz) = (180, 0, 0).
"""
import math

import numpy as np

from .mathx import rotx, roty, rotz, hom, hinv

D1, A1, A2, D4, D6 = 103.0, 20.0, 165.0, 165.0, 40.0
NAMES = ("S", "L", "U", "R", "B", "T")
LIMITS = np.array([(-170, 170), (-85, 90), (-50, 90), (-140, 140), (-30, 210), (-360, 360)], float)
VMAX = np.array([315.0, 315.0, 420.0, 600.0, 600.0, 600.0])          # độ/s (Bảng 1)
JOINT_SIGN = np.array([1, 1, 1, 1, 1, 1], float)                     # góc hiển thị = sign * góc mô hình
PULSE_PER_DEG = np.array([34816 / 30, 102400 / 90, 51200 / 90, 10204 / 30, 10204 / 30, 10204 / 30])  # Bài 4
R_FIX = roty(90) @ rotz(180)            # cổ tay (X dọc tay trên) -> hệ mặt bích (Z ra khỏi bích)
SINGULAR_B = 2.0                        # |sin B| < sin(2 độ): cổ tay thẳng, trục R và T trùng nhau


class IKError(Exception):
    pass


def _m(q):
    return np.asarray(q, float) * JOINT_SIGN


def link_frames(q):
    """khung (4x4, hệ đế) của các khâu để vẽ 3D: base, S, L, U, R, B, T(mặt bích).
    Mỗi khung đặt tại tâm khớp của khâu đó."""
    s, l, u, r, b, t = _m(q)
    F = {"base": np.eye(4)}
    TS = hom(rotz(s))
    F["S"] = TS
    TL = TS @ hom(None, [A1, 0, D1]) @ hom(roty(l))
    F["L"] = TL
    TU = TL @ hom(None, [0, 0, A2]) @ hom(roty(-u))
    F["U"] = TU
    TR = TU @ hom(rotx(r))
    F["R"] = TR
    TB = TR @ hom(None, [D4, 0, 0]) @ hom(roty(b))
    F["B"] = TB
    TT = TB @ hom(rotx(t)) @ hom(None, [D6, 0, 0])
    F["T"] = TT @ hom(R_FIX)
    return F


def fk(q, tool=None):
    """tư thế mặt bích (hoặc TCP nếu có tool 4x4) trong hệ đế."""
    Tf = link_frames(q)["T"]
    return Tf @ tool if tool is not None else Tf


def within_limits(q, tol=1e-6):
    q = np.asarray(q, float)
    return bool(np.all(q >= LIMITS[:, 0] - tol) and np.all(q <= LIMITS[:, 1] + tol))


def first_violation(q, tol=1e-6):
    for i in range(6):
        if not (LIMITS[i, 0] - tol <= q[i] <= LIMITS[i, 1] + tol):
            return i
    return -1


def is_singular(q):
    return abs(math.sin(math.radians(q[4]))) < math.sin(math.radians(SINGULAR_B))


def _wrap_near(a, ref, lo, hi):
    best = None
    for k in (-2, -1, 0, 1, 2):
        v = a + 360.0 * k
        if lo - 1e-6 <= v <= hi + 1e-6 and (best is None or abs(v - ref) < abs(best - ref)):
            best = v
    return best


def ik_all(T_flange, q_ref):
    """mọi nghiệm (góc hiển thị) cho tư thế mặt bích, đã đưa về trong giới hạn và gần q_ref nhất."""
    q_ref = np.asarray(q_ref, float)
    R_f, p_f = T_flange[:3, :3], T_flange[:3, 3]
    wc = p_f - D6 * R_f[:, 2]                    # tâm cổ tay
    sols = []
    ref_m = _m(q_ref)
    for back in (False, True):
        s = math.degrees(math.atan2(wc[1], wc[0])) + (180.0 if back else 0.0)
        rho = math.hypot(wc[0], wc[1]) * (-1 if back else 1) - A1
        z = wc[2] - D1
        d2 = rho * rho + z * z
        c = (d2 - A2 * A2 - D4 * D4) / (2 * A2 * D4)
        if c > 1 + 1e-9 or c < -1 - 1e-9:
            continue
        c = max(-1.0, min(1.0, c))
        for gsign in (-1, 1):
            g = gsign * math.acos(c)                       # góc tay trên so với tay dưới
            alpha = math.atan2(z, rho) - math.atan2(D4 * math.sin(g), A2 + D4 * math.cos(g))
            l = 90.0 - math.degrees(alpha)
            u = math.degrees(g) + 90.0
            R03 = rotz(s) @ roty(l - u)
            M = R03.T @ R_f @ R_FIX.T                     # = Rx(R) Ry(B) Rx(T)
            cb = max(-1.0, min(1.0, M[0, 0]))
            b0 = math.degrees(math.acos(cb))
            for flip in (False, True):
                b = -b0 if flip else b0
                if abs(math.sin(math.radians(b))) < 1e-6:     # kỳ dị: giữ R hiện tại, dồn vào T
                    r = ref_m[3]
                    # M = Rx(r + t) khi b = 0 ; Rx(r) Ry(180) Rx(t) khi b = 180
                    if cb > 0:
                        t = math.degrees(math.atan2(M[2, 1], M[1, 1])) - r
                    else:
                        t = r - math.degrees(math.atan2(-M[2, 1], M[1, 1]))
                else:
                    sb = math.sin(math.radians(b))
                    r = math.degrees(math.atan2(M[1, 0] / sb, -M[2, 0] / sb))
                    t = math.degrees(math.atan2(M[0, 1] / sb, M[0, 2] / sb))
                qm = np.array([s, l, u, r, b, t])
                q = qm * JOINT_SIGN
                ok = True
                for i in range(6):
                    w = _wrap_near(q[i], q_ref[i], *LIMITS[i])
                    if w is None:
                        ok = False
                        break
                    q[i] = w
                if ok:
                    sols.append(q)
    return sols


def ik(T_flange, q_ref, max_jump=None):
    """nghiệm gần q_ref nhất (theo thời gian chạy các khớp). Lỗi -> IKError."""
    sols = ik_all(T_flange, q_ref)
    if not sols:
        wc = T_flange[:3, 3] - D6 * T_flange[:3, 2]
        r = math.hypot(math.hypot(wc[0], wc[1]) - A1, wc[2] - D1)
        if r > A2 + D4 + 1e-6:
            raise IKError(f"ngoai tam voi (tam co tay cach truc L {r:.0f} mm > {A2 + D4:.0f} mm)")
        raise IKError("vuot gioi han khop")
    q_ref = np.asarray(q_ref, float)
    best = min(sols, key=lambda q: float(np.max(np.abs(q - q_ref) / VMAX)))
    if max_jump is not None and np.max(np.abs(best - q_ref)) > max_jump:
        raise IKError("doi tu the tay (nhay khop) - dung MOVJ")
    return best


def tcp_ik(T_tcp, tool, q_ref, max_jump=None):
    return ik(T_tcp @ hinv(tool), q_ref, max_jump)


def to_pulse(q):
    return np.round(np.asarray(q, float) * PULSE_PER_DEG).astype(np.int64)


def from_pulse(p):
    return np.asarray(p, float) / PULSE_PER_DEG
