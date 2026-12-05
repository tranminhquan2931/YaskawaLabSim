/********************************************************************************
** Form generated from reading UI file 'mainwindow.ui'
**
** Created by: Qt User Interface Compiler version 6.12.1
**
** WARNING! All changes made in this file will be lost when recompiling UI file!
********************************************************************************/

#ifndef UI_MAINWINDOW_H
#define UI_MAINWINDOW_H

#include <QtCore/QVariant>
#include <QtWidgets/QApplication>
#include <QtWidgets/QCheckBox>
#include <QtWidgets/QGridLayout>
#include <QtWidgets/QGroupBox>
#include <QtWidgets/QHBoxLayout>
#include <QtWidgets/QLabel>
#include <QtWidgets/QLineEdit>
#include <QtWidgets/QMainWindow>
#include <QtWidgets/QPlainTextEdit>
#include <QtWidgets/QPushButton>
#include <QtWidgets/QRadioButton>
#include <QtWidgets/QSlider>
#include <QtWidgets/QSpacerItem>
#include <QtWidgets/QVBoxLayout>
#include <QtWidgets/QWidget>

QT_BEGIN_NAMESPACE

class Ui_MainWindow
{
public:
    QWidget *centralwidget;
    QVBoxLayout *vl_main;
    QHBoxLayout *hl_row0;
    QVBoxLayout *vl_col0;
    QGroupBox *grp_Connection;
    QGridLayout *gl_conn;
    QLabel *lbl_ip;
    QLineEdit *tbx_IpAddress;
    QLabel *lbl_port;
    QLineEdit *tbx_Port;
    QLabel *lbl_lport;
    QLineEdit *tbx_LocalPort;
    QPushButton *btn_Connect;
    QGroupBox *grp_Basic;
    QGridLayout *gl_basic;
    QPushButton *btn_GoHome;
    QPushButton *btn_ToolOn;
    QPushButton *btn_OnOff_Servo;
    QPushButton *btn_ResetAlarm;
    QSpacerItem *sp_col0;
    QGroupBox *grp_Current;
    QGridLayout *gl_cur;
    QLabel *lbl_cur0;
    QLineEdit *txt_xAxis;
    QLabel *lbl_curu0;
    QLabel *lbl_cur1;
    QLineEdit *txt_yAxis;
    QLabel *lbl_curu1;
    QLabel *lbl_cur2;
    QLineEdit *txt_zAxis;
    QLabel *lbl_curu2;
    QLabel *lbl_cur3;
    QLineEdit *txt_roll;
    QLabel *lbl_curu3;
    QLabel *lbl_cur4;
    QLineEdit *txt_pitch;
    QLabel *lbl_curu4;
    QLabel *lbl_cur5;
    QLineEdit *txt_yaw;
    QLabel *lbl_curu5;
    QPushButton *btn_GetPosition;
    QCheckBox *chk_AutoUpdate;
    QLabel *lbl_rs;
    QLabel *lbl_RobotStatus;
    QGroupBox *grp_Set;
    QGridLayout *gl_set;
    QLabel *lbl_set0;
    QLineEdit *txt_setX;
    QLabel *lbl_setu0;
    QLabel *lbl_set1;
    QLineEdit *txt_setY;
    QLabel *lbl_setu1;
    QLabel *lbl_set2;
    QLineEdit *txt_setZ;
    QLabel *lbl_setu2;
    QLabel *lbl_set3;
    QLineEdit *txt_setRoll;
    QLabel *lbl_setu3;
    QLabel *lbl_set4;
    QLineEdit *txt_setPitch;
    QLabel *lbl_setu4;
    QLabel *lbl_set5;
    QLineEdit *txt_setYaw;
    QLabel *lbl_setu5;
    QLabel *lbl_speed;
    QLineEdit *txt_speed;
    QLabel *lbl_speedu;
    QHBoxLayout *hl_spdtype;
    QRadioButton *rb_SpeedXYZ;
    QRadioButton *rb_SpeedRPY;
    QPushButton *btn_SetPosition;
    QWidget *wg_movetype;
    QHBoxLayout *hl_movetype;
    QRadioButton *rb_LinkAbs;
    QRadioButton *rb_LineAbs;
    QRadioButton *rb_LineInc;
    QLabel *lbl_setnote;
    QHBoxLayout *hl_row1;
    QGroupBox *grp_Incremental;
    QGridLayout *gl_inc;
    QLabel *lbl_inc0;
    QPushButton *btn_xM;
    QPushButton *btn_xP;
    QLabel *lbl_inc1;
    QPushButton *btn_yM;
    QPushButton *btn_yP;
    QLabel *lbl_inc2;
    QPushButton *btn_zM;
    QPushButton *btn_zP;
    QLabel *lbl_inc3;
    QPushButton *btn_rollM;
    QPushButton *btn_rollP;
    QLabel *lbl_inc4;
    QPushButton *btn_pitchM;
    QPushButton *btn_pitchP;
    QLabel *lbl_inc5;
    QPushButton *btn_yawM;
    QPushButton *btn_yawP;
    QLabel *lbl_dist;
    QSlider *sld_DistMM;
    QLabel *lbl_DistMM;
    QSlider *sld_DistDeg;
    QLabel *lbl_DistDeg;
    QLabel *lbl_spd;
    QSlider *sld_SpeedMM;
    QLabel *lbl_SpeedMM;
    QSlider *sld_SpeedDeg;
    QLabel *lbl_SpeedDeg;
    QHBoxLayout *hl_inccoord;
    QLabel *lbl_inccoord;
    QRadioButton *rb_IncBase;
    QRadioButton *rb_IncTool;
    QGroupBox *grp_FK;
    QGridLayout *gl_fk;
    QLabel *lbl_j0;
    QLineEdit *txt_J1;
    QLabel *lbl_ju0;
    QLabel *lbl_fk0;
    QLineEdit *txt_fkX;
    QLabel *lbl_fku0;
    QLabel *lbl_j1;
    QLineEdit *txt_J2;
    QLabel *lbl_ju1;
    QLabel *lbl_fk1;
    QLineEdit *txt_fkY;
    QLabel *lbl_fku1;
    QLabel *lbl_j2;
    QLineEdit *txt_J3;
    QLabel *lbl_ju2;
    QLabel *lbl_fk2;
    QLineEdit *txt_fkZ;
    QLabel *lbl_fku2;
    QLabel *lbl_j3;
    QLineEdit *txt_J4;
    QLabel *lbl_ju3;
    QLabel *lbl_fk3;
    QLineEdit *txt_fkRoll;
    QLabel *lbl_fku3;
    QLabel *lbl_j4;
    QLineEdit *txt_J5;
    QLabel *lbl_ju4;
    QLabel *lbl_fk4;
    QLineEdit *txt_fkPitch;
    QLabel *lbl_fku4;
    QLabel *lbl_j5;
    QLineEdit *txt_J6;
    QLabel *lbl_ju5;
    QLabel *lbl_fk5;
    QLineEdit *txt_fkYaw;
    QLabel *lbl_fku5;
    QLabel *lbl_tool;
    QLineEdit *txt_ToolLength;
    QLabel *lbl_Pulse;
    QPushButton *btn_GetJoints;
    QPushButton *btn_CalculateFK;
    QLabel *lbl_FKError;
    QGroupBox *grp_Log;
    QVBoxLayout *vl_log;
    QCheckBox *chk_LogPolling;
    QPlainTextEdit *txt_Log;

