"""Kiểm thử thiết bị: nam châm hút / thả, xếp chồng, va chạm, băng tải, mâm xoay, chạy trọn Bài 1 YC 2.1."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from ylab.station import Station                   # noqa: E402
from ylab.plant import layout as L                  # noqa: E402

LOG = []


def run(st, sec):
    for _ in range(int(round(sec / 0.02))):
        st.tick()


def teach_bai1(st, cells_place):
    """dạy điểm như Hình 13: P000 home, mỗi ô 1 điểm trên cao 50 mm + điểm tiếp xúc (thêm tầng thì +PIECE_H)."""
    y = st.yrc
    y.pvar_set(0, [185.0, 0.0, 228.0, 180.0, 0.0, 0.0], [0, 0, 0, 0, 90, 0])
    top1 = L.PAL_TOP + L.PIECE_H
    n = 1
    pts = {}
    for c in ("A1", "A2", "A3"):
        x, yy, ang, _, _ = L.CELLS[c]
        y.pvar_set(n, [x, yy, top1 + 50, 180, 0, ang])
        y.pvar_set(n + 1, [x, yy, top1, 180, 0, ang])
        pts[c] = (n, n + 1)
        n += 2
    for c in cells_place:
        x, yy, ang, _, _ = L.CELLS[c]
        y.pvar_set(n, [x, yy, top1 + 3 * L.PIECE_H + 50, 180, 0, ang])
        for k in range(3):
            y.pvar_set(n + 1 + k, [x, yy, top1 + k * L.PIECE_H, 180, 0, ang])
        pts[c] = (n, n + 1, n + 2, n + 3)
        n += 4
    return pts


def pick_job(up, down):
    return f"NOP\nMOVJ P000 VJ=30.00\nMOVJ P{up:03d} VJ=30.00\nMOVL P{down:03d} V=80.0\nDOUT OT#(1) ON\nTIMER T=0.200\nMOVL P{up:03d} V=80.0\nEND"


def place_job(up, down):
    return f"NOP\nMOVJ P000 VJ=30.00\nMOVJ P{up:03d} VJ=30.00\nMOVL P{down:03d} V=80.0\nDOUT #OT(1) OFF\nTIMER T=0.200\nMOVL P{up:03d} V=80.0\nEND"


def play(st, sec):
    y = st.yrc
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.cycle = "1CYCLE"
    y.start("play")
    for _ in range(int(sec / 0.02)):
        st.tick()
        if y.state == "STOP":
            break
    assert y.state == "STOP", (y.state, y.alarm, y.cursor)


def test_bai1_yc21_a1_to_b_a2_to_c():
    st = Station(log=LOG.append)
    st.setup("A1A2")
    p = teach_bai1(st, ("B", "C"))
    y = st.yrc
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y.jobs = {"PICK-A1": pick_job(*p["A1"]), "PICK-A2": pick_job(*p["A2"]),
              "PLACE-B": place_job(p["B"][0], p["B"][1]), "PLACE-C": place_job(p["C"][0], p["C"][1]),
              "MAIN": "NOP\nCALL JOB: PICK-A1\nCALL JOB: PLACE-B\nCALL JOB:PICK-A2\nCALL JOB:PLACE-C\nMOVJ P000 VJ=30.00\nEND"}
    y.job_sel = "MAIN"
    play(st, 60)
    pl = st.plant
    assert pl.count_on("B") == 1 and pl.count_on("C") == 1 and pl.count_on("A1") == 0, \
        [(q.x, q.y, q.z, q.on) for q in pl.pieces]
    pc = [q for q in pl.pieces if abs(q.x - L.CELLS["C"][0]) < 5 and abs(q.y - L.CELLS["C"][1]) < 5][0]
    assert abs(((pc.yaw - 45) + 45) % 90 - 45) < 1.0        # vật ở C xoay 45 độ cho khớp ô


def test_stack_three_in_b():
    st = Station(log=LOG.append)
    st.setup("A1A2A3")
    p = teach_bai1(st, ("B",))
    y = st.yrc
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    jobs = {}
    main = ["NOP"]
    for k, c in enumerate(("A1", "A2", "A3")):
        jobs[f"PICK-{c}"] = pick_job(*p[c])
        jobs[f"PLACE-B{k}"] = place_job(p["B"][0], p["B"][1 + k])
        main += [f"CALL JOB:PICK-{c}", f"CALL JOB:PLACE-B{k}"]
    jobs["MAIN"] = "\n".join(main + ["END"])
    y.jobs, y.job_sel = jobs, "MAIN"
    play(st, 90)
    pl = st.plant
    assert pl.count_on("B") == 3
    zs = sorted(q.z for q in pl.pieces)
    assert np.allclose(zs, [L.PAL_TOP + k * L.PIECE_H for k in range(3)])


def test_collision_stops_jog():
    st = Station(log=LOG.append)
    y = st.yrc
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y.servo_on_ready()
    y.set_enable(True)
    y.coord, y.speed = "CARTESIAN", "HIGH"
    st.plant.add_piece(185, 0, 0)
    y.jog(2, -1)
    run(st, 3)
    z = y.pose()[2]
    top = st.plant.pieces[0].top
    assert top - 3.0 < z < top + 1.0, (z, top)        # dừng ngay trên mặt vật, không xuyên qua
    y.jog(2, 1)
    run(st, 0.5)
    y.jog(0, 0)
    assert y.pose()[2] > z + 5                         # jog ngược ra được


def test_collision_alarm_in_job():
    st = Station(log=LOG.append)
    y = st.yrc
    y.pvar_set(1, [185.0, 0, -5.0, 180, 0, 0])         # điểm dạy dưới mặt bàn
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y.jobs = {"MAIN": "NOP\nMOVL P001 V=100.0\nEND"}
    y.set_mode("PLAY")
    y.servo_on_ready()
    y.start("play")
    run(st, 4)
    assert "VA CHAM" in y.alarm and not y.servo


def test_self_collision_wrist():
    st = Station(log=LOG.append)
    st.setup("none")
    y = st.yrc
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y.servo_on_ready()
    y.set_enable(True)
    y.coord, y.speed = "JOINT", "HIGH"
    y.jog(4, 1)                                        # B+ gập cổ tay về phía cánh tay trên
    run(st, 3)
    b = y.mc.q[4]
    assert 115 < b < 140, b                            # dừng trước khi nam châm chạm cánh tay
    y.jog(4, -1)
    run(st, 0.5)
    y.jog(0, 0)
    assert y.mc.q[4] < b - 5                           # gập ngược ra được
    # trong JOB: báo alarm, không xuyên qua
    st2 = Station(log=LOG.append)
    st2.setup("none")
    y2 = st2.yrc
    qt = [0, 0, 0, 0, 200, 0.0]
    y2.mc.q = np.array(qt)
    y2.pvar_set(1, y2.pose(), q=qt)
    y2.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y2.jobs = {"MAIN": "NOP\nMOVJ P001 VJ=50.00\nEND"}
    y2.set_mode("PLAY")
    y2.servo_on_ready()
    y2.start("play")
    run(st2, 4)
    assert "VA CHAM" in y2.alarm and not y2.servo, y2.alarm
    assert y2.mc.q[4] < 140, y2.mc.q[4]


def _grab_a1(st):
    """đưa nam châm xuống mặt vật ở A1, bật OT#1, nhấc lên 40 mm; trả về vật."""
    from ylab.core import kinematics as K
    from ylab.core.mathx import pose_to_T
    y, pl = st.yrc, st.plant
    p = [q for q in pl.pieces if abs(q.x - L.CELLS["A1"][0]) < 5 and abs(q.y - L.CELLS["A1"][1]) < 5][0]
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    y.mc.q = K.tcp_ik(pose_to_T([p.x, p.y, p.top, 180, 0, 0]), y.tool, y.mc.q)
    y.OT[1] = 1
    run(st, 0.1)
    assert p.holder == "robot"
    y.mc.q = K.tcp_ik(pose_to_T([p.x, p.y, p.top + 40, 180, 0, 0]), y.tool, y.mc.q)
    run(st, 0.1)
    return p


