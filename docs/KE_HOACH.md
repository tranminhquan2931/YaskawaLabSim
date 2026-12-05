# Kiến trúc và kế hoạch YaskawaLabSim

## Công nghệ
| Phần | Chọn | Lý do |
|---|---|---|
| Ngôn ngữ | Python 3.12 | dễ đọc, dễ sửa, có sẵn numpy |
| Giao diện | PySide6 (Qt for Python) | giao diện giống phần mềm công nghiệp, cùng nền Qt với Bài 4 |
| 3D | PyVista / VTK nhúng trong Qt | hình robot ngay trong cửa sổ, đọc được STL nếu có model CAD thật |
| Bài 4 | Qt 6 + Qt Creator (C++), `QUdpSocket` | đúng yêu cầu đề |

## Cấu trúc mã
```
ylab/core     mathx (toán), kinematics (FK / IK giải tích), motion (MOVJ / MOVL / MOVC, jog, HOLD)
ylab/robot    inform (dịch + chạy INFORM), yrc (tủ YRC1000micro + bộ lập trình), hse (UDP 10040)
ylab/view     robot_model (hình khâu), scene3d (cảnh 3D)
ylab/gui      main (cửa sổ), pendant (bộ lập trình), editors (soạn JOB, bảng biến P)
ylab/mc       (GĐ3) thanh ghi, Ladder, Motion, trục servo, MSG-SNDE
ylab/plant    (GĐ2) bàn, palette, phôi, nam châm, băng tải, mâm xoay, thanh trượt, va chạm
ylab/labs     (GĐ4) đề bài, tự kiểm tra kết quả, lời giải mẫu
client_qt     (GĐ4) client Qt C++ mẫu cho Bài 4
```
Một vòng lặp 20 ms trong luồng giao diện: Ethernet → MC → robot → thiết bị → va chạm → vẽ 3D.

## Giai đoạn
1. **(xong)** Lõi robot + 3D + bộ lập trình + JOB INFORM + Ethernet.
2. **(xong)** Thiết bị Bài 1: bàn, palette A1 A2 A3 B C, phôi thép, nam châm OT#1 hút / thả (xếp chồng), va chạm;
   Control Panel (4 nút, 8 công tắc, 8 đèn) và I/O Box; nối IN#5–8 / OT#5–8 (YC 1.2, 2.1, 2.2);
   băng tải, mâm xoay, thanh trượt điều khiển tay; tab Nhiệm vụ (40 nhiệm vụ, hướng dẫn, code mẫu, lưu tích).
3. **(xong: 3a thanh ghi, Ladder, MSG-SNDE, Bài 2; 3b Motion, trục SVC, Test Run, Bài 3)** Machine controller MP3300 kiểu MPE720: Module Configuration (CPU301, 218IFD, LIO-04, SVC), thanh ghi S M G I O C D
   đủ kiểu B W L Q F D A, **Ladder vẽ đồ hoạ** (High-speed / Low-speed / Start / Function), chương trình Motion
   (ZRN MOV MVS IOW TIM1MS ABS INC WHILE IF), trục SVC với Fixed / Setting Parameter, về zero kiểu 19,
   giới hạn mềm, Test Run; băng tải + biến tần J1000, mâm xoay, thanh trượt B / C nam châm MAG2;
   MSG-SNDE đủ tham số, import struct header (Bài 2, 3).
4. **(xong)** Client Qt C++ mẫu (Bài 4) `client_qt/YRCClient`, hướng dẫn cài Qt + Qt Creator, kiểm thử với robot ảo.
5. (tuỳ chọn) Bài 5: camera ảo + OpenCV.

## Phần mềm nên cài
- Bắt buộc: Python 3.12.
- Bài 4: Qt 6 Open Source + Qt Creator (https://www.qt.io/download-open-source), kit MinGW.
- Gỡ lỗi Ethernet: Wireshark (lọc `udp.port == 10040`) hoặc Packet Sender.
- Hình robot giống thật (tuỳ chọn): tải CAD MotoMINI (STEP) trên trang Yaskawa, FreeCAD xuất từng khâu ra STL,
  đặt vào `assets/motomini/` (xem `ylab/view/robot_model.py`).
- Đối chiếu với hàng thật (tuỳ chọn, cần bản quyền): MotoSim EG-VRC (Yaskawa) cho INFORM; MPE720 Ver.7 cho Ladder/Motion.

## Cần kiểm tra trên robot thật
- Chiều dương các khớp (đang theo Hình 2 và tầm chuyển động Bảng 1; đổi ở `JOINT_SIGN` nếu khác).
- Chiều dài nam châm (đang 45 mm).

## Chỗ đề TN không khớp (mô phỏng theo Bảng 1)
- Bài 3 ghi cảm biến zero B1 = DI-08, C1 = DI-04; Bảng 1 ghi HOME_B = DI_06, HOME_C = DI_09.
- Bài 3 ghi "MW000001 11325", thực tế là MW00000.
