"""Kiểm thử phần lõi: động học, nội suy, INFORM, tủ YRC, Ethernet. Chạy: python -m pytest tests  (hoặc python tests/test_core.py)"""
import os
import socket
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from ylab.core import kinematics as K                      # noqa: E402
from ylab.core.mathx import T_to_pose, pose_to_T           # noqa: E402
from ylab.robot import inform                               # noqa: E402
from ylab.robot.yrc import YRC1000                          # noqa: E402
from ylab.robot import hse                                  # noqa: E402

LOG = []


def mk():
    y = YRC1000(log=LOG.append)
    return y


def run(y, sec):
    for _ in range(int(sec / y.dt)):
        y.tick()


def servo_teach(y):
    y.set_mode("TEACH")
    y.servo_on_ready()
    y.set_enable(True)
    assert y.servo


# ------------------------------------------------------------------ động học
def test_fk_home():
    p = T_to_pose(K.fk(np.zeros(6)))
    assert np.allclose(p[:3], [20 + 165 + 40, 0, 103 + 165])


def test_tool_down_pose():
    p = T_to_pose(K.fk([0, 0, 0, 0, 90, 0], np.diag([1, 1, 1, 1.0])))
    assert np.allclose(p[3:], [180, 0, 0], atol=1e-6) or np.allclose(p[3:], [-180, 0, 0], atol=1e-6)


def test_ik_roundtrip():
    rng = np.random.default_rng(3)
    for _ in range(500):
        q = np.array([rng.uniform(lo, hi) for lo, hi in K.LIMITS])
        if abs(np.sin(np.radians(q[4]))) < 0.05:
            continue
        q2 = K.ik(K.fk(q), q)
        assert np.allclose(K.fk(q2), K.fk(q), atol=1e-6)


def test_pulse():
    q = np.array([30, 90, 90, 30, 30, 30.0])
    assert list(K.to_pulse(q)) == [34816, 102400, 51200, 10204, 10204, 10204]


# ------------------------------------------------------------------ INFORM
def test_parse_bang4():
    lines = ["MOVJ P001 VJ=5.00", "MOVL P001 V=20.00 PL=0", "MOVC P001 V=20.00 PL=0", "MOVS P001 VL=20.00 PL=0",
             "SPEED VJ=10.00", "DOUT OT#(1) ON", "PULSE OT#(5) T=0.500", "DIN B016 IN#(6)", "WAIT IN#(2)=ON T=10.000",
             "WAIT IN#(2)=B002", "JUMP *LABEL", "JUMP JOB:TEST1 IF IN#(4)=OFF", "*LB1", "CALL JOB:TEST1 IF IN#(5)=ON",
             "RET IF IN#(12) =OFF", "END", "NOP", "TIMER T=2.000", "IF ( B001=1 ) THEN", "SET B004=1",
             "ELSEIF ( B001=2) THEN", "ENDIF", "PAUSE IF IN#(12)=OFF", "‘Draws 100mm diameter circle",
             "ADD I001 I002", "SUB D011 D012", "SET P004 P005", "AND B000 B010", "OR B000 B010",
             "0004 DOUT #OT(1) OFF", "CALL JOB: PICK-A1", "MOVL P003 V=10.0 UNTIL IN#(1)=ON"]
    for ln in lines:
        inform.parse_line(ln)


def test_if_while_logic():
    y = mk()
    y.jobs = {"MAIN": "\n".join(["NOP", "SET B000 0", "SET B001 2", "WHILE (B000<5)", "INC B000", "ENDWHILE",
                                 "IF (B001=1) THEN", "SET B004 1", "ELSEIF (B001=2) THEN", "SET B004 2", "ELSE",
                                 "SET B004 3", "ENDIF", "CALL JOB:SUB", "END"]),
              "SUB": "NOP\nADD I001 7\nRET\nEND"}
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")
    run(y, 0.2)
    assert y.vars["B"][0] == 5 and y.vars["B"][4] == 2 and y.vars["I"][1] == 7 and y.state == "STOP"


# ------------------------------------------------------------------ servo / chế độ (Bài 1)
def test_servo_ready_enable():
    y = mk()
    y.servo_on_ready()
    assert y.ready and not y.servo                  # đèn nhấp nháy
    y.set_enable(True)
    assert y.servo
    y.set_enable(False)
    assert not y.servo and y.ready                  # buông: servo OFF, đè lại là ON
    y.set_enable(True)
    assert y.servo
    y.set_mode("PLAY")
    assert not y.servo and not y.ready
    y.servo_on_ready()
    assert y.servo                                  # PLAY: không cần Enable


def test_jog_and_teach_and_play():
    y = mk()
    servo_teach(y)
    y.second_home()
    run(y, 4)
    assert np.allclose(y.q, [0, 0, 0, 0, 90, 0], atol=1e-6)
    y.pvar_modify(0)
    y.coord, y.speed = "CARTESIAN", "MED"
    z0 = y.pose()[2]
    y.jog(2, -1)
    run(y, 1.0)
    y.jog(0, 0)
    assert abs((z0 - y.pose()[2]) - 50) < 2.5 and abs(y.pose()[3]) > 179
    y.pvar_modify(1)
    y.jobs = {"MAIN": "NOP\nMOVJ P000 VJ=50.00\nMOVL P001 V=100.0\nDOUT OT#(1) ON\nMOVJ P000 VJ=50.00\nEND"}
    y.job_sel = "MAIN"
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")
    run(y, 5)
    assert y.state == "STOP" and y.OT[1] == 1
    assert np.allclose(y.pose()[:3], y.pvar_get(0)[:3], atol=1e-3)


