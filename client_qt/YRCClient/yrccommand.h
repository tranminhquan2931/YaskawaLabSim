// yrccommand.h - Khoi "Command Generator" (muc 3.2.2)
// Tao goi lenh tu mot header mac dinh roi thay cac truong Command No, Instance, Attribute,
// Service va phan data cho tung lenh cu the.
#pragma once
#include <QByteArray>
#include <QVector>

namespace YRCCommand {

// Header mac dinh 32 byte (request ID, command, instance, attribute, service do ham goi dien vao)
QByteArray defaultHeader(int dataSize);
// Goi lenh day du
QByteArray build(quint8 requestId, quint16 cmd, quint16 instance, quint8 attribute, quint8 service,
                 const QByteArray &data = QByteArray());
// Doi mang so nguyen 32 bit sang byte (little-endian)
QByteArray i32(const QVector<qint32> &v);

QByteArray setServoOn(quint8 requestId);
QByteArray setServoOff(quint8 requestId);
QByteArray setHold(quint8 requestId, bool on);
QByteArray resetAlarm(quint8 requestId);
QByteArray readStatus(quint8 requestId);
QByteArray readPositionCartesian(quint8 requestId);
QByteArray readPositionPulse(quint8 requestId);
// moveType: CMD_HEADER_MOVE_INSTANCE_... ; coordinate: CMD_DATA_MOVE_COORDINATE_... ;
// speedType: CMD_DATA_MOVE_SPEED_TYPE_... ; speed: % (link), mm/s (V) hoac do/s (VR)
// pos: X Y Z (mm), Rx Ry Rz (do)
QByteArray moveCartesian(quint8 requestId, qint32 coordinate, quint16 moveType, qint32 speedType,
                         double speed, const double pos[6], qint32 toolNo = 0, qint32 userNo = 0);
// pulses: S L U R B T (xung); speedPercent: % toc do khop
QByteArray movePulse(quint8 requestId, double speedPercent, const qint32 pulses[6]);
QByteArray writeGeneralOutput(quint8 requestId, quint8 bits);   // OT#1..8

}  // namespace YRCCommand