    void setupUi(QMainWindow *MainWindow)
    {
        if (MainWindow->objectName().isEmpty())
            MainWindow->setObjectName("MainWindow");
        MainWindow->resize(1100, 820);
        centralwidget = new QWidget(MainWindow);
        centralwidget->setObjectName("centralwidget");
        vl_main = new QVBoxLayout(centralwidget);
        vl_main->setObjectName("vl_main");
        hl_row0 = new QHBoxLayout();
        hl_row0->setObjectName("hl_row0");
        vl_col0 = new QVBoxLayout();
        vl_col0->setObjectName("vl_col0");
        grp_Connection = new QGroupBox(centralwidget);
        grp_Connection->setObjectName("grp_Connection");
        gl_conn = new QGridLayout(grp_Connection);
        gl_conn->setObjectName("gl_conn");
        lbl_ip = new QLabel(grp_Connection);
        lbl_ip->setObjectName("lbl_ip");

        gl_conn->addWidget(lbl_ip, 0, 0, 1, 1);

        tbx_IpAddress = new QLineEdit(grp_Connection);
        tbx_IpAddress->setObjectName("tbx_IpAddress");

        gl_conn->addWidget(tbx_IpAddress, 0, 1, 1, 1);

        lbl_port = new QLabel(grp_Connection);
        lbl_port->setObjectName("lbl_port");

        gl_conn->addWidget(lbl_port, 1, 0, 1, 1);

        tbx_Port = new QLineEdit(grp_Connection);
        tbx_Port->setObjectName("tbx_Port");

        gl_conn->addWidget(tbx_Port, 1, 1, 1, 1);

        lbl_lport = new QLabel(grp_Connection);
        lbl_lport->setObjectName("lbl_lport");

        gl_conn->addWidget(lbl_lport, 2, 0, 1, 1);

        tbx_LocalPort = new QLineEdit(grp_Connection);
        tbx_LocalPort->setObjectName("tbx_LocalPort");

        gl_conn->addWidget(tbx_LocalPort, 2, 1, 1, 1);

        btn_Connect = new QPushButton(grp_Connection);
        btn_Connect->setObjectName("btn_Connect");

        gl_conn->addWidget(btn_Connect, 3, 0, 1, 2);


        vl_col0->addWidget(grp_Connection);

        grp_Basic = new QGroupBox(centralwidget);
        grp_Basic->setObjectName("grp_Basic");
        gl_basic = new QGridLayout(grp_Basic);
        gl_basic->setObjectName("gl_basic");
        btn_GoHome = new QPushButton(grp_Basic);
        btn_GoHome->setObjectName("btn_GoHome");
        btn_GoHome->setMinimumSize(QSize(0, 48));

        gl_basic->addWidget(btn_GoHome, 0, 0, 1, 1);

        btn_ToolOn = new QPushButton(grp_Basic);
        btn_ToolOn->setObjectName("btn_ToolOn");
        btn_ToolOn->setMinimumSize(QSize(0, 48));

        gl_basic->addWidget(btn_ToolOn, 0, 1, 1, 1);

        btn_OnOff_Servo = new QPushButton(grp_Basic);
        btn_OnOff_Servo->setObjectName("btn_OnOff_Servo");
        btn_OnOff_Servo->setMinimumSize(QSize(0, 48));

        gl_basic->addWidget(btn_OnOff_Servo, 0, 2, 1, 1);

        btn_ResetAlarm = new QPushButton(grp_Basic);
        btn_ResetAlarm->setObjectName("btn_ResetAlarm");

        gl_basic->addWidget(btn_ResetAlarm, 1, 0, 1, 3);


        vl_col0->addWidget(grp_Basic);

        sp_col0 = new QSpacerItem(0, 0, QSizePolicy::Policy::Minimum, QSizePolicy::Policy::Expanding);

        vl_col0->addItem(sp_col0);


        hl_row0->addLayout(vl_col0);

        grp_Current = new QGroupBox(centralwidget);
        grp_Current->setObjectName("grp_Current");
        gl_cur = new QGridLayout(grp_Current);
        gl_cur->setObjectName("gl_cur");
        lbl_cur0 = new QLabel(grp_Current);
        lbl_cur0->setObjectName("lbl_cur0");

        gl_cur->addWidget(lbl_cur0, 0, 0, 1, 1);

        txt_xAxis = new QLineEdit(grp_Current);
        txt_xAxis->setObjectName("txt_xAxis");
        txt_xAxis->setReadOnly(true);

        gl_cur->addWidget(txt_xAxis, 0, 1, 1, 1);

        lbl_curu0 = new QLabel(grp_Current);
        lbl_curu0->setObjectName("lbl_curu0");

        gl_cur->addWidget(lbl_curu0, 0, 2, 1, 1);

        lbl_cur1 = new QLabel(grp_Current);
        lbl_cur1->setObjectName("lbl_cur1");

        gl_cur->addWidget(lbl_cur1, 1, 0, 1, 1);

        txt_yAxis = new QLineEdit(grp_Current);
        txt_yAxis->setObjectName("txt_yAxis");
        txt_yAxis->setReadOnly(true);

        gl_cur->addWidget(txt_yAxis, 1, 1, 1, 1);

        lbl_curu1 = new QLabel(grp_Current);
        lbl_curu1->setObjectName("lbl_curu1");

        gl_cur->addWidget(lbl_curu1, 1, 2, 1, 1);

        lbl_cur2 = new QLabel(grp_Current);
        lbl_cur2->setObjectName("lbl_cur2");

        gl_cur->addWidget(lbl_cur2, 2, 0, 1, 1);

        txt_zAxis = new QLineEdit(grp_Current);
        txt_zAxis->setObjectName("txt_zAxis");
        txt_zAxis->setReadOnly(true);

        gl_cur->addWidget(txt_zAxis, 2, 1, 1, 1);

        lbl_curu2 = new QLabel(grp_Current);
        lbl_curu2->setObjectName("lbl_curu2");

        gl_cur->addWidget(lbl_curu2, 2, 2, 1, 1);

        lbl_cur3 = new QLabel(grp_Current);
        lbl_cur3->setObjectName("lbl_cur3");

        gl_cur->addWidget(lbl_cur3, 3, 0, 1, 1);

        txt_roll = new QLineEdit(grp_Current);
        txt_roll->setObjectName("txt_roll");
        txt_roll->setReadOnly(true);

        gl_cur->addWidget(txt_roll, 3, 1, 1, 1);

        lbl_curu3 = new QLabel(grp_Current);
        lbl_curu3->setObjectName("lbl_curu3");

        gl_cur->addWidget(lbl_curu3, 3, 2, 1, 1);

        lbl_cur4 = new QLabel(grp_Current);
        lbl_cur4->setObjectName("lbl_cur4");

        gl_cur->addWidget(lbl_cur4, 4, 0, 1, 1);

        txt_pitch = new QLineEdit(grp_Current);
        txt_pitch->setObjectName("txt_pitch");
        txt_pitch->setReadOnly(true);

        gl_cur->addWidget(txt_pitch, 4, 1, 1, 1);

        lbl_curu4 = new QLabel(grp_Current);
        lbl_curu4->setObjectName("lbl_curu4");

        gl_cur->addWidget(lbl_curu4, 4, 2, 1, 1);

        lbl_cur5 = new QLabel(grp_Current);
        lbl_cur5->setObjectName("lbl_cur5");

        gl_cur->addWidget(lbl_cur5, 5, 0, 1, 1);

        txt_yaw = new QLineEdit(grp_Current);
        txt_yaw->setObjectName("txt_yaw");
        txt_yaw->setReadOnly(true);

        gl_cur->addWidget(txt_yaw, 5, 1, 1, 1);

        lbl_curu5 = new QLabel(grp_Current);
        lbl_curu5->setObjectName("lbl_curu5");

        gl_cur->addWidget(lbl_curu5, 5, 2, 1, 1);

        btn_GetPosition = new QPushButton(grp_Current);
        btn_GetPosition->setObjectName("btn_GetPosition");

        gl_cur->addWidget(btn_GetPosition, 6, 0, 1, 3);

        chk_AutoUpdate = new QCheckBox(grp_Current);
        chk_AutoUpdate->setObjectName("chk_AutoUpdate");
        chk_AutoUpdate->setChecked(true);

        gl_cur->addWidget(chk_AutoUpdate, 7, 0, 1, 3);

        lbl_rs = new QLabel(grp_Current);
        lbl_rs->setObjectName("lbl_rs");

        gl_cur->addWidget(lbl_rs, 8, 0, 1, 1);

        lbl_RobotStatus = new QLabel(grp_Current);
        lbl_RobotStatus->setObjectName("lbl_RobotStatus");

        gl_cur->addWidget(lbl_RobotStatus, 8, 1, 1, 2);


        hl_row0->addWidget(grp_Current);

        grp_Set = new QGroupBox(centralwidget);
        grp_Set->setObjectName("grp_Set");
        gl_set = new QGridLayout(grp_Set);
        gl_set->setObjectName("gl_set");
        lbl_set0 = new QLabel(grp_Set);
        lbl_set0->setObjectName("lbl_set0");

        gl_set->addWidget(lbl_set0, 0, 0, 1, 1);

        txt_setX = new QLineEdit(grp_Set);
        txt_setX->setObjectName("txt_setX");

        gl_set->addWidget(txt_setX, 0, 1, 1, 2);

        lbl_setu0 = new QLabel(grp_Set);
        lbl_setu0->setObjectName("lbl_setu0");

        gl_set->addWidget(lbl_setu0, 0, 3, 1, 1);

        lbl_set1 = new QLabel(grp_Set);
        lbl_set1->setObjectName("lbl_set1");

        gl_set->addWidget(lbl_set1, 1, 0, 1, 1);

        txt_setY = new QLineEdit(grp_Set);
        txt_setY->setObjectName("txt_setY");

        gl_set->addWidget(txt_setY, 1, 1, 1, 2);

        lbl_setu1 = new QLabel(grp_Set);
        lbl_setu1->setObjectName("lbl_setu1");

        gl_set->addWidget(lbl_setu1, 1, 3, 1, 1);

        lbl_set2 = new QLabel(grp_Set);
        lbl_set2->setObjectName("lbl_set2");

        gl_set->addWidget(lbl_set2, 2, 0, 1, 1);

        txt_setZ = new QLineEdit(grp_Set);
        txt_setZ->setObjectName("txt_setZ");

        gl_set->addWidget(txt_setZ, 2, 1, 1, 2);

        lbl_setu2 = new QLabel(grp_Set);
        lbl_setu2->setObjectName("lbl_setu2");

        gl_set->addWidget(lbl_setu2, 2, 3, 1, 1);

        lbl_set3 = new QLabel(grp_Set);
        lbl_set3->setObjectName("lbl_set3");

        gl_set->addWidget(lbl_set3, 3, 0, 1, 1);

        txt_setRoll = new QLineEdit(grp_Set);
        txt_setRoll->setObjectName("txt_setRoll");

        gl_set->addWidget(txt_setRoll, 3, 1, 1, 2);

        lbl_setu3 = new QLabel(grp_Set);
        lbl_setu3->setObjectName("lbl_setu3");

        gl_set->addWidget(lbl_setu3, 3, 3, 1, 1);

        lbl_set4 = new QLabel(grp_Set);
        lbl_set4->setObjectName("lbl_set4");

        gl_set->addWidget(lbl_set4, 4, 0, 1, 1);

        txt_setPitch = new QLineEdit(grp_Set);
        txt_setPitch->setObjectName("txt_setPitch");

        gl_set->addWidget(txt_setPitch, 4, 1, 1, 2);

        lbl_setu4 = new QLabel(grp_Set);
        lbl_setu4->setObjectName("lbl_setu4");

        gl_set->addWidget(lbl_setu4, 4, 3, 1, 1);

        lbl_set5 = new QLabel(grp_Set);
        lbl_set5->setObjectName("lbl_set5");

        gl_set->addWidget(lbl_set5, 5, 0, 1, 1);

        txt_setYaw = new QLineEdit(grp_Set);
        txt_setYaw->setObjectName("txt_setYaw");

        gl_set->addWidget(txt_setYaw, 5, 1, 1, 2);

        lbl_setu5 = new QLabel(grp_Set);
        lbl_setu5->setObjectName("lbl_setu5");

        gl_set->addWidget(lbl_setu5, 5, 3, 1, 1);

        lbl_speed = new QLabel(grp_Set);
        lbl_speed->setObjectName("lbl_speed");

        gl_set->addWidget(lbl_speed, 6, 0, 1, 1);

        txt_speed = new QLineEdit(grp_Set);
        txt_speed->setObjectName("txt_speed");

        gl_set->addWidget(txt_speed, 6, 1, 1, 2);

        lbl_speedu = new QLabel(grp_Set);
        lbl_speedu->setObjectName("lbl_speedu");

        gl_set->addWidget(lbl_speedu, 6, 3, 1, 1);

        hl_spdtype = new QHBoxLayout();
        hl_spdtype->setObjectName("hl_spdtype");
        rb_SpeedXYZ = new QRadioButton(grp_Set);
        rb_SpeedXYZ->setObjectName("rb_SpeedXYZ");
        rb_SpeedXYZ->setChecked(true);

        hl_spdtype->addWidget(rb_SpeedXYZ);

        rb_SpeedRPY = new QRadioButton(grp_Set);
        rb_SpeedRPY->setObjectName("rb_SpeedRPY");

        hl_spdtype->addWidget(rb_SpeedRPY);


        gl_set->addLayout(hl_spdtype, 7, 0, 1, 2);

        btn_SetPosition = new QPushButton(grp_Set);
        btn_SetPosition->setObjectName("btn_SetPosition");

        gl_set->addWidget(btn_SetPosition, 7, 2, 1, 2);

        wg_movetype = new QWidget(grp_Set);
        wg_movetype->setObjectName("wg_movetype");
        hl_movetype = new QHBoxLayout(wg_movetype);
        hl_movetype->setObjectName("hl_movetype");
        hl_movetype->setContentsMargins(0, 0, 0, 0);
        rb_LinkAbs = new QRadioButton(wg_movetype);
        rb_LinkAbs->setObjectName("rb_LinkAbs");

        hl_movetype->addWidget(rb_LinkAbs);

        rb_LineAbs = new QRadioButton(wg_movetype);
        rb_LineAbs->setObjectName("rb_LineAbs");

        hl_movetype->addWidget(rb_LineAbs);

        rb_LineInc = new QRadioButton(wg_movetype);
        rb_LineInc->setObjectName("rb_LineInc");
        rb_LineInc->setChecked(true);

        hl_movetype->addWidget(rb_LineInc);


        gl_set->addWidget(wg_movetype, 8, 0, 1, 4);

        lbl_setnote = new QLabel(grp_Set);
        lbl_setnote->setObjectName("lbl_setnote");

        gl_set->addWidget(lbl_setnote, 9, 0, 1, 4);


        hl_row0->addWidget(grp_Set);


        vl_main->addLayout(hl_row0);

        hl_row1 = new QHBoxLayout();
        hl_row1->setObjectName("hl_row1");
        grp_Incremental = new QGroupBox(centralwidget);
        grp_Incremental->setObjectName("grp_Incremental");
        gl_inc = new QGridLayout(grp_Incremental);
        gl_inc->setObjectName("gl_inc");
        lbl_inc0 = new QLabel(grp_Incremental);
        lbl_inc0->setObjectName("lbl_inc0");

        gl_inc->addWidget(lbl_inc0, 0, 0, 1, 1);

        btn_xM = new QPushButton(grp_Incremental);
        btn_xM->setObjectName("btn_xM");

        gl_inc->addWidget(btn_xM, 0, 1, 1, 1);

        btn_xP = new QPushButton(grp_Incremental);
        btn_xP->setObjectName("btn_xP");

        gl_inc->addWidget(btn_xP, 0, 2, 1, 1);

        lbl_inc1 = new QLabel(grp_Incremental);
        lbl_inc1->setObjectName("lbl_inc1");

        gl_inc->addWidget(lbl_inc1, 1, 0, 1, 1);

        btn_yM = new QPushButton(grp_Incremental);
        btn_yM->setObjectName("btn_yM");

        gl_inc->addWidget(btn_yM, 1, 1, 1, 1);

        btn_yP = new QPushButton(grp_Incremental);
        btn_yP->setObjectName("btn_yP");

        gl_inc->addWidget(btn_yP, 1, 2, 1, 1);

        lbl_inc2 = new QLabel(grp_Incremental);
        lbl_inc2->setObjectName("lbl_inc2");

        gl_inc->addWidget(lbl_inc2, 2, 0, 1, 1);

        btn_zM = new QPushButton(grp_Incremental);
        btn_zM->setObjectName("btn_zM");

        gl_inc->addWidget(btn_zM, 2, 1, 1, 1);

        btn_zP = new QPushButton(grp_Incremental);
        btn_zP->setObjectName("btn_zP");

        gl_inc->addWidget(btn_zP, 2, 2, 1, 1);

        lbl_inc3 = new QLabel(grp_Incremental);
        lbl_inc3->setObjectName("lbl_inc3");

        gl_inc->addWidget(lbl_inc3, 3, 0, 1, 1);

        btn_rollM = new QPushButton(grp_Incremental);
        btn_rollM->setObjectName("btn_rollM");

        gl_inc->addWidget(btn_rollM, 3, 1, 1, 1);

        btn_rollP = new QPushButton(grp_Incremental);
        btn_rollP->setObjectName("btn_rollP");

        gl_inc->addWidget(btn_rollP, 3, 2, 1, 1);

        lbl_inc4 = new QLabel(grp_Incremental);
        lbl_inc4->setObjectName("lbl_inc4");

        gl_inc->addWidget(lbl_inc4, 4, 0, 1, 1);

        btn_pitchM = new QPushButton(grp_Incremental);
        btn_pitchM->setObjectName("btn_pitchM");

        gl_inc->addWidget(btn_pitchM, 4, 1, 1, 1);

        btn_pitchP = new QPushButton(grp_Incremental);
        btn_pitchP->setObjectName("btn_pitchP");

        gl_inc->addWidget(btn_pitchP, 4, 2, 1, 1);

        lbl_inc5 = new QLabel(grp_Incremental);
        lbl_inc5->setObjectName("lbl_inc5");

        gl_inc->addWidget(lbl_inc5, 5, 0, 1, 1);

        btn_yawM = new QPushButton(grp_Incremental);
        btn_yawM->setObjectName("btn_yawM");

        gl_inc->addWidget(btn_yawM, 5, 1, 1, 1);

        btn_yawP = new QPushButton(grp_Incremental);
        btn_yawP->setObjectName("btn_yawP");

        gl_inc->addWidget(btn_yawP, 5, 2, 1, 1);

        lbl_dist = new QLabel(grp_Incremental);
        lbl_dist->setObjectName("lbl_dist");

        gl_inc->addWidget(lbl_dist, 0, 3, 1, 2);

        sld_DistMM = new QSlider(grp_Incremental);
        sld_DistMM->setObjectName("sld_DistMM");
        sld_DistMM->setMaximum(100);
        sld_DistMM->setValue(10);
        sld_DistMM->setOrientation(Qt::Horizontal);

        gl_inc->addWidget(sld_DistMM, 1, 3, 1, 1);

        lbl_DistMM = new QLabel(grp_Incremental);
        lbl_DistMM->setObjectName("lbl_DistMM");

        gl_inc->addWidget(lbl_DistMM, 1, 4, 1, 1);

        sld_DistDeg = new QSlider(grp_Incremental);
        sld_DistDeg->setObjectName("sld_DistDeg");
        sld_DistDeg->setMaximum(90);
        sld_DistDeg->setValue(5);
        sld_DistDeg->setOrientation(Qt::Horizontal);

        gl_inc->addWidget(sld_DistDeg, 2, 3, 1, 1);

        lbl_DistDeg = new QLabel(grp_Incremental);
        lbl_DistDeg->setObjectName("lbl_DistDeg");

        gl_inc->addWidget(lbl_DistDeg, 2, 4, 1, 1);

        lbl_spd = new QLabel(grp_Incremental);
        lbl_spd->setObjectName("lbl_spd");

        gl_inc->addWidget(lbl_spd, 3, 3, 1, 2);

        sld_SpeedMM = new QSlider(grp_Incremental);
        sld_SpeedMM->setObjectName("sld_SpeedMM");
        sld_SpeedMM->setMaximum(250);
        sld_SpeedMM->setValue(50);
        sld_SpeedMM->setOrientation(Qt::Horizontal);

        gl_inc->addWidget(sld_SpeedMM, 4, 3, 1, 1);

        lbl_SpeedMM = new QLabel(grp_Incremental);
        lbl_SpeedMM->setObjectName("lbl_SpeedMM");

        gl_inc->addWidget(lbl_SpeedMM, 4, 4, 1, 1);

        sld_SpeedDeg = new QSlider(grp_Incremental);
        sld_SpeedDeg->setObjectName("sld_SpeedDeg");
        sld_SpeedDeg->setMaximum(100);
        sld_SpeedDeg->setValue(20);
        sld_SpeedDeg->setOrientation(Qt::Horizontal);

        gl_inc->addWidget(sld_SpeedDeg, 5, 3, 1, 1);

        lbl_SpeedDeg = new QLabel(grp_Incremental);
        lbl_SpeedDeg->setObjectName("lbl_SpeedDeg");

        gl_inc->addWidget(lbl_SpeedDeg, 5, 4, 1, 1);

        hl_inccoord = new QHBoxLayout();
        hl_inccoord->setObjectName("hl_inccoord");
        lbl_inccoord = new QLabel(grp_Incremental);
        lbl_inccoord->setObjectName("lbl_inccoord");

        hl_inccoord->addWidget(lbl_inccoord);

        rb_IncBase = new QRadioButton(grp_Incremental);
        rb_IncBase->setObjectName("rb_IncBase");
        rb_IncBase->setChecked(true);

        hl_inccoord->addWidget(rb_IncBase);

        rb_IncTool = new QRadioButton(grp_Incremental);
        rb_IncTool->setObjectName("rb_IncTool");

        hl_inccoord->addWidget(rb_IncTool);


        gl_inc->addLayout(hl_inccoord, 6, 3, 1, 2);


        hl_row1->addWidget(grp_Incremental);

        grp_FK = new QGroupBox(centralwidget);
        grp_FK->setObjectName("grp_FK");
        gl_fk = new QGridLayout(grp_FK);
        gl_fk->setObjectName("gl_fk");
        lbl_j0 = new QLabel(grp_FK);
        lbl_j0->setObjectName("lbl_j0");

        gl_fk->addWidget(lbl_j0, 0, 0, 1, 1);

        txt_J1 = new QLineEdit(grp_FK);
        txt_J1->setObjectName("txt_J1");

        gl_fk->addWidget(txt_J1, 0, 1, 1, 1);

        lbl_ju0 = new QLabel(grp_FK);
        lbl_ju0->setObjectName("lbl_ju0");

        gl_fk->addWidget(lbl_ju0, 0, 2, 1, 1);

        lbl_fk0 = new QLabel(grp_FK);
        lbl_fk0->setObjectName("lbl_fk0");

        gl_fk->addWidget(lbl_fk0, 0, 3, 1, 1);

        txt_fkX = new QLineEdit(grp_FK);
        txt_fkX->setObjectName("txt_fkX");
        txt_fkX->setReadOnly(true);

        gl_fk->addWidget(txt_fkX, 0, 4, 1, 1);

        lbl_fku0 = new QLabel(grp_FK);
        lbl_fku0->setObjectName("lbl_fku0");

        gl_fk->addWidget(lbl_fku0, 0, 5, 1, 1);

        lbl_j1 = new QLabel(grp_FK);
        lbl_j1->setObjectName("lbl_j1");

        gl_fk->addWidget(lbl_j1, 1, 0, 1, 1);

        txt_J2 = new QLineEdit(grp_FK);
        txt_J2->setObjectName("txt_J2");

        gl_fk->addWidget(txt_J2, 1, 1, 1, 1);

        lbl_ju1 = new QLabel(grp_FK);
        lbl_ju1->setObjectName("lbl_ju1");

        gl_fk->addWidget(lbl_ju1, 1, 2, 1, 1);

        lbl_fk1 = new QLabel(grp_FK);
        lbl_fk1->setObjectName("lbl_fk1");

        gl_fk->addWidget(lbl_fk1, 1, 3, 1, 1);

        txt_fkY = new QLineEdit(grp_FK);
        txt_fkY->setObjectName("txt_fkY");
        txt_fkY->setReadOnly(true);

        gl_fk->addWidget(txt_fkY, 1, 4, 1, 1);

        lbl_fku1 = new QLabel(grp_FK);
        lbl_fku1->setObjectName("lbl_fku1");

        gl_fk->addWidget(lbl_fku1, 1, 5, 1, 1);

        lbl_j2 = new QLabel(grp_FK);
        lbl_j2->setObjectName("lbl_j2");

        gl_fk->addWidget(lbl_j2, 2, 0, 1, 1);

        txt_J3 = new QLineEdit(grp_FK);
        txt_J3->setObjectName("txt_J3");

        gl_fk->addWidget(txt_J3, 2, 1, 1, 1);

        lbl_ju2 = new QLabel(grp_FK);
        lbl_ju2->setObjectName("lbl_ju2");

        gl_fk->addWidget(lbl_ju2, 2, 2, 1, 1);

        lbl_fk2 = new QLabel(grp_FK);
        lbl_fk2->setObjectName("lbl_fk2");

        gl_fk->addWidget(lbl_fk2, 2, 3, 1, 1);

        txt_fkZ = new QLineEdit(grp_FK);
        txt_fkZ->setObjectName("txt_fkZ");
        txt_fkZ->setReadOnly(true);

        gl_fk->addWidget(txt_fkZ, 2, 4, 1, 1);

        lbl_fku2 = new QLabel(grp_FK);
        lbl_fku2->setObjectName("lbl_fku2");

        gl_fk->addWidget(lbl_fku2, 2, 5, 1, 1);

        lbl_j3 = new QLabel(grp_FK);
        lbl_j3->setObjectName("lbl_j3");

        gl_fk->addWidget(lbl_j3, 3, 0, 1, 1);

        txt_J4 = new QLineEdit(grp_FK);
        txt_J4->setObjectName("txt_J4");

        gl_fk->addWidget(txt_J4, 3, 1, 1, 1);

        lbl_ju3 = new QLabel(grp_FK);
        lbl_ju3->setObjectName("lbl_ju3");

        gl_fk->addWidget(lbl_ju3, 3, 2, 1, 1);

        lbl_fk3 = new QLabel(grp_FK);
        lbl_fk3->setObjectName("lbl_fk3");

        gl_fk->addWidget(lbl_fk3, 3, 3, 1, 1);

        txt_fkRoll = new QLineEdit(grp_FK);
        txt_fkRoll->setObjectName("txt_fkRoll");
        txt_fkRoll->setReadOnly(true);

        gl_fk->addWidget(txt_fkRoll, 3, 4, 1, 1);

        lbl_fku3 = new QLabel(grp_FK);
        lbl_fku3->setObjectName("lbl_fku3");

        gl_fk->addWidget(lbl_fku3, 3, 5, 1, 1);

        lbl_j4 = new QLabel(grp_FK);
        lbl_j4->setObjectName("lbl_j4");

        gl_fk->addWidget(lbl_j4, 4, 0, 1, 1);

        txt_J5 = new QLineEdit(grp_FK);
        txt_J5->setObjectName("txt_J5");

        gl_fk->addWidget(txt_J5, 4, 1, 1, 1);

        lbl_ju4 = new QLabel(grp_FK);
        lbl_ju4->setObjectName("lbl_ju4");

        gl_fk->addWidget(lbl_ju4, 4, 2, 1, 1);

        lbl_fk4 = new QLabel(grp_FK);
        lbl_fk4->setObjectName("lbl_fk4");

        gl_fk->addWidget(lbl_fk4, 4, 3, 1, 1);

        txt_fkPitch = new QLineEdit(grp_FK);
        txt_fkPitch->setObjectName("txt_fkPitch");
        txt_fkPitch->setReadOnly(true);

        gl_fk->addWidget(txt_fkPitch, 4, 4, 1, 1);

        lbl_fku4 = new QLabel(grp_FK);
        lbl_fku4->setObjectName("lbl_fku4");

        gl_fk->addWidget(lbl_fku4, 4, 5, 1, 1);

        lbl_j5 = new QLabel(grp_FK);
        lbl_j5->setObjectName("lbl_j5");

        gl_fk->addWidget(lbl_j5, 5, 0, 1, 1);

        txt_J6 = new QLineEdit(grp_FK);
        txt_J6->setObjectName("txt_J6");

        gl_fk->addWidget(txt_J6, 5, 1, 1, 1);

        lbl_ju5 = new QLabel(grp_FK);
        lbl_ju5->setObjectName("lbl_ju5");

        gl_fk->addWidget(lbl_ju5, 5, 2, 1, 1);

        lbl_fk5 = new QLabel(grp_FK);
        lbl_fk5->setObjectName("lbl_fk5");

        gl_fk->addWidget(lbl_fk5, 5, 3, 1, 1);

        txt_fkYaw = new QLineEdit(grp_FK);
        txt_fkYaw->setObjectName("txt_fkYaw");
        txt_fkYaw->setReadOnly(true);

        gl_fk->addWidget(txt_fkYaw, 5, 4, 1, 1);

        lbl_fku5 = new QLabel(grp_FK);
        lbl_fku5->setObjectName("lbl_fku5");

        gl_fk->addWidget(lbl_fku5, 5, 5, 1, 1);

        lbl_tool = new QLabel(grp_FK);
        lbl_tool->setObjectName("lbl_tool");

        gl_fk->addWidget(lbl_tool, 6, 0, 1, 1);

        txt_ToolLength = new QLineEdit(grp_FK);
        txt_ToolLength->setObjectName("txt_ToolLength");

        gl_fk->addWidget(txt_ToolLength, 6, 1, 1, 1);

        lbl_Pulse = new QLabel(grp_FK);
        lbl_Pulse->setObjectName("lbl_Pulse");

        gl_fk->addWidget(lbl_Pulse, 6, 3, 1, 3);

        btn_GetJoints = new QPushButton(grp_FK);
        btn_GetJoints->setObjectName("btn_GetJoints");

        gl_fk->addWidget(btn_GetJoints, 7, 0, 1, 3);

        btn_CalculateFK = new QPushButton(grp_FK);
        btn_CalculateFK->setObjectName("btn_CalculateFK");

        gl_fk->addWidget(btn_CalculateFK, 7, 3, 1, 3);

        lbl_FKError = new QLabel(grp_FK);
        lbl_FKError->setObjectName("lbl_FKError");

        gl_fk->addWidget(lbl_FKError, 8, 0, 1, 6);


        hl_row1->addWidget(grp_FK);


        vl_main->addLayout(hl_row1);

        grp_Log = new QGroupBox(centralwidget);
        grp_Log->setObjectName("grp_Log");
        vl_log = new QVBoxLayout(grp_Log);
        vl_log->setObjectName("vl_log");
        chk_LogPolling = new QCheckBox(grp_Log);
        chk_LogPolling->setObjectName("chk_LogPolling");

        vl_log->addWidget(chk_LogPolling);

        txt_Log = new QPlainTextEdit(grp_Log);
        txt_Log->setObjectName("txt_Log");
        txt_Log->setReadOnly(true);
        txt_Log->setMaximumBlockCount(500);

        vl_log->addWidget(txt_Log);


        vl_main->addWidget(grp_Log);

        MainWindow->setCentralWidget(centralwidget);

        retranslateUi(MainWindow);

        QMetaObject::connectSlotsByName(MainWindow);
    } // setupUi

