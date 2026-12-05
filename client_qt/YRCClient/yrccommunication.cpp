#include "yrccommunication.h"

#include <QtEndian>

#include "constants.h"
#include "yrccommand.h"

using namespace Constant;

YRCCommunication::YRCCommunication(const QHostAddress &ip, quint16 port, quint16 localPort, QObject *parent)
    : QObject(parent), m_ip(ip), m_port(port), m_localPort(localPort) {
    connect(&m_udp, &UDPConnection::dataReceived, this, &YRCCommunication::OnYRCDataCallback);
}

YRCCommunication::~YRCCommunication() { m_udp.CloseMotoman(); }

bool YRCCommunication::YRCConnect() { return m_udp.ConnectMotoman(m_ip, m_port, m_localPort); }
bool YRCCommunication::YRCDisconnect() { return m_udp.CloseMotoman(); }

bool YRCCommunication::send(const QByteArray &frame, quint16 cmd, const QString &name, bool readType) {
    if (!m_udp.isOpen())
        return false;
    quint8 id = request_id_index;
    QByteArray f = frame;
    f[CMD_REQUEST_ID] = char(id);
    if (m_udp.SendCommand(f) != f.size())
        return false;
    request_code[id] = cmd;
    read_pos_type[id] = readType;
    request_name[id] = name;
    request_id_index++;                       // quint8: tu quay vong 255 -> 0
    emit frameLog(QStringLiteral("TX"), name, toHex(f));
    return true;
}

bool YRCCommunication::YRCOnServo() {
    return send(YRCCommand::setServoOn(request_id_index), CMD_ID_SERVO_ON, "Servo ON");
}

bool YRCCommunication::YRCOffServo() {
    return send(YRCCommand::setServoOff(request_id_index), CMD_ID_SERVO_OFF, "Servo OFF");
}

bool YRCCommunication::YRCHold(bool on) {
    return send(YRCCommand::setHold(request_id_index, on), CMD_ID_SERVO_ON, on ? "Hold ON" : "Hold OFF");
}

bool YRCCommunication::YRCResetAlarm() {
    return send(YRCCommand::resetAlarm(request_id_index), CMD_ID_ALARM_RESET, "Alarm reset");
}

bool YRCCommunication::YRCReadStatus() {
    return send(YRCCommand::readStatus(request_id_index), CMD_ID_STATUS_READING, "Read status");
}

bool YRCCommunication::YRCReadPosition() {
    return send(YRCCommand::readPositionCartesian(request_id_index), CMD_ID_READ_ROBOT_POS, "Read position",
                READ_POSITION_CARTESIAN);
}

bool YRCCommunication::YRCReadPositionPulse() {
    return send(YRCCommand::readPositionPulse(request_id_index), CMD_ID_READ_ROBOT_POS, "Read pulse",
                READ_POSITION_PULSE);
}

bool YRCCommunication::YRCMoveCartesian(qint32 coordinate, quint16 moveType, qint32 speedType, double speed,
                                        const double pos[6]) {
    return send(YRCCommand::moveCartesian(request_id_index, coordinate, moveType, speedType, speed, pos),
                CMD_ID_MOVE_CARTESIAN, "Move cartesian");
}

bool YRCCommunication::YRCMovePulse(double speedPercent, const qint32 pulses[6]) {
    return send(YRCCommand::movePulse(request_id_index, speedPercent, pulses), CMD_ID_MOVE_PULSE, "Move pulse");
}

bool YRCCommunication::YRCGoHome(double speedPercent) {
    const qint32 zero[6] = {0, 0, 0, 0, 0, 0};
    return YRCMovePulse(speedPercent, zero);
}

bool YRCCommunication::YRCToolOn(bool on) {
    quint8 bits = on ? (m_outputs | 0x01) : (m_outputs & ~0x01);
    if (!send(YRCCommand::writeGeneralOutput(request_id_index, bits), CMD_ID_IO, on ? "Tool ON" : "Tool OFF"))
        return false;
    m_outputs = bits;
    return true;
}

std::array<double, 6> YRCCommunication::updateRobotJointDeg() const {
    std::array<double, 6> q{};
    for (int i = 0; i < 6; ++i)
        q[i] = m_pulse[i] / PULSE_PER_DEG[i];
    return q;
}

