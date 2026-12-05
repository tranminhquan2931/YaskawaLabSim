#include "mainwindow.h"

#include <algorithm>

#include <QHostAddress>
#include <QMessageBox>
#include <QStatusBar>
#include <QTime>
#include <cmath>

#include "constants.h"
#include "kinematics.h"
#include "ui_mainwindow.h"

using namespace Constant;

MainWindow::MainWindow(QWidget *parent) : QMainWindow(parent), ui(new Ui::MainWindow) {
    ui->setupUi(this);

    connect(ui->btn_Connect, &QPushButton::clicked, this, &MainWindow::btn_Connect_Click);
    connect(ui->btn_OnOff_Servo, &QPushButton::clicked, this, &MainWindow::btn_OnOff_Servo_Click);
    connect(ui->btn_GoHome, &QPushButton::clicked, this, &MainWindow::btn_GoHome_Click);
    connect(ui->btn_ToolOn, &QPushButton::clicked, this, &MainWindow::btn_ToolOn_Click);
    connect(ui->btn_ResetAlarm, &QPushButton::clicked, this, &MainWindow::btn_ResetAlarm_Click);
    connect(ui->btn_SetPosition, &QPushButton::clicked, this, &MainWindow::btn_SetPosition_Click);
    connect(ui->btn_GetPosition, &QPushButton::clicked, this, &MainWindow::btn_GetPosition_Click);
    connect(ui->btn_GetJoints, &QPushButton::clicked, this, &MainWindow::btn_GetJoints_Click);
    connect(ui->btn_CalculateFK, &QPushButton::clicked, this, &MainWindow::btn_CalculateFK_Click);

    // 6 cap nut - / + cua khung Incremental Position
    QPushButton *minus[6] = {ui->btn_xM, ui->btn_yM, ui->btn_zM, ui->btn_rollM, ui->btn_pitchM, ui->btn_yawM};
    QPushButton *plus[6] = {ui->btn_xP, ui->btn_yP, ui->btn_zP, ui->btn_rollP, ui->btn_pitchP, ui->btn_yawP};
    for (int i = 0; i < 6; ++i) {
        connect(minus[i], &QPushButton::clicked, this, [this, i] { incrementalMove(i, -1); });
        connect(plus[i], &QPushButton::clicked, this, [this, i] { incrementalMove(i, +1); });
    }
    for (QSlider *s : {ui->sld_DistMM, ui->sld_DistDeg, ui->sld_SpeedMM, ui->sld_SpeedDeg})
        connect(s, &QSlider::valueChanged, this, &MainWindow::updateSliderLabels);
    ui->sld_SpeedMM->setMinimum(1);
    ui->sld_SpeedDeg->setMinimum(1);
    updateSliderLabels();

    timer.setInterval(500);
    posUpdateTimer.setInterval(200);
    connect(&timer, &QTimer::timeout, this, &MainWindow::onTimer);
    connect(&posUpdateTimer, &QTimer::timeout, this, &MainWindow::onPosUpdateTimer);

    for (QWidget *wdg : {static_cast<QWidget *>(ui->grp_Basic), static_cast<QWidget *>(ui->grp_Set),
                         static_cast<QWidget *>(ui->grp_Incremental), static_cast<QWidget *>(ui->btn_GetPosition),
                         static_cast<QWidget *>(ui->btn_GetJoints)})
        wdg->setEnabled(false);
    log("Robot ao (YaskawaLabSim): IP 127.0.0.1, Port 10040. Tren robot ao xoay Mode Switch sang REMOTE "
        "thi moi bat servo / di chuyen duoc.");
}

MainWindow::~MainWindow() {
    timer.stop();
    posUpdateTimer.stop();
    delete YRCComm;
    delete ui;
}

