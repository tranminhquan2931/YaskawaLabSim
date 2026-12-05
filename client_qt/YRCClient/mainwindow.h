// mainwindow.h - Lop hien thi (Yeu cau 1) va xu ly nut bam (Yeu cau 2)
#pragma once
#include <QMainWindow>
#include <QElapsedTimer>
#include <QTimer>

#include "yrccommunication.h"

QT_BEGIN_NAMESPACE
namespace Ui { class MainWindow; }
class QLineEdit;
QT_END_NAMESPACE

class MainWindow : public QMainWindow {
    Q_OBJECT
public:
    explicit MainWindow(QWidget *parent = nullptr);
    ~MainWindow() override;

private slots:
    // 4.2.1
    void btn_Connect_Click();
    void btn_OnOff_Servo_Click();
    void btn_GoHome_Click();
    void btn_ToolOn_Click();
    void btn_ResetAlarm_Click();
    // 4.2.2, 4.2.3
    void btn_SetPosition_Click();
    void incrementalMove(int axis, int sign);
    // 4.2.4
    void btn_GetPosition_Click();
    void onPositionUpdated();
    // 4.2.5, 4.2.6
    void btn_GetJoints_Click();
    void onPulseUpdated();
    void btn_CalculateFK_Click();
    // dinh ky
    void onTimer();
    void onPosUpdateTimer();
    void onStatusUpdated();
    void onCommandError(const QString &command, const QString &message);
    void onFrameLog(const QString &direction, const QString &command, const QString &hex);

private:
    void log(const QString &text);
    void updateSliderLabels();
    bool readDouble(QLineEdit *e, double &v);

    Ui::MainWindow *ui;
    YRCCommunication *YRCComm = nullptr;
    QTimer timer;            // doc trang thai robot (500 ms)
    QTimer posUpdateTimer;   // doc vi tri hien tai (200 ms)
    bool m_wantJoints = false;
    bool m_toolOn = false;
    QElapsedTimer m_lastRx;  // thoi gian tu goi tra loi cuoi cung (phat hien mat lien lac)
};
