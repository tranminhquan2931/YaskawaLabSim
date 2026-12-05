// constants.h - cac hang so cua giao thuc High-Speed Ethernet Server (YRC1000micro)
// Ten hang so dat giong doan ma C# trong tai lieu Bai 4 (Constant.CMD_...).
#pragma once
#include <QtGlobal>

namespace Constant {

// ---------------- Vi tri cac truong trong goi tin (byte offset)
// Header 32 byte: "YERC"(0..3) | header size(4..5) | data size(6..7) | reserve1(8) | division(9)
//                 | ACK(10) | request ID(11) | block no(12..15) | reserve2 "99999999"(16..23)
// Gui:  command no(24..25) | instance(26..27) | attribute(28) | service(29) | padding(30..31)
// Nhan: service(24) | status(25) | added status size(26) | padding(27) | added status(28..29) | padding(30..31)
constexpr int HEADER_SIZE        = 32;
constexpr int CMD_DATA_SIZE      = 6;    // 2 byte
constexpr int CMD_ACK            = 10;
constexpr int CMD_REQUEST_ID     = 11;
constexpr int CMD_ID_ADDRESS     = 24;   // command no (2 byte)
constexpr int CMD_INSTANCE       = 26;   // 2 byte
constexpr int CMD_ATTRIBUTE      = 28;
constexpr int CMD_SERVICE        = 29;
constexpr int DATA_BYTE0         = 32;   // byte dau tien cua data part
constexpr int RES_SERVICE        = 24;
constexpr int RES_STATUS         = 25;
constexpr int RES_ADDED_STATUS   = 28;   // 2 byte
constexpr int MAX_DATA_SIZE      = 479;

// ---------------- Command No
constexpr quint16 CMD_ID_ALARM_READ      = 0x70;
constexpr quint16 CMD_ID_STATUS_READING  = 0x72;
constexpr quint16 CMD_ID_READ_ROBOT_POS  = 0x75;
constexpr quint16 CMD_ID_IO              = 0x78;
constexpr quint16 CMD_ID_ALARM_RESET     = 0x82;
constexpr quint16 CMD_ID_SERVO_ON        = 0x83;   // HOLD / servo / HLOCK dung chung 0x83
constexpr quint16 CMD_ID_SERVO_OFF       = 0x83;
constexpr quint16 CMD_ID_MOVE_CARTESIAN  = 0x8A;
constexpr quint16 CMD_ID_MOVE_PULSE      = 0x8B;

// ---------------- Service
constexpr quint8 SERVICE_GET_ALL     = 0x01;   // Get_Attribute_All
constexpr quint8 SERVICE_SET_ALL     = 0x02;   // Set_Attribute_All
constexpr quint8 SERVICE_GET_SINGLE  = 0x0E;   // Get_Attribute_Single
constexpr quint8 SERVICE_SET_SINGLE  = 0x10;   // Set_Attribute_Single

// ---------------- Servo (0x83)
constexpr quint16 CMD_HEADER_HOLD_INSTANCE       = 1;
constexpr quint16 CMD_HEADER_SERVO_INSTANCE_ON   = 2;   // instance 2 = servo
constexpr quint8  CMD_HEADER_SERVO_ATTRIBUTE     = 1;
constexpr quint8  CMD_HEADER_SERVO_SERVICE       = SERVICE_SET_SINGLE;
constexpr qint32  CMD_DATA_SERVO_ON              = 1;
constexpr qint32  CMD_DATA_SERVO_OFF             = 2;

// ---------------- Doc vi tri (0x75)
constexpr quint16 CMD_HEADER_READ_POS_PULSE      = 1;     // robot 1, toa do xung
constexpr quint16 CMD_HEADER_READ_POS_CARTESIAN  = 101;   // robot 1, toa do Descartes (he de)
constexpr bool READ_POSITION_PULSE     = false;
constexpr bool READ_POSITION_CARTESIAN = true;

// ---------------- Di chuyen (0x8A / 0x8B)
constexpr quint16 CMD_HEADER_MOVE_INSTANCE_LINK_ABSOLUTE      = 1;   // MOVJ toi diem tuyet doi
constexpr quint16 CMD_HEADER_MOVE_INSTANCE_STRAIGHT_ABSOLUTE  = 2;   // MOVL toi diem tuyet doi
constexpr quint16 CMD_HEADER_MOVE_INSTANCE_STRAIGHT_INCREMENT = 3;   // MOVL tang tien
constexpr quint8  CMD_HEADER_MOVE_ATTRIBUTE = 1;
constexpr quint8  CMD_HEADER_MOVE_SERVICE   = SERVICE_SET_ALL;
constexpr qint32  CMD_DATA_MOVE_SPEED_TYPE_LINK_SPEED = 0;   // % toc do khop, don vi 0.01 %
constexpr qint32  CMD_DATA_MOVE_SPEED_TYPE_V_SPEED    = 1;   // toc do thang V, don vi 0.1 mm/s
constexpr qint32  CMD_DATA_MOVE_SPEED_TYPE_VR_SPEED   = 2;   // toc do quay VR, don vi 0.1 do/s
constexpr qint32  CMD_DATA_MOVE_COORDINATE_BASE  = 16;
constexpr qint32  CMD_DATA_MOVE_COORDINATE_ROBOT = 17;
constexpr qint32  CMD_DATA_MOVE_COORDINATE_USER  = 18;
constexpr qint32  CMD_DATA_MOVE_COORDINATE_TOOL  = 19;
constexpr int MOVE_CARTESIAN_WORDS = 26;   // 0x8A: 26 so nguyen 32 bit
constexpr int MOVE_PULSE_WORDS     = 22;   // 0x8B: 22 so nguyen 32 bit

// ---------------- I/O (0x78)
constexpr quint16 CMD_HEADER_IO_GENERAL_OUTPUT = 1001;   // OT#1..8 (ghi duoc tren MO PHONG; tu that chi ghi network input 2701..)

// ---------------- Trang thai (0x72) data 1 / data 2
constexpr quint32 ST1_STEP = 0x01, ST1_1CYCLE = 0x02, ST1_AUTO = 0x04, ST1_RUNNING = 0x08,
                  ST1_TEACH = 0x20, ST1_PLAY = 0x40, ST1_REMOTE = 0x80;
constexpr quint32 ST2_HOLD_PP = 0x02, ST2_HOLD_EXT = 0x04, ST2_HOLD_CMD = 0x08,
                  ST2_ALARM = 0x10, ST2_ERROR = 0x20, ST2_SERVO_ON = 0x40;

// ---------------- Ty le xung / do (bang trong muc 4.2.5)
constexpr double PULSE_PER_DEG[6] = {34816.0 / 30, 102400.0 / 90, 51200.0 / 90,
                                     10204.0 / 30, 10204.0 / 30, 10204.0 / 30};

}  // namespace Constant