// ====================================================================== 4.2.1 Servo on / off
void MainWindow::btn_Connect_Click() {
    if (ui->btn_Connect->text() == "Connect") {
        QHostAddress ip;
        if (!ip.setAddress(ui->tbx_IpAddress->text().trimmed())) {
            QMessageBox::warning(this, "Connect", "IP address khong hop le");
            return;
        }
        delete YRCComm;
        YRCComm = new YRCCommunication(ip, quint16(ui->tbx_Port->text().toUInt()),
                                       quint16(ui->tbx_LocalPort->text().toUInt()), this);
        connect(YRCComm, &YRCCommunication::positionUpdated, this, &MainWindow::onPositionUpdated);
        connect(YRCComm, &YRCCommunication::pulseUpdated, this, &MainWindow::onPulseUpdated);
        connect(YRCComm, &YRCCommunication::statusUpdated, this, &MainWindow::onStatusUpdated);
        connect(YRCComm, &YRCCommunication::commandError, this, &MainWindow::onCommandError);
        connect(YRCComm, &YRCCommunication::frameLog, this, &MainWindow::onFrameLog);
        if (YRCComm->YRCConnect()) {
            ui->btn_Connect->setText("Disconnect");
            timer.start();
            posUpdateTimer.start();
            m_lastRx.start();
            onTimer();
            log(QString("Mo UDP toi %1:%2 (cong cuc bo %3)")
                    .arg(ui->tbx_IpAddress->text(), ui->tbx_Port->text()).arg(YRCComm->localPort()));
            if (ui->tbx_LocalPort->text().toUInt() != 0 && YRCComm->localPort() != ui->tbx_LocalPort->text().toUInt())
                log("Chu y: Local Port " + ui->tbx_LocalPort->text() + " dang bi chuong trinh khac giu "
                    "(con cua so client cu?), da tu dung cong khac.");
        } else {
            QMessageBox::warning(this, "Connect", "Khong mo duoc cong UDP cuc bo (Local Port da bi dung?)");
            delete YRCComm;
            YRCComm = nullptr;
            return;
        }
    } else {
        timer.stop();
        posUpdateTimer.stop();
        YRCComm->YRCDisconnect();
        YRCComm->deleteLater();
        YRCComm = nullptr;
        ui->btn_Connect->setText("Connect");
        ui->lbl_RobotStatus->setText("---");
    }
    bool on = YRCComm != nullptr;
    for (QWidget *wdg : {static_cast<QWidget *>(ui->grp_Basic), static_cast<QWidget *>(ui->grp_Set),
                         static_cast<QWidget *>(ui->grp_Incremental), static_cast<QWidget *>(ui->btn_GetPosition),
                         static_cast<QWidget *>(ui->btn_GetJoints)})
        wdg->setEnabled(on);
    ui->tbx_IpAddress->setEnabled(!on);
    ui->tbx_Port->setEnabled(!on);
    ui->tbx_LocalPort->setEnabled(!on);
}

void MainWindow::btn_OnOff_Servo_Click() {
    if (!YRCComm) return;
    if (ui->btn_OnOff_Servo->text() == "ON Servo") {
        if (!YRCComm->YRCOnServo())
            QMessageBox::warning(this, "Servo", "Can not turn on servo!");
    } else {
        if (!YRCComm->YRCOffServo())
            QMessageBox::warning(this, "Servo", "Can not turn off servo!");
    }
    // Chu tren nut duoc doi theo trang thai that doc ve (bit Servo ON cua lenh 0x72) trong onStatusUpdated()
}

void MainWindow::btn_GoHome_Click() {
    if (YRCComm) YRCComm->YRCGoHome(10.0);   // MOVJ toi 0 xung, 10 %
}

void MainWindow::btn_ToolOn_Click() {
    if (!YRCComm) return;
    if (YRCComm->YRCToolOn(!m_toolOn)) {
        m_toolOn = !m_toolOn;
        ui->btn_ToolOn->setText(m_toolOn ? "Tool Off" : "Tool On");
    }
}

void MainWindow::btn_ResetAlarm_Click() {
    if (YRCComm) YRCComm->YRCResetAlarm();
}

// ====================================================================== 4.2.2 / 4.2.3 Di chuyen
bool MainWindow::readDouble(QLineEdit *e, double &v) {
    bool ok = false;
    v = e->text().trimmed().replace(',', '.').toDouble(&ok);
    if (!ok) {
        e->setFocus();
        e->selectAll();
        QMessageBox::warning(this, "Du lieu", "So khong hop le: " + e->text());
    }
    return ok;
}

