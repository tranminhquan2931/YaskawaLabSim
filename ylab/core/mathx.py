"""Toán dùng chung. Đơn vị: mm và độ ở giao diện, radian bên trong các hàm có hậu tố _r.

Quy ước góc Yaskawa: hướng dụng cụ cho bởi Rx, Ry, Rz (độ), R = Rz(Rz) · Ry(Ry) · Rx(Rx)
(xoay quanh các trục CỐ ĐỊNH theo thứ tự X rồi Y rồi Z).
"""
import math

import numpy as np

D2R = math.pi / 180.0
R2D = 180.0 / math.pi


def rotx(a_deg):
    c, s = math.cos(a_deg * D2R), math.sin(a_deg * D2R)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def roty(a_deg):
    c, s = math.cos(a_deg * D2R), math.sin(a_deg * D2R)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rotz(a_deg):
    c, s = math.cos(a_deg * D2R), math.sin(a_deg * D2R)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def hom(R=None, p=None):
    """ma trận thuần nhất 4x4."""
    T = np.eye(4)
    if R is not None:
        T[:3, :3] = R
    if p is not None:
        T[:3, 3] = p
    return T


def hinv(T):
    Ti = np.eye(4)
    R = T[:3, :3]
    Ti[:3, :3] = R.T
    Ti[:3, 3] = -R.T @ T[:3, 3]
    return Ti


def rpy_to_R(rx, ry, rz):
    return rotz(rz) @ roty(ry) @ rotx(rx)


def R_to_rpy(R):
    """trả (Rx, Ry, Rz) độ. Khi |Ry| = 90 (kỳ dị) đặt Rx = 0."""
    sy = -R[2, 0]
    sy = max(-1.0, min(1.0, sy))
    ry = math.asin(sy)
    if abs(math.cos(ry)) > 1e-9:
        rx = math.atan2(R[2, 1], R[2, 2])
        rz = math.atan2(R[1, 0], R[0, 0])
    else:
        rx = 0.0
        rz = math.atan2(-R[0, 1], R[1, 1])
    return rx * R2D, ry * R2D, rz * R2D


def pose_to_T(v):
    """[X Y Z Rx Ry Rz] -> 4x4."""
    return hom(rpy_to_R(v[3], v[4], v[5]), v[:3])


def T_to_pose(T):
    rx, ry, rz = R_to_rpy(T[:3, :3])
    return [float(T[0, 3]), float(T[1, 3]), float(T[2, 3]), rx, ry, rz]


# ---------------------------------------------------------------- quaternion [w x y z]
def R_to_q(R):
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def q_to_R(q):
    w, x, y, z = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(q0, q1, u):
    q0, q1 = np.asarray(q0, float), np.asarray(q1, float)
    d = float(np.dot(q0, q1))
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + u * (q1 - q0)
        return q / np.linalg.norm(q)
    th = math.acos(min(1.0, d))
    return (math.sin((1 - u) * th) * q0 + math.sin(u * th) * q1) / math.sin(th)


def angle_between_R(R0, R1):
    """góc xoay (độ) giữa hai ma trận hướng."""
    c = (np.trace(R0.T @ R1) - 1) / 2
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def axis_angle_R(axis, ang_deg):
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    t = ang_deg * D2R
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0