def test_enable_release_midmove_resumes_to_target():
    """lỗi đã thấy ở MotoLab: mất servo giữa lệnh MOV thì khi chạy tiếp phải tới đúng điểm đích."""
    y = mk()
    servo_teach(y)
    y.second_home()
    run(y, 4)
    y.pvar_modify(0)
    y.pvar_set(1, [185, 0, 120, 180, 0, 0])
    y.jobs = {"MAIN": "NOP\nMOVL P001 V=20.0\nDOUT OT#(1) ON\nEND"}
    y.cursor = ("MAIN", 0)
    y.start("test")
    run(y, 1.0)
    y.set_enable(False)                             # buông Enable giữa đường
    assert y.state == "HOLD" and not y.servo
    run(y, 0.5)
    y.set_enable(True)
    y.start("test")
    run(y, 8)
    assert y.OT[1] == 1
    assert np.allclose(y.pose()[:3], [185, 0, 120], atol=1e-3)


def test_hold_resume():
    y = mk()
    y.pvar_set(1, [200, 50, 150, 180, 0, 0])
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y.jobs = {"MAIN": "NOP\nMOVL P001 V=50.0\nEND"}
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")
    run(y, 0.6)
    y.hold()
    run(y, 1.0)
    q_hold = y.q.copy()
    run(y, 0.5)
    assert np.allclose(q_hold, y.q)                 # đã dừng
    y.start("play")
    run(y, 5)
    assert np.allclose(y.pose()[:3], [200, 50, 150], atol=1e-3)


def test_pulse_and_wait_timeout():
    y = mk()
    y.jobs = {"MAIN": "NOP\nPULSE OT#(5) T=0.100\nWAIT IN#(1)=ON T=0.500\nEND"}
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")
    run(y, 0.06)
    assert y.OT[5] == 1
    run(y, 0.1)
    assert y.OT[5] == 0
    run(y, 0.6)
    assert y.state == "STOP"


def test_movc():
    y = mk()
    y.mc.q = np.array([0, 10, 0, 0, 80, 0.0])
    T0 = y.tcp()
    c = T0[:3, 3]
    ori = list(T_to_pose(T0)[3:])
    y.pvar_set(1, list(c) + ori)
    y.pvar_set(2, list(c + [30, 30, 0]) + ori)
    y.pvar_set(3, list(c + [60, 0, 0]) + ori)
    y.jobs = {"MAIN": "NOP\nMOVC P001 V=50.0\nMOVC P002 V=50.0\nMOVC P003 V=50.0\nEND"}
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")
    rmax = 0
    for _ in range(300):
        y.tick()
        p = y.pose()[:3]
        rmax = max(rmax, np.hypot(p[0] - (c[0] + 30), p[1] - c[1]))
    assert y.state == "STOP" and np.allclose(y.pose()[:3], c + [60, 0, 0], atol=1e-3)
    assert rmax < 30.5


# ------------------------------------------------------------------ Ethernet (Bài 2, 4)
def test_hse_frames():
    y = mk()
    s = hse.HSEServer(y, log=LOG.append)
    # bật servo như khung Bài 2: cmd 0x83 inst 2 attr 1 service 0x10 data 1
    r = hse.parse_response(s.handle(hse.request(0x83, 2, 1, 0x10, struct.pack("<i", 1))))
    assert r["status"] == 0x1F and r["added"] == 0x2100          # chưa REMOTE
    y.set_mode("REMOTE")
    r = hse.parse_response(s.handle(hse.request(0x83, 2, 1, 0x10, struct.pack("<i", 1))))
    assert r["status"] == 0 and y.servo
    r = hse.parse_response(s.handle(hse.request(0x75, 101, 0, 0x01)))
    v = struct.unpack("<13i", r["data"])
    assert v[0] == 16 and abs(v[5] / 1000 - y.pose()[0]) < 1e-3
    r = hse.parse_response(s.handle(hse.request(0x75, 1, 0, 0x01)))
    assert struct.unpack("<13i", r["data"])[5:11] == tuple(K.to_pulse(y.q))
    # MOVL tăng tiến +Z 20 mm trong hệ đế, 50 mm/s
    d = struct.pack("<26i", 1, 0, 1, 500, 16, 0, 0, -20000, 0, 0, 0, 0, 0, 0, 0, 0, *([0] * 10))
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    z0 = y.pose()[2]
    r = hse.parse_response(s.handle(hse.request(0x8A, 3, 1, 0x02, d)))
    assert r["status"] == 0
    run(y, 2)
    assert abs(y.pose()[2] - (z0 - 20)) < 1e-3
    # START JOB
    y.jobs = {"MAIN": "NOP\nSET B010 7\nEND"}
    s.handle(hse.request(0x87, 1, 1, 0x02, b"MAIN".ljust(32, b"\0") + struct.pack("<I", 0)))
    r = hse.parse_response(s.handle(hse.request(0x86, 1, 1, 0x10, struct.pack("<i", 1))))
    assert r["status"] == 0
    y.cycle = "1CYCLE"
    run(y, 0.1)
    assert y.vars["B"][10] == 7
    # biến B đọc / ghi
    s.handle(hse.request(0x7A, 3, 1, 0x10, bytes([42])))
    assert hse.parse_response(s.handle(hse.request(0x7A, 3, 1, 0x0E)))["data"] == bytes([42])


