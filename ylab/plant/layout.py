"""Bố trí phòng thí nghiệm (mm, hệ đế robot; mặt bàn z = 0). Sửa ở đây cho khớp phòng lab thật.

Palette (Hình 12 Bài 1): hàng ô A1 A2 A3 (chữ nhật đứng), ô B (chữ nhật ngang), ô C (hình vuông xoay 45 độ),
đặt trước robot, song song mặt bàn. Vật là tấm thép vuông (dán hình), nam châm hút được.
Băng tải (Bài 2) bên trái robot (+Y), vật chạy theo +X tới chặn cuối, có cảm biến cuối băng (DI_11).
Mâm xoay - trục A (Bài 2, 3) bên phải robot (-Y), 4 ổ đặt vật. Robot thả vật ở ổ hướng về robot;
mâm quay 90 độ đưa vật tới dưới hệ thanh trượt. Thanh trượt: trục B ngang (dọc -X), trục C đứng, nam châm MAG2,
đem vật sang khay ra.
"""
import math

# ---- vật
PIECE = 40.0              # cạnh tấm vuông
PIECE_H = 10.0            # dày (xếp chồng mỗi tầng 10 mm)

# ---- palette
PAL_CX, PAL_CY = 250.0, -5.0
PAL_SX, PAL_SY, PAL_H = 135.0, 350.0, 8.0
PAL_TOP = PAL_H
# ô: tên -> (x, y, góc xoay độ, rộng theo X, dài theo Y)
CELLS = {
    "A1": (225.0, 135.0, 0.0, 70.0, 50.0),
    "A2": (225.0, 80.0, 0.0, 70.0, 50.0),
    "A3": (225.0, 25.0, 0.0, 70.0, 50.0),
    "B": (265.0, -60.0, 0.0, 50.0, 70.0),
    "C": (265.0, -135.0, 45.0, 52.0, 52.0),
}

# ---- băng tải
CONV_Y = 235.0
CONV_X0, CONV_X1 = -330.0, 190.0           # đầu vào ... chặn cuối
CONV_W = 70.0
CONV_TOP = 60.0
CONV_SPEED = 60.0                          # mm/s khi biến tần chạy
CONV_SENSOR_X = CONV_X1 - 3.0             # cảm biến quang sát chặn cuối: vật tới cuối băng mới che
CONV_PICK = (CONV_X1 - PIECE / 2 - 2, CONV_Y)

# ---- mâm xoay (trục A)
ROT_C = (195.0, -255.0)
ROT_R = 95.0
ROT_TOP = 55.0
NEST_R = 58.0
NEST_ANG0 = 90.0           # ổ k ở góc NEST_ANG0 + 90k + A (độ, quanh Z)
ROBOT_NEST_ANG = 90.0      # ổ hướng về robot (+Y)
GANTRY_NEST_ANG = 180.0    # ổ dưới thanh trượt (-X) = sau khi mâm quay +90 độ

# ---- hệ thanh trượt (trục B ngang dọc X, trục C đứng)
GANTRY_Y = ROT_C[1]
GANTRY_X0 = ROT_C[0] + NEST_R * math.cos(math.radians(GANTRY_NEST_ANG))    # B = 0 (cơ khí): trên ổ mâm
GANTRY_Z0 = ROT_TOP + PIECE_H + 62.0       # mặt nam châm MAG2 khi C = 0
B_MECH = (-292.0, 10.0)                    # hành trình cơ khí trục B (mm)
C_MECH = (-72.0, 10.0)
B_POT, B_NOT, B_HOME = 5.0, -287.0, 0.0    # vị trí cảm biến (mm, theo toạ độ cơ khí)
C_POT, C_NOT, C_HOME = 5.0, -67.0, 0.0
HOME_A_ANG = 0.0                           # cảm biến zero mâm xoay (góc cơ khí)

# ---- khay ra
TRAY_C = (GANTRY_X0 - 265.0, GANTRY_Y)
TRAY_SX, TRAY_SY, TRAY_TOP = 90.0, 90.0, 20.0
TRAY_LIFE = 2.0                            # vật nằm trên khay 2 s thì trượt xuống thùng (biến mất)


def nest_xy(k, a_deg):
    ang = math.radians(NEST_ANG0 + 90.0 * k + a_deg)
    return ROT_C[0] + NEST_R * math.cos(ang), ROT_C[1] + NEST_R * math.sin(ang)
