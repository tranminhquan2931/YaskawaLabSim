"""Kiểm thử machine controller MP3300 ảo: thanh ghi, Ladder, MSG-SNDE, Bài 2 chạy trọn."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from ylab.station import Station                    # noqa: E402
from ylab.labs import tasks as T                     # noqa: E402
from ylab.mc.mp3300 import MP3300, ROBOT_IP           # noqa: E402
from ylab.mc.regs import Registers                    # noqa: E402

LOG = []


def ticks(st, sec):
    for _ in range(int(round(sec / 0.02))):
        st.tick()


def until(st, cond, sec):
    for _ in range(int(sec / 0.02)):
        st.tick()
        if cond():
            return True
    return False


def press(st, kind, i, sec=0.1):
    st.panel[kind][i] = 1
    ticks(st, sec)
    st.panel[kind][i] = 0
    ticks(st, sec)


def test_registers_tn_example():
    r = Registers()
    for i, v in enumerate((0x2C3D, 0x9AD4, 0x9DE6, 0xC001)):
        r.mem["M"][i] = v
    assert r.read("MW00000") == 11325 and r.read("MW00001") == -25900
    assert r.read("MB000002B") == 1
    assert r.read("ML00000") == -1697371075
    assert abs(r.read("MF00002") - (-2.02526)) < 1e-4
    assert abs(r.read("MD00000") - (-2.2021)) < 1e-4
    r.write("ML00010", -2)
    assert r.read("MW00010") == -2 and r.read("MW00011") == -1
    r.write("MB000100", 1)
    assert r.read("MW00010") == -1


def _mc(src, vars_text=""):
    mc = MP3300(log=LOG.append)
    mc.vars_text = vars_text
    mc.set_program("H01", "H", src)
    errs = mc.compile()
    assert not errs, errs
    assert mc.run()
    return mc


def test_ladder_basics():
    mc = _mc("""// tu giu
