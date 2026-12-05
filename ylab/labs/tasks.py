"""Nhiệm vụ của 4 bài thí nghiệm (theo tài liệu TN Kỹ thuật Robot, ĐHBK TP.HCM, 01/2021).

Mỗi nhiệm vụ: id, tiêu đề, đề (trích tài liệu), hướng dẫn làm trên YaskawaLabSim, code mẫu.
Code mẫu kiểu 'inform' (dict JOB -> nội dung) nạp thẳng vào robot ảo; 'points' là hàm dạy sẵn điểm mẫu.
Kiểu 'ladder' / 'motion' dùng cho machine controller MP3300 (chạy được từ giai đoạn 3);
kiểu 'cpp' là đoạn mã Qt C++ cho Bài 4.
"""
from ..plant import layout as L

TOP1 = L.PAL_TOP + L.PIECE_H          # mặt trên 1 vật nằm trên palette
H = L.PIECE_H
DOWN = (180.0, 0.0)                   # Rx, Ry: dụng cụ chúc xuống


# =================================================================== điểm mẫu
def _p(y, n, x, yy, z, rz=0.0):
    y.pvar_set(n, [x, yy, z, DOWN[0], DOWN[1], rz])


def points_bai1(y):
    """Hình 13: P000 home (dụng cụ chúc xuống), P001/P002 A1, P003/P004 A2, P005/P006 A3,
    P007 trên B, P008 P009 P010 = tầng 1 2 3 ở B, P011 trên C, P012 P013 P014 = tầng 1 2 3 ở C."""
    y.pvar_set(0, [185.0, 0.0, 228.0, 180.0, 0.0, 0.0], [0, 0, 0, 0, 90, 0])
    n = 1
    for c in ("A1", "A2", "A3"):
        x, yy, ang, _, _ = L.CELLS[c]
        _p(y, n, x, yy, TOP1 + 50, ang)
        _p(y, n + 1, x, yy, TOP1, ang)
        n += 2
    for c in ("B", "C"):
        x, yy, ang, _, _ = L.CELLS[c]
        _p(y, n, x, yy, TOP1 + 2 * H + 50, ang)
        for k in range(3):
            _p(y, n + 1 + k, x, yy, TOP1 + k * H, ang)
        n += 4


def points_bai2(y):
    """P000 home, P001 trên điểm gắp ở băng tải, P002 điểm gắp, P003 điểm trung gian cao,
    P004 trên ổ mâm xoay hướng về robot, P005 điểm thả trên mâm."""
    y.pvar_set(0, [185.0, 0.0, 228.0, 180.0, 0.0, 0.0], [0, 0, 0, 0, 90, 0])
    cx, cy = L.CONV_PICK
    _p(y, 1, cx, cy, L.CONV_TOP + H + 50, 0)
    _p(y, 2, cx, cy, L.CONV_TOP + H, 0)
    _p(y, 3, 200.0, 0.0, 200.0, 0)
    nx, ny = L.nest_xy(0, 0)
    _p(y, 4, nx, ny, L.ROT_TOP + H + 50, 0)
    _p(y, 5, nx, ny, L.ROT_TOP + H + 1, 0)


# =================================================================== code mẫu INFORM
def _pick(up, down):
    return (f"NOP\nMOVJ P000 VJ=20.00\nMOVJ P{up:03d} VJ=20.00\nMOVL P{down:03d} V=50.0 PL=0\nDOUT OT#(1) ON\n"
            f"TIMER T=0.300\nMOVL P{up:03d} V=50.0\nEND")


def _place(up, down):
    return (f"NOP\nMOVJ P000 VJ=20.00\nMOVJ P{up:03d} VJ=20.00\nMOVL P{down:03d} V=50.0 PL=0\nDOUT OT#(1) OFF\n"
            f"TIMER T=0.300\nMOVL P{up:03d} V=50.0\nEND")


def _place_stack(up, lv, counter):
    """thả chồng: tầng chọn theo biến đếm Bxxx (0, 1, 2)."""
    c = f"B{counter:03d}"
    return "\n".join(["NOP", "MOVJ P000 VJ=20.00", f"MOVJ P{up:03d} VJ=20.00",
                      f"IF ({c}=0) THEN", f"MOVL P{lv[0]:03d} V=50.0 PL=0",
                      f"ELSEIF ({c}=1) THEN", f"MOVL P{lv[1]:03d} V=50.0 PL=0",
                      "ELSE", f"MOVL P{lv[2]:03d} V=50.0 PL=0", "ENDIF",
                      "DOUT OT#(1) OFF", "TIMER T=0.300", f"MOVL P{up:03d} V=50.0", f"INC {c}", "END"])


JOBS_BAI1_A = {
    "PICK-A1": _pick(1, 2), "PICK-A2": _pick(3, 4),
    "PLACE-B": _place(7, 8), "PLACE-C": _place(11, 12),
    "MAIN": "NOP\nCALL JOB:PICK-A1\nCALL JOB:PLACE-B\nCALL JOB:PICK-A2\nCALL JOB:PLACE-C\nMOVJ P000 VJ=20.00\nEND",
}
JOBS_BAI1_B = {
    "PICK-A1": _pick(1, 2), "PICK-A2": _pick(3, 4), "PICK-A3": _pick(5, 6),
    "PLACE-B": _place_stack(7, (8, 9, 10), 0),
    "MAIN": "NOP\nSET B000 0\nCALL JOB:PICK-A1\nCALL JOB:PLACE-B\nCALL JOB:PICK-A2\nCALL JOB:PLACE-B\n"
            "CALL JOB:PICK-A3\nCALL JOB:PLACE-B\nMOVJ P000 VJ=20.00\nEND",
}
JOBS_BAI1_22A = {
    "PICK-A1": _pick(1, 2), "PICK-A2": _pick(3, 4), "PICK-A3": _pick(5, 6),
    "PLACE-B": _place_stack(7, (8, 9, 10), 0),
    "MAIN": "\n".join([
        "NOP", "'I4 I5 I6 (IN#5 6 7) chon vat o A1 A2 A3, tha chong o B, xung 1 s ra Q4 (OT#5)",
        "SET B000 0", "SET B011 0", "SET B012 0", "SET B013 0", "MOVJ P000 VJ=20.00",
        "*CHO", "JUMP *XONG IF B000>=3",
        "IF (IN#(5)=ON AND B011=0) THEN", "CALL JOB:PICK-A1", "SET B011 1",
        "ELSEIF (IN#(6)=ON AND B012=0) THEN", "CALL JOB:PICK-A2", "SET B012 1",
        "ELSEIF (IN#(7)=ON AND B013=0) THEN", "CALL JOB:PICK-A3", "SET B013 1",
        "ELSE", "JUMP *CHO", "ENDIF",
        "CALL JOB:PLACE-B", "PULSE OT#(5) T=1.000", "JUMP *CHO",
        "*XONG", "MOVJ P000 VJ=20.00", "END"]),
}
JOBS_BAI1_22B = {
    "PICK-A1": _pick(1, 2), "PICK-A2": _pick(3, 4), "PICK-A3": _pick(5, 6),
    "PLACE-B": _place_stack(7, (8, 9, 10), 0), "PLACE-C": _place_stack(11, (12, 13, 14), 1),
    "MAIN": "\n".join([
        "NOP", "'I7 (IN#8) OFF -> tha vao B + xung Q4 (OT#5); ON -> tha vao C + xung Q5 (OT#6)",
        "SET B000 0", "SET B001 0", "SET B011 0", "SET B012 0", "SET B013 0", "MOVJ P000 VJ=20.00",
        "*CHO", "SET B020 B011", "ADD B020 B012", "ADD B020 B013", "JUMP *XONG IF B020>=3",
        "IF (IN#(5)=ON AND B011=0) THEN", "CALL JOB:PICK-A1", "SET B011 1",
        "ELSEIF (IN#(6)=ON AND B012=0) THEN", "CALL JOB:PICK-A2", "SET B012 1",
        "ELSEIF (IN#(7)=ON AND B013=0) THEN", "CALL JOB:PICK-A3", "SET B013 1",
        "ELSE", "JUMP *CHO", "ENDIF",
        "IF (IN#(8)=ON) THEN", "CALL JOB:PLACE-C", "PULSE OT#(6) T=1.000",
        "ELSE", "CALL JOB:PLACE-B", "PULSE OT#(5) T=1.000", "ENDIF",
        "JUMP *CHO", "*XONG", "MOVJ P000 VJ=20.00", "END"]),
}
JOBS_BAI2 = {
    "MAIN": "\n".join([
        "NOP", "*L1", "MOVJ P000 VJ=20.00", "'1. cho: IN#1 ON (co vat o bang tai) va IN#2 OFF (mam ranh)",
        "WAIT IN#(1)=ON AND IN#(2)=OFF",
        "MOVJ P001 VJ=20.00", "MOVL P002 V=50.0 PL=0", "DOUT OT#(1) ON", "TIMER T=0.300", "MOVL P001 V=50.0",
        "MOVJ P003 VJ=20.00", "MOVJ P004 VJ=20.00", "MOVL P005 V=50.0 PL=0", "DOUT OT#(1) OFF", "TIMER T=0.300",
        "MOVL P004 V=50.0", "MOVJ P003 VJ=20.00", "'bao MC xoay mam: xung 100 ms ra OT#3 (DI_12)",
        "PULSE OT#(3) T=0.100", "JUMP *L1", "END"]),
}

# =================================================================== code mẫu MP3300 (Ladder dạng lệnh, Motion MPE720)
LADDER_BAI2_YC11 = """// Bai 2 - YC 1.1: bang tai + bao robot
// START (DI_00) / STOP (DI_01): chot trang thai chay MB000100
LD DI_00
OR MB000100
ANDN DI_01
OUT MB000100
// bang tai chay khi he chay va khong co vat chan cam bien
LD MB000100
ANDN DI_11
OUT DO_00
// co vat o cuoi bang (khi he chay) -> bao robot IN#1
LD MB000100
AND DI_11
OUT DO_01
// robot bao da tha vat (canh len DI_12) -> mam ban: DO_02 (IN#2) va den Q0 I/O Box (DO_24)
LDP DI_12
SET DO_02
SET DO_24
// nguoi dung lay vat va bat I0 I/O Box (DI_24) -> tat
LD DI_24
RST DO_02
RST DO_24
"""

VARS_BAI2_YC21 = """// Bien cho YC 2.1 (tab Bien cua MP3300)
Hdr     : HSE_HEADER AT MW00300   // struct header 32 byte = 16 word (MW00300..MW00315)
DuLieu  : L AT ML00316            // 4 byte du lieu ngay sau header: byte 32 = word +16
Snd     : MSG_SNDE                // Execute Abort Busy Complete Error
SndPar  : MSG_PARAM               // ST_NO, SENDER_DATA_ADR_HIGH/LOW, SENDER_DATA_TYPE, DATA_SIZE
ServoOn : B AT MB000200           // trang thai servo robot mong muon
NutRb   : B AT MB000201           // xung khi nhan Robot_ON
"""

LADDER_BAI2_YC21 = """// Bai 2 - YC 2.1: Robot_ON (DI_03) bat / tat servo robot, DI_31 START JOB qua Ethernet (MSG-SNDE)
// Khung 36 byte = 18 word: header Hdr (MW00300..00315) + du lieu DuLieu (ML00316)
// Header co dinh va tham so MSG-SNDE, gan moi lan quet
LD SB000004
CALC Hdr.Identifier = H43524559
CALC Hdr.HeaderSize = H0020
CALC Hdr.DataSize = 4
CALC Hdr.Reserve1_Division = H0103
CALC Hdr.Ack_RequestID = 0
CALC Hdr.BlockNo = 0
CALC Hdr.Reserve2 = H3939393939393939
CALC Hdr.Padding = 0
CALC SndPar.ST_NO = 1
CALC SndPar.SENDER_DATA_ADR_HIGH = 0
CALC SndPar.SENDER_DATA_ADR_LOW = 300
CALC SndPar.SENDER_DATA_TYPE = 0
CALC SndPar.DATA_SIZE = 18
// a) Robot_ON: moi lan nhan thi dao trang thai ServoOn
LDP DI_03
OUT NutRb
LD NutRb
ANDN ServoOn
LDN NutRb
AND ServoOn
ORB
OUT ServoOn
// ServoOn len 1: lenh 0x83 (servo), instance 2, attribute 1, service 0x10, du lieu 1 = ON
LDP ServoOn
CALC Hdr.Command = H0083
CALC Hdr.Instance = 2
CALC Hdr.Attribute_Service = H1001
CALC DuLieu = 1
SET Snd.Execute
// ServoOn ve 0: cung lenh, du lieu 2 = OFF
LDF ServoOn
CALC Hdr.Command = H0083
CALC Hdr.Instance = 2
CALC Hdr.Attribute_Service = H1001
CALC DuLieu = 2
SET Snd.Execute
// b) Bat switch DI_31: START JOB (0x86, instance 1, attribute 1, service 0x10, du lieu 1)
LDP DI_31
CALC Hdr.Command = H0086
CALC Hdr.Instance = 1
CALC Hdr.Attribute_Service = H1001
CALC DuLieu = 1
SET Snd.Execute
// Gui khung: Dev-Type 16 (218IFD), Pro-Type 2 (khong giao thuc), Cir-No 1, Ch-No 1
LD SB000004
MSG-SNDE Snd DEV=16 PRO=2 CIR=1 CH=1 PARAM=SndPar
// Gui xong hoac loi thi tra Execute ve 0
LD Snd.Complete
OR Snd.Error
RST Snd.Execute
"""

MOTION_BAI3_MPM001_A = """// Bai 3 - YC 1.1: MPM001 ve zero mam xoay (kieu 19: chi dung Input Signal = DI_10)
// Thong so A1 (Module Configuration -> SVC): Creep Speed 50 deg/s, Speed Reference 50 deg/s,
// Travel Distance 360 deg. Ladder phai co 2 dong: LD DI_10 roi OUT A1.ZeroPointReturn.InputSignal
VAR;
END_VAR;
ABS;
ZRN [A1]0;
END;
"""