def test_held_piece_collides():
    st = Station(log=LOG.append)
    st.setup("A1A2")
    y = st.yrc
    p = _grab_a1(st)
    bx, by = L.CELLS["B"][0], L.CELLS["B"][1]
    from ylab.core import kinematics as K
    from ylab.core.mathx import pose_to_T
    y.mc.q = K.tcp_ik(pose_to_T([bx, by, 60, 180, 0, 0]), y.tool, y.mc.q)
    run(st, 0.1)
    y.servo_on_ready()
    y.set_enable(True)
    y.coord, y.speed = "CARTESIAN", "MED"
    y.jog(2, -1)                                       # jog Z- đang giữ vật xuống ô B
    run(st, 3)
    y.jog(0, 0)
    run(st, 0.1)
    assert p.holder == "robot"
    assert L.PAL_TOP - 3.0 < p.z < L.PAL_TOP + 1.5, (p.z, L.PAL_TOP)   # vật dừng trên mặt palette
    z = y.pose()[2]
    y.jog(2, 1)
    run(st, 0.5)
    y.jog(0, 0)
    assert y.pose()[2] > z + 5                         # jog lên lại được
    # vật đang giữ chạm vật khác (A2) -> dừng
    a2 = [q for q in st.plant.pieces if q is not p][0]
    y.mc.q = K.tcp_ik(pose_to_T([a2.x, a2.y, a2.top + 40, 180, 0, 0]), y.tool, y.mc.q)
    run(st, 0.1)
    y.jog(2, -1)
    run(st, 3)
    y.jog(0, 0)
    assert a2.top - 3.0 < p.z < a2.top + 1.5, (p.z, a2.top)
    # trong JOB: MOVL đưa vật xuống dưới mặt palette -> alarm va chạm
    st2 = Station(log=LOG.append)
    st2.setup("A1A2")
    y2 = st2.yrc
    p2 = _grab_a1(st2)
    y2.pvar_set(1, [bx, by, L.PAL_TOP - 10, 180, 0, 0])
    y2.jobs = {"MAIN": "NOP\nMOVL P001 V=100.0\nEND"}
    y2.set_mode("PLAY")
    y2.servo_on_ready()
    y2.start("play")
    run(st2, 6)
    assert "VA CHAM" in y2.alarm and not y2.servo, y2.alarm
    assert p2.z > L.PAL_TOP - 3.0, p2.z


