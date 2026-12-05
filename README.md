# YaskawaLabSim – Phòng thí nghiệm Kỹ thuật Robot ảo

Phần mềm mô phỏng bộ thí nghiệm Yaskawa của Bộ môn Điều khiển Tự động (ĐHBK TP.HCM). Bạn làm được các Bài 1–4 ngay trên máy tính:
robot **MotoMINI** + tủ **YRC1000micro** (JOB INFORM), machine controller **MP3300** (Ladder, Motion, 3 trục servo),
băng tải, mâm xoay, thanh trượt, Control Panel, I/O Box và **High-Speed Ethernet Server** (UDP 10040).
Hình 3D hiện ngay trong cửa sổ chương trình, không cần cài phần mềm 3D riêng.

![Giao diện YaskawaLabSim](docs/anh_giai_doan2.png)

---

## Mục lục
1. [Yêu cầu](#1-yêu-cầu)
2. [Tải mã nguồn](#2-tải-mã-nguồn)
3. [Cài đặt (làm một lần)](#3-cài-đặt-làm-một-lần)
4. [Chạy mô phỏng](#4-chạy-mô-phỏng)
5. [Thao tác cơ bản](#5-thao-tác-cơ-bản)
6. [Bài 4: client Qt C++](#6-bài-4-client-qt-c)
7. [Chạy kiểm thử](#7-chạy-kiểm-thử)
8. [Lỗi thường gặp](#8-lỗi-thường-gặp)
9. [Cấu trúc thư mục](#9-cấu-trúc-thư-mục)
10. [Tính năng đã có](#10-tính-năng-đã-có)

---

## 1. Yêu cầu

| Thành phần | Ghi chú |
|---|---|
| Hệ điều hành | Windows 10/11 (khuyên dùng). macOS và Linux cũng chạy được. |
| Python | **3.12** (3.10 trở lên đều được) |
| Thư viện | `numpy`, `PySide6`, `pyvista`, `pyvistaqt` (tự cài bằng `SETUP.bat`) |
| Card đồ hoạ | Hỗ trợ OpenGL (máy văn phòng bình thường là đủ) |
| Bài 4 (tuỳ chọn) | Qt 6 + Qt Creator, xem [mục 6](#6-bài-4-client-qt-c) |

## 2. Tải mã nguồn

**Cách 1, không cần Git:** vào trang repo trên GitHub, bấm nút xanh **Code → Download ZIP**, rồi giải nén ra một thư mục,
ví dụ `D:\LabSim\YaskawaLabSim`.

**Cách 2, dùng Git:**
```bash
git clone https://github.com/tranminhquan2931/YaskawaLabSim.git
cd YaskawaLabSim
```

> Nên đặt thư mục ở đường dẫn **không dấu, không khoảng trắng** để tránh lỗi khi tạo môi trường ảo.

## 3. Cài đặt (làm một lần)

### Windows
1. Cài **Python 3.12** từ https://www.python.org/downloads/.
   Ở màn hình đầu tiên của trình cài, nhớ tích **Add python.exe to PATH**.
2. Bấm đúp **`SETUP.bat`**. Script sẽ:
   - tạo môi trường ảo `.venv` ngay trong thư mục dự án,
   - cài các thư viện trong `requirements.txt` (cần mạng, tải khoảng vài trăm MB),
   - chạy thử kiểm thử phần lõi. Thấy dòng `KET QUA: TAT CA DAT` là cài thành công.

Nếu muốn cài bằng tay trong Command Prompt / PowerShell:
```bat
cd /d D:\LabSim\YaskawaLabSim
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### macOS / Linux
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## 4. Chạy mô phỏng

### Windows
Bấm đúp **`RUN.bat`**. Cửa sổ chính *YaskawaLabSim – Phòng thí nghiệm Kỹ thuật Robot ảo* hiện ra với khung 3D bên trái và các tab bên phải.

Muốn chạy từ dòng lệnh:
```bat
RUN.bat
RUN.bat --lan
```

### macOS / Linux
```bash
.venv/bin/python run.py
.venv/bin/python run.py --lan
```

### Tuỳ chọn `--lan`
Mặc định robot ảo chỉ nhận lệnh UDP (cổng **10040**) từ chính máy đó (`127.0.0.1`).
Thêm `--lan` để máy khác trong mạng LAN gửi lệnh tới được (ví dụ chạy client Bài 4 hoặc MP3300 thật trên máy khác).
Khi đó cần cho phép Python qua Windows Firewall.

### Dữ liệu được lưu ở đâu
Chương trình tự lưu công việc vào thư mục `projects/` (tạo tự động khi chạy lần đầu):
- `projects/_tu_dong_luu.json`: JOB, biến vị trí, ladder, Motion, thông số trục… Mở lại chương trình là có lại.
- `projects/tien_do_nhiem_vu.json`: các nhiệm vụ đã tích hoàn thành ở tab **Nhiệm vụ ✓**.

## 5. Thao tác cơ bản

### Các tab chính
| Tab | Dùng để |
|---|---|
| **Bộ lập trình** | Mode Switch TEACH/PLAY/REMOTE, SERVO ON, E-STOP, HOLD, START, hệ toạ độ, tốc độ jog, phím trục |
| **JOB (INFORM)** | Soạn và chạy chương trình INFORM (MOVJ, MOVL, DOUT, WAIT, IF…) |
| **Biến vị trí P** | Dạy và sửa các điểm P000–P127 |
| **Control Panel & I/O** | 4 nút, 8 công tắc, 8 đèn, I/O Box (Bài 1) |
| **Thiết bị** | Bày vật lên palette, điều khiển tay băng tải, mâm xoay, thanh trượt |
| **MPE720 (MP3300)** | Ladder, Motion, thanh ghi, Module Configuration, MSG-SNDE, Test Run (Bài 2, 3) |
| **Nhiệm vụ ✓** | 40 nhiệm vụ của Bài 1–4: đề bài, hướng dẫn từng bước, code mẫu, nút nạp code |
| **Nhật ký / Ethernet** | Nhật ký hoạt động và các gói UDP nhận / gửi |

### Jog robot bằng bàn phím (chế độ TEACH)
1. Tab **Bộ lập trình**: Mode Switch để **TEACH**, bấm **SERVO ON READY**.
2. **Giữ phím SPACE** (tương đương Enable Switch trên bộ lập trình thật). Đèn SERVO ON sáng.
3. Vừa giữ SPACE vừa giữ phím trục:

   | Trục | + | − |
   |---|---|---|
   | S (1) | Q | A |
   | L (2) | W | S |
   | U (3) | E | D |
   | R (4) | R | F |
   | B (5) | T | G |
   | T (6) | Y | H |

   Ở hệ CARTESIAN/TOOL/USER, 6 trục tương ứng là X, Y, Z, Rx, Ry, Rz.
4. Buông SPACE là servo tắt, giống tủ thật. Phím tắt không có tác dụng khi con trỏ đang ở trong ô soạn thảo (bấm **Esc** để thoát ô).

### Làm bài theo tab Nhiệm vụ (cách nhanh nhất)
1. Mở tab **Nhiệm vụ ✓**, chọn bài và nhiệm vụ.
2. Đọc đề và hướng dẫn. Bấm **Nạp vào robot** (với code INFORM) hoặc **Nạp vào MP3300** (với Ladder / Motion).
   Chương trình tự nạp JOB, dạy điểm và bày vật.
3. Chạy JOB: chuyển sang **PLAY**, bấm **SERVO ON READY**, rồi **START**.
   Với MP3300: tab **MPE720 (MP3300)**, bật **RUN**.

### Tiện ích
- **⟲ Reset hệ thống** (thanh trên khung 3D hoặc menu Tệp): đưa cả trạm về như lúc vừa nạp code. Robot về 0, servo OFF, xoá alarm, bày lại vật.
  JOB, biến P, ladder, Motion và thông số trục vẫn giữ nguyên.
- **Tách tab ra cửa sổ riêng**: bấm đúp tên tab, chuột phải → *Tách ra cửa sổ riêng*, hoặc nút **⧉ Tách tab**. Đóng cửa sổ đó thì tab gắn lại chỗ cũ.
- Ô **Chiếu dọc + khoảng cách** trên khung 3D: hiện khoảng cách từ nam châm xuống mặt bên dưới (xanh > 20 mm, vàng 5–20 mm, đỏ < 5 mm).
  Ô **Bóng đổ**: bật bóng thật. Máy yếu bị giật thì tắt đi.

## 6. Bài 4: client Qt C++

Thư mục `client_qt/YRCClient` là project Qt 6 (CMake) điều khiển robot qua High-Speed Ethernet Server. Tóm tắt:

1. Cài **Qt 6 Open Source** + **Qt Creator** (kit *Desktop Qt 6.x MinGW 64-bit*, kèm CMake và Ninja).
2. Qt Creator → **File → Open File or Project…** → chọn `client_qt/YRCClient/CMakeLists.txt` → **Configure Project** → **Run** (Ctrl+R).
3. Mở YaskawaLabSim, tab **Bộ lập trình** → Mode Switch **REMOTE**.
4. Trong YRCClient nhập IP `127.0.0.1`, Port `10040`, Local Port `10041` → **Connect** → **ON Servo**.

Hướng dẫn đầy đủ (cài Qt từng bước, bảng yêu cầu ↔ hàm ↔ lệnh HSE, xử lý lỗi kết nối): [`client_qt/HUONG_DAN_QT.md`](client_qt/HUONG_DAN_QT.md).

![Client Qt](docs/anh_giai_doan4_qt.png)

## 7. Chạy kiểm thử

Các file kiểm thử chạy thẳng bằng Python, không cần mở giao diện. Mỗi file in `KET QUA: TAT CA DAT` nếu đạt.

Windows:
```bat
.venv\Scripts\python.exe tests\test_core.py
.venv\Scripts\python.exe tests\test_plant.py
.venv\Scripts\python.exe tests\test_samples.py
.venv\Scripts\python.exe tests\test_mc.py
.venv\Scripts\python.exe tests\test_mc3.py
```

macOS / Linux: thay `.venv\Scripts\python.exe` bằng `.venv/bin/python` và `\` bằng `/`.
Nếu đã cài `pytest` thì có thể chạy tất cả bằng `python -m pytest tests`.

| File | Kiểm tra |
|---|---|
| `test_core.py` | Động học thuận / nghịch, nội suy, INFORM, tủ YRC, Ethernet UDP |
| `test_plant.py` | Bàn, palette, phôi, nam châm, va chạm, băng tải, mâm xoay, Control Panel |
| `test_samples.py` | Code mẫu của tab Nhiệm vụ |
| `test_mc.py` | MP3300: thanh ghi, Ladder, MSG-SNDE, Bài 2 |
| `test_mc3.py` | MP3300: Motion, trục servo, về zero, Bài 3 |

## 8. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `SETUP.bat` báo **Chưa có Python** | Cài lại Python và tích *Add python.exe to PATH*, rồi mở lại `SETUP.bat`. |
| `RUN.bat` báo **Chay SETUP.bat truoc** | Chưa có `.venv`. Chạy `SETUP.bat` trước. |
| `pip` thất bại khi cài | Kiểm tra mạng / proxy, rồi chạy lại `SETUP.bat`. |
| Cửa sổ 3D đen hoặc chương trình tắt ngay | Cập nhật driver card đồ hoạ. Tắt ô **Bóng đổ**. |
| Jog không chạy | Phải ở **TEACH**, đã bấm **SERVO ON READY** và đang **giữ SPACE**. Bấm vào khung 3D nếu con trỏ đang ở ô soạn thảo. |
| Robot không nhận lệnh Ethernet | Robot phải ở **REMOTE** mới nhận lệnh servo / di chuyển. Mỗi lần xoay Mode Switch robot tự tắt servo, phải bấm ON Servo lại. |
| Tab Nhật ký ghi cổng 10040 **KHÔNG mở được** | Còn một cửa sổ YaskawaLabSim khác đang chạy. Đóng hết (Task Manager → python) rồi mở lại một cửa sổ. |
| Đã chuyển thư mục dự án sang chỗ khác và không chạy được | Xoá thư mục `.venv` rồi chạy lại `SETUP.bat`. |

## 9. Cấu trúc thư mục

```
YaskawaLabSim/
├─ SETUP.bat, RUN.bat     cài đặt / chạy trên Windows
├─ run.py                 điểm khởi động (python run.py [--lan])
├─ requirements.txt       thư viện Python cần cài
├─ ylab/
│  ├─ core/               toán, động học FK / IK, nội suy MOVJ / MOVL / MOVC
│  ├─ robot/              tủ YRC1000micro, trình dịch INFORM, Ethernet UDP 10040
│  ├─ mc/                 MP3300: thanh ghi, Ladder, Motion, trục servo
│  ├─ plant/              bàn, palette, phôi, băng tải, mâm xoay, thanh trượt, va chạm
│  ├─ labs/               đề bài, hướng dẫn, code mẫu (tab Nhiệm vụ)
│  ├─ view/               cảnh 3D, hình robot
│  └─ gui/                cửa sổ chính, bộ lập trình, MPE720
├─ client_qt/             Bài 4: client Qt C++ (YRCClient) + hướng dẫn
├─ tests/                 kiểm thử tự động
├─ docs/                  ảnh minh hoạ, kế hoạch (KE_HOACH.md)
└─ projects/              dữ liệu tự lưu khi chạy (tạo tự động)
```

## 10. Tính năng đã có

- **Bài 1 – Vận hành robot:** động học giải tích MotoMINI theo Bảng 1; bộ lập trình đủ phím; biến P000–P127, dạy hệ USER;
  JOB INFORM có kiểm tra lỗi, TEST START, FWD / BWD, STEP / 1CYCLE / AUTO; bàn thí nghiệm, palette A1 A2 A3 B C, phôi thép,
  nam châm OT#1, xếp chồng; va chạm với thiết bị và tự va chạm; Control Panel, I/O Box nối đúng Bảng 1.
- **Bài 2 – Giao tiếp robot với machine controller:** MP3300 kiểu MPE720, thanh ghi S M G I O C D, Ladder tự vẽ sơ đồ thang,
  MSG-SNDE gửi khung tới robot qua UDP.
- **Bài 3 – Điều khiển servo:** 3 trục A1 (mâm xoay), B1, C1 (thanh trượt); chương trình Motion (ZRN, MOV, MVS, IOW, WHILE, IF…),
  về zero kiểu 19, giới hạn mềm, Test Run.
- **Bài 4 – Giao tiếp robot với máy tính:** High-Speed Ethernet Server (các lệnh 0x70–0x8B) và client Qt C++ mẫu.

Chi tiết kiến trúc và kế hoạch: [`docs/KE_HOACH.md`](docs/KE_HOACH.md).
