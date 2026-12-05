// yrccommunication.h - Khoi "Communication control" (muc 3.2.3)
// Quan ly ket noi, gui lenh (goi Command Generator -> UDP Connection), ghi nho ma lenh theo
// request ID de biet goi tra loi thuoc lenh nao, xu ly loi va tra loi trong OnYRCDataCallback().
#pragma once
#include <QHostAddress>
#include <QObject>
#include <array>

#include "udpconnection.h"

class YRCCommunication : public QObject {
    Q_OBJECT
public:
    YRCCommunication(const QHostAddress &ip, quint16 port, quint16 localPort = 0, QObject *parent = nullptr);
    ~YRCCommunication() override;

    // ---- API
    bool YRCConnect();
    bool YRCDisconnect();
    bool YRCOnServo();
    bool YRCOffServo();
    bool YRCHold(bool on);
    bool YRCResetAlarm();
    bool YRCReadStatus();
    bool YRCReadPosition();          // toa do Descartes (X Y Z Rx Ry Rz)
    bool YRCReadPositionPulse();     // toa do khop (xung)
    bool YRCMoveCartesian(qint32 coordinate, quint16 moveType, qint32 speedType, double speed, const double pos[6]);
    bool YRCMovePulse(double speedPercent, const qint32 pulses[6]);
    bool YRCGoHome(double speedPercent = 10.0);   // ve vi tri 0 xung
    bool YRCToolOn(bool on);                      // OT#1 = nam cham (bat / tat)

    // ---- du lieu moi nhat doc ve (luu trong bien noi cua thu vien)
    std::array<double, 6> updateRobotPosition() const { return m_pos; }
    std::array<qint32, 6> updateRobotPulse() const { return m_pulse; }
    std::array<double, 6> updateRobotJointDeg() const;
    quint32 status1() const { return m_status1; }
    quint32 status2() const { return m_status2; }
    bool hasStatus() const { return m_hasStatus; }
    QString statusText() const;
    bool isConnected() const { return m_udp.isOpen(); }
    quint16 localPort() const { return m_udp.localPort(); }

    static QString errorText(quint8 status, quint16 added);
    static QString toHex(const QByteArray &a);

signals:
    void positionUpdated();
    void pulseUpdated();
    void statusUpdated();
    void commandError(const QString &command, const QString &message);
    void frameLog(const QString &direction, const QString &command, const QString &hex);

public slots:
    void OnYRCDataCallback(const QByteArray &data);

private:
    bool send(const QByteArray &frame, quint16 cmd, const QString &name, bool readType = false);
    void YRCReadPositionResponse(const QByteArray &data);
    void YRCReadPositionPulseResponse(const QByteArray &data);
    void YRCReadStatusResponse(const QByteArray &data);

    UDPConnection m_udp;
    QHostAddress m_ip;
    quint16 m_port, m_localPort;
    quint8 request_id_index = 0;
    std::array<quint16, 256> request_code{};      // ma lenh cua tung request ID
    std::array<bool, 256> read_pos_type{};        // 0x75: Descartes hay xung
    std::array<QString, 256> request_name{};
    std::array<double, 6> m_pos{};
    std::array<qint32, 6> m_pulse{};
    quint32 m_status1 = 0, m_status2 = 0;
    bool m_hasStatus = false;
    quint8 m_outputs = 0;                         // trang thai OT#1..8 da ghi
};