def test_surface_under():
    st = Station(log=LOG.append)
    st.setup("A1A2")
    c = st.coll
    bx, by = L.CELLS["B"][:2]
    assert c.surface_under(bx, by, 100) == (L.PAL_TOP, "palette")
    a2 = [p for p in st.plant.pieces if abs(p.y - L.CELLS["A2"][1]) < 5][0]
    z, nm = c.surface_under(a2.x, a2.y, 100)
    assert abs(z - a2.top) < 1e-6 and nm.startswith("vat"), (z, nm)
    assert c.surface_under(a2.x, a2.y, a2.top - 5)[0] == L.PAL_TOP      # điểm thấp hơn mặt vật: lấy mặt dưới nữa
    assert c.surface_under(100, -300, 100) == (0.0, "mat ban")
    assert c.surface_under(0, L.CONV_Y, 200)[0] == L.CONV_TOP


def test_magnet_holds_one_piece():
    from ylab.core import kinematics as K
    from ylab.core.mathx import pose_to_T
    st = Station(log=LOG.append)
    st.setup("A1A2A3")
    y, pl = st.yrc, st.plant
    y.mc.q = np.array([0, 0, 0, 0, 90, 0.0])
    a3 = [p for p in pl.pieces if abs(p.y - L.CELLS["A3"][1]) < 5][0]

    def go(cell, z):
        x, yy = L.CELLS[cell][:2]
        y.mc.q = K.tcp_ik(pose_to_T([x, yy, z, 180, 0, 0]), y.tool, y.mc.q)
        run(st, 0.06)

    def move(src, dst, z_pick, z_place):
        go(src, 60)
        y.OT[1] = 1
        go(src, z_pick)
        assert len(pl.holding("robot")) == 1
        go(src, 60)
        go(dst, 60)
        go(dst, z_place)
        y.OT[1] = 0
        run(st, 0.06)
        go(dst, 60)

    top = L.PAL_TOP + L.PIECE_H
    move("A1", "A2", top, top + L.PIECE_H + 0.5)          # chồng 2 vật ở A2
    move("A3", "A2", top, top + 2 * L.PIECE_H + 0.5)      # chồng 3 vật ở A2
    y.OT[1] = 1
    go("A2", top + 2 * L.PIECE_H)                         # hạ nam châm lên chồng 3 vật
    go("A2", 90)
    held = pl.holding("robot")
    assert len(held) == 1 and held[0] is a3, [p.id for p in held]   # chỉ vật trên cùng
    assert pl.count_on("A2") == 2
    go("A1", 30)                                           # đang giữ 1 vật, quẹt qua chỗ khác: không hút thêm
    assert len(pl.holding("robot")) == 1


def test_conveyor_and_turntable():
    st = Station(log=LOG.append)
    pl = st.plant
    pl.add_on_conveyor()
    st.dev.conv = True
    run(st, 12)
    assert pl.sensors()["conv"]
    p = pl.pieces[0]
    assert abs(p.x - (L.CONV_X1 - L.PIECE / 2)) < 1e-6
    # đặt vật lên ổ mâm hướng về robot, quay 90 độ -> tới dưới thanh trượt (Test Run khi MP3300 STOP)
    mo = st.mc.motion
    assert mo.test_move_mech("A1", 0.0) and mo.test_move_mech("B1", 0.0) and mo.test_move_mech("C1", 0.0)
    run(st, 4)
    x, yy = L.nest_xy(0, pl.a_deg)
    q = pl.add_piece(x, yy)
    mo.test_move_mech("A1", 90.0)
    run(st, 3)
    gx = L.GANTRY_X0
    assert abs(q.x - gx) < 1e-6 and abs(q.y - L.GANTRY_Y) < 1e-6, (q.x, q.y, pl.a_deg)
    # thanh trượt hạ xuống, hút, nâng, đưa ra khay, thả
    mo.test_move_mech("C1", q.top - L.GANTRY_Z0)
    run(st, 3)
    st.dev.mag2 = True
    run(st, 0.1)
    assert pl.holding("gantry")
    mo.test_move_mech("C1", 0.0)
    run(st, 3)
    mo.test_move_mech("B1", L.TRAY_C[0] - L.GANTRY_X0)
    run(st, 6)
    st.dev.mag2 = False
    run(st, 0.1)
    assert pl.count_on("khay") == 1
    run(st, 3)
    assert pl.count_on("khay") == 0                    # trượt xuống thùng


def test_panel_wiring():
    st = Station(log=LOG.append)
    st.panel["sw"][4] = 1
    st.yrc.OT[6] = 1
    st.tick()
    assert st.yrc.IN[5] == 1 and st.panel_lamps()[5] == 1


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
