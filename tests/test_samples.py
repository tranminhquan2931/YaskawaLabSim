"""Chạy thử code mẫu trong tab Nhiệm vụ trên trạm ảo."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from ylab.station import Station                    # noqa: E402
from ylab.labs import tasks as T                     # noqa: E402
from ylab.plant import layout as L                   # noqa: E402


def load(st, jobs, pts, setup):
    st.setup(setup)
    T.POINT_FUNCS[pts](st.yrc)
    st.yrc.jobs = dict(jobs)
    st.yrc.job_sel = "MAIN"
    st.yrc.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y = st.yrc
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")


def until(st, cond, sec):
    for _ in range(int(sec / 0.02)):
        st.tick()
        if cond():
            return True
    return False


def test_b1_21a():
    st = Station(log=lambda m: None)
    load(st, T.JOBS_BAI1_A, "points_bai1", "A1A2")
    assert until(st, lambda: st.yrc.state == "STOP", 90), st.yrc.alarm
    assert st.plant.count_on("B") == 1 and st.plant.count_on("C") == 1


def test_b1_21b():
    st = Station(log=lambda m: None)
    load(st, T.JOBS_BAI1_B, "points_bai1", "A1A2A3")
    assert until(st, lambda: st.yrc.state == "STOP", 120), st.yrc.alarm
    assert st.plant.count_on("B") == 3


def test_b1_22b_switches():
    st = Station(log=lambda m: None)
    load(st, T.JOBS_BAI1_22B, "points_bai1", "A1A2A3")
    seen = set()
    st.panel["sw"][5] = 1                       # I5 -> A2, I7 OFF -> B
    assert until(st, lambda: st.plant.count_on("B") == 1, 60), st.yrc.alarm
    assert until(st, lambda: st.yrc.OT[5] == 1 or seen.add(1), 3)
    st.panel["sw"][7] = 1                       # I7 ON -> C
    st.panel["sw"][4] = 1                       # I4 -> A1
    assert until(st, lambda: st.plant.count_on("C") == 1, 60), st.yrc.alarm
    st.panel["sw"][7] = 0
    st.panel["sw"][6] = 1                       # I6 -> A3 -> B
    assert until(st, lambda: st.yrc.state == "STOP", 90), st.yrc.alarm
    assert st.plant.count_on("B") == 2 and st.plant.count_on("C") == 1


def test_b2_points_reachable():
    st = Station(log=lambda m: None)
    load(st, T.JOBS_BAI2, "points_bai2", "none")
    st.plant.add_on_conveyor()
    st.dev.conv = True
    for _ in range(int(60 / 0.02)):
        st.mc_do[1] = int(st.plant.sensors()["conv"])     # giả lập ladder: có vật ở cảm biến -> DO_01 (IN#1)
        st.dev.conv = not st.plant.sensors()["conv"]
        st.tick()
        if st.plant.count_on("mam") == 1:
            break
    assert st.plant.count_on("mam") == 1, (st.yrc.alarm, [(p.x, p.y, p.z, p.on) for p in st.plant.pieces])
    assert until(st, lambda: st.yrc.OT[3] == 1, 20)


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