MOTION_BAI3_MPM002_A = """// Bai 3 - YC 1.2: MPM002 moi lan robot bao (DI_12) thi mam xoay 90 do
VAR;
  YeuCau : MB000301;      // ladder chot canh len DI_12 vao bit nay
END_VAR;
WHILE SB000004 == 1;      // SB000004 luon ON: lap mai
  IOW YeuCau == 1;        // cho robot bao
  YeuCau = 0;
  INC;
  MOV [A1]900;            // 900 x 0.1 do = 90 do
WEND;
END;
"""

LADDER_BAI3_YC13 = """// Bai 3 - YC 1.3 (ladder H01). Goi MPM001 (Zero) va MPM002 (Rot) bang MSEE
// a) Servo_ON (DI_02): lan 1 bat ca 3 servo, lan 2 tat; den DO_16 17 18
LDP DI_02
OUT MB000101
LD MB000101
ANDN MB000100
LDN MB000101
AND MB000100
ORB
OUT MB000100
LD MB000100
OUT A1.ServoOn
OUT B1.ServoOn
OUT C1.ServoOn
LD A1.Running
OUT DO_16
LD B1.Running
OUT DO_17
LD C1.Running
OUT DO_18
// tin hieu zero mam xoay
LD DI_10
OUT A1.ZeroPointReturn.InputSignal
// b) bang tai nhu Bai 2: START / STOP chot MB000110
LD DI_00
OR MB000110
ANDN DI_01
OUT MB000110
LD MB000110
ANDN DI_11
OUT DO_00
LD MB000110
AND DI_11
OUT DO_01
// chot canh len DI_12 (robot bao da tha vat) cho MPM002
LDP DI_12
SET MB000301
// c) START: ve zero mam (MPM001), xoa yeu cau xoay cu; STOP: dung chuong trinh motion
LDP DI_00
OUT Zero.Control.Run
RST MB000301
// MPM002 chi chay khi bang tai dang chay VA mam da ve zero xong
// (ANDN DI_00: luc dang giu START thi chua chay, tranh xoay mam trong luc ve zero lai)
LD MB000110
AND A1.ZeroPointReturnCompleted
ANDN DI_00
OUT Rot.Control.Run
LD DI_01
OUT Rot.Control.Stop
OUT Zero.Control.Stop
// loi CPU / servo / motion -> DO_19 nhap nhay 1 Hz
LD CPU.Status.Alarm
OR CPU.Status.Error
OR Rot.Status.Alarm
OR Rot.Status.SystemPause
OR Zero.Status.Alarm
OR [A1.Alarm <> 0]
OR [A1.Warning <> 0]
OUT MB000400
LD MB000400
ANDN T1
TON T0 500
LD T0
TON T1 500
LD MB000400
ANDN T0
OUT DO_19
// Robot_ON (DI_03): reset alarm / warning
LD DI_03
OUT Rot.Control.AlarmReset
OUT Zero.Control.AlarmReset
OUT A1.AlarmClear
// goi chuong trinh motion
LD SB000004
MSEE MPM001 Zero
MSEE MPM002 Rot
"""

MOTION_BAI3_MPM001_B = """// Bai 3 - YC 2.2: MPM001 ve zero C1 TRUOC (truc dung), roi B1, roi mam xoay A1 (kieu 19)
// B1, C1: Creep 20 mm/s, Speed Reference 20 mm/s, Travel Distance 0
VAR;
END_VAR;
ABS;
ZRN [C1]0;
ZRN [B1]0;
ZRN [A1]0;
END;
"""

MOTION_BAI3_MPM002_B = """// Bai 3 - YC 2.3a: MPM002 phoi hop mam xoay + thanh truot dua vat ra khay
// Toa do (0.1 mm) GL00100.. tim bang Test Run (YC 2.4), gan o day (YC 2.4 buoc 6)
VAR;
  YeuCau : MB000301;      // ladder chot canh len DI_12
  Mag2   : DO_05;         // nam cham truc C
END_VAR;
GL00100 = 0;              // C1 o tren cao (an toan)
GL00102 = -580;           // C1 xuong hut vat tren mam
GL00104 = -400;           // C1 xuong tren khay
GL00200 = 0;              // B1 tren o mam
GL00202 = -2650;          // B1 tren khay
ABS;
MOV [C1]GL00100;          // 1) C1 len cao truoc
MOV [B1]GL00200;          //    roi B1 toi tren mam
WHILE SB000004 == 1;
  IOW YeuCau == 1;        // 2) cho robot bao (DI_12)
  YeuCau = 0;
  INC;
  MOV [A1]900;            // 3) mam xoay 90 do
  ABS;
  MOV [C1]GL00102;        // 4) C1 xuong, bat nam cham, len
  Mag2 = 1;
  TIM1MS T300;
  MOV [C1]GL00100;
  MOV [B1]GL00202;        // 5) B1 sang khay
  MOV [C1]GL00104;        // 6) C1 xuong, tat nam cham, len
  Mag2 = 0;
  TIM1MS T300;
  MOV [C1]GL00100;
  MOV [B1]GL00200;        // 7) B1 ve tren mam
WEND;                     // 8) quay lai buoc 2
END;
"""

LADDER_BAI3_YC23 = """// Bai 3 - YC 2.3b, c (ladder H01 phan 2): servo, bang tai, zero, goi MPM001 / MPM002
// Servo_ON (DI_02): lan 1 bat ca 3 servo, lan 2 tat; den DO_16 17 18
LDP DI_02
OUT MB000101
LD MB000101
ANDN MB000100
LDN MB000101
AND MB000100
ORB
OUT MB000100
LD MB000100
OUT A1.ServoOn
OUT B1.ServoOn
OUT C1.ServoOn
LD A1.Running
OUT DO_16
LD B1.Running
OUT DO_17
LD C1.Running
OUT DO_18
// bang tai nhu Bai 2
LD DI_00
OR MB000110
ANDN DI_01
OUT MB000110
LD MB000110
ANDN DI_11
OUT DO_00
LD MB000110
AND DI_11
OUT DO_01
// chot canh len DI_12 cho MPM002
LDP DI_12
SET MB000301
// tin hieu zero: A1 = DI_10, B1 = HOME_B (DI_06), C1 = HOME_C (DI_09) theo Bang 1
// (de muc 4.2.2 ghi DI-08 / DI-04: doi chieu lai voi lab that)
LD DI_10
OUT A1.ZeroPointReturn.InputSignal
LD DI_06
OUT B1.ZeroPointReturn.InputSignal
LD DI_09
OUT C1.ZeroPointReturn.InputSignal
// den ve zero xong
LD A1.ZeroPointReturnCompleted
OUT DO_24
LD B1.ZeroPointReturnCompleted
OUT DO_25
LD C1.ZeroPointReturnCompleted
OUT DO_26
// b) bat DI_24: ve zero (MPM001)
LD DI_24
OUT Home.Control.Run
// c) DI_25 bat: chay MPM002, tat: dung; DI_26 bat: tam dung, tat: chay tiep
LD DI_25
OUT Run.Control.Run
LDN DI_25
OUT Run.Control.Stop
LD DI_26
OUT Run.Control.Pause
// loi -> DO_19 nhap nhay; canh len DI_31: reset
LD CPU.Status.Alarm
OR CPU.Status.Error
OR Home.Status.Alarm
OR Run.Status.Alarm
OR [A1.Alarm <> 0]
OR [B1.Alarm <> 0]
OR [C1.Alarm <> 0]
OR [A1.Warning <> 0]
OR [B1.Warning <> 0]
OR [C1.Warning <> 0]
OUT MB000400
LD MB000400
ANDN T1
TON T0 500
LD T0
TON T1 500
LD MB000400
ANDN T0
OUT DO_19
LDP DI_31
OUT MB000102
LD MB000102
OUT Home.Control.AlarmReset
OUT Run.Control.AlarmReset
OUT A1.AlarmClear
OUT B1.AlarmClear
OUT C1.AlarmClear
// goi chuong trinh motion
LD SB000004
MSEE MPM001 Home
MSEE MPM002 Run
"""

AXES_BAI3_P2 = {"B1": {"soft_on": True, "soft_pos": 1.0, "soft_neg": -280.0},
                "C1": {"soft_on": True, "soft_pos": 1.0, "soft_neg": -60.0}}

MCSET_BAI3_P1 = {"ladder": {"H01": LADDER_BAI3_YC13},
                 "motions": {"MPM001": MOTION_BAI3_MPM001_A, "MPM002": MOTION_BAI3_MPM002_A}, "axes": {}}
LADDER_BAI3_YC12 = """// Bai 3 - YC 1.2 (thu rieng): chay MPM002, moi xung DI_12 xoay mam 90 do
// bat servo A1
LD SB000004
OUT A1.ServoOn
// chot canh len DI_12 (xung OT#3 cua robot) vao MB000301
LDP DI_12
SET MB000301
// cho MPM002 chay ngay khi RUN
LD SB000004
OUT Xoay.Control.Run
// goi Motion MPM002, Xoay la struct dieu khien (tu tao kieu MSEE_DATA)
LD SB000004
MSEE MPM002 Xoay
"""
MCSET_BAI3_YC12 = {"ladder": {"H01": LADDER_BAI3_YC12}, "motions": {"MPM002": MOTION_BAI3_MPM002_A}, "axes": {}}
MCSET_BAI3_P2 = {"ladder": {"H01": LADDER_BAI3_YC23},
                 "motions": {"MPM001": MOTION_BAI3_MPM001_B, "MPM002": MOTION_BAI3_MPM002_B}, "axes": AXES_BAI3_P2}


CPP_BAI4_LIB = r"""// yrccommunication.h / .cpp - thu vien giao tiep High-Speed Ethernet Server (Qt 6, module Network)
// .pro:  QT += network widgets      CMake: find_package(Qt6 REQUIRED COMPONENTS Network Widgets)
#include <QUdpSocket>
#include <QtEndian>
#include <cstring>

class YRCCommunication : public QObject {
    Q_OBJECT
public:
    YRCCommunication(QHostAddress ip, quint16 port = 10040, QObject *p = nullptr)
        : QObject(p), m_ip(ip), m_port(port) {
        connect(&m_sock, &QUdpSocket::readyRead, this, &YRCCommunication::onData);
    }
    bool connectRobot() { return m_sock.bind(QHostAddress::AnyIPv4, 0); }
    void disconnectRobot() { m_sock.close(); }

    // ---------- Command Generator: header 32 byte + data
    QByteArray command(quint16 cmd, quint16 inst, quint8 attr, quint8 serv, const QByteArray &data = {}) {
        QByteArray f(32, 0);
        std::memcpy(f.data(), "YERC", 4);
        qToLittleEndian<quint16>(0x20, f.data() + 4);           // header size
        qToLittleEndian<quint16>(data.size(), f.data() + 6);    // data size
        f[8] = 3; f[9] = 1; f[10] = 0;                          // reserve1, division, ACK
        f[11] = char(m_reqId);                                  // request ID
        std::memcpy(f.data() + 16, "99999999", 8);              // reserve2
        qToLittleEndian<quint16>(cmd, f.data() + 24);
        qToLittleEndian<quint16>(inst, f.data() + 26);
        f[28] = char(attr); f[29] = char(serv);
        m_request[m_reqId] = cmd;
        m_reqId++;
        return f + data;
    }
    static QByteArray i32(std::initializer_list<qint32> v) {
        QByteArray d(int(v.size()) * 4, 0); int k = 0;
        for (qint32 x : v) qToLittleEndian<qint32>(x, d.data() + 4 * k++);
        return d;
    }
    void send(const QByteArray &f) { m_sock.writeDatagram(f, m_ip, m_port); }

    // ---------- Communication control (API)
    void servo(bool on)          { send(command(0x83, 2, 1, 0x10, i32({on ? 1 : 2}))); }
    void readPositionCartesian() { send(command(0x75, 101, 0, 0x01)); }
    void readPositionPulse()     { send(command(0x75, 1, 0, 0x01)); }
    // inst 1 = MOVJ tuyet doi, 2 = MOVL tuyet doi, 3 = MOVL tang tien; coord 16 = he de, 19 = he dung cu
    // speedType 0 = % (x0.01%), 1 = V mm/s (x0.1), 2 = VR do/s (x0.1); pos: mm va do
    void moveCartesian(int inst, int coord, int speedType, double speed, const double pos[6]) {
        QVector<qint32> v(26, 0);
        v[0] = 1; v[1] = 0; v[2] = speedType;
        v[3] = qint32(speedType == 0 ? speed * 100 : speed * 10);
        v[4] = coord;
        for (int i = 0; i < 3; ++i) v[5 + i] = qint32(qRound(pos[i] * 1000));      // um
        for (int i = 3; i < 6; ++i) v[5 + i] = qint32(qRound(pos[i] * 10000));     // 0.0001 do
        QByteArray d(26 * 4, 0);
        for (int i = 0; i < 26; ++i) qToLittleEndian<qint32>(v[i], d.data() + 4 * i);
        send(command(0x8A, inst, 1, 0x02, d));
    }

signals:
    void cartesian(QVector<double> xyzrpy);
    void pulses(QVector<qint32> p);
    void status(quint8 st, quint16 added);

private slots:
    // ---------- OnYRCDataCallback: phan tich tra loi
    void onData() {
        while (m_sock.hasPendingDatagrams()) {
            QByteArray r(int(m_sock.pendingDatagramSize()), 0);
            m_sock.readDatagram(r.data(), r.size());
            if (r.size() < 32) continue;
            quint8 rid = quint8(r[11]);
            quint8 st = quint8(r[25]);
            quint16 added = qFromLittleEndian<quint16>(r.constData() + 28);
            emit status(st, added);
            if (st != 0 || m_request[rid] != 0x75 || r.size() < 32 + 52) continue;
            const char *d = r.constData() + 32;
            qint32 v[13];
            for (int i = 0; i < 13; ++i) v[i] = qFromLittleEndian<qint32>(d + 4 * i);
            if (v[0] >= 16) {                                    // du lieu Descartes
                emit cartesian({v[5] / 1000.0, v[6] / 1000.0, v[7] / 1000.0,
                                v[8] / 10000.0, v[9] / 10000.0, v[10] / 10000.0});
            } else {
                emit pulses({v[5], v[6], v[7], v[8], v[9], v[10]});
            }
        }
    }
private:
    QUdpSocket m_sock;
    QHostAddress m_ip;
    quint16 m_port;
    quint8 m_reqId = 0;
    quint16 m_request[256] = {};
};
"""