LD DI_00
OR MB000100
ANDN DI_01
OUT MB000100
LD MB000100
OUT DO_16
// canh len dem
LDP DI_02
CALC MW00020 = MW00020 + 1
// ORB, so sanh
LD DI_03
AND DI_04
LD [MW00020 >= 2]
ORB
OUT DO_17
// timer
LD DI_05
TON T0 100
LD T0
OUT DO_18
""")
    di = [0] * 32

    def scan(n=1):
        for _ in range(n):
            do = mc.scan(0.02, di)
        return do
    di[0] = 1
    scan()
    di[0] = 0
    assert scan()[16] == 1
    di[1] = 1
    assert scan()[16] == 0
    di[1] = 0
    for _ in range(3):
        di[2] = 1
        scan()
        di[2] = 0
        scan()
    assert mc.regs.read("MW00020") == 3
    assert scan()[17] == 1
    di[5] = 1
    assert scan(3)[18] == 0
    assert scan(3)[18] == 1
    di[5] = 0
    assert scan()[18] == 0
    # địa chỉ LIO-04: DI_12 = IB0C40C, DO_05 = OB0C445
    assert mc.sym.resolve("DI_12").__repr__() == "IB0C40C"
    assert mc.sym.resolve("DO_05").__repr__() == "OB0C445"


def test_ladder_errors():
    mc = MP3300(log=LOG.append)
    mc.set_program("H01", "H", "LD DI_00\nAND MW00010\nOUT DO_99\nXYZ 1\nLD DI_01")
    errs = mc.compile()
    assert len(errs) == 4, errs
    assert not mc.run()


def _bai2_robot(st):
    y = st.yrc
    T.POINT_FUNCS["points_bai2"](y)
    y.jobs = dict(T.JOBS_BAI2)
    y.job_sel = "MAIN"
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])


def test_bai2_yc11_yc12_full():
    st = Station(log=LOG.append)
    st.setup("none")
    mc, y, pl = st.mc, st.yrc, st.plant
    mc.set_program("H01", "H", T.LADDER_BAI2_YC11)
    assert not mc.compile(), mc.errors
    mc.run()
    _bai2_robot(st)
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "AUTO"
    y.start("play")
    pl.add_on_conveyor()
    press(st, "btn", 0)                                   # START
    assert pl.conv_on
    assert until(st, lambda: st.mc_do[1] == 1, 30)        # vật tới cảm biến -> DO_01 (IN#1)
    assert not pl.conv_on                                 # băng tải dừng
    assert until(st, lambda: st.mc_do[2] == 1, 60), (y.alarm, y.state)   # robot thả lên mâm, OT#3 -> DO_02
    assert pl.count_on("mam") == 1 and st.box_lamps()[0] == 1
    assert pl.conv_on                                     # vật đã đi, băng tải chạy lại
    pl.add_on_conveyor()
    assert until(st, lambda: st.mc_do[1] == 1, 30)
    ticks(st, 6)
    assert pl.count_on("bang tai") == 1                   # mâm còn vật (IN#2 ON): robot chờ
    pl.remove(lambda p: p.holder is None and pl.root(p) == "mam")
    st.panel["box"][0] = 1                                # I0 I/O Box (DI_24)
    ticks(st, 0.2)
    st.panel["box"][0] = 0
    assert st.mc_do[2] == 0 and st.box_lamps()[0] == 0
    assert until(st, lambda: pl.count_on("mam") == 1, 60)
    press(st, "btn", 1)                                   # STOP
    assert not pl.conv_on


def _eth_setup(st):
    mc = st.mc
    mc.cfg["conns"] = [{"cno": 1, "local_port": 10001, "node_ip": ROBOT_IP, "node_port": 10040,
                        "type": "UDP", "code": "BIN", "proto": "None"}]
    mc.vars_text = T.VARS_BAI2_YC21
    mc.set_program("H02", "H", T.LADDER_BAI2_YC21)
    assert not mc.compile(), mc.errors
    mc.run()


def test_bai2_yc21_ethernet():
    st = Station(log=LOG.append)
    st.setup("none")
    _eth_setup(st)
    y, mc = st.yrc, st.mc
    _bai2_robot(st)
    y.set_mode("REMOTE")
    press(st, "btn", 3)                                   # Robot_ON lần 1 -> servo ON
    assert until(st, lambda: y.servo, 2), mc.msg_log[-2:]
    assert mc.regs.read("MW00312") == 0x83
    pkt = mc.msg_log[-2][2]
    assert len(pkt) == 36 and pkt[:4] == b"YERC" and pkt[32:36] == (1).to_bytes(4, "little")
    press(st, "btn", 3)                                   # lần 2 -> servo OFF
    assert until(st, lambda: not y.servo, 2)
    press(st, "btn", 3)
    assert until(st, lambda: y.servo, 2)
    st.panel["box"][7] = 1                                # DI_31 -> START JOB
    assert until(st, lambda: y.state == "RUN", 2), (y.state, y.alarm, LOG[-5:])
    st.panel["box"][7] = 0
    ticks(st, 0.5)
    assert y.mc.busy() or y.state == "RUN"


def test_msg_snde_errors():
    st = Station(log=LOG.append)
    _eth_setup(st)
    y, mc = st.yrc, st.mc
    y.set_mode("TEACH")                                    # không ở REMOTE: robot trả lỗi
    LOG.clear()
    press(st, "btn", 3)
    ticks(st, 0.3)
    assert not y.servo and any("LOI 0x89" in m for m in LOG), LOG[-5:]
    mc.cfg["conns"] = []                                   # chưa cấu hình 218IFD
    mc.compiled = False
    mc.run()
    ticks(st, 0.2)
    LOG.clear()
    y.set_mode("REMOTE")
    press(st, "btn", 3)
    ticks(st, 0.3)
    assert any("LOI 0x85" in m for m in LOG), LOG[-5:]


def test_var_type_aliases():
    """tên kiểu sinh viên hay gõ và dấu ; sau AT vẫn nhận; mọi code mẫu MC biên dịch được."""
    from ylab.mc.symbols import Symbols
    from ylab.mc.mp3300 import DEFAULT_CFG, MP3300, apply_set
    s = Symbols(DEFAULT_CFG)
    errs = s.load("VAR;\nHdr : HighSpeedEthernetFunctionHeader AT MW00300;\nSnd : MSG-SNDE;\nP : msg_param;\n"
                  "Call : MOTION_CALL;\nX : INT AT MW00010 ;\nY : BOOL;\nEND_VAR;")
    assert not errs, errs
    assert s.vars["Hdr"][0] == "HSE_HEADER" and s.vars["Snd"][0] == "MSG_SNDE" and s.vars["X"][0] == "W"
    assert s.load("Z : Foo;")
    for lab in T.TASKS:
        for it in lab["items"]:
            for title, kind, body, extra, spec in it.get("samples", []):
                if kind not in ("ladder", "motion", "mcset"):
                    continue
                mc = MP3300(log=LOG.append)
                if kind == "mcset":
                    apply_set(mc, body)
                elif kind == "motion":
                    mc.set_motion(spec, body)
                else:
                    mc.vars_text = extra or ""
                    mc.set_program(spec.split("+")[0], "H", body)
                    if "MSEE" in body:              # ladder gọi Motion: cần có Motion của cùng nhiệm vụ
                        for t2, k2, b2, e2, s2 in it["samples"]:
                            if k2 == "mcset":
                                for n, src in b2["motions"].items():
                                    mc.set_motion(n, src)
                errs = mc.compile()
                assert not errs, (it["id"], title, errs)


def test_save_load():
    st = Station(log=LOG.append)
    _eth_setup(st)
    d = st.to_dict()
    st2 = Station(log=LOG.append)
    st2.from_dict(d)
    assert st2.mc.programs == st.mc.programs and st2.mc.cfg["conns"] == st.mc.cfg["conns"]
    assert not st2.mc.compile()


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
