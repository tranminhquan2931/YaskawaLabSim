# Bài 4 – Client Qt C++ điều khiển robot qua High-Speed Ethernet Server

Thư mục `YRCClient/` là một project Qt 6 (CMake) hoàn chỉnh, làm đúng Yêu cầu 1 và Yêu cầu 2 (4.2.1 – 4.2.6)
của Bài 4. Chạy được với robot ảo YaskawaLabSim trên cùng máy, và với tủ YRC1000micro thật trong lab.

![Giao diện](../docs/anh_giai_doan4_qt.png)

## 1. Cài Qt (Windows, làm một lần)
1. Tải **Qt Online Installer** ở https://www.qt.io/download-qt-installer-oss (bản Open Source).
   Cần tạo tài khoản Qt (miễn phí) để đăng nhập trong trình cài.
2. Ở bước *Installation Folder* chọn **Custom installation**.
3. Ở bước *Select Components*, tích:
   - **Qt → Qt 6.x** (bản 6 mới nhất, từ 6.5 trở lên) → **MinGW 64-bit**. Không cần tích các module khác.
   - **Qt → Build Tools** (hoặc *Developer and Designer Tools*) → **MinGW 64-bit** (cùng phiên bản với dòng ở trên),
     **CMake**, **Ninja**.
   - **Qt Creator** (luôn được tích sẵn).
4. Cài xong (khoảng 3 – 5 GB), mở **Qt Creator**.

## 2. Mở và chạy project
1. Qt Creator → **File → Open File or Project…** → chọn `client_qt/YRCClient/CMakeLists.txt`.
2. Màn hình *Configure Project*: tích kit **Desktop Qt 6.x MinGW 64-bit** → **Configure Project**.
3. Bấm nút **Run** (tam giác xanh, hoặc Ctrl+R). Lần đầu biên dịch mất khoảng 1 phút.
4. Muốn sửa giao diện (Yêu cầu 1): bấm đúp `mainwindow.ui` trong cây project để mở **Qt Designer**.

> Nếu Qt Creator báo không tìm thấy kit: **Edit → Preferences → Kits**, kiểm tra kit Desktop Qt 6.x MinGW
> có Compiler MinGW và Qt version 6.x (không có dấu chấm than đỏ).

## 3. Chạy với robot ảo
1. Mở YaskawaLabSim (`RUN.bat`). Tab **Bộ lập trình** → **Mode Switch** chọn **REMOTE**
   (tủ thật cũng chỉ nhận lệnh servo / di chuyển qua Ethernet khi ở REMOTE).
2. Trong YRCClient: IP `127.0.0.1`, Port `10040`, Local Port `10041` → **Connect**.
   Ô *Robot Status* hiện `REMOTE | Servo OFF | Stop`.
3. **ON Servo** → robot ảo bật servo, nút đổi thành **OFF Servo**.
4. Thử các chức năng (xem bảng dưới). Tab **Nhật ký / Ethernet** của YaskawaLabSim hiện từng gói nhận / gửi;
   khung *Ethernet log* của client hiện các gói ở dạng hex để đối chiếu với bảng gói tin trong tài liệu.

Muốn chạy client trên máy khác trong mạng LAN: mở YaskawaLabSim bằng `python run.py --lan`, client nhập IP của máy chạy mô phỏng.

## 3b. Không "Connect" / không điều khiển được

- **Robot ở PLAY hoặc TEACH:** client vẫn liên lạc được (nhãn trạng thái hiện `PLAY | ...`), nhưng robot **từ chối** bật servo và di chuyển, báo "Chua o che do REMOTE". Robot thật cũng vậy.
- **Mỗi lần xoay Mode Switch, robot tự tắt servo.** Sau khi xoay về REMOTE phải bấm **ON Servo** lại. Không cần Disconnect / Connect.
- **Nhãn hiện "KHONG CO TRA LOI tu robot":** robot ảo chưa chạy, hoặc sai IP / Port. Trên YaskawaLabSim, dòng trạng thái tab Nhật ký / Ethernet phải ghi "đang nghe". Nếu ghi "KHÔNG mở được" thì còn một cửa sổ YaskawaLabSim cũ giữ cổng 10040: đóng hết (Task Manager → python) rồi mở lại một cái.
- **Local Port bị chiếm** (còn một cửa sổ client cũ đang chạy): client tự chuyển sang cổng trống và ghi chú vào nhật ký. Nên đóng client cũ.

