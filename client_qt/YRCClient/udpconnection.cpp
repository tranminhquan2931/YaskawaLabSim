#include "udpconnection.h"

#include <QNetworkDatagram>

UDPConnection::UDPConnection(QObject *parent) : QObject(parent) {
    connect(&m_socket, &QUdpSocket::readyRead, this, &UDPConnection::onReadyRead);
}

bool UDPConnection::ConnectMotoman(const QHostAddress &ip, quint16 port, quint16 localPort) {
    CloseMotoman();
    m_ip = ip;
    m_port = port;
    // UDP khong co "ket noi" that su: chi mo cong cuc bo (localPort = 0 -> he dieu hanh tu chon)
    if (m_socket.bind(QHostAddress::AnyIPv4, localPort))
        return true;
    // Cong cuc bo dang bi chuong trinh khac giu (vd. con mot cua so client cu dang chay):
    // de he dieu hanh chon cong trong. Robot tra loi ve dung cong gui di nen van lien lac duoc.
    return localPort != 0 && m_socket.bind(QHostAddress::AnyIPv4, 0);
}

bool UDPConnection::CloseMotoman() {
    if (m_socket.state() != QAbstractSocket::UnconnectedState)
        m_socket.close();
    return true;
}

qint64 UDPConnection::SendCommand(const QByteArray &command) {
    return m_socket.writeDatagram(command, m_ip, m_port);
}

void UDPConnection::onReadyRead() {
    while (m_socket.hasPendingDatagrams()) {
        QNetworkDatagram dg = m_socket.receiveDatagram();
        if (!dg.isValid())        // Windows: goi ICMP "port unreachable" (luc robot ao chua mo) -> bo qua, khong lap mai
            break;
        ReceiveBytes = dg.data();
        emit dataReceived(ReceiveBytes);
    }
}