// ------------------------------------------------------------------ xu ly tra loi
void YRCCommunication::OnYRCDataCallback(const QByteArray &data) {
    if (data.size() < HEADER_SIZE || !data.startsWith("YERC")) {
        emit frameLog(QStringLiteral("RX"), QStringLiteral("?"), toHex(data));
        return;
    }
    quint8 res_id_index = quint8(data[CMD_REQUEST_ID]);
    emit frameLog(QStringLiteral("RX"), request_name[res_id_index], toHex(data));
    quint16 response_id = request_code[res_id_index];
    quint8 status = quint8(data[RES_STATUS]);
    quint16 added = qFromLittleEndian<quint16>(data.constData() + RES_ADDED_STATUS);
    if (status != 0) {
        emit commandError(request_name[res_id_index], errorText(status, added));
        return;
    }
    if (response_id == CMD_ID_READ_ROBOT_POS) {
        bool response_read_type = read_pos_type[res_id_index];
        if (response_read_type == READ_POSITION_CARTESIAN)
            YRCReadPositionResponse(data);
        else
            YRCReadPositionPulseResponse(data);
    } else if (response_id == CMD_ID_STATUS_READING) {
        YRCReadStatusResponse(data);
    }
}

static qint32 wordAt(const QByteArray &data, int k) {
    return qFromLittleEndian<qint32>(data.constData() + DATA_BYTE0 + 4 * k);
}

void YRCCommunication::YRCReadPositionResponse(const QByteArray &data) {
    // 13 so: data type, form, tool no, user coord no, extended form, X Y Z (um), Rx Ry Rz (0.0001 do), 7th, 8th
    if (data.size() < DATA_BYTE0 + 13 * 4)
        return;
    for (int i = 0; i < 3; ++i) m_pos[i] = wordAt(data, 5 + i) / 1000.0;
    for (int i = 3; i < 6; ++i) m_pos[i] = wordAt(data, 5 + i) / 10000.0;
    emit positionUpdated();
}

void YRCCommunication::YRCReadPositionPulseResponse(const QByteArray &data) {
    if (data.size() < DATA_BYTE0 + 13 * 4)
        return;
    for (int i = 0; i < 6; ++i) m_pulse[i] = wordAt(data, 5 + i);
    emit pulseUpdated();
}

void YRCCommunication::YRCReadStatusResponse(const QByteArray &data) {
    if (data.size() < DATA_BYTE0 + 8)
        return;
    m_status1 = quint32(wordAt(data, 0));
    m_status2 = quint32(wordAt(data, 1));
    m_hasStatus = true;
    emit statusUpdated();
}

QString YRCCommunication::statusText() const {
    if (!m_hasStatus)
        return QStringLiteral("---");
    QString mode = (m_status1 & ST1_REMOTE) ? "REMOTE" : (m_status1 & ST1_PLAY) ? "PLAY" : "TEACH";
    QString s = mode + " | " + ((m_status2 & ST2_SERVO_ON) ? "Servo ON" : "Servo OFF");
    if (m_status1 & ST1_RUNNING) s += " | Running";
    else s += " | Stop";
    if (m_status2 & (ST2_HOLD_PP | ST2_HOLD_EXT | ST2_HOLD_CMD)) s += " | Hold";
    if (m_status2 & ST2_ALARM) s += " | ALARM";
    if (m_status2 & ST2_ERROR) s += " | ERROR";
    return s;
}

QString YRCCommunication::errorText(quint8 status, quint16 added) {
    QString s = QString("status 0x%1, added status 0x%2").arg(status, 2, 16, QChar('0')).arg(added, 4, 16, QChar('0'));
    QString why;
    switch (status) {
    case 0x08: why = "Lenh khong ho tro"; break;
    case 0x09: why = "Sai attribute"; break;
    case 0x14: why = "Sai kich thuoc du lieu"; break;
    case 0x28: why = "Sai instance"; break;
    default: break;
    }
    switch (added) {
    case 0x2010: why = "Robot dang chay"; break;
    case 0x2020: why = "Robot dang HOLD"; break;
    case 0x2060: why = "Dang co alarm"; break;
    case 0x2070: why = "Servo dang OFF"; break;
    case 0x2100: why = "Chua o che do REMOTE (xoay Mode Switch sang REMOTE)"; break;
    case 0x4040: why = "Khong co JOB"; break;
    case 0xA001: why = "Vi tri ngoai tam voi / gioi han"; break;
    case 0xB008: why = "Sai du lieu"; break;
    default: break;
    }
    return why.isEmpty() ? s : why + " (" + s + ")";
}

QString YRCCommunication::toHex(const QByteArray &a) {
    return QString::fromLatin1(a.toHex(' ')).toUpper();
}