void MainWindow::btn_SetPosition_Click() {
    if (!YRCComm) return;
    QLineEdit *f[6] = {ui->txt_setX, ui->txt_setY, ui->txt_setZ, ui->txt_setRoll, ui->txt_setPitch, ui->txt_setYaw};
    double pos[6], speed;
    for (int i = 0; i < 6; ++i)
        if (!readDouble(f[i], pos[i])) return;
    if (!readDouble(ui->txt_speed, speed)) return;
    quint16 moveType = ui->rb_LinkAbs->isChecked()   ? CMD_HEADER_MOVE_INSTANCE_LINK_ABSOLUTE
                       : ui->rb_LineAbs->isChecked() ? CMD_HEADER_MOVE_INSTANCE_STRAIGHT_ABSOLUTE
                                                     : CMD_HEADER_MOVE_INSTANCE_STRAIGHT_INCREMENT;
    qint32 speedType = moveType == CMD_HEADER_MOVE_INSTANCE_LINK_ABSOLUTE ? CMD_DATA_MOVE_SPEED_TYPE_LINK_SPEED
                       : ui->rb_SpeedRPY->isChecked()                     ? CMD_DATA_MOVE_SPEED_TYPE_VR_SPEED
                                                                          : CMD_DATA_MOVE_SPEED_TYPE_V_SPEED;
    YRCComm->YRCMoveCartesian(CMD_DATA_MOVE_COORDINATE_ROBOT, moveType, speedType, speed, pos);
}

void MainWindow::incrementalMove(int axis, int sign) {
    if (!YRCComm) return;
    double pos[6] = {0, 0, 0, 0, 0, 0};
    bool rot = axis >= 3;
    pos[axis] = sign * (rot ? ui->sld_DistDeg->value() : ui->sld_DistMM->value());
    qint32 speedType = rot ? CMD_DATA_MOVE_SPEED_TYPE_VR_SPEED : CMD_DATA_MOVE_SPEED_TYPE_V_SPEED;
    double speed = rot ? ui->sld_SpeedDeg->value() : ui->sld_SpeedMM->value();
    qint32 coord = ui->rb_IncTool->isChecked() ? CMD_DATA_MOVE_COORDINATE_TOOL : CMD_DATA_MOVE_COORDINATE_ROBOT;
    YRCComm->YRCMoveCartesian(coord, CMD_HEADER_MOVE_INSTANCE_STRAIGHT_INCREMENT, speedType, speed, pos);
}

void MainWindow::updateSliderLabels() {
    ui->lbl_DistMM->setText(QString("%1 mm").arg(ui->sld_DistMM->value()));
    ui->lbl_DistDeg->setText(QString("%1 deg").arg(ui->sld_DistDeg->value()));
    ui->lbl_SpeedMM->setText(QString("%1 mm/s").arg(ui->sld_SpeedMM->value()));
    ui->lbl_SpeedDeg->setText(QString("%1 deg/s").arg(ui->sld_SpeedDeg->value()));
}

// ====================================================================== 4.2.4 Doc toa do khong gian
void MainWindow::btn_GetPosition_Click() {
    if (YRCComm) YRCComm->YRCReadPosition();   // ket qua ve trong onPositionUpdated()
}

void MainWindow::onPositionUpdated() {
    std::array<double, 6> curr_pos = YRCComm->updateRobotPosition();
    QLineEdit *f[6] = {ui->txt_xAxis, ui->txt_yAxis, ui->txt_zAxis, ui->txt_roll, ui->txt_pitch, ui->txt_yaw};
    for (int i = 0; i < 6; ++i)
        f[i]->setText(QString::number(curr_pos[i], 'f', i < 3 ? 3 : 4));
}

// ====================================================================== 4.2.5 Doc toa do khop
void MainWindow::btn_GetJoints_Click() {
    if (!YRCComm) return;
    m_wantJoints = true;
    YRCComm->YRCReadPositionPulse();
}