    void retranslateUi(QMainWindow *MainWindow)
    {
        MainWindow->setWindowTitle(QCoreApplication::translate("MainWindow", "YRC Client - Bai 4 (High-Speed Ethernet Server)", nullptr));
        grp_Connection->setTitle(QCoreApplication::translate("MainWindow", "Connection", nullptr));
        lbl_ip->setText(QCoreApplication::translate("MainWindow", "IP address", nullptr));
        tbx_IpAddress->setText(QCoreApplication::translate("MainWindow", "127.0.0.1", nullptr));
#if QT_CONFIG(tooltip)
        tbx_IpAddress->setToolTip(QCoreApplication::translate("MainWindow", "Robot ao: 127.0.0.1 (cung may). Robot that trong lab: 192.168.1.13", nullptr));
#endif // QT_CONFIG(tooltip)
        lbl_port->setText(QCoreApplication::translate("MainWindow", "Port", nullptr));
        tbx_Port->setText(QCoreApplication::translate("MainWindow", "10040", nullptr));
        lbl_lport->setText(QCoreApplication::translate("MainWindow", "Local Port", nullptr));
        tbx_LocalPort->setText(QCoreApplication::translate("MainWindow", "10041", nullptr));
#if QT_CONFIG(tooltip)
        tbx_LocalPort->setToolTip(QCoreApplication::translate("MainWindow", "Cong UDP cuc bo cua may tinh (0 = tu chon)", nullptr));
#endif // QT_CONFIG(tooltip)
        btn_Connect->setText(QCoreApplication::translate("MainWindow", "Connect", nullptr));
        grp_Basic->setTitle(QCoreApplication::translate("MainWindow", "Basic control", nullptr));
        btn_GoHome->setText(QCoreApplication::translate("MainWindow", "Go Home", nullptr));
        btn_ToolOn->setText(QCoreApplication::translate("MainWindow", "Tool On", nullptr));
        btn_OnOff_Servo->setText(QCoreApplication::translate("MainWindow", "ON Servo", nullptr));
        btn_ResetAlarm->setText(QCoreApplication::translate("MainWindow", "Reset Alarm", nullptr));
        grp_Current->setTitle(QCoreApplication::translate("MainWindow", "Current Position", nullptr));
        lbl_cur0->setText(QCoreApplication::translate("MainWindow", "X", nullptr));
        txt_xAxis->setText(QString());
        lbl_curu0->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_cur1->setText(QCoreApplication::translate("MainWindow", "Y", nullptr));
        txt_yAxis->setText(QString());
        lbl_curu1->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_cur2->setText(QCoreApplication::translate("MainWindow", "Z", nullptr));
        txt_zAxis->setText(QString());
        lbl_curu2->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_cur3->setText(QCoreApplication::translate("MainWindow", "Roll", nullptr));
        txt_roll->setText(QString());
        lbl_curu3->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_cur4->setText(QCoreApplication::translate("MainWindow", "Pitch", nullptr));
        txt_pitch->setText(QString());
        lbl_curu4->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_cur5->setText(QCoreApplication::translate("MainWindow", "Yaw", nullptr));
        txt_yaw->setText(QString());
        lbl_curu5->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        btn_GetPosition->setText(QCoreApplication::translate("MainWindow", "Get Position", nullptr));
        chk_AutoUpdate->setText(QCoreApplication::translate("MainWindow", "Tu cap nhat (200 ms)", nullptr));
        lbl_rs->setText(QCoreApplication::translate("MainWindow", "Robot Status :", nullptr));
        lbl_RobotStatus->setText(QCoreApplication::translate("MainWindow", "---", nullptr));
        grp_Set->setTitle(QCoreApplication::translate("MainWindow", "Set Position", nullptr));
        lbl_set0->setText(QCoreApplication::translate("MainWindow", "X", nullptr));
        txt_setX->setText(QCoreApplication::translate("MainWindow", "0", nullptr));
        lbl_setu0->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_set1->setText(QCoreApplication::translate("MainWindow", "Y", nullptr));
        txt_setY->setText(QCoreApplication::translate("MainWindow", "0", nullptr));
        lbl_setu1->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_set2->setText(QCoreApplication::translate("MainWindow", "Z", nullptr));
        txt_setZ->setText(QCoreApplication::translate("MainWindow", "0", nullptr));
        lbl_setu2->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_set3->setText(QCoreApplication::translate("MainWindow", "Roll", nullptr));
        txt_setRoll->setText(QCoreApplication::translate("MainWindow", "0", nullptr));
        lbl_setu3->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_set4->setText(QCoreApplication::translate("MainWindow", "Pitch", nullptr));
        txt_setPitch->setText(QCoreApplication::translate("MainWindow", "0", nullptr));
        lbl_setu4->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_set5->setText(QCoreApplication::translate("MainWindow", "Yaw", nullptr));
        txt_setYaw->setText(QCoreApplication::translate("MainWindow", "0", nullptr));
        lbl_setu5->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_speed->setText(QCoreApplication::translate("MainWindow", "Speed", nullptr));
        txt_speed->setText(QCoreApplication::translate("MainWindow", "20", nullptr));
        lbl_speedu->setText(QCoreApplication::translate("MainWindow", "mm/s - deg/s", nullptr));
        rb_SpeedXYZ->setText(QCoreApplication::translate("MainWindow", "XYZ", nullptr));
        rb_SpeedRPY->setText(QCoreApplication::translate("MainWindow", "RPY", nullptr));
        btn_SetPosition->setText(QCoreApplication::translate("MainWindow", "Set Position", nullptr));
        rb_LinkAbs->setText(QCoreApplication::translate("MainWindow", "Link Abs", nullptr));
        rb_LineAbs->setText(QCoreApplication::translate("MainWindow", "Line Abs", nullptr));
        rb_LineInc->setText(QCoreApplication::translate("MainWindow", "Line Inc", nullptr));
        lbl_setnote->setText(QCoreApplication::translate("MainWindow", "XYZ = toc do thang V (mm/s), RPY = toc do quay VR (deg/s); Link Abs: Speed tinh theo %", nullptr));
        grp_Incremental->setTitle(QCoreApplication::translate("MainWindow", "Incremental Position", nullptr));
        lbl_inc0->setText(QCoreApplication::translate("MainWindow", "X", nullptr));
        btn_xM->setText(QCoreApplication::translate("MainWindow", "-", nullptr));
        btn_xP->setText(QCoreApplication::translate("MainWindow", "+", nullptr));
        lbl_inc1->setText(QCoreApplication::translate("MainWindow", "Y", nullptr));
        btn_yM->setText(QCoreApplication::translate("MainWindow", "-", nullptr));
        btn_yP->setText(QCoreApplication::translate("MainWindow", "+", nullptr));
        lbl_inc2->setText(QCoreApplication::translate("MainWindow", "Z", nullptr));
        btn_zM->setText(QCoreApplication::translate("MainWindow", "-", nullptr));
        btn_zP->setText(QCoreApplication::translate("MainWindow", "+", nullptr));
        lbl_inc3->setText(QCoreApplication::translate("MainWindow", "Roll", nullptr));
        btn_rollM->setText(QCoreApplication::translate("MainWindow", "-", nullptr));
        btn_rollP->setText(QCoreApplication::translate("MainWindow", "+", nullptr));
        lbl_inc4->setText(QCoreApplication::translate("MainWindow", "Pitch", nullptr));
        btn_pitchM->setText(QCoreApplication::translate("MainWindow", "-", nullptr));
        btn_pitchP->setText(QCoreApplication::translate("MainWindow", "+", nullptr));
        lbl_inc5->setText(QCoreApplication::translate("MainWindow", "Yaw", nullptr));
        btn_yawM->setText(QCoreApplication::translate("MainWindow", "-", nullptr));
        btn_yawP->setText(QCoreApplication::translate("MainWindow", "+", nullptr));
        lbl_dist->setText(QCoreApplication::translate("MainWindow", "DISTANCE", nullptr));
        lbl_DistMM->setText(QCoreApplication::translate("MainWindow", "10 mm", nullptr));
        lbl_DistDeg->setText(QCoreApplication::translate("MainWindow", "5 deg", nullptr));
        lbl_spd->setText(QCoreApplication::translate("MainWindow", "SPEED", nullptr));
        lbl_SpeedMM->setText(QCoreApplication::translate("MainWindow", "50 mm/s", nullptr));
        lbl_SpeedDeg->setText(QCoreApplication::translate("MainWindow", "20 deg/s", nullptr));
        lbl_inccoord->setText(QCoreApplication::translate("MainWindow", "He toa do:", nullptr));
        rb_IncBase->setText(QCoreApplication::translate("MainWindow", "Base", nullptr));
        rb_IncTool->setText(QCoreApplication::translate("MainWindow", "Tool", nullptr));
        grp_FK->setTitle(QCoreApplication::translate("MainWindow", "Get Joint, Calculate Forward kinematic", nullptr));
        lbl_j0->setText(QCoreApplication::translate("MainWindow", "J1", nullptr));
        txt_J1->setText(QString());
        lbl_ju0->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_fk0->setText(QCoreApplication::translate("MainWindow", "X", nullptr));
        txt_fkX->setText(QString());
        lbl_fku0->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_j1->setText(QCoreApplication::translate("MainWindow", "J2", nullptr));
        txt_J2->setText(QString());
        lbl_ju1->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_fk1->setText(QCoreApplication::translate("MainWindow", "Y", nullptr));
        txt_fkY->setText(QString());
        lbl_fku1->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_j2->setText(QCoreApplication::translate("MainWindow", "J3", nullptr));
        txt_J3->setText(QString());
        lbl_ju2->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_fk2->setText(QCoreApplication::translate("MainWindow", "Z", nullptr));
        txt_fkZ->setText(QString());
        lbl_fku2->setText(QCoreApplication::translate("MainWindow", "mm", nullptr));
        lbl_j3->setText(QCoreApplication::translate("MainWindow", "J4", nullptr));
        txt_J4->setText(QString());
        lbl_ju3->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_fk3->setText(QCoreApplication::translate("MainWindow", "Roll", nullptr));
        txt_fkRoll->setText(QString());
        lbl_fku3->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_j4->setText(QCoreApplication::translate("MainWindow", "J5", nullptr));
        txt_J5->setText(QString());
        lbl_ju4->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_fk4->setText(QCoreApplication::translate("MainWindow", "Pitch", nullptr));
        txt_fkPitch->setText(QString());
        lbl_fku4->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_j5->setText(QCoreApplication::translate("MainWindow", "J6", nullptr));
        txt_J6->setText(QString());
        lbl_ju5->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_fk5->setText(QCoreApplication::translate("MainWindow", "Yaw", nullptr));
        txt_fkYaw->setText(QString());
        lbl_fku5->setText(QCoreApplication::translate("MainWindow", "deg", nullptr));
        lbl_tool->setText(QCoreApplication::translate("MainWindow", "Tool (mm)", nullptr));
        txt_ToolLength->setText(QCoreApplication::translate("MainWindow", "45", nullptr));
#if QT_CONFIG(tooltip)
        txt_ToolLength->setToolTip(QCoreApplication::translate("MainWindow", "Chieu dai dung cu theo Z mat bich; robot ao: nam cham 45 mm", nullptr));
#endif // QT_CONFIG(tooltip)
        lbl_Pulse->setText(QCoreApplication::translate("MainWindow", "Pulse: ---", nullptr));
        btn_GetJoints->setText(QCoreApplication::translate("MainWindow", "Get Joints", nullptr));
        btn_CalculateFK->setText(QCoreApplication::translate("MainWindow", "Calculate FK", nullptr));
        lbl_FKError->setText(QString());
        grp_Log->setTitle(QCoreApplication::translate("MainWindow", "Ethernet log (goi gui / nhan, hex)", nullptr));
        chk_LogPolling->setText(QCoreApplication::translate("MainWindow", "Ghi ca lenh doc dinh ky (status / position)", nullptr));
    } // retranslateUi

};

namespace Ui {
    class MainWindow: public Ui_MainWindow {};
} // namespace Ui

QT_END_NAMESPACE

#endif // UI_MAINWINDOW_H
