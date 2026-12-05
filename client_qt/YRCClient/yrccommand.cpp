#include "yrccommand.h"

#include <QtEndian>
#include <cmath>

#include "constants.h"

namespace YRCCommand {
using namespace Constant;

QByteArray defaultHeader(int dataSize) {
    QByteArray h(HEADER_SIZE, 0);
    h.replace(0, 4, "YERC");                                   // identifier
    qToLittleEndian<quint16>(HEADER_SIZE, h.data() + 4);       // header size = 0x20
    qToLittleEndian<quint16>(quint16(dataSize), h.data() + CMD_DATA_SIZE);
    h[8] = 3;                                                   // reserve 1
    h[9] = 1;                                                   // processing division: 1 = robot control
    h[CMD_ACK] = 0;                                             // 0 = yeu cau
    h.replace(16, 8, "99999999");                               // reserve 2
    return h;
}

QByteArray build(quint8 requestId, quint16 cmd, quint16 instance, quint8 attribute, quint8 service,
                 const QByteArray &data) {
    QByteArray f = defaultHeader(data.size()) + data;
    f[CMD_REQUEST_ID] = char(requestId);
    qToLittleEndian<quint16>(cmd, f.data() + CMD_ID_ADDRESS);
    qToLittleEndian<quint16>(instance, f.data() + CMD_INSTANCE);
    f[CMD_ATTRIBUTE] = char(attribute);
    f[CMD_SERVICE] = char(service);
    return f;
}

QByteArray i32(const QVector<qint32> &v) {
    QByteArray d(v.size() * 4, 0);
    for (int i = 0; i < v.size(); ++i)
        qToLittleEndian<qint32>(v[i], d.data() + 4 * i);
    return d;
}

QByteArray setServoOn(quint8 requestId) {
    return build(requestId, CMD_ID_SERVO_ON, CMD_HEADER_SERVO_INSTANCE_ON, CMD_HEADER_SERVO_ATTRIBUTE,
                 CMD_HEADER_SERVO_SERVICE, i32({CMD_DATA_SERVO_ON}));
}

QByteArray setServoOff(quint8 requestId) {
    return build(requestId, CMD_ID_SERVO_OFF, CMD_HEADER_SERVO_INSTANCE_ON, CMD_HEADER_SERVO_ATTRIBUTE,
                 CMD_HEADER_SERVO_SERVICE, i32({CMD_DATA_SERVO_OFF}));
}

QByteArray setHold(quint8 requestId, bool on) {
    return build(requestId, CMD_ID_SERVO_ON, CMD_HEADER_HOLD_INSTANCE, 1, SERVICE_SET_SINGLE,
                 i32({on ? 1 : 2}));
}

QByteArray resetAlarm(quint8 requestId) {
    return build(requestId, CMD_ID_ALARM_RESET, 1, 1, SERVICE_SET_SINGLE, i32({1}));
}

QByteArray readStatus(quint8 requestId) {
    return build(requestId, CMD_ID_STATUS_READING, 1, 0, SERVICE_GET_ALL);
}

QByteArray readPositionCartesian(quint8 requestId) {
    return build(requestId, CMD_ID_READ_ROBOT_POS, CMD_HEADER_READ_POS_CARTESIAN, 0, SERVICE_GET_ALL);
}

QByteArray readPositionPulse(quint8 requestId) {
    return build(requestId, CMD_ID_READ_ROBOT_POS, CMD_HEADER_READ_POS_PULSE, 0, SERVICE_GET_ALL);
}

QByteArray moveCartesian(quint8 requestId, qint32 coordinate, quint16 moveType, qint32 speedType,
                         double speed, const double pos[6], qint32 toolNo, qint32 userNo) {
    QVector<qint32> v(MOVE_CARTESIAN_WORDS, 0);
    v[0] = 1;                                                   // robot no
    v[1] = 0;                                                   // station no
    v[2] = speedType;                                           // classification in speed
    v[3] = qint32(std::lround(speedType == CMD_DATA_MOVE_SPEED_TYPE_LINK_SPEED ? speed * 100 : speed * 10));
    v[4] = coordinate;
    for (int i = 0; i < 3; ++i) v[5 + i] = qint32(std::lround(pos[i] * 1000.0));    // um
    for (int i = 3; i < 6; ++i) v[5 + i] = qint32(std::lround(pos[i] * 10000.0));   // 0.0001 do
    // v[11], v[12] du tru; v[13] type (form); v[14] expanded type
    v[15] = toolNo;
    v[16] = userNo;
    // v[17..19] truc de, v[20..25] truc tram: 0
    return build(requestId, CMD_ID_MOVE_CARTESIAN, moveType, CMD_HEADER_MOVE_ATTRIBUTE, CMD_HEADER_MOVE_SERVICE,
                 i32(v));
}

QByteArray movePulse(quint8 requestId, double speedPercent, const qint32 pulses[6]) {
    QVector<qint32> v(MOVE_PULSE_WORDS, 0);
    v[0] = 1;
    v[1] = 0;
    v[2] = CMD_DATA_MOVE_SPEED_TYPE_LINK_SPEED;
    v[3] = qint32(std::lround(speedPercent * 100));
    for (int i = 0; i < 6; ++i) v[4 + i] = pulses[i];          // S L U R B T; v[10], v[11] = truc 7, 8
    return build(requestId, CMD_ID_MOVE_PULSE, CMD_HEADER_MOVE_INSTANCE_LINK_ABSOLUTE, CMD_HEADER_MOVE_ATTRIBUTE,
                 CMD_HEADER_MOVE_SERVICE, i32(v));
}

QByteArray writeGeneralOutput(quint8 requestId, quint8 bits) {
    return build(requestId, CMD_ID_IO, CMD_HEADER_IO_GENERAL_OUTPUT, 1, SERVICE_SET_SINGLE,
                 QByteArray(1, char(bits)));
}

}  // namespace YRCCommand