CPP_BAI4_FK = r"""// Bai 4 - 4.2.5 va 4.2.6: doi xung -> do, dong hoc thuan (dung kich thuoc mo phong)
#include <cmath>
static const double PPD[6] = {34816.0 / 30, 102400.0 / 90, 51200.0 / 90, 10204.0 / 30, 10204.0 / 30, 10204.0 / 30};
void pulseToDeg(const qint32 p[6], double q[6]) { for (int i = 0; i < 6; ++i) q[i] = p[i] / PPD[i]; }

// ma tran 3x3
struct M3 { double a[3][3]; };
static M3 mul(const M3 &A, const M3 &B) { M3 C{}; for (int i=0;i<3;++i) for (int j=0;j<3;++j) for (int k=0;k<3;++k) C.a[i][j]+=A.a[i][k]*B.a[k][j]; return C; }
static M3 rz(double t){double c=cos(t),s=sin(t);return {{{c,-s,0},{s,c,0},{0,0,1}}};}
static M3 ry(double t){double c=cos(t),s=sin(t);return {{{c,0,s},{0,1,0},{-s,0,c}}};}
static M3 rx(double t){double c=cos(t),s=sin(t);return {{{1,0,0},{0,c,-s},{0,s,c}}};}
static void add(double p[3], const M3 &R, double x, double y, double z){for(int i=0;i<3;++i)p[i]+=R.a[i][0]*x+R.a[i][1]*y+R.a[i][2]*z;}

// q (do) -> X Y Z (mm), Rx Ry Rz (do) cua TCP; tool = chieu dai nam cham (mm)
void fkMotoMini(const double qd[6], double out[6], double tool = 45.0) {
    const double D1 = 103, A1 = 20, A2 = 165, D4 = 165, D6 = 40, r = M_PI / 180;
    double s=qd[0]*r, l=qd[1]*r, u=qd[2]*r, R=qd[3]*r, b=qd[4]*r, t=qd[5]*r;
    double p[3] = {0, 0, 0};
    M3 M = rz(s);            add(p, M, A1, 0, D1);   // truc S, toi truc L
    M = mul(M, ry(l));       add(p, M, 0, 0, A2);    // L: tay duoi nga truoc = +
    M = mul(M, ry(-u));      M = mul(M, rx(R));      // U: tay tren ngang len = +, R quanh tay tren
    add(p, M, D4, 0, 0);
    M = mul(M, ry(b));       M = mul(M, rx(t));      // B: gap xuong = +, T quanh truc mat bich
    add(p, M, D6 + tool, 0, 0);
    M = mul(M, mul(ry(M_PI / 2), rz(M_PI)));         // he mat bich: Z ra khoi bich
    out[0] = p[0]; out[1] = p[1]; out[2] = p[2];
    double ry_ = asin(-M.a[2][0]);                   // R = Rz*Ry*Rx
    out[3] = atan2(M.a[2][1], M.a[2][2]) / r;
    out[4] = ry_ / r;
    out[5] = atan2(M.a[1][0], M.a[0][0]) / r;
}
"""

CPP_BAI4_GUI = r"""// Bai 4 - xu ly nut bam (mainwindow.cpp), giong 4.2.1 - 4.2.4
void MainWindow::on_btnConnect_clicked() {
    if (!m_yrc) {
        m_yrc = new YRCCommunication(QHostAddress(ui->txtIp->text()), ui->txtPort->text().toUShort(), this);
        connect(m_yrc, &YRCCommunication::cartesian, this, [this](QVector<double> v) {
            ui->txtX->setText(QString::number(v[0], 'f', 3)); ui->txtY->setText(QString::number(v[1], 'f', 3));
            ui->txtZ->setText(QString::number(v[2], 'f', 3)); ui->txtRx->setText(QString::number(v[3], 'f', 4));
            ui->txtRy->setText(QString::number(v[4], 'f', 4)); ui->txtRz->setText(QString::number(v[5], 'f', 4));
        });
        m_yrc->connectRobot();
        m_timer.start(200);                               // cap nhat vi tri 5 lan / s
        connect(&m_timer, &QTimer::timeout, m_yrc, &YRCCommunication::readPositionCartesian);
        ui->btnConnect->setText("Disconnect");
    } else {
        m_timer.stop(); m_yrc->disconnectRobot(); m_yrc->deleteLater(); m_yrc = nullptr;
        ui->btnConnect->setText("Connect");
    }
}
void MainWindow::on_btnServo_clicked() {
    bool on = ui->btnServo->text() == "ON Servo";
    m_yrc->servo(on);
    ui->btnServo->setText(on ? "OFF Servo" : "ON Servo");
}
// X+ tang tien (MOVL tang tien, he de, toc do mm/s)
void MainWindow::on_btnXp_clicked() {
    double pos[6] = {ui->txtStep->text().toDouble(), 0, 0, 0, 0, 0};
    m_yrc->moveCartesian(3, 16, 1, ui->txtSpeed->text().toDouble(), pos);
}
// di chuyen tuyet doi toi vi tri nhap tren giao dien
void MainWindow::on_btnMoveAbs_clicked() {
    double pos[6] = {ui->inX->value(), ui->inY->value(), ui->inZ->value(), ui->inRx->value(), ui->inRy->value(), ui->inRz->value()};
    m_yrc->moveCartesian(2, 16, 1, ui->txtSpeed->text().toDouble(), pos);
}
"""

