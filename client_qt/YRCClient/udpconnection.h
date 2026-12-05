// udpconnection.h - Khoi "UDP Connection" (muc 3.2.1)
// Khoi tao lien ket UDP, gui goi lenh toi robot va nhan goi tra loi.
// Tai lieu dung C# (UdpClient + thread nhan). Qt dung QUdpSocket: khi co goi den,
// tin hieu readyRead() duoc phat trong vong lap su kien -> khong can thread rieng,
// va du lieu duoc chuyen tiep qua tin hieu dataReceived() (tuong duong OnYRCDataCallback).
#pragma once
#include <QHostAddress>
#include <QObject>
#include <QUdpSocket>

class UDPConnection : public QObject {
    Q_OBJECT
public:
    explicit UDPConnection(QObject *parent = nullptr);

    bool ConnectMotoman(const QHostAddress &ip, quint16 port, quint16 localPort = 0);
    bool CloseMotoman();
    qint64 SendCommand(const QByteArray &command);
    bool isOpen() const { return m_socket.state() == QAbstractSocket::BoundState; }
    QString lastError() const { return m_socket.errorString(); }
    quint16 localPort() const { return m_socket.localPort(); }   // cong cuc bo dang dung that su

    QByteArray ReceiveBytes;          // goi vua nhan (giong ten bien trong tai lieu)

signals:
    void dataReceived(const QByteArray &data);

private slots:
    void onReadyRead();

private:
    QUdpSocket m_socket;
    QHostAddress m_ip;
    quint16 m_port = 10040;
};