void MainWindow::onPulseUpdated() {
    if (!m_wantJoints) return;
    m_wantJoints = false;
    std::array<qint32, 6> p = YRCComm->updateRobotPulse();
    std::array<double, 6> q = YRCComm->updateRobotJointDeg();   // xung / (xung/do)
    QLineEdit *f[6] = {ui->txt_J1, ui->txt_J2, ui->txt_J3, ui->txt_J4, ui->txt_J5, ui->txt_J6};
    for (int i = 0; i < 6; ++i)
        f[i]->setText(QString::number(q[i], 'f', 4));
    ui->lbl_Pulse->setText(QString("Pulse: %1 %2 %3 %4 %5 %6")
                               .arg(p[0]).arg(p[1]).arg(p[2]).arg(p[3]).arg(p[4]).arg(p[5]));
}

// ====================================================================== 4.2.6 Dong hoc thuan
void MainWindow::btn_CalculateFK_Click() {
    QLineEdit *f[6] = {ui->txt_J1, ui->txt_J2, ui->txt_J3, ui->txt_J4, ui->txt_J5, ui->txt_J6};
    std::array<double, 6> q{};
    double tool;
    for (int i = 0; i < 6; ++i)
        if (!readDouble(f[i], q[i])) return;
    if (!readDouble(ui->txt_ToolLength, tool)) return;
    std::array<double, 6> pose = Kinematics::toPose(Kinematics::forward(q, tool));
    QLineEdit *o[6] = {ui->txt_fkX, ui->txt_fkY, ui->txt_fkZ, ui->txt_fkRoll, ui->txt_fkPitch, ui->txt_fkYaw};
    for (int i = 0; i < 6; ++i)
        o[i]->setText(QString::number(pose[i], 'f', i < 3 ? 3 : 4));

    // Kiem chung voi toa do doc duoc o 4.2.4 (Current Position)
    QLineEdit *c[6] = {ui->txt_xAxis, ui->txt_yAxis, ui->txt_zAxis, ui->txt_roll, ui->txt_pitch, ui->txt_yaw};
    double dp = 0, da = 0;
    bool ok = true;
    for (int i = 0; i < 6; ++i) {
        bool k = false;
        double v = c[i]->text().toDouble(&k);
        ok = ok && k;
        double d = pose[i] - v;
        if (i < 3) dp = std::max(dp, std::fabs(d));
        else da = std::max(da, std::fabs(std::remainder(d, 360.0)));
    }
    ui->lbl_FKError->setText(ok ? QString("So voi Current Position: sai lech vi tri max %1 mm, goc max %2 deg")
                                      .arg(dp, 0, 'f', 3).arg(da, 0, 'f', 4)
                                : QString("Chua co Current Position de so sanh"));
}

// ====================================================================== cap nhat dinh ky
void MainWindow::onTimer() {
    if (!YRCComm) return;
    YRCComm->YRCReadStatus();
    if (m_lastRx.isValid() && m_lastRx.elapsed() > 2000)
        ui->lbl_RobotStatus->setText("KHONG CO TRA LOI tu robot: kiem tra robot ao dang chay, IP / Port, tuong lua");
}

void MainWindow::onPosUpdateTimer() {
    if (YRCComm && ui->chk_AutoUpdate->isChecked()) YRCComm->YRCReadPosition();
}

void MainWindow::onStatusUpdated() {
    ui->lbl_RobotStatus->setText(YRCComm->statusText());
    bool servo = YRCComm->status2() & ST2_SERVO_ON;
    ui->btn_OnOff_Servo->setText(servo ? "OFF Servo" : "ON Servo");
}

void MainWindow::onCommandError(const QString &command, const QString &message) {
    log("LOI " + command + ": " + message);
    statusBar()->showMessage(command + ": " + message, 5000);
}

void MainWindow::onFrameLog(const QString &direction, const QString &command, const QString &hex) {
    if (direction == "RX") m_lastRx.restart();
    bool polling = command == "Read status" || command == "Read position";
    if (polling && !ui->chk_LogPolling->isChecked()) return;
    log(direction + " [" + command + "] " + hex);
}

void MainWindow::log(const QString &text) {
    ui->txt_Log->appendPlainText(QTime::currentTime().toString("HH:mm:ss.zzz  ") + text);
}