# =================================================================== nhiệm vụ
TASKS = [
    {"lab": 1, "title": "Bài 1 – Vận hành robot công nghiệp", "items": [
        {"id": "b1.cb", "title": "Chuẩn bị: làm quen bộ lập trình, viết sẵn chương trình YC 2.1, 2.2",
         "task": "- Đọc phần mô tả thiết bị (robot MotoMINI, tủ YRC1000micro, bộ lập trình).\n"
                 "- Viết sẵn trên giấy chương trình robot cho YC 2.1 và YC 2.2.",
         "guide": "## Bản đồ giao diện mô phỏng\n"
                  "- **Bên trái**: hình 3D. Chuột trái xoay, chuột phải / lăn để zoom, nút Góc nhìn 3D / Trước / Bên / Trên.\n"
                  "- Tab **Bộ lập trình**: Mode Switch (TEACH / PLAY / REMOTE), START, HOLD, EMERGENCY STOP, SERVO ON READY, "
                  "Enable Switch (giữ phím **SPACE**), RESET alarm, [COORD], [MANUAL SPEED], phím trục, nút OT#1 nam châm.\n"
                  "- Tab **JOB (INFORM)**: soạn chương trình. Tab **Biến vị trí P**: dạy điểm.\n"
                  "- Tab **Thiết bị**: bày vật lên palette. Tab **Control Panel & I/O**: công tắc I0..I7, đèn Q0..Q7.\n"
                  "## Phím tắt (khi không gõ trong ô soạn thảo)\n"
                  "- **SPACE** = Enable Switch (giữ). **Q/A W/S E/D R/F T/G Y/H** = trục 1..6 chiều + / −.\n"
                  "## Bảng lệnh INFORM\n"
                  "Tab JOB → nút **INFORM LIST ▾** có đủ nhóm lệnh MOTION, INOUT, CONTROL, ARITH (giống Bảng 4).\n"
                  "## Mẹo\n"
                  "- Robot kẹt / có alarm và muốn làm lại từ đầu: nút **⟲ Reset hệ thống** (giữ JOB và điểm P).\n"
                  "- Muốn xem 2 tab cùng lúc: bấm đúp vào tên tab để tách ra cửa sổ riêng."},
        {"id": "b1.11a", "title": "YC 1.1a – Hệ JOINT: chạy từng khớp, vẽ sơ đồ DH",
         "task": "- Hệ toạ độ **Joint**, tốc độ **Trung bình**.\n"
                 "- Chạy lần lượt từng khớp S, L, U, R, B, T.\n"
                 "- Vẽ lại sơ đồ động học (DH) của robot.",
         "guide": "## Các bước\n"
                  "1) Tab **Bộ lập trình**: Mode Switch = **TEACH**.\n"
                  "2) [COORD] = **JOINT**, [MANUAL SPEED] = **MED**.\n"
                  "3) Bấm **SERVO ON READY**: đèn SERVO ON nhấp nháy.\n"
                  "4) Giữ **SPACE** (Enable Switch): đèn SERVO ON sáng đều. Buông SPACE là mất servo.\n"
                  "5) Vẫn giữ SPACE, giữ nút **−** / **+** của từng trục (hoặc phím Q/A, W/S, E/D, R/F, T/G, Y/H).\n"
                  "6) Quan sát trục quay của mỗi khớp trên hình 3D, bảng bên phải hiện góc khớp (độ) và số xung.\n"
                  "## Số liệu để vẽ DH (mm)\n"
                  "Cao trục L so với đế d1 = 103; lệch trục L so với trục S a1 = 20; tay dưới a2 = 165; tay trên d4 = 165; "
                  "tâm cổ tay tới mặt bích d6 = 40; nam châm dài 45.\n"
                  "Tư thế 0: tay dưới thẳng đứng, tay trên nằm ngang hướng +X.\n"
                  "## Kết quả cần có\n"
                  "Sơ đồ 6 khớp quay, ghi chiều dương của từng khớp, bảng tham số DH.\n"
                  "## Lưu ý\n"
                  "Không xoay B và T quá mức (trên máy thật sẽ đứt dây dụng cụ). Chạm giới hạn khớp thì robot tự dừng."},
        {"id": "b1.11b", "title": "YC 1.1b – Hệ CARTESIAN: X Y Z, Rx Ry Rz",
         "task": "- Hệ toạ độ **Cartesian**, chạy theo X, Y, Z và Rx, Ry, Rz.\n"
                 "- Nhận xét: vị trí TCP khi xoay Rx Ry Rz; hướng TCP khi tịnh tiến X Y Z.",
         "guide": "## Các bước\n"
                  "1) Như YC 1.1a bước 1–4, nhưng [COORD] = **CARTESIAN**.\n"
                  "2) Nên bấm giữ **Second Home** trước (dụng cụ chúc thẳng xuống) để dễ quan sát.\n"
                  "3) Jog X, Y, Z: ghi lại X Y Z và Rx Ry Rz của TCP ở bảng bên phải.\n"
                  "4) Jog Rx, Ry, Rz: ghi lại như trên.\n"
                  "## Kết quả đúng\n"
                  "- Tịnh tiến: X Y Z thay đổi, **Rx Ry Rz giữ nguyên** (dụng cụ không đổi hướng).\n"
                  "- Xoay: **X Y Z của TCP gần như giữ nguyên**, dụng cụ xoay quanh đầu nam châm.\n"
                  "## Lưu ý\n"
                  "Gần B = 0 (cổ tay duỗi thẳng) là điểm kỳ dị cổ tay, bảng bên phải hiện cảnh báo. Nên giữ B gập (vd. 30–90°) khi chạy hệ Cartesian."},
        {"id": "b1.11c", "title": "YC 1.1c – Hệ TOOL: so sánh với CARTESIAN",
         "task": "- Hệ toạ độ **Tool**, chạy theo từng trục.\n"
                 "- So sánh phương, chiều chuyển động của TCP giữa hệ Tool và hệ Cartesian.",
         "guide": "## Các bước\n"
                  "1) [COORD] = **CARTESIAN**, jog Ry khoảng 30° cho dụng cụ nghiêng.\n"
                  "2) Chuyển [COORD] = **TOOL**, jog X, Y, Z.\n"
                  "3) Quay lại CARTESIAN, jog X, Y, Z để so sánh.\n"
                  "## Kết quả đúng\n"
                  "- Hệ Tool gắn với dụng cụ: Z dọc theo nam châm (mũi tên xanh dương ở đầu dụng cụ), nên jog Z thì TCP đi **xiên** "
                  "theo hướng dụng cụ.\n"
                  "- Hệ Cartesian cố định ở đế: jog Z luôn đi thẳng đứng dù dụng cụ nghiêng.\n"
                  "- Khi dụng cụ chúc thẳng xuống, Z của hệ Tool ngược chiều Z của hệ đế."},
        {"id": "b1.12a", "title": "YC 1.2a – Điều khiển tay: gắp A1 → B, A2 → C",
         "task": "- Đặt sẵn vật ở A1 và A2.\n"
                 "- Dùng hệ Cartesian, điều khiển tay: gắp vật A1 thả vào B, gắp vật A2 thả vào C.",
         "guide": "## Chuẩn bị\n"
                  "Tab **Thiết bị** → **2 vật ở A1, A2 (YC 1.2a)**. Bật ô **Chiếu dọc + khoảng cách** (trên hình 3D) để thấy "
                  "khoảng cách từ nam châm tới mặt bên dưới.\n"
                  "## Các bước\n"
                  "1) TEACH, SERVO ON READY, giữ SPACE. Giữ **Second Home** để dụng cụ chúc xuống.\n"
                  "2) [COORD] = CARTESIAN, MED: jog X, Y tới ngay trên A1 (chấm chiếu nằm giữa vật).\n"
                  "3) Đổi tốc độ **LOW** rồi **INCH**, jog Z xuống tới khi khoảng cách = 0 (chấm đỏ).\n"
                  "4) Bấm **OT#1 nam châm ON/OFF** (= INTERLOCK + SELECT trên máy thật): vật dính vào nam châm.\n"
                  "5) Jog Z lên khoảng 50 mm, sang trên ô B, hạ xuống sát mặt, bấm OT#1 để thả.\n"
                  "6) Làm tương tự A2 → C. Ô C xoay 45°: jog **Rz** 45° cho vật nằm khớp ô.\n"
                  "## Lỗi hay gặp\n"
                  "- Robot dừng và báo va chạm: nam châm / vật chạm palette. Jog ngược ra (bấm RESET alarm nếu có).\n"
                  "- Nam châm chỉ hút **1 vật** gần nhất. Thả khi còn cao thì vật rơi xuống mặt đỡ bên dưới."},
        {"id": "b1.12b", "title": "YC 1.2b – Điều khiển tay: xếp chồng A1, A2, A3 ở B",
         "task": "- Đặt sẵn vật ở A1, A2, A3.\n"
                 "- Điều khiển tay: gắp lần lượt A1, A2, A3, thả chồng lên nhau ở B.",
         "guide": "## Chuẩn bị\n"
                  "Tab **Thiết bị** → **3 vật ở A1, A2, A3**.\n"
                  "## Các bước\n"
                  "Như YC 1.2a. Mỗi vật cao 10 mm, nên vật thứ 2 thả cao hơn vật thứ nhất 10 mm, vật thứ 3 cao hơn 20 mm. "
                  "Dòng chữ chiếu dọc cho biết đang ở trên vật nào và còn cách bao nhiêu mm.\n"
                  "## Kết quả đúng\n"
                  "3 vật chồng thẳng ở B. Ghi lại toạ độ Z từng tầng để dùng ở YC 2.1b."},
        {"id": "b1.21", "title": "YC 2.1 – Lập trình gắp thả (Hình 13)",
         "task": "- Lập trình tự động làm lại YC 1.2 (câu a và b).\n"
                 "- Dạy điểm theo Hình 13: P000 home; P001, P003, P005, P007, P011 là điểm trên cao (cách 50 mm); "
                 "P002, P004, P006 là điểm gắp ở A1 A2 A3; P008–P010 tầng 1–3 ở B; P012–P014 tầng 1–3 ở C.\n"
                 "- Viết các JOB MAIN, PICK-A1, PLACE-B… và chạy tự động.",
         "guide": "## Bước 1 – Teach (dạy điểm)\n"
                  "1) Jog robot tới điểm cần nhớ (như YC 1.2).\n"
                  "2) Tab **Biến vị trí P** → chọn dòng Pxxx → **MODIFY + ENTER**. Kiểm tra: chọn điểm, giữ SPACE + giữ **FWD** "
                  "để robot đi tới.\n"
                  "## Bước 2 – Program (viết JOB)\n"
                  "1) Tab **JOB (INFORM)** → **Tạo mới** → tên PICK-A1. Xoá nội dung có sẵn, dán khối dưới (mỗi lệnh một dòng):\n"
                  "```\n"
                  "NOP\n"
                  "MOVJ P000 VJ=20.00\n"
                  "MOVJ P001 VJ=20.00\n"
                  "MOVL P002 V=50.0 PL=0\n"
                  "DOUT OT#(1) ON\n"
                  "TIMER T=0.300\n"
                  "MOVL P001 V=50.0\n"
                  "END\n"
                  "```\n"
                  "PLACE-B giống hệt nhưng dùng P007, P008 và `DOUT OT#(1) OFF`. JOB MAIN:\n"
                  "```\n"
                  "NOP\n"
                  "CALL JOB:PICK-A1\n"
                  "CALL JOB:PLACE-B\n"
                  "CALL JOB:PICK-A2\n"
                  "CALL JOB:PLACE-C\n"
                  "MOVJ P000 VJ=20.00\n"
                  "END\n"
                  "```\n"
                  "2) Tạo thêm PICK-A2 (P003, P004) và PLACE-C (P011, P012) theo cùng mẫu.\n"
                  "3) Bấm **Kiểm tra** để dò lỗi cú pháp. Nút **Chèn MOVJ / MOVL tại vị trí robot** chèn nhanh lệnh tới chỗ robot đang đứng.\n"
                  "## Bước 3 – Test (chạy thử)\n"
                  "TEACH, SERVO ON READY, giữ SPACE, giữ nút **INTERLOCK + TEST START**. Buông là dừng. "
                  "Muốn chạy từng điểm: đặt con trỏ vào dòng MOV, giữ **FWD**.\n"
                  "## Bước 4 – Play (chạy tự động)\n"
                  "Chọn MAIN → **Đặt làm JOB chạy (Select Job)** → Mode **PLAY** → SERVO ON READY → **START**. HOLD để tạm dừng.\n"
                  "## Câu b – xếp chồng\n"
                  "Dùng biến đếm, ví dụ B000 = số tầng đã xếp, `JUMP` theo B000 để chọn P008 / P009 / P010. Xem mẫu (b).\n"
                  "## Code mẫu\n"
                  "Nút **Nạp vào robot** nạp JOB, dạy sẵn điểm và bày vật. Nên tự làm trước rồi mới so với mẫu.",
         "samples": [("INFORM – YC 2.1a (A1→B, A2→C)", "inform", JOBS_BAI1_A, "points_bai1", "A1A2"),
                     ("INFORM – YC 2.1b (xếp chồng ở B)", "inform", JOBS_BAI1_B, "points_bai1", "A1A2A3")]},
        {"id": "b1.22a", "title": "YC 2.2a – I4, I5, I6 chọn vật, xung 1 s ra Q4",
         "task": "- Đặt sẵn vật ở A1, A2, A3, gạt mọi công tắc về OFF.\n"
                 "- Bật ngẫu nhiên **I4 / I5 / I6** → robot gắp vật ở **A1 / A2 / A3**, thả chồng ở **B**.\n"
                 "- Thả xong mỗi vật → xung **1 s** ra đèn **Q4**.",
         "guide": "## Nối dây (đã nối sẵn trong mô phỏng)\n"
                  "Công tắc I4..I7 của Control Panel → robot **IN#5..IN#8**; robot **OT#5..OT#8** → đèn **Q4..Q7**.\n"
                  "## Gợi ý chương trình\n"
                  "- Vòng lặp: `*L1` … `JUMP *L1`.\n"
                  "- Chọn vật: đoạn chờ công tắc trong MAIN (mỗi lệnh một dòng; các nhãn *A1 *A2 *A3 bạn tự viết tiếp bên dưới):\n"
                  "```\n"
                  "*CHO\n"
                  "JUMP *A1 IF IN#(5)=ON\n"
                  "JUMP *A2 IF IN#(6)=ON\n"
                  "JUMP *A3 IF IN#(7)=ON\n"
                  "JUMP *CHO\n"
                  "```\n"
                  "- Sau khi thả: `PULSE OT#(5) T=1.000` (Q4 sáng 1 s). Tầng xếp: biến B000 tăng dần.\n"
                  "- Tránh gắp lại vật đã lấy: chờ công tắc tắt (`WAIT IN#(5)=OFF`) hoặc dùng biến đánh dấu.\n"
                  "## Thử\n"
                  "Chạy PLAY. Tab **Control Panel & I/O** (nên tách ra cửa sổ riêng): bật I5 → robot lấy A2 → thả ở B → Q4 sáng 1 s.",
         "samples": [("INFORM – YC 2.2a", "inform", JOBS_BAI1_22A, "points_bai1", "A1A2A3")]},
        {"id": "b1.22b", "title": "YC 2.2b – thêm I7: OFF thả B, ON thả C; xung Q4 / Q5",
         "task": "- Như câu a, thêm công tắc **I7**: OFF → thả vào **B**, ON → thả vào **C**.\n"
                 "- Thả ở B → xung 1 s ra **Q4**; thả ở C → xung 1 s ra **Q5**.",
         "guide": "## Gợi ý\n"
                  "- I7 = `IN#(8)`, Q5 = `OT#(6)`.\n"
                  "- Hai biến đếm tầng riêng: B000 cho B, B001 cho C (dùng điểm P008–P010 và P012–P014).\n"
                  "- Đọc I7 ngay trước khi thả: `JUMP *THA_C IF IN#(8)=ON`.\n"
                  "## Thử\n"
                  "Bật I4 với I7 OFF → vật vào B, Q4 nháy. Bật I7 rồi bật I5 → vật vào C, Q5 nháy.",
         "samples": [("INFORM – YC 2.2b", "inform", JOBS_BAI1_22B, "points_bai1", "A1A2A3")]},
        {"id": "b1.bc", "title": "Báo cáo Bài 1",
         "task": "Chương trình robot, hình ảnh / video kết quả, trả lời câu hỏi, nhận xét, kết luận.",
         "guide": "- Lưu: menu **Tệp → Lưu dự án** (JOB + điểm P).\n"
                  "- Chụp màn hình: Win+Shift+S. Quay video: Win+Alt+R.\n"
                  "- Nội dung nên có: sơ đồ DH (YC 1.1a), bảng nhận xét 3 hệ toạ độ (1.1b, c), bảng toạ độ các điểm P, "
                  "chương trình các JOB, ảnh kết quả xếp chồng."},
    ]},
    {"lab": 2, "title": "Bài 2 – Giao tiếp robot và machine controller", "items": [
        {"id": "b2.cb1", "title": "Chuẩn bị 3.1 – Thanh ghi và kiểu dữ liệu MP3300",
         "task": "- Điền bảng các vùng thanh ghi **S M G I O C D** và kiểu dữ liệu **B W L Q F D A**.\n"
                 "- Cho MW00000..MW00003 = 2C3D, 9AD4, 9DE6, C001 (hex). Tính **MW00001, MB000002B, ML00000, MF00002, MD00000**.",
         "guide": "## Kiến thức cần nhớ\n"
                  "- S hệ thống, M dữ liệu chung, G dữ liệu toàn cục, I vào, O ra, C hằng số, D riêng của bản vẽ.\n"
                  "- B bit, W 16 bit, L 32 bit, Q 64 bit, F số thực 32 bit, D số thực 64 bit, A địa chỉ.\n"
                  "- Dữ liệu nhiều word lưu **little-endian**: word thấp ở địa chỉ nhỏ. ML00000 = MW00001 : MW00000.\n"
                  "- MB000002B = bit **B** (số 11) của MW00002.\n"
                  "## Đáp án để đối chiếu\n"
                  "- MW00001 = 9AD4 hex = **−25900** (số có dấu). 11325 là giá trị của MW00000 (2C3D).\n"
                  "- MB000002B: 9DE6 = 1001 1101 1110 0110, bit 11 = **1**.\n"
                  "- ML00000 = 9AD4 2C3D hex = **−1697371075**.\n"
                  "## Tự kiểm tra trên mô phỏng\n"
                  "1) Tab **MPE720 (MP3300)** → tab con **Thanh ghi**.\n"
                  "2) Gõ địa chỉ MW00000, ghi giá trị **H2C3D** (chữ H đứng trước = hex). Tương tự MW00001 = H9AD4, MW00002 = H9DE6, MW00003 = HC001.\n"
                  "3) Thêm dòng ML00000, MF00002, MD00000, MB000002B để đọc kết quả."},
        {"id": "b2.cb2", "title": "Chuẩn bị 3.2 – Cấu hình MC (218IFD, LIO-04)",
         "task": "- 218IFD: IP **192.168.1.1**, mask **255.255.255.0**.\n"
                 "- Khe 01: module **LIO-04** (32 vào, 32 ra). Save to Project.",
         "guide": "## Các bước\n"
                  "1) Tab **MPE720** → **Module Configuration**.\n"
                  "2) Khung 218IFD: IP của MC = 192.168.1.1, Subnet Mask = 255.255.255.0.\n"
                  "3) Khung LIO-04: thanh ghi vào **0C40**, ra **0C44** (mặc định). Khi đó DI_00..15 = IW0C40, DI_16..31 = IW0C41; "
                  "DO_00..15 = OW0C44, DO_16..31 = OW0C45. Ví dụ DI_12 = **IB0C40C**.\n"
                  "4) Chu kỳ quét High-speed 10 ms, Low-speed 40 ms.\n"
                  "## Lưu ý\n"
                  "Địa chỉ LIO-04 trên máy thật xem trong MPE720 của lab, nếu khác thì sửa 2 ô trên cho giống."},
        {"id": "b2.cb3", "title": "Chuẩn bị 3.3 – Khung Ethernet bật / tắt servo, START JOB",
         "task": "Điền các trường (hex) của khung High-Speed Ethernet cho 3 lệnh: **bật servo, tắt servo, bắt đầu JOB**.",
         "guide": "## Header 32 byte (giống nhau cho cả 3 lệnh)\n"
                  "- Identifier = 'YERC' (59 45 52 43), Header size = 0x0020, Data size = 0x0004.\n"
                  "- Reserve1 = 0x03, Processing division = 0x01, ACK = 0x00, Request ID tuỳ chọn, Block no = 0.\n"
                  "- Reserve2 = '99999999' (0x39 × 8).\n"
                  "## Phần lệnh\n"
                  "- **Bật servo**: Command 0x83, Instance 0x0002, Attribute 0x01, Service 0x10, Data = 01 00 00 00.\n"
                  "- **Tắt servo**: như trên, Data = 02 00 00 00.\n"
                  "- **START JOB**: Command 0x86, Instance 0x0001, Attribute 0x01, Service 0x10, Data = 01 00 00 00.\n"
                  "Tất cả số nhiều byte ghi little-endian (byte thấp trước).\n"
                  "## Thử\n"
                  "Robot ở Mode **REMOTE**. Dùng Packet Sender gửi khung (hex, UDP) tới 127.0.0.1:10040. Tab **Nhật ký / Ethernet** ghi lệnh robot nhận "
                  "(vd. SERVO ON) và đếm số gói; Packet Sender hiện gói trả lời (byte 25 = status, 00 là tốt)."},
        {"id": "b2.11", "title": "YC 1.1 – Ladder: băng tải, báo robot, mâm bận",
         "task": "- **Start (DI_00)**: băng tải (DO_00) chạy. **Stop (DI_01)**: dừng.\n"
                 "- Đang chạy mà vật chắn cảm biến (DI_11): băng tải dừng, **DO_01** bật; hết chắn thì chạy tiếp, DO_01 tắt.\n"
                 "- **Cạnh lên DI_12** (robot báo đã đặt vật): bật **DO_02** và **DO_24** (mâm bận).\n"
                 "- Lấy vật khỏi mâm rồi bật **DI_24**: tắt DO_02, DO_24.",
         "guide": "## Các bước\n"
                  "1) Tab **MPE720** → **Ladder** → nút **Mới…** → loại **H – High-speed** → tên H01.\n"
                  "2) Tab con **Danh sách lệnh (soạn)**: mỗi dòng một lệnh, rung mới bắt đầu bằng `LD`. Các nút LD AND OR OUT… chèn nhanh.\n"
                  "3) **Biên dịch (F4)** → tab **Sơ đồ thang** xem dạng hình thang.\n"
                  "4) **RUN**. Phần đang thông được tô xanh.\n"
                  "## Gợi ý ladder (dán được, mỗi lệnh một dòng; dòng `//` là chú thích của rung)\n"
                  "```\n"
                  "// tu giu: START bat, STOP tat\n"
                  "LD DI_00\n"
                  "OR MB000110\n"
                  "ANDN DI_01\n"
                  "OUT MB000110\n"
                  "// bang tai chay khi khong co vat chan cam bien\n"
                  "LD MB000110\n"
                  "ANDN DI_11\n"
                  "OUT DO_00\n"
                  "// co vat o cuoi bang -> bao robot IN#1\n"
                  "LD MB000110\n"
                  "AND DI_11\n"
                  "OUT DO_01\n"
                  "// canh len DI_12 -> mam ban\n"
                  "LDP DI_12\n"
                  "SET DO_02\n"
                  "SET DO_24\n"
                  "// lay vat, bat DI_24 -> het ban\n"
                  "LD DI_24\n"
                  "RST DO_02\n"
                  "RST DO_24\n"
                  "```\n"
                  "## Thử\n"
                  "Tab **Control Panel & I/O**: giữ **START**. Tab **Thiết bị**: **Thêm vật lên đầu băng tải** → vật tới cảm biến thì băng tải dừng, "
                  "IN#1 của robot = 1 (xem bảng Trạng thái I/O). Bật / tắt **I0 của I/O Box** = DI_24.",
         "samples": [("Ladder – YC 1.1", "ladder", LADDER_BAI2_YC11, None, "H01")]},
        {"id": "b2.12", "title": "YC 1.2 – JOB robot: gắp ở băng tải, đặt lên mâm, báo OT#3",
         "task": "1) Chờ ở **P000**.\n"
                 "2) Khi **IN#1 ON** và **IN#2 OFF**: tới P001 (trên điểm gắp), xuống P002, bật nam châm OT#1, lên P001.\n"
                 "3) Tới P003 (trung gian).\n"
                 "4) Tới P004 (trên điểm thả), xuống P005, tắt nam châm, lên P003.\n"
                 "5) Xuất xung **OT#3** 100 ms (báo MC). 6) Quay lại bước 1.",
         "guide": "## Các bước\n"
                  "1) Tab **Thiết bị** → **Thêm vật lên đầu băng tải**, bật băng tải bằng tay cho vật chạy tới cảm biến rồi tắt.\n"
                  "2) Dạy 6 điểm P000..P005 (tab **Biến vị trí P** → MODIFY + ENTER). P004 / P005 là ô mâm xoay hướng về robot.\n"
                  "3) Viết JOB MAIN (xoá nội dung có sẵn, dán khối dưới):\n"
                  "```\n"
                  "NOP\n"
                  "*L1\n"
                  "MOVJ P000 VJ=20.00\n"
                  "WAIT IN#(1)=ON AND IN#(2)=OFF\n"
                  "MOVJ P001 VJ=20.00\n"
                  "MOVL P002 V=50.0 PL=0\n"
                  "DOUT OT#(1) ON\n"
                  "TIMER T=0.300\n"
                  "MOVL P001 V=50.0\n"
                  "MOVJ P003 VJ=20.00\n"
                  "MOVJ P004 VJ=20.00\n"
                  "MOVL P005 V=50.0 PL=0\n"
                  "DOUT OT#(1) OFF\n"
                  "TIMER T=0.300\n"
                  "MOVL P004 V=50.0\n"
                  "MOVJ P003 VJ=20.00\n"
                  "PULSE OT#(3) T=0.100\n"
                  "JUMP *L1\n"
                  "END\n"
                  "```\n"
                  "4) Kiểm tra từng điểm bằng FWD ở tốc độ LOW, rồi chạy thử TEST START.\n"
                  "5) Chạy: chọn MAIN làm JOB chạy → PLAY → SERVO ON READY → START.\n"
                  "## Nối dây\n"
                  "MC DO_01..04 → robot IN#1..4; robot OT#3 → MC DI_12.",
         "samples": [("INFORM – YC 1.2", "inform", JOBS_BAI2, "points_bai2", "CONV")]},
        {"id": "b2.ht", "title": "Chạy hệ thống: băng tải + robot + mâm",
         "task": "Chạy cùng lúc ladder YC 1.1 và JOB YC 1.2: băng tải đưa vật tới, robot gắp đặt lên mâm, "
                 "lấy vật khỏi mâm rồi bật DI_24 để chạy vòng tiếp.",
         "guide": "## Các bước\n"
                  "1) Nạp ladder YC 1.1 → tab MPE720 → **RUN**.\n"
                  "2) Nạp JOB YC 1.2 → robot Mode **PLAY** → SERVO ON READY → **START** (cycle AUTO).\n"
                  "3) Control Panel: giữ **START**. Tab **Thiết bị**: tick **Tự cấp vật lên băng tải**.\n"
                  "## Kết quả đúng\n"
                  "Vật tới cảm biến → băng tải dừng → robot gắp đặt lên mâm → đèn **Q0 I/O Box** sáng, robot chờ (IN#2 = 1). "
                  "Tab Thiết bị → **Lấy hết vật khỏi mâm xoay**, rồi bật-tắt **I0 I/O Box** (DI_24) → robot làm vòng tiếp."},
        {"id": "b2.21cfg", "title": "4.2.1 – 4.2.2 Cấu hình 218IFD (UDP 10040) và struct header",
         "task": "- 218IFD: thêm kết nối tới robot: IP robot, **Port 10040, UDP, BIN, Protocol None**.\n"
                 "- Khai báo struct header High-Speed Ethernet (32 byte) để soạn khung lệnh.",
         "guide": "## Kết nối\n"
                  "Tab **MPE720** → **Module Configuration** → 218IFD → **Thêm kết nối**: CNO 1, Local Port 10001, "
                  "Node IP **192.168.1.11** (robot ảo), Node Port **10040**, UDP, BIN, Protocol None.\n"
                  "## Struct\n"
                  "Tab **Biến / Struct**, khai báo (thay cho import file CSV; gõ kiểu HighSpeedEthernetFunctionHeader cũng được):\n"
                  "```\n"
                  "Hdr : HSE_HEADER AT MW00300;\n"
                  "```\n"
                  "Struct dài 16 word = 32 byte. Các trường: Hdr.Identifier, Hdr.HeaderSize, Hdr.DataSize, Hdr.Command, Hdr.Instance, "
                  "Hdr.Attribute_Service… (xem danh sách đầy đủ ở tab Biến / Struct).\n"
                  "## Dữ liệu sau header\n"
                  "Byte 32 = word +16, tức **ML00316**. Đề ghi \"+32\" là tính theo byte. DATA_SIZE của MSG-SNDE = **18 word** "
                  "(16 word header + 2 word dữ liệu)."},
        {"id": "b2.21", "title": "YC 2.1 – Ladder Ethernet: Robot_ON bật / tắt servo, DI_31 chạy JOB",
         "task": "- Nhấn **Robot_ON (DI_03)** lần 1: bật servo robot; lần 2: tắt.\n"
                 "- Bật **DI_31**: chạy JOB robot (phần 3).\n"
                 "- Robot phải ở **REMOTE**. Dùng MSG-SNDE, DATA_SIZE 18 word, reset Execute khi Complete / Error.",
         "guide": "## Các bước\n"
                  "1) Robot: Mode **REMOTE** (servo do MC bật qua Ethernet).\n"
                  "2) Nạp mẫu (đã kèm biến và kết nối CNO 1) → MPE720 → **RUN**.\n"
                  "3) Control Panel: nhấn **Robot_ON** → servo robot bật. Nhấn lần nữa → tắt.\n"
                  "4) Bật servo, bật công tắc **I7 của I/O Box** (DI_31) → JOB MAIN chạy.\n"
                  "## Xem gói tin\n"
                  "- Tab MPE720 → **Ethernet (MSG)**: từng khung 36 byte gửi đi và trả lời của robot.\n"
                  "- Tab **Thanh ghi**: SndPar.RESULT (0 = tốt), SndPar.STATUS (mã lỗi robot).\n"
                  "## Lỗi hay gặp\n"
                  "- Status 0x1F, added 0x2100: robot không ở REMOTE.\n"
                  "- \"kiểu … không có\": tên kiểu struct sai. Dùng HSE_HEADER, MSG_SNDE, MSG_PARAM (gõ MSG-SNDE cũng được).\n"
                  "- Gửi liên tục: quên reset Execute sau Complete.",
         "samples": [("Ladder – YC 2.1", "ladder", LADDER_BAI2_YC21, VARS_BAI2_YC21, "H02+ETH"),
                     ("Biến – YC 2.1", "vars", VARS_BAI2_YC21, None, None)]},
        {"id": "b2.bc", "title": "Báo cáo Bài 2",
         "task": "Chương trình robot, ladder, hình ảnh / video kết quả, nhận xét, kết luận.",
         "guide": "- Lưu: menu **Tệp → Lưu dự án** (JOB, điểm P, ladder, biến, cấu hình MC).\n"
                  "- Ảnh ladder: tab **Sơ đồ thang** lúc RUN. Ảnh khung Ethernet: tab **Ethernet (MSG)**.\n"
                  "- Nên giải thích từng trường của khung lệnh servo / START JOB và cách tính địa chỉ dữ liệu ML00316."},
    ]},
    {"lab": 3, "title": "Bài 3 – Điều khiển servo dùng machine controller", "items": [
        {"id": "b3.cb1", "title": "Chuẩn bị 3.1 – Cấu hình 3 servo SGD7S, Fixed / Setting Parameter",
         "task": '- Cấu hình 3 trục servo **SGD7S** trong module SVC, địa chỉ servopack **03H, 04H, 05H** (A = mâm xoay, B = thanh trượt ngang, C = thanh trượt đứng).\n- Đặt **Fixed Parameter** (đơn vị, số thập phân, quãng đường / vòng, tỉ số truyền, giới hạn mềm, encoder, tốc độ định mức).\n- Đặt **Setting Parameter**: đơn vị tốc độ = reference unit/s, gia tốc = reference unit/s².',
         "guide": '## Câu hỏi nên trả lời trong báo cáo\n- Số chữ số thập phân = 1 thì 1 đơn vị tham chiếu là bao nhiêu? `MOV [A1]900` quay mâm bao nhiêu độ?\n- Encoder incremental khác absolute thế nào, tại sao phải về zero sau mỗi lần bật điện?\n'
                  "## Trên mô phỏng đã có sẵn\n"
                  "Dòng đầu của tab **MPE720 (MP3300) → Module Configuration** cho thấy rack: CPU301, khe 01 LIO-04, 218IFD, "
                  "SVC với Axis0101 = **A1**, Axis0102 = **B1**, Axis0103 = **C1** (servopack 03H, 04H, 05H). "
                  "Không cần tạo trục, chỉ cần xem và sửa thông số.\n"
                  "## Các bước\n"
                  "1) Mở tab **MPE720 (MP3300)** → tab con **Module Configuration**, kéo xuống khung **SVC – trục servo**.\n"
                  "2) Ô **Trục** chọn A1. Bảng có 2 phần: **Fixed Parameter** (đơn vị, số thập phân, trục vô hạn, quãng đường / vòng, "
                  "tỉ số truyền, giới hạn mềm, encoder, tốc độ định mức) và **Setting Parameter** (tốc độ, gia tốc, creep, "
                  "kiểu về zero, khoảng chạy sau zero, chiều về zero, tốc độ jog).\n"
                  "3) Bấm đúp vào ô **Giá trị** để sửa, Enter để ghi. Lặp lại với B1, C1.\n"
                  "4) Sửa **Fixed Parameter** xong phải bấm **Save to Flash + tắt / bật nguồn MC** thì mới có hiệu lực "
                  "(giống máy thật). Sau đó trục mất gốc toạ độ, phải về zero lại. Setting Parameter có hiệu lực ngay.\n"
                  "## Giá trị mặc định của mô phỏng\n"
                  "- A1: deg, 1 số thập phân, trục vô hạn 360°, 360 deg / vòng máy, hộp số 10 : 1, 3000 vòng/phút, encoder incremental.\n"
                  "- B1, C1: mm, 1 số thập phân, vít me 10 mm / vòng, 3000 vòng/phút, encoder incremental.\n"
                  "- Đơn vị tham chiếu = 0.1 deg hoặc 0.1 mm. Vậy `MOV [A1]900` = quay 90°, `MOV [B1]-2650` = tới −265 mm.\n"
                  "## Kiểm tra\n"
                  "Menu **Tệp → Lưu dự án**; mở lại dự án thì thông số trục vẫn còn."},
        {"id": "b3.cb2", "title": "Chuẩn bị 3.2 – Các hàm Motion: ZRN WHILE/WEND IOW ABS INC MOV MVS TIM1MS",
         "task": 'Nêu chức năng các lệnh Motion: **ZRN, WHILE / WEND, IOW, ABS, INC, MOV, MVS, TIM1MS**.',
         "guide": "## Đáp án gọn\n"
                  "- **ZRN** – về điểm zero các trục trong ngoặc, cùng lúc. Số sau tên trục bắt buộc là 0.\n"
                  "- **WHILE … WEND** – lặp khi điều kiện đúng. `WHILE SB000004 == 1` lặp mãi vì SB000004 luôn ON "
                  "(trong tài liệu viết tắt SB1 / AlwaysOn).\n"
                  "- **IOW** – chờ tới khi điều kiện đúng mới chạy lệnh kế tiếp. `IB0C40C` = DI_12 (bit C của IW0C40).\n"
                  "- **ABS / INC** – từ đây trở đi toạ độ hiểu là tuyệt đối / tương đối (tăng thêm). Mặc định là ABS.\n"
                  "- **MOV** – định vị các trục, các trục **bắt đầu cùng lúc** nhưng mỗi trục chạy tốc độ riêng nên kết thúc khác nhau.\n"
                  "- **MVS** – nội suy đường thẳng: các trục **bắt đầu và kết thúc cùng lúc**. Thêm `F` để đặt tốc độ, tính bằng đơn vị tham chiếu / phút: B1 có đơn vị 0.1 mm nên `MVS [B1]-1000 F60000;` = tới −100 mm với 100 mm/s.\n"
                  "- **TIM1MS T250** – chờ 250 ms.\n"
                  "## Thử ngay trên mô phỏng\n"
                  "1) Tab **MPE720** → Ladder → nút **Mới…** → loại **M – Motion** → tên MPM003.\n"
                  "2) Gõ ví dụ, bấm **Biên dịch (F4)**. Lỗi cú pháp hiện ở khung dưới cùng kèm số dòng.\n"
                  "3) Muốn chạy thì ladder phải gọi bằng MSEE (xem YC 1.3). Trong mô phỏng cú pháp mỗi câu kết thúc bằng `;`, "
                  "chú thích bằng `//`."},
        {"id": "b3.cb3", "title": "Chuẩn bị 3.3 – Software Limit",
         "task": 'Đọc mục Software Limits và trả lời:\na) Vì sao cần giới hạn mềm?\nb) Cần đặt những thông số nào?\nc) Lệnh MOV bị giới hạn mềm ảnh hưởng thế nào?',
         "guide": "## Gợi ý trả lời\n"
                  "a) Giới hạn trên và dưới cho tầm di chuyển của máy, tránh đâm vào cữ chặn cơ khí làm hư máy.\n"
                  "b) Fixed Parameter: bật chức năng giới hạn mềm, Positive software limit value, Negative software limit value.\n"
                  "c) Trục giảm tốc khi tới gần và dừng đúng tại giá trị giới hạn, đồng thời báo alarm. "
                  "Giới hạn mềm chỉ có hiệu lực sau khi trục đã về zero (encoder incremental chưa có gốc thì toạ độ không có nghĩa).\n"
                  "## Thấy tận mắt trên mô phỏng\n"
                  "Chạy hệ thống ở YC 2.3 (đã có giới hạn mềm và đã về zero). Khi MPM002 **đang chạy**, vào tab **Thanh ghi** ghi "
                  "GL00202 = −3000 (MPM002 gán lại giá trị mẫu mỗi lần bắt đầu chạy, nên phải ghi sau đó). Lần tới B1 sang khay sẽ "
                  "dừng đúng ở −280 mm, `B1.Alarm` khác 0, đèn lỗi DO_19 nhấp nháy."},
        {"id": "b3.11", "title": "YC 1.1 – Motion MPM001: về zero mâm xoay (kiểu 19, DI-10)",
         "task": '- Viết Motion **MPM001** về zero mâm xoay bằng **cách 19** (chỉ dùng tín hiệu zero).\n- Điểm zero = chỗ cảm biến trên mâm (**DI_10**) bật.\n- Thông số A1: Creep 50 deg/s, Speed Reference 50 deg/s, Travel Distance 360 deg.',
         "guide": '## Kiến thức\n- Encoder incremental: vừa bật điện thì servo coi chỗ đang đứng là 0, nên phải dò zero mỗi lần bật lại.\n- Cách 19: chạy tốc độ **Creep** tới **cạnh lên** của tín hiệu zero, chạy thêm **Travel Distance** với tốc độ **Speed Reference**; chỗ dừng là zero.\n- Biến trục: `A1.ServoOn` (OB80000) bật servo, `A1.Running` (IB80001) = servo đã bật, `A1.ZeroPointReturn.InputSignal` = tín hiệu zero (ladder phải gán bằng DI_10).\n- Đề ghi tên MP0001; mô phỏng dùng tên chuẩn MPM001.\n'
                  "## Bước 1 – kiểm tra thông số A1\n"
                  "Tab **MPE720** → **Module Configuration** → SVC → Trục A1: creep = 50, speed = 50, zrn_type = 19, "
                  "zrn_travel = 360, zrn_dir = +1 (mặc định đã đúng).\n"
                  "## Bước 2 – viết MPM001\n"
                  "1) Tab **Ladder** → nút **Mới…** → loại **M – Motion** → tên `MPM001`.\n"
                  "2) Dán khối dưới (mỗi lệnh một dòng):\n"
                  "```\n"
                  "VAR;\n"
                  "END_VAR;\n"
                  "ABS;\n"
                  "ZRN [A1]0;\n"
                  "END;\n"
                  "```\n"
                  "3) **Biên dịch (F4)**: khung dưới báo \"Không có lỗi\".\n"
                  "## Bước 3 – chạy thử bằng ladder tối thiểu\n"
                  "Motion không tự chạy, phải gọi bằng MSEE trong ladder. Tạo bản vẽ High-speed H01 (nút **Mới…** → H), "
                  "dán khối dưới. Mỗi lệnh một dòng; dòng bắt đầu bằng `//` là chú thích:\n"
                  "```\n"
                  "// dua cam bien zero DI_10 vao servo A1\n"
                  "LD DI_10\n"
                  "OUT A1.ZeroPointReturn.InputSignal\n"
                  "// bat servo A1\n"
                  "LD SB000004\n"
                  "OUT A1.ServoOn\n"
                  "// nut START (DI_00) chay MPM001\n"
                  "LD DI_00\n"
                  "OUT Zero.Control.Run\n"
                  "// goi Motion MPM001, Zero la struct dieu khien (tu tao kieu MSEE_DATA)\n"
                  "LD SB000004\n"
                  "MSEE MPM001 Zero\n"
                  "```\n"
                  "Biên dịch → **RUN** → tab **Control Panel & I/O** giữ nút **START** một chút.\n"
                  "## Kết quả mong đợi\n"
                  "Mâm xoay chậm (50 °/s) tới khi chấm cam trên mâm qua cảm biến, rồi xoay thêm đúng 1 vòng và dừng. "
                  "Tab **Thanh ghi** thêm dòng `A1.ZeroPointReturnCompleted` (= 1) và `A1.Position` (= 0).\n"
                  "Mẫu đầy đủ (Motion + ladder) nằm ở YC 1.3 → \"Trọn bộ phần 1\".",
         "samples": [("Motion MPM001 – YC 1.1", "motion", MOTION_BAI3_MPM001_A, None, "MPM001")]},
        {"id": "b3.12", "title": "YC 1.2 – Motion MPM002: mỗi lần DI-12 bật thì mâm xoay 90°",
         "task": '- Viết Motion **MPM002**: mỗi lần robot báo (**DI_12** = OUT#3 robot) thì mâm xoay **90°**.\n- Lặp mãi (gợi ý: bit luôn ON SB000004).',
         "guide": "## Ý tưởng\n"
                  "Vòng lặp vô hạn: chờ tín hiệu → xoay tương đối +900 (0.1°) → chờ tiếp.\n"
                  "## Lưu ý quan trọng: xung OT#3 chỉ dài 100 ms\n"
                  "Nếu Motion đang xoay mà robot báo, `IOW DI_12 == 1` có thể lỡ xung. Cách chắc chắn: ladder **chốt cạnh lên** "
                  "DI_12 vào bit nhớ MB000301, Motion chờ bit này rồi tự xoá.\n"
                  "## Bước 1 – Motion MPM002\n"
                  "Tab **Ladder** → **Mới…** → loại **M – Motion** → tên `MPM002`. Dán khối dưới (mỗi lệnh một dòng), **Biên dịch (F4)**:\n"
                  "```\n"
                  "VAR;\n"
                  "YeuCau : MB000301;\n"
                  "END_VAR;\n"
                  "WHILE SB000004 == 1;\n"
                  "IOW YeuCau == 1;\n"
                  "YeuCau = 0;\n"
                  "INC;\n"
                  "MOV [A1]900;\n"
                  "WEND;\n"
                  "END;\n"
                  "```\n"
                  "(trong VAR của Motion, `Ten : DIA_CHI;` là đặt tên cho một thanh ghi)\n"
                  "## Bước 2 – ladder H01 để chạy MPM002\n"
                  "Motion không tự chạy: ladder phải bật servo, đặt `Xoay.Control.Run` = 1 và gọi `MSEE`. Nếu thiếu dòng "
                  "`OUT Xoay.Control.Run` hoặc thiếu `OUT A1.ServoOn` thì biên dịch vẫn qua nhưng mâm **không xoay**. "
                  "Để thử riêng YC này, xoá nội dung H01 (hoặc tạo bản vẽ H mới) rồi dán:\n"
                  "```\n"
                  "// bat servo A1\n"
                  "LD SB000004\n"
                  "OUT A1.ServoOn\n"
                  "// chot canh len DI_12 (xung OT#3 cua robot) vao MB000301\n"
                  "LDP DI_12\n"
                  "SET MB000301\n"
                  "// cho MPM002 chay ngay khi RUN\n"
                  "LD SB000004\n"
                  "OUT Xoay.Control.Run\n"
                  "// goi Motion MPM002, Xoay la struct dieu khien (tu tao kieu MSEE_DATA)\n"
                  "LD SB000004\n"
                  "MSEE MPM002 Xoay\n"
                  "```\n"
                  "## Thử mà không cần robot\n"
                  "Biên dịch → **RUN**. Tab **Thanh ghi** gõ `MB000301`, ghi giá trị 1: mâm xoay 90°, bit tự về 0. "
                  "Ghi 1 lần nữa: xoay tiếp 90° (đã thử trên mô phỏng: 2 lần ghi → 90° rồi 180°).\n"
                  "Ở YC 1.3, \"Trọn bộ phần 1\" gộp MPM001 + MPM002 + ladder đầy đủ: MPM002 chỉ chạy sau khi về zero xong.\n"
                  "## Thử với robot\n"
                  "Nạp JOB mẫu ở YC 3 (như Bài 2). Mỗi lần robot đặt vật lên mâm, JOB phát xung OT#3 → mâm xoay 90°.",
         "samples": [("Motion MPM002 – YC 1.2", "motion", MOTION_BAI3_MPM002_A, None, "MPM002"),
                     ("Thử riêng YC 1.2: Motion MPM002 + ladder H01", "mcset", MCSET_BAI3_YC12, None, "YC12")]},
        {"id": "b3.13", "title": "YC 1.3 – Ladder: Servo_ON, băng tải, START/STOP motion, đèn lỗi DO-19",
         "task": 'Viết ladder:\n**a)** Servo_ON (DI_02) lần 1 bật cả 3 servo, lần 2 tắt; đèn **DO_16, 17, 18** báo trạng thái.\n**b)** Băng tải như Bài 2: Start (DI_00) chạy, Stop (DI_01) dừng; vật chắn DI_11 thì dừng và bật DO_01.\n**c)** Start chạy Motion, Stop dừng Motion. Có lỗi CPU / servo / Motion thì **DO_19 nhấp nháy**; Robot_ON (DI_03) reset lỗi.',
         "guide": '## Biến dùng cho đèn lỗi và reset\n- `CPU.Status.Alarm` (SB402), `CPU.Status.Error` (SB403): lỗi CPU.\n- `Ten.Status.Alarm`: lỗi chương trình Motion (vd. MOV khi chưa bật servo). `Ten.Status.SystemPause`: Motion bị buộc dừng. `Ten` là tên struct bạn đặt trong lệnh MSEE (vd. Zero, Rot).\n- `A1.Alarm` khác 0: servo lỗi. Reset: `A1.AlarmClear` và `Ten.Control.AlarmReset` (cạnh lên).\n'
                  "## Cách nhanh: nạp mẫu trọn bộ rồi đọc hiểu\n"
                  "1) Chọn mẫu **\"Trọn bộ phần 1\"** → **Nạp vào MP3300**. Mẫu này nạp ladder H01 + MPM001 + MPM002 cùng lúc. "
                  "Nếu chỉ nạp riêng \"Ladder – YC 1.3\" thì phải có sẵn MPM001, MPM002, nếu không sẽ báo lỗi MSEE.\n"
                  "2) Tab **MPE720** → **RUN** (chữ MP3300: RUN màu xanh).\n"
                  "## Kiểm tra từng ý (tab Control Panel & I/O, nút là nút nhấn giữ)\n"
                  "**a)** Nhấn **Servo_ON**: đèn Control Panel **Q0 Q1 Q2** (= DO_16..18) sáng. Nhấn lần nữa: tắt.\n"
                  "**b)** Bật servo, nhấn **START**: băng tải chạy. Tab **Thiết bị** → \"Thêm vật lên đầu băng tải\": vật tới cảm biến "
                  "thì băng tải dừng, IN#1 của robot (xem bảng Trạng thái I/O) = 1. Nhấn **STOP**: băng tải dừng.\n"
                  "**c)** START cũng chạy MPM001: mâm về zero (xoay chậm, khoảng 15 s). Về zero xong MPM002 tự chạy (chờ DI_12). "
                  "STOP dừng Motion.\n"
                  "**MPM002 \"không chạy\"?** MPM002 chỉ được gọi khi đủ 2 điều kiện: băng tải đang ở trạng thái chạy (MB000110 = 1, "
                  "tức đã nhấn START và chưa nhấn STOP) **và** mâm đã về zero xong (`A1.ZeroPointReturnCompleted` = 1). "
                  "Khi chạy, nó **đứng chờ** ở dòng `IOW YeuCau == 1`, nên mâm đứng yên là đúng. Mâm chỉ xoay 90° khi robot "
                  "phát xung OT#3 (DI_12) hoặc bạn ghi `MB000301` = 1 ở tab **Thanh ghi**.\n"
                  "Xem trạng thái: tab **MPE720 → Test Run**, dòng `Motion MPM002 (Rot)`: \"chạy, đang chờ điều kiện IOW\" là bình thường. "
                  "Nếu MPM001 báo ALARM (vd. nhấn START khi servo còn tắt) thì mâm không về zero và MPM002 không bao giờ chạy: "
                  "nhấn **Robot_ON** (DI_03) để xoá lỗi, bật servo rồi nhấn START lại.\n"
                  "**Đèn lỗi:** tắt servo (Servo_ON) rồi nhấn START → MPM001 báo lỗi (ZRN khi servo OFF) → Control Panel "
                  "**Q3** (= DO_19) nhấp nháy 1 Hz. Nhấn **Robot_ON** (DI_03) → hết nhấp nháy.\n"
                  "## Đọc hiểu ladder mẫu\n"
                  "- Lật trạng thái bằng cạnh lên: MB000101 = xung cạnh lên của DI_02, rồi MB000100 = MB000101 XOR MB000100:\n"
                  "```\n"
                  "LDP DI_02\n"
                  "OUT MB000101\n"
                  "LD MB000101\n"
                  "ANDN MB000100\n"
                  "LDN MB000101\n"
                  "AND MB000100\n"
                  "ORB\n"
                  "OUT MB000100\n"
                  "```\n"
                  "- Nhấp nháy: 2 timer T0, T1 500 ms nối vòng.\n"
                  "- `[A1.Alarm <> 0]` là tiếp điểm so sánh (đúng khi biểu thức đúng).\n"
                  "- Tab **Ladder → Sơ đồ thang (theo dõi)**: khi RUN, phần đang thông tô xanh, dễ thấy rung nào đang hoạt động.\n"
                  "## Lỗi hay gặp\n"
                  "- \"MSEE gọi MPM00x nhưng chưa có chương trình Motion\": tạo / nạp Motion trước.\n"
                  "- Khai báo struct sai tên kiểu: kiểu cho MSEE là `MSEE_DATA` (gõ MOTION_CALL cũng được). Không khai báo thì "
                  "lệnh MSEE tự tạo.",
         "samples": [("Trọn bộ phần 1: Ladder H01 + MPM001 + MPM002", "mcset", MCSET_BAI3_P1, None, "P1"),
                     ("Ladder – YC 1.3 (cần có MPM001, MPM002)", "ladder", LADDER_BAI3_YC13, None, "H01")]},
        {"id": "b3.21", "title": "YC 2.1 – Giới hạn mềm B1, C1",
         "task": 'Đặt giới hạn mềm rồi **Save to Flash**, tắt / bật nguồn MC:\n- B1: +1 mm / −280 mm.\n- C1: +1 mm / −60 mm.',
         "guide": '## Kiến thức\nThanh trượt cần giới hạn hành trình. Cảm biến P-OT / N-OT của lab nối vào MC chứ không vào servopack, nên dùng giới hạn mềm. |giới hạn mềm| luôn nhỏ hơn |vị trí cảm biến OT|.\n'
                  "## Các bước\n"
                  "1) Tab **MPE720** → **STOP** (không sửa thông số khi MC đang chạy máy).\n"
                  "2) **Module Configuration** → SVC → Trục **B1**: soft_on = True, soft_pos = 1, soft_neg = −280 "
                  "(bấm đúp vào ô Giá trị, Enter).\n"
                  "3) Trục **C1**: soft_on = True, soft_pos = 1, soft_neg = −60.\n"
                  "4) Bấm **Save to Flash + tắt / bật nguồn MC**. Nhật ký báo đã ghi; mọi trục mất gốc toạ độ (chưa về zero).\n"
                  "## Kết quả mong đợi\n"
                  "Giới hạn chỉ có hiệu lực sau khi về zero (YC 2.2). Khi đó lệnh MOV vượt giới hạn: trục dừng đúng tại giới hạn, "
                  "`B1.Alarm` khác 0, đèn DO_19 nhấp nháy. Xoá lỗi bằng `B1.AlarmClear` (cạnh lên) hoặc cạnh lên DI_31 ở ladder mẫu.\n"
                  "## Vì sao cần\n"
                  "Cữ chặn cơ khí: B khoảng −292 … +10 mm, C khoảng −72 … +10 mm (toạ độ so với zero). Chạm cữ thì mô phỏng báo "
                  "overtravel và tắt servo, giống máy thật bị đâm.\n"
                  "Mẫu \"Trọn bộ phần 2\" ở YC 2.3 đã kèm sẵn giới hạn mềm này."},
        {"id": "b3.22", "title": "YC 2.2 – MPM001: về zero C1 rồi B1 (kiểu 19), đèn DO-25, DO-26",
         "task": '- Thêm vào **MPM001**: về zero trục **C1 trước**, rồi **B1** (cách 19).\n- B1, C1: Creep 20 mm/s, Speed Reference 20 mm/s, Travel Distance 0.\n- Đèn **DO_25** (B) và **DO_26** (C) báo về zero xong.',
         "guide": "## Motion MPM001 mới\n"
                  "```\n"
                  "VAR;\n"
                  "END_VAR;\n"
                  "ABS;\n"
                  "ZRN [C1]0;\n"
                  "ZRN [B1]0;\n"
                  "ZRN [A1]0;\n"
                  "END;\n"
                  "```\n"
                  "Mỗi ZRN chờ trục về xong mới sang lệnh kế, nên C1 chắc chắn xong trước B1.\n"
                  "## Ladder: tín hiệu zero và đèn\n"
                  "Thêm vào ladder H01 (A1 → DO_24 dùng ở YC 2.4):\n"
                  "```\n"
                  "// tin hieu zero: C1 = DI_09, B1 = DI_06 (Bang 1)\n"
                  "LD DI_09\n"
                  "OUT C1.ZeroPointReturn.InputSignal\n"
                  "LD DI_06\n"
                  "OUT B1.ZeroPointReturn.InputSignal\n"
                  "// den bao ve zero xong\n"
                  "LD B1.ZeroPointReturnCompleted\n"
                  "OUT DO_25\n"
                  "LD C1.ZeroPointReturnCompleted\n"
                  "OUT DO_26\n"
                  "```\n"
                  "## Chú ý: số DI của cảm biến zero\n"
                  "Đề ghi B1 = DI-08, C1 = DI-04, nhưng **Bảng 1** ghi HOME_B = **DI_06**, HOME_C = **DI_09** (DI_04 là POT_B, DI_08 là NOT_C). "
                  "Mô phỏng nối theo Bảng 1. Trên máy thật hãy hỏi cán bộ hướng dẫn.\n"
                  "## Kiểm tra\n"
                  "Nạp \"Trọn bộ phần 2\" (YC 2.3) → RUN → Servo_ON → bật công tắc **I0 của I/O Box** (DI_24). C1 đi lên trước, "
                  "rồi B1 chạy về phía mâm, rồi mâm xoay. Đèn **I/O Box Q0, Q1, Q2** (DO_24, 25, 26) sáng lần lượt khi từng trục xong. "
                  "Xong thì tắt DI_24.",
         "samples": [("Motion MPM001 – YC 2.2", "motion", MOTION_BAI3_MPM001_B, None, "MPM001")]},
        {"id": "b3.23", "title": "YC 2.3 – MPM002 phối hợp mâm xoay + thanh trượt; ladder DI-24/25/26/31",
         "task": '**a)** Thêm vào **MPM002**: C1 tới GL100, B1 tới GL200 → chờ DI_12 → mâm xoay 90° → C1 xuống GL102, bật nam châm DO_05, lên GL100 → B1 tới GL202 → C1 xuống GL104, tắt nam châm, lên GL100 → B1 về GL200 → lặp lại từ bước chờ.\n**b)** Ladder: bật **DI_24** → chạy MPM001 (về zero).\n**c)** Ladder: **DI_25** bật chạy / tắt dừng MPM002; **DI_26** bật tạm dừng / tắt chạy tiếp; lỗi → DO_19 nhấp nháy; cạnh lên **DI_31** reset lỗi.',
         "guide": "## Nạp và chạy cả hệ thống (băng tải → robot → mâm → thanh trượt → khay)\n"
                  "1) Mẫu **\"Trọn bộ phần 2\"** → **Nạp vào MP3300** (ladder H01 + MPM001 + MPM002 + giới hạn mềm B1, C1).\n"
                  "2) Nạp JOB robot ở **YC 3** (nút Nạp vào robot). Robot: Mode **PLAY** → SERVO ON READY → **START**.\n"
                  "3) Tab **MPE720** → **RUN**. Tab **Control Panel & I/O**: nhấn **Servo_ON** (Q0..Q2 sáng).\n"
                  "4) Bật **I/O Box I0** (DI_24): về zero, chờ I/O Box Q0..Q2 sáng, rồi tắt I0.\n"
                  "5) Bật **I/O Box I1** (DI_25): MPM002 chạy, C1 lên GL100, B1 tới GL200 (trên mâm).\n"
                  "6) Nhấn **START** trên Control Panel: băng tải chạy. Tab **Thiết bị** tick \"Tự cấp vật\".\n"
                  "## Kết quả mong đợi\n"
                  "Robot gắp vật ở băng tải đặt lên mâm, báo OT#3 → mâm xoay 90° → C1 xuống hút vật (MAG2) → lên → B1 sang khay → "
                  "C1 xuống thả → lên → B1 về. Vật nằm trong khay.\n"
                  "## Thử từng điều khiển\n"
                  "- Bật **I2** (DI_26) khi đang chạy: chương trình tạm dừng (lệnh di chuyển đang chạy dở vẫn chạy hết rồi đứng yên, "
                  "không sang lệnh kế); tắt I2: chạy tiếp từ chỗ dừng.\n"
                  "- Tắt **I1** (DI_25): MPM002 dừng hẳn (bật lại thì chạy từ đầu).\n"
                  "- Tạo lỗi: khi MPM002 đang chạy, Thanh ghi ghi GL00202 = −3000 → lần tới B1 dừng ở giới hạn mềm −280 mm, "
                  "Control Panel Q3 (DO_19) nhấp nháy. "
                  "Sửa lại GL00202, bật-tắt **I7** (DI_31) để reset.\n"
                  "## Đọc hiểu mẫu\n"
                  "- MPM002 gán GL00100… ở đầu chương trình (giá trị tìm ở YC 2.4). Đơn vị 0.1 mm: −2650 = −265 mm.\n"
                  "- `Mag2 : DO_05;` trong VAR đặt tên cho đầu ra nam châm. `TIM1MS T300` chờ nam châm hút / nhả.\n"
                  "- Pause là mức (giữ ON = tạm dừng), Run / Stop / AlarmReset là cạnh lên.\n"
                  "## Thanh trượt chạy chậm?\n"
                  "`MOV` chạy với **Speed reference** của trục: B1, C1 đặt 20 mm/s theo đề, nên từ lúc hút vật tới lúc thả vào khay "
                  "mất khoảng 19 s. Muốn nhanh hơn, chọn một trong hai cách:\n"
                  "- Tab **MPE720 → Module Configuration → SVC**, chọn trục B1 rồi C1: sửa `speed` = 100 và `accel` = 500. "
                  "Thời gian hút → thả giảm còn khoảng 4–5 s (đã thử trên mô phỏng, hệ thống vẫn chạy đúng).\n"
                  "- Hoặc giữ thông số, đổi lệnh di chuyển B1 trong MPM002 sang `MVS` có tốc độ `F` (đơn vị tham chiếu / phút; "
                  "F60000 = 6000 mm/phút = 100 mm/s):\n"
                  "```\n"
                  "MVS [B1]GL00202 F60000;\n"
                  "MVS [B1]GL00200 F60000;\n"
                  "```\n"
                  "Robot chậm thì tăng tốc trong JOB: `VJ=` (% tốc độ khớp, vd. VJ=50.00) cho MOVJ và `V=` (mm/s, vd. V=150.0) cho MOVL; "
                  "khi chạy từng điểm bằng FWD / BWD, chọn MANUAL SPEED = HIGH trên tay dạy.",
         "samples": [("Trọn bộ phần 2: Ladder H01 + MPM001 + MPM002 + giới hạn mềm", "mcset", MCSET_BAI3_P2, None, "P2"),
                     ("Motion MPM002 – YC 2.3a", "motion", MOTION_BAI3_MPM002_B, None, "MPM002"),
                     ("Ladder – YC 2.3b, c (cần có MPM001, MPM002)", "ladder", LADDER_BAI3_YC23, None, "H01")]},
        {"id": "b3.24", "title": "YC 2.4 – Test Run tìm toạ độ GL100, GL102, GL104, GL200, GL202",
         "task": '- Dùng **Test Run** jog từng trục (≤ 10 mm/s) để đo toạ độ **GL100, GL102, GL104** (C1) và **GL200, GL202** (B1).\n- Ghi vào bảng, gán vào chương trình.\n- **Luôn đưa C1 lên chỗ an toàn rồi mới chạy B1.**',
         "guide": "## Các bước trên mô phỏng\n"
                  "1) Như YC 2.3 bước 1–4: về zero xong (I/O Box Q0..Q2 sáng). Nhấn Servo_ON lần nữa để tắt servo, tắt I0 (DI_24).\n"
                  "2) Tab **MPE720 → Ladder**: chuột phải H01 → **Enable / Disable** (cây hiện \"(Disable)\"). Hoặc bấm **STOP**.\n"
                  "3) Tab con **Test Run**: chọn trục **C1** → tick **Enable (Servo ON)** → Tốc độ jog 5 → **Set**.\n"
                  "4) Giữ **Backward** để C1 đi xuống (âm), **Forward** để đi lên. Nhìn hình 3D (bấm **Bên** / **Trước** để thấy rõ độ cao) "
                  "và bảng dưới nút: vị trí theo mm và theo đơn vị tham chiếu 0.1 mm.\n"
                  "5) Đưa C1 lên cao (GL100) rồi mới chọn B1 jog sang trên mâm (GL200) và trên khay (GL202). "
                  "Đưa C1 xuống chạm vật trên mâm (GL102) và xuống trên khay (GL104).\n"
                  "6) Bấm **Kết thúc Test Run**, Enable lại H01, sửa các dòng `GL00100 = …;` ở đầu MPM002.\n"
                  "## Giá trị tham khảo trên mô phỏng (0.1 mm)\n"
                  "GL100 = 0, GL102 = −580, GL104 = −400, GL200 = 0, GL202 = −2650. Máy thật sẽ khác, phải tự đo.\n"
                  "## Lưu ý\n"
                  "- Test Run bị từ chối khi MC đang RUN mà còn ladder Enable (giống MPE720).\n"
                  "- Jog quá cữ chặn cơ khí hoặc cho B1 chạy khi C1 đang thấp sẽ va chạm: trục dừng, báo alarm → bấm **Alarm Clear**.\n"
                  "- Kẹt hẳn thì dùng nút **⟲ Reset hệ thống** (trục về vị trí lúc bật máy, chương trình giữ nguyên)."},
        {"id": "b3.3", "title": "YC 3 – Chương trình robot như Bài 2",
         "task": 'Dùng lại chương trình robot Bài 2: gắp vật ở băng tải, đặt lên mâm, phát xung **OT#3** 100 ms báo MC, lặp lại.',
         "guide": "1) Chọn mẫu → **Nạp vào robot** (nạp JOB, dạy sẵn điểm P000..P005, bày 1 vật trên băng tải).\n"
                  "2) Kiểm tra điểm: Mode TEACH, mở JOB, đặt con trỏ vào dòng MOV, giữ SPACE + giữ FWD (tốc độ LOW).\n"
                  "3) Chạy: Mode **PLAY** → **SERVO ON READY** → **START** (cycle AUTO).\n"
                  "4) Robot chỉ gắp khi IN#1 = 1 (DO_01: vật chắn cảm biến băng tải) và IN#2 = 0. Ở Bài 3 ladder mẫu không dùng IN#2.\n"
                  "Xung OT#3 đi vào DI_12 của MC → MPM002 xoay mâm.",
         "samples": [("INFORM – như Bài 2", "inform", JOBS_BAI2, "points_bai2", "CONV")]},
        {"id": "b3.bc", "title": "Báo cáo Bài 3",
         "task": 'Chương trình robot, ladder, Motion, hình ảnh / video, trả lời câu hỏi chuẩn bị, nhận xét, kết luận.',
         "guide": "- Lưu toàn bộ: Tệp → Lưu dự án (JOB, điểm P, ladder, Motion, thông số trục).\n"
                  "- Ảnh ladder: tab Ladder → Sơ đồ thang khi đang RUN (thấy phần đang thông). Ảnh Motion: tab Danh sách lệnh.\n"
                  "- Video: dùng Win+Alt+R (Xbox Game Bar) quay lúc hệ thống chạy trọn vòng băng tải → robot → mâm → khay.\n"
                  "- Ghi bảng toạ độ GL tìm được ở YC 2.4 và giải thích vì sao phải về zero C1 trước B1."},
    ]},
    {"lab": 4, "title": "Bài 4 – Giao tiếp robot và máy tính (Qt C++)", "items": [
        {"id": "b4.cb", "title": "Chuẩn bị 3.1 – 3.2: thư viện YRC Ethernet (UDP, Command Generator, Communication control)",
         "task": "Viết thư viện giao tiếp gồm 3 khối:\n"
                 "- **UDP Connection**: mở cổng UDP, gửi lệnh, nhận trả lời.\n"
                 "- **Command Generator**: tạo khung lệnh từ header mặc định (đổi Command, Instance, Attribute, Service, data).\n"
                 "- **Communication control**: API cho giao diện (YRCOnServo, YRCReadPosition…), xử lý trả lời trong `OnYRCDataCallback`.",
         "guide": "## Cài Qt (một lần)\n"
                  "1) Tải **Qt Online Installer** (bản Open Source, cần tài khoản Qt miễn phí).\n"
                  "2) Custom installation → tích **Qt 6.x → MinGW 64-bit**, **Build Tools → MinGW 64-bit, CMake, Ninja**, **Qt Creator**.\n"
                  "Chi tiết có ảnh: file `client_qt/HUONG_DAN_QT.md`.\n"
                  "## Mở project mẫu\n"
                  "Qt Creator → File → Open File or Project → `client_qt/YRCClient/CMakeLists.txt` → chọn kit MinGW → Configure → Run.\n"
                  "## 3 khối nằm ở đâu\n"
                  "- `udpconnection.cpp`: `ConnectMotoman`, `SendCommand`, nhận gói bằng tín hiệu `readyRead` (Qt không cần thread riêng như C#).\n"
                  "- `yrccommand.cpp`: `defaultHeader`, `build`, `setServoOn`, `moveCartesian`…\n"
                  "- `yrccommunication.cpp`: ghi mã lệnh theo request ID (byte 11) vào `request_code[]`, `OnYRCDataCallback` dựa vào đó "
                  "để biết gói trả lời thuộc lệnh nào.\n"
                  "## Robot ảo\n"
                  "IP **127.0.0.1**, Port **10040**. Robot phải ở Mode **REMOTE** (tab Bộ lập trình) thì mới nhận lệnh servo / di chuyển.",
         "samples": [("Qt C++ – thư viện YRCCommunication", "cpp", CPP_BAI4_LIB, None, None)]},
        {"id": "b4.1", "title": "YC 1 – Giao diện Qt theo mẫu",
         "task": "Làm giao diện theo hình mẫu trong tài liệu, gồm 6 khung: **Connection, Basic control, Current Position, "
                 "Set Position, Incremental Position, Get Joint / Calculate Forward kinematic**.",
         "guide": "## Các bước\n"
                  "1) Trong Qt Creator bấm đúp `mainwindow.ui` để mở **Qt Designer**.\n"
                  "2) Kéo **Group Box** cho 6 khung, bên trong dùng **Grid Layout**.\n"
                  "3) Thêm Label, **Line Edit** (ô số), **Push Button**, **Radio Button** (Link Abs / Line Abs / Line Inc; XYZ / RPY), "
                  "**Horizontal Slider** (khoảng cách, tốc độ).\n"
                  "4) Đặt **objectName** dễ hiểu (vd. `btn_Connect`, `txt_xAxis`) vì code dùng tên này.\n"
                  "5) Ctrl+R để chạy xem giao diện.\n"
                  "## Mẫu\n"
                  "`client_qt/YRCClient/mainwindow.ui` đã làm đủ 6 khung, thêm khung nhật ký gói tin hex."},
        {"id": "b4.21", "title": "4.2.1 – Kết nối, Servo on / off",
         "task": "- Nút **Connect**: tạo đối tượng YRCCommunication với IP, port; bật các timer cập nhật giao diện.\n"
                 "- Nút **ON Servo / OFF Servo**: gọi YRCOnServo / YRCOffServo.",
         "guide": "## Lệnh Ethernet\n"
                  "Servo: Command **0x83**, Instance **2**, Attribute 1, Service **0x10**, data 4 byte = **1** (bật) / **2** (tắt).\n"
                  "## Thử với robot ảo\n"
                  "1) YaskawaLabSim: Mode Switch = **REMOTE**.\n"
                  "2) Client: 127.0.0.1 : 10040 → **Connect**. Robot Status hiện `REMOTE | Servo OFF | Stop`.\n"
                  "3) **ON Servo** → đèn SERVO ON trên bộ lập trình ảo sáng, nút đổi thành OFF Servo.\n"
                  "## Lỗi hay gặp\n"
                  "- Added status **0x2100**: robot chưa ở REMOTE.\n"
                  "- Không có trả lời: sai IP / port, hoặc YaskawaLabSim chưa mở.",
         "samples": [("Qt C++ – xử lý nút", "cpp", CPP_BAI4_GUI, None, None)]},
        {"id": "b4.22", "title": "4.2.2 – Di chuyển tới vị trí cho trước (tuyệt đối)",
         "task": "Nút **Set Position**: gọi `YRCMoveCartesian` với hệ toạ độ, kiểu di chuyển (Link Abs = MOVJ, Line Abs = MOVL), "
                 "kiểu tốc độ, tốc độ, vị trí X Y Z và hướng Rx Ry Rz.",
         "guide": "## Lệnh 0x8A (26 số 32 bit)\n"
                  "Instance **1** = MOVJ, **2** = MOVL. Data: robot no (1), station (0), kiểu tốc độ, tốc độ, hệ toạ độ, "
                  "X Y Z (đơn vị **µm**), Rx Ry Rz (đơn vị **0.0001°**), 2 số dự trữ, type, expanded type, tool, user frame, 3 trục đế, 6 trục trạm.\n"
                  "- Kiểu tốc độ: 0 = % khớp (0.01 %), 1 = V (0.1 mm/s), 2 = VR (0.1 °/s).\n"
                  "- Hệ toạ độ: 16 = đế, 17 = robot, 18 = user, 19 = dụng cụ.\n"
                  "## Thử\n"
                  "Servo ON, nhập X = 200, Y = 50, Z = 150, Roll = 180, Pitch = 0, Yaw = 0, Speed = 50, chọn **Line Abs**, bấm **Set Position**. "
                  "Current Position phải về đúng các số đó."},
        {"id": "b4.23", "title": "4.2.3 – Di chuyển tăng tiến theo từng trục",
         "task": "Các nút **− / +** của khung Incremental Position: robot đi thêm một khoảng (thanh trượt DISTANCE) theo một trục, "
                 "tốc độ theo thanh trượt SPEED. Như 4.2.2 nhưng đổi Absolute thành **Incremental**.",
         "guide": "## Cách làm\n"
                  "Lệnh 0x8A **instance 3** (MOVL tăng tiến). Vị trí chỉ có 1 số khác 0, ví dụ +Z 10 mm: {0, 0, 10, 0, 0, 0}.\n"
                  "- Trục X Y Z: tốc độ kiểu V (mm/s). Trục Roll Pitch Yaw: kiểu VR (°/s).\n"
                  "- Hệ **Base** (17): đi theo trục của đế. Hệ **Tool** (19): đi theo hướng dụng cụ.\n"
                  "## Thử\n"
                  "Đặt DISTANCE 10 mm, bấm **Z +** → Current Position Z tăng đúng 10."},
        {"id": "b4.24", "title": "4.2.4 – Đọc toạ độ không gian",
         "task": "Gọi `YRCReadPosition` và cập nhật 6 ô **X Y Z Roll Pitch Yaw** của Current Position (nút Get Position và tự cập nhật bằng timer).",
         "guide": "## Lệnh\n"
                  "0x75, instance **101**, service 0x01. Trả về 13 số: kiểu dữ liệu, form, tool, user frame, extended form, "
                  "**X Y Z (µm)**, **Rx Ry Rz (0.0001°)**, trục 7, 8.\n"
                  "## Lưu ý\n"
                  "Trả lời đến bất đồng bộ: hàm đọc chỉ gửi lệnh; giá trị cập nhật trong `OnYRCDataCallback` rồi phát tín hiệu cho giao diện. "
                  "Toạ độ trả về là điểm cuối **dụng cụ** (nam châm 45 mm), không phải mặt bích."},
        {"id": "b4.25", "title": "4.2.5 – Đọc toạ độ khớp (xung) và đổi sang độ",
         "task": "Nút **Get Joints**: đọc góc 6 khớp theo **xung**, đổi ra **độ** theo tỉ lệ:\n"
                 "S 34816/30, L 102400/90, U 51200/90, R B T 10204/30 (xung / độ).",
         "guide": "## Lệnh\n"
                  "0x75, instance **1**: 6 số đầu sau phần mô tả là xung S L U R B T.\n"
                  "## Đổi đơn vị\n"
                  "góc (độ) = xung ÷ (xung/độ). Ví dụ L = 22756 xung → 22756 ÷ (102400/90) = 20.00°.\n"
                  "## Kiểm tra\n"
                  "So với bảng Khớp (độ) / Xung trên tab Bộ lập trình của YaskawaLabSim.",
         "samples": [("Qt C++ – đổi xung và động học thuận", "cpp", CPP_BAI4_FK, None, None)]},
        {"id": "b4.26", "title": "4.2.6 – Động học thuận, kiểm chứng với toạ độ đọc được",
         "task": "Nút **Calculate FK**: từ 6 góc khớp ở 4.2.5 tính toạ độ X Y Z Rx Ry Rz của điểm cuối, so với toạ độ đọc ở 4.2.4.",
         "guide": "## Mô hình (mm)\n"
                  "T = Rz(S) · Tr(20, 0, 103) · Ry(L) · Tr(0, 0, 165) · Ry(−U) · Rx(R) · Tr(165, 0, 0) · Ry(B) · Rx(T) · Tr(40, 0, 0) "
                  "· Ry(90) · Rz(180) · Tr(0, 0, dụng cụ).\n"
                  "Hướng theo Yaskawa: R = Rz(Rz) · Ry(Ry) · Rx(Rx).\n"
                  "## Thử\n"
                  "Get Position → Get Joints → Calculate FK. Dòng dưới cùng báo sai lệch, với robot ảo khoảng **0.003 mm** "
                  "(chỉ do làm tròn xung). Ô Tool = 45 mm; đặt 0 để tính mặt bích.\n"
                  "## Sai lệch lớn thì kiểm tra\n"
                  "Đơn vị độ / radian, chiều dương khớp U (dấu trừ), thứ tự nhân ma trận, chiều dài dụng cụ."},
        {"id": "b4.bc", "title": "Báo cáo Bài 4",
         "task": "Chương trình giao diện, hình ảnh / video kết quả, trả lời câu hỏi, nhận xét, kết luận.",
         "guide": "- Ảnh giao diện lúc đang kết nối (Robot Status có REMOTE | Servo ON).\n"
                  "- Ảnh khung Ethernet log: một gói gửi và gói trả lời, giải thích từng trường.\n"
                  "- Bảng so sánh FK tính được với toạ độ robot ở vài tư thế khác nhau."},
    ]},
]


POINT_FUNCS = {"points_bai1": points_bai1, "points_bai2": points_bai2}


def all_ids():
    return [it["id"] for lab in TASKS for it in lab["items"]]