def test_hse_bai4_extras():
    """các điểm client Qt Bài 4 dùng: bit trạng thái, ghi OT#1 (Tool On), số tool ở word 15 của 0x8A, MOVJ theo xung."""
    y = mk()
    s = hse.HSEServer(y, log=LOG.append)
    y.mode = "REMOTE"
    d1, d2 = struct.unpack("<II", hse.parse_response(s.handle(hse.request(0x72, 1, 0, 0x01)))["data"])
    assert d1 & 0x80 and not d2 & 0x40
    s.handle(hse.request(0x83, 2, 1, 0x10, struct.pack("<i", 1)))
    y.alarm, y.alarm_code = "TEST", 4000
    d1, d2 = struct.unpack("<II", hse.parse_response(s.handle(hse.request(0x72, 1, 0, 0x01)))["data"])
    assert d2 & 0x40 and d2 & 0x10 and not d2 & 0x0C
    y.alarm = ""
    r = hse.parse_response(s.handle(hse.request(0x78, 1001, 1, 0x10, bytes([1]))))
    assert r["status"] == 0 and y.OT[1] == 1 and y.OT[2] == 0
    assert hse.parse_response(s.handle(hse.request(0x78, 1, 1, 0x10, bytes([1]))))["status"] != 0
    # 0x8A: word 15 = tool 0, word 16 = user frame 1, hệ user (18) tuyệt đối MOVL
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    p = y.pose()
    v = [1, 0, 1, 500, 18] + [int(round(p[i] * 1000)) for i in range(3)] + [int(round(p[i] * 10000)) for i in range(3, 6)]
    v += [0, 0, 0, 0, 0, 1] + [0] * 9
    v[7] -= 15000
    r = hse.parse_response(s.handle(hse.request(0x8A, 2, 1, 0x02, struct.pack("<26i", *v))))
    assert r["status"] == 0, r
    run(y, 2)
    assert abs(y.pose()[2] - (p[2] - 15)) < 1e-3
    r = hse.parse_response(s.handle(hse.request(0x8B, 1, 1, 0x02, struct.pack("<22i", 1, 0, 0, 2000, *([0] * 18)))))
    assert r["status"] == 0
    run(y, 6)
    assert np.allclose(y.mc.q, 0, atol=1e-6)


def test_hse_udp_real():
    y = mk()
    s = hse.HSEServer(y, log=LOG.append, port=0)
    s.port = 0
    assert s.start()
    port = s.sock.getsockname()[1]
    c = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    c.settimeout(2)
    c.sendto(hse.request(0x72, 1, 0, 0x01, req_id=5), ("127.0.0.1", port))
    import time
    for _ in range(50):
        s.poll()
        time.sleep(0.01)
        try:
            data = c.recv(1024)
            break
        except socket.timeout:
            pass
    s.stop()
    r = hse.parse_response(data)
    assert r["rid"] == 5 and r["status"] == 0 and len(r["data"]) == 8


def test_hse_survives_client_reset():
    """Windows: client cũ đóng -> recvfrom báo ConnectionResetError; server phải nghe tiếp cho client mới."""
    import time
    y = mk()
    s = hse.HSEServer(y, log=LOG.append, port=0)
    assert s.start()
    real = s.sock
    port = real.getsockname()[1]

    class Flaky:
        n = 0

        def recvfrom(self, k):
            if Flaky.n < 3:
                Flaky.n += 1
                raise ConnectionResetError(10054, "WSAECONNRESET")
            return real.recvfrom(k)

        def __getattr__(self, a):
            return getattr(real, a)
    s.sock = Flaky()
    time.sleep(0.3)
    c = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    c.settimeout(0.05)
    c.sendto(hse.request(0x72, 1, 0, 0x01, req_id=7), ("127.0.0.1", port))
    data = None
    for _ in range(100):
        s.poll()
        try:
            data = c.recv(1024)
            break
        except socket.timeout:
            pass
    s.stop()
    assert Flaky.n == 3 and data is not None and hse.parse_response(data)["rid"] == 7


if __name__ == "__main__":
    bad = 0
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("DAT ", name)
            except Exception as e:                    # noqa: BLE001
                bad += 1
                import traceback
                traceback.print_exc()
                print("LOI ", name, e)
    print("KET QUA:", "TAT CA DAT" if not bad else f"{bad} LOI")
    sys.exit(1 if bad else 0)