## 4. Các yêu cầu nằm ở đâu trong code

| Yêu cầu | Nút / ô | Hàm | Lệnh HSE |
|---|---|---|---|
| 3.2.1 UDP Connection | | `udpconnection.cpp`: `ConnectMotoman`, `SendCommand`, `onReadyRead` | |
| 3.2.2 Command Generator | | `yrccommand.cpp`: `defaultHeader`, `build`, `setServoOn`, `moveCartesian`… | |
| 3.2.3 Communication control | | `yrccommunication.cpp`: `YRCOnServo`, `OnYRCDataCallback`… | |
| YC 1 Giao diện | | `mainwindow.ui` | |
| 4.2.1 Servo on / off | Connect, ON Servo | `btn_Connect_Click`, `btn_OnOff_Servo_Click` | 0x83 inst 2, dữ liệu 1 / 2 |
| 4.2.2 Tới vị trí cho trước | Set Position + Link Abs / Line Abs | `btn_SetPosition_Click` → `YRCMoveCartesian` | 0x8A inst 1 (MOVJ) / 2 (MOVL) |
| 4.2.3 Tăng tiến từng trục | Incremental − / +, hoặc Line Inc | `incrementalMove` | 0x8A inst 3, hệ 17 (robot) / 19 (dụng cụ) |
| 4.2.4 Đọc toạ độ không gian | Get Position (tự cập nhật 200 ms) | `YRCReadPosition`, `updateRobotPosition` | 0x75 inst 101 |
| 4.2.5 Đọc toạ độ khớp | Get Joints | `YRCReadPositionPulse`, `updateRobotJointDeg` | 0x75 inst 1, chia tỉ lệ xung / độ |
| 4.2.6 Động học thuận | Calculate FK | `kinematics.cpp`: `forward`, `toPose` | |
| (thêm) Go Home | Go Home | `YRCGoHome` | 0x8B, mọi khớp 0 xung |
| (thêm) Tool On | Tool On / Tool Off | `YRCToolOn` | 0x78 inst 1001 (xem lưu ý) |
| (thêm) Reset Alarm, trạng thái | Reset Alarm, Robot Status | `YRCResetAlarm`, `YRCReadStatus` | 0x82, 0x72 |

Một số điểm khác với đoạn mã C# trong tài liệu:
- Tài liệu dùng `UdpClient` + một thread nhận. Qt dùng `QUdpSocket`: khi có gói đến, tín hiệu `readyRead` gọi
  `OnYRCDataCallback` ngay trong vòng lặp sự kiện, nên không cần thread riêng và cập nhật giao diện an toàn.
- `request_code[]` ghi mã lệnh theo request ID (byte 11) để biết gói trả lời thuộc lệnh nào, giống tài liệu.
- Lỗi (status ≠ 0) được dịch ra chữ, ví dụ added status 0x2100 là "chưa ở REMOTE", 0x2070 là "servo đang OFF".

## 5. Kiểm chứng động học thuận (4.2.6)
Bấm **Get Position**, **Get Joints** rồi **Calculate FK**: dòng dưới cùng báo sai lệch giữa toạ độ tính được và
toạ độ đọc từ robot. Với robot ảo, sai lệch khoảng 0.003 mm, chỉ do làm tròn số xung. Ô **Tool (mm)** = 45 là chiều dài
nam châm của robot ảo (toạ độ robot trả về là điểm cuối dụng cụ số 0). Đặt 0 để tính toạ độ mặt bích.

Kích thước dùng trong `kinematics.h`: D1 = 103, A1 = 20, A2 = 165, D4 = 165, D6 = 40 mm. Hướng tính theo quy ước
Yaskawa R = Rz · Ry · Rx (trục cố định).

## 6. Lưu ý khi chạy với robot thật
- IP tủ trong lab (ví dụ 192.168.1.13 như hình mẫu), máy tính đặt IP cùng dải. Tường lửa Windows phải cho phép YRCClient.
- **Tool On** ghi đầu ra OT#1 bằng lệnh 0x78 instance 1001. Đây là **mở rộng của mô phỏng**: tủ thật chỉ cho ghi
  network input (instance 2701…). Với robot thật, hỏi cán bộ hướng dẫn cách nối nam châm (thường dùng network input + JOB).
- Kích thước tay máy và chiều quay khớp lấy theo bản vẽ MotoMINI. Nếu FK lệch với robot thật, kiểm tra lại chiều dài dụng cụ
  và các hằng số trong `kinematics.h`.
