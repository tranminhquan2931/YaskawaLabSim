"""Kiểm thử Bài 3: trục servo, về zero kiểu 19, giới hạn mềm, chương trình Motion, hệ thống trọn vẹn."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from ylab.station import Station                    # noqa: E402
from ylab.labs import tasks as T                     # noqa: E402
from ylab.plant import layout as L                   # noqa: E402
from ylab.mc.mp3300 import apply_set                  # noqa: E402
from ylab.mc.motion import AL_NEG_SOFT                # noqa: E402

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


def _load(st, mcset):
    apply_set(st.mc, mcset)
    assert not st.mc.compile(), st.mc.errors
    assert st.mc.run()


def test_motion_compile_errors():
    st = Station(log=LOG.append)
    st.mc.set_motion("MPM001", "ABS;\nMOV [D1]100;\nZRN [A1]5;\nWHILE SB000004 == 1;\nIOW MB000301 == 1\nEND;")
    errs = st.mc.compile()
    assert len(errs) >= 3, errs


def test_part1_zero_and_rotate():
    st = Station(log=LOG.append)
    st.setup("none")
    _load(st, T.MCSET_BAI3_P1)
    mc, pl = st.mc, st.plant
    r = mc.regs
    press(st, "btn", 2)                                   # Servo_ON
    assert until(st, lambda: mc.read_bit("A1.Running") if hasattr(mc, "read_bit") else r.get(mc.sym.resolve("A1.Running")), 1)
    assert st.mc_do[16] == 1 and st.mc_do[17] == 1 and st.mc_do[18] == 1
    press(st, "btn", 0)                                   # START: về zero mâm rồi chạy MPM002
    ax = mc.motion.axes["A1"]
    assert until(st, lambda: ax.zrn_done, 30), (ax.mech, ax.mode, LOG[-5:])
    assert abs(pl.a_deg % 360.0) < 1e-6 and abs(ax.pos()) < 1e-6
    assert until(st, lambda: r.get(mc.sym.resolve("Rot.Status.Run")) == 1, 2)
    a0 = pl.a_deg
    st.yrc.OT[3] = 1                                      # robot báo (xung 100 ms)
    ticks(st, 0.1)
    st.yrc.OT[3] = 0
    assert until(st, lambda: abs(pl.a_deg - (a0 + 90)) < 1e-6, 5), pl.a_deg
    assert abs(r.get(mc.sym.resolve("A1.Position")) - 900) <= 1
    press(st, "btn", 1)                                   # STOP: motion buộc dừng -> DO_19 nhấp nháy
    seen = set()
    for _ in range(100):
        st.tick()
        seen.add(st.mc_do[19])
    assert seen == {0, 1}
    press(st, "btn", 3)                                   # Robot_ON: reset
    ticks(st, 1.2)
    assert st.mc_do[19] == 0


def test_soft_limit_and_servo_off_alarm():
    st = Station(log=LOG.append)
    mc = st.mc
    mc.cfg["axes"]["B1"].update(soft_on=True, soft_pos=1.0, soft_neg=-280.0)
    mc.vars_text = "Mv : MSEE_DATA\n"
    apply_set(mc, {"ladder": {"H01": "LD SB000004\nOUT A1.ServoOn\nOUT B1.ServoOn\nOUT C1.ServoOn\n"
                              "LD DI_06\nOUT B1.ZeroPointReturn.InputSignal\nLD DI_09\nOUT C1.ZeroPointReturn.InputSignal\n"
                              "LD DI_24\nOUT Mv.Control.Run\nLD DI_31\nOUT Mv.Control.AlarmReset\nOUT B1.AlarmClear\n"
                              "LD SB000004\nMSEE MPM001 Mv\n"},
                   "motions": {"MPM001": "ZRN [C1]0;\nZRN [B1]0;\nABS;\nMOV [B1]-3000;\nEND;"}})
    assert not mc.compile(), mc.errors
    mc.run()
    ticks(st, 0.3)                                        # chờ servo ON
    ax = mc.motion.axes["B1"]
    st.panel["box"][0] = 1                                # DI_24
    assert until(st, lambda: ax.alarm != 0, 40), (ax.mech, ax.mode)
    ticks(st, 0.1)
    assert ax.alarm & AL_NEG_SOFT and abs(ax.pos() - (-280.0)) < 0.05
    assert mc.regs.get(mc.sym.resolve("Mv.Status.Alarm")) == 1
    st.panel["box"][0] = 0
    press(st, "box", 7)                                   # DI_31: reset
    assert ax.alarm == 0 and mc.regs.get(mc.sym.resolve("Mv.Status.Alarm")) == 0
    # MOV khi servo OFF -> alarm chương trình
    mc.set_program("H01", "H", "LD DI_24\nOUT Mv.Control.Run\nLD SB000004\nMSEE MPM001 Mv\n")
    mc.set_motion("MPM001", "ABS;\nMOV [A1]100;\nEND;")
    mc.compile()
    mc.run()
    press(st, "box", 0)
    assert mc.regs.get(mc.sym.resolve("Mv.AlarmCode")) == 1


def test_test_run_jog():
    st = Station(log=LOG.append)
    mo = st.mc.motion
    mo.test_set_servo("C1", True)
    ticks(st, 0.2)
    c0 = mo.axes["C1"].mech
    assert mo.test_jog("C1", 1)
    ticks(st, 1.0)
    mo.test_jog("C1", 0)
    ticks(st, 0.5)
    assert 9.0 < mo.axes["C1"].mech - c0 < 11.5
    st.mc.compile()
    st.mc.run()                                           # RUN: Test Run kết thúc
    assert not mo.test_run
    # MC đang RUN với ladder Enable -> từ chối; Disable hết ladder -> cho phép
    st.mc.set_program("H01", "H", "LD SB000004\nOUT MB000001\n")
    st.mc.compile(); st.mc.run()
    assert not mo.test_begin()
    for p in st.mc.programs:
        p["enabled"] = False
    assert mo.test_begin()
    mo.test_end()


def test_reset_system():
    st = Station(log=LOG.append)
    apply_set(st.mc, T.MCSET_BAI3_P1)
    st.mc.compile(); st.mc.run()
    st.yrc.jobs["XYZ"] = "NOP\nEND"
    st.yrc.pvar_set(5, [1, 2, 3, 0, 0, 0])
    st.setup("CONV")
    ticks(st, 1.0)
    st.yrc.mc.q = np.array([10, 20, 0, 0, 60, 0.0]); st.yrc.OT[1] = 1; st.yrc.raise_alarm("x")
    st.mc.motion.axes["B1"].mech = -100.0
    st.panel["sw"][3] = 1
    st.reset_system()
    ticks(st, 0.2)
    y = st.yrc
    assert np.allclose(y.q, 0) and not y.servo and not y.alarm and not any(y.OT) and not st.mc.running
    assert st.mc.motion.axes["B1"].mech == -30.0 and not st.mc.motion.axes["A1"].zrn_done
    assert [p.on for p in st.plant.pieces] == ["bang tai"] and not any(st.panel["sw"])
    assert "XYZ" in y.jobs and y.pvar_get(5) is not None and len(st.mc.motions) == 2 and st.mc.compiled
    assert st.mc.run()                                     # chạy lại được ngay


def _bai2_robot(st):
    y = st.yrc
    T.POINT_FUNCS["points_bai2"](y)
    y.jobs = dict(T.JOBS_BAI2)
    y.job_sel = "MAIN"
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])


def test_part2_full_system():
    st = Station(log=LOG.append)
    st.setup("none")
    _load(st, T.MCSET_BAI3_P2)
    mc, pl, y = st.mc, st.plant, st.yrc
    press(st, "btn", 2)                                   # servo ON
    st.panel["box"][0] = 1                                # DI_24: về zero C1, B1, A1
    assert until(st, lambda: st.mc_do[24] and st.mc_do[25] and st.mc_do[26], 60), \
        [(a.name, a.mech, a.mode, a.alarm) for a in mc.motion.axes.values()]
    st.panel["box"][0] = 0
    assert abs(pl.b_mm) < 1e-6 and abs(pl.c_mm) < 1e-6 and abs(pl.a_deg % 360) < 1e-6
    st.panel["box"][1] = 1                                # DI_25: chạy MPM002
    _bai2_robot(st)
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "AUTO"
    y.start("play")
    press(st, "btn", 0)                                   # START băng tải
    LOG.clear()
    pl.add_on_conveyor()
    assert until(st, lambda: any("-> khay" in m for m in LOG), 90), (LOG[-8:], y.alarm,
                                                                    [(a.name, a.mech, a.alarm) for a in mc.motion.axes.values()])
    pl.add_on_conveyor()
    LOG.clear()
    assert until(st, lambda: any("-> khay" in m for m in LOG), 90), LOG[-8:]
    assert not y.alarm and st.mc_do[19] == 0
    # DI_26: tạm dừng, tắt: chạy tiếp
    st.panel["box"][2] = 1
    ticks(st, 0.3)
    assert mc.regs.get(mc.sym.resolve("Run.Status.Pause")) == 1
    st.panel["box"][2] = 0
    ticks(st, 0.3)
    assert mc.regs.get(mc.sym.resolve("Run.Status.Pause")) == 0


def test_gantry_collision_alarm():
    st = Station(log=LOG.append)
    mo = st.mc.motion
    mo.test_move_mech("B1", 0.0)
    ticks(st, 3)
    st.plant.add_piece(L.GANTRY_X0, L.GANTRY_Y)          # vật nằm dưới nam châm MAG2
    mo.test_move_mech("C1", -70.0)                       # không giới hạn mềm: đâm xuống vật
    ticks(st, 6)
    ax = mo.axes["C1"]
    assert ax.alarm != 0 and ax.mech > -65.0, (ax.mech, ax.alarm)       # dừng khi chạm mặt vật
    st.plant.remove(lambda p: True)
    ax.alarm = 0
    mo.test_move_mech("B1", -100.0)
    ticks(st, 8)
    mo.test_move_mech("C1", -90.0)                       # quá hành trình cơ khí -> overtravel
    ticks(st, 8)
    assert ax.alarm != 0 and ax.mech >= L.C_MECH[0] - 1e-6, (ax.mech, ax.alarm)


def _guide_blocks(tid):
    it = next(i for lab in T.TASKS for i in lab["items"] if i["id"] == tid)
    out, cur = [], None
    for ln in it["guide"].split("\n"):
        if ln.strip().startswith("```"):
            if cur is None:
                cur = []
            else:
                out.append("\n".join(cur) + "\n")
                cur = None
        elif cur is not None:
            cur.append(ln)
    return out


def test_b3_12_guide_code_runs():
    """code dán từ hướng dẫn YC 1.2 Bài 3: mỗi lần chốt MB000301 thì mâm xoay đúng 90°."""
    mot, lad = _guide_blocks("b3.12")
    for src in ("guide", "sample"):
        st = Station(log=LOG.append)
        if src == "guide":
            st.mc.set_motion("MPM002", mot)
            st.mc.set_program("H01", "H", lad)
        else:
            apply_set(st.mc, T.MCSET_BAI3_YC12)
        _b3_12_turns(st)


def _b3_12_turns(st):
    assert st.mc.compile() == []
    st.mc.run()
    ticks(st, 0.5)
    a = st.mc.motion.axes["A1"]
    m0 = a.mech
    for k in (1, 2):
        st.yrc.OT[3] = 1
        ticks(st, 0.1)
        st.yrc.OT[3] = 0
        ticks(st, 4.0)
        assert abs(a.mech - m0 - 90.0 * k) < 0.01, a.mech - m0


def test_p1_mpm002_after_restart():
    """Trọn bộ phần 1: STOP, có yêu cầu xoay cũ, START lại -> về zero xong mới chạy MPM002, mâm dừng đúng zero."""
    st = Station(log=LOG.append)
    apply_set(st.mc, T.MCSET_BAI3_P1)
    assert st.mc.compile() == [] and st.mc.run()
    btn = st.panel["btn"]

    def press(i):
        btn[i] = 1
        ticks(st, 0.3)
        btn[i] = 0
        ticks(st, 0.2)
    from ylab.mc.regs import parse
    press(0)                                              # START khi servo tắt -> MPM001 alarm
    assert st.mc.motion.runners["Zero"].alarm
    press(2)
    press(3)                                              # Servo_ON, Robot_ON xoá lỗi
    press(0)
    ticks(st, 20)
    a = st.mc.motion.axes["A1"]
    assert a.zrn_done and st.mc.motion.runners["Rot"].running
    press(1)                                              # STOP
    st.mc.regs.set(parse("MB000301"), 1)
    press(0)
    ticks(st, 20)
    assert a.zrn_done and abs(a.pos()) < 0.01 and st.mc.motion.runners["Rot"].running
    st.mc.regs.set(parse("MB000301"), 1)
    ticks(st, 4)
    assert abs(a.pos() - 90.0) < 0.01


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
