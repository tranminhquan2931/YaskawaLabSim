"""Cửa sổ chính YaskawaLabSim: robot MotoMINI + bộ lập trình + JOB INFORM + thiết bị lab + Ethernet + nhiệm vụ.

Chạy:  python run.py            (Ethernet chỉ nghe 127.0.0.1)
       python run.py --lan      (cho máy khác trong mạng LAN kết nối UDP 10040)
"""
import json
import os
import re
import sys
import time

from PySide6.QtCore import Qt, QTimer, QEvent, QObject
from PySide6.QtWidgets import (QApplication, QMainWindow, QSplitter, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QComboBox, QLabel, QPlainTextEdit, QMessageBox, QInputDialog, QMenu,
                               QFileDialog, QRadioButton, QButtonGroup, QGroupBox, QGridLayout, QSpinBox, QCheckBox,
                               QLineEdit, QToolButton)
from pyvistaqt import QtInteractor

from ..robot.yrc import YRCError
from ..station import Station
from ..robot import inform
from ..core.motion import MotionError
from ..view.scene3d import Scene3D
from ..view.lab3d import Lab3D
from ..view.guide3d import DropGuide
from .mpe720 import MPE720Tab
from .tabs import TasksTab, PanelTab, DevicesTab
from .pendant import Pendant, hold_button
from .editors import CodeEditor, InformHighlighter, PosTable, MONO

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROJ_DIR = os.path.join(ROOT, "projects")
AUTOSAVE = os.path.join(PROJ_DIR, "_tu_dong_luu.json")
PROGRESS = os.path.join(PROJ_DIR, "tien_do_nhiem_vu.json")
DT = 0.02
JOG_KEYS = {Qt.Key_Q: (0, 1), Qt.Key_A: (0, -1), Qt.Key_W: (1, 1), Qt.Key_S: (1, -1), Qt.Key_E: (2, 1),
            Qt.Key_D: (2, -1), Qt.Key_R: (3, 1), Qt.Key_F: (3, -1), Qt.Key_T: (4, 1), Qt.Key_G: (4, -1),
            Qt.Key_Y: (5, 1), Qt.Key_H: (5, -1)}


class KeyFilter(QObject):
    """SPACE = Enable Switch, Q..H = phím trục; bỏ qua khi đang gõ trong ô soạn thảo."""

    def __init__(self, win):
        super().__init__()
        self.w = win

    def eventFilter(self, obj, ev):
        t = ev.type()
        if t in (QEvent.KeyPress, QEvent.KeyRelease) and not ev.isAutoRepeat():
            fw = QApplication.focusWidget()
            if isinstance(fw, (QPlainTextEdit, QLineEdit)) and not fw.isReadOnly():
                if ev.key() == Qt.Key_Escape and t == QEvent.KeyPress:
                    self.w.setFocus()
                    return True
                return False
            k = ev.key()
            if k == Qt.Key_Space:
                self.w.act("enable", t == QEvent.KeyPress)
                return True
            if k in JOG_KEYS and self.w.pendant.isVisible():
                ax, d = JOG_KEYS[k]
                self.w.act("jog", ax, d if t == QEvent.KeyPress else 0)
                return True
        if t == QEvent.ApplicationDeactivate:
            self.w.act("enable", False)
        return False


class TabWindow(QWidget):
    """một tab được tách ra thành cửa sổ riêng; đóng cửa sổ thì tab gắn lại vào cửa sổ chính."""

    def __init__(self, main, page, title):
        super().__init__(None, Qt.Window)
        self.main, self.page, self.title = main, page, title
        self.setWindowTitle(title.replace("&&", "&") + " – YaskawaLabSim")
        v = QVBoxLayout(self)
        v.setContentsMargins(4, 4, 4, 4)
        h = QHBoxLayout()
        h.addWidget(QLabel("Cửa sổ tách từ cửa sổ chính. Đóng cửa sổ này (hoặc bấm nút bên phải) để gắn lại."))
        h.addStretch(1)
        h.addWidget(QPushButton("⇤ Gắn lại vào cửa sổ chính", clicked=self.close))
        v.addLayout(h)
        v.addWidget(page, 1)
        page.show()
        self.resize(max(page.width(), 640), max(page.height(), 720))

    def closeEvent(self, e):
        self.main._reattach(self)
        e.accept()


class MainWindow(QMainWindow):
    def __init__(self, lan=False):
        super().__init__()
        self.setWindowTitle("YaskawaLabSim – Phòng thí nghiệm Kỹ thuật Robot ảo (MotoMINI / YRC1000micro)")
        self.resize(1500, 900)
        self.logs = []
        self.st = Station(log=self.log, lan=lan)
        self.y = self.st.yrc
        self.hse = self.st.hse
        self.cur_job = "MAIN"
        # ---- bố cục
        split = QSplitter(Qt.Horizontal)
        self.view = QtInteractor(split)
        self.scene = Scene3D(self.view)
        self.lab3d = Lab3D(self.scene)
        self.guide = DropGuide(self.scene)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        for nm, lab in (("iso", "Góc nhìn 3D"), ("front", "Trước"), ("side", "Bên"), ("top", "Trên")):
            bar.addWidget(QPushButton(lab, clicked=lambda _=False, nm=nm: (self.scene.set_view(nm), self.scene.render())))
        b_reset = QPushButton("⟲ Reset hệ thống", clicked=self.reset_system,
                              toolTip="Đưa cả trạm về như lúc vừa nạp code: robot về 0, servo OFF, hết alarm, I/O = 0,\n"
                                      "bày lại vật của bài đang làm, mâm xoay / thanh trượt về vị trí lúc bật máy, MP3300 STOP.\n"
                                      "Giữ nguyên JOB, biến vị trí P, ladder / Motion / thông số trục.")
        b_reset.setStyleSheet("background:#ffcdd2; font-weight:bold")
        bar.addWidget(b_reset)
        bar.addStretch(1)
        self.cb_guide = QCheckBox("Chiếu dọc + khoảng cách", checked=True,
                                  toolTip="Chấm chiếu thẳng từ nam châm (hoặc đáy vật đang hút) xuống mặt bên dưới,\n"
                                          "màu theo khoảng cách: xanh > 20 mm, vàng 5–20 mm, đỏ < 5 mm.")
        self.cb_guide.toggled.connect(lambda on: (self.guide.set_visible(on), self.scene.render()))
        self.cb_shadow = QCheckBox("Bóng đổ", checked=False,
                                   toolTip="Bóng đổ thật, đèn chiếu thẳng từ trên xuống. Máy yếu có thể bị giật.")
        self.cb_shadow.toggled.connect(lambda on: (self.guide.set_shadows(on), self.scene.render()))
        bar.addWidget(self.cb_guide)
        bar.addWidget(self.cb_shadow)
        lv.addLayout(bar)
        lv.addWidget(self.view.interactor, 1)
        split.addWidget(left)
        self.tabs = QTabWidget()
        self.pendant = Pendant(self.act)
        self.tabs.addTab(self.pendant, "Bộ lập trình")
        self.tabs.addTab(self._tab_job(), "JOB (INFORM)")
        self.tabs.addTab(self._tab_pos(), "Biến vị trí P")
        self.panel_tab = PanelTab(self.st)
        self.tabs.addTab(self.panel_tab, "Control Panel && I/O")
        self.dev_tab = DevicesTab(self.st, self.log)
        self.tabs.addTab(self.dev_tab, "Thiết bị")
        self.mpe_tab = MPE720Tab(self.st, self.log)
        self.tabs.addTab(self.mpe_tab, "MPE720 (MP3300)")
        self.tasks_tab = TasksTab(self, PROGRESS)
        self.tabs.addTab(self.tasks_tab, "Nhiệm vụ ✓")
        self.tabs.addTab(self._tab_log(), "Nhật ký / Ethernet")
        self._pages = [(self.tabs.widget(i), self.tabs.tabText(i)) for i in range(self.tabs.count())]
        self._detached = []
        self.tabs.tabBarDoubleClicked.connect(self.detach_tab)
        tb = self.tabs.tabBar()
        tb.setContextMenuPolicy(Qt.CustomContextMenu)
        tb.customContextMenuRequested.connect(self._tab_menu)
        corner = QToolButton(text="⧉ Tách tab", autoRaise=True,
                             toolTip="Tách tab đang xem ra cửa sổ riêng để xem nhiều tab cùng lúc\n"
                                     "(hoặc bấm đúp / chuột phải vào tên tab). Đóng cửa sổ đó thì tab gắn lại.")
        corner.clicked.connect(lambda: self.detach_tab(self.tabs.currentIndex()))
        self.tabs.setCornerWidget(corner, Qt.TopRightCorner)
        split.addWidget(self.tabs)
        split.setSizes([800, 700])
        self.setCentralWidget(split)
        self._menu()
        self.status = QLabel()
        self.statusBar().addWidget(self.status, 1)
        self._load(AUTOSAVE, quiet=True)
        self.hse.start()
        self.st.setup("A1A2")
        self._key = KeyFilter(self)
        QApplication.instance().installEventFilter(self._key)
        self._n = 0
        self.timer = QTimer(self, interval=int(DT * 1000), timeout=self.tick)
        self.timer.start()

    # ------------------------------------------------------------ menu / dự án
    def _menu(self):
        m = self.menuBar().addMenu("Tệp")
        m.addAction("Mở dự án…", self.open_project)
        m.addAction("Lưu dự án…", self.save_project)
        m.addSeparator()
        m.addAction("Reset hệ thống (về trạng thái ban đầu)", self.reset_system)

    def project(self):
        return {"version": 2, "robot": self.y.to_dict(), "mc": self.st.mc.to_dict()}

    def _load(self, path, quiet=False):
        if not os.path.exists(path):
            return
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
            self.y.from_dict(d.get("robot", {}))
            if "mc" in d:
                self.st.mc.from_dict(d["mc"])
                self.mpe_tab.reload()
            self.cur_job = self.y.job_sel
            self._load_jobs()
            self.log(f"[du an] da mo {os.path.basename(path)}")
        except (OSError, ValueError, KeyError, TypeError) as e:
            if not quiet:
                QMessageBox.warning(self, "Mở dự án", f"Không đọc được tệp: {e}")

    def open_project(self):
        p, _ = QFileDialog.getOpenFileName(self, "Mở dự án", PROJ_DIR, "Dự án (*.json)")
        if p:
            self._load(p)

    def save_project(self, path=None):
        self._save_job_text()
        p = path or QFileDialog.getSaveFileName(self, "Lưu dự án", PROJ_DIR, "Dự án (*.json)")[0]
        if not p:
            return
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(self.project(), fh, ensure_ascii=False, indent=1)
        if not path:
            self.log(f"[du an] da luu {os.path.basename(p)}")

    # ------------------------------------------------------------ tách tab ra cửa sổ riêng
    def _tab_menu(self, pos):
        i = self.tabs.tabBar().tabAt(pos)
        if i < 0:
            return
        m = QMenu(self)
        m.addAction("Tách ra cửa sổ riêng", lambda: self.detach_tab(i))
        if self._detached:
            m.addAction("Gắn lại mọi tab đã tách", self.reattach_all)
        m.exec(self.tabs.tabBar().mapToGlobal(pos))

    def detach_tab(self, i):
        if i < 0 or self.tabs.count() <= 1:
            return None
        page, title = self.tabs.widget(i), self.tabs.tabText(i)
        self.tabs.removeTab(i)
        win = TabWindow(self, page, title)
        self._detached.append(win)
        g = self.geometry()
        win.move(g.x() + 60 + 30 * len(self._detached), g.y() + 60 + 30 * len(self._detached))
        win.show()
        return win

    def _reattach(self, win):
        if win not in self._detached:
            return
        self._detached.remove(win)
        order = [p for p, _ in self._pages]                  # giữ đúng thứ tự tab ban đầu
        pos = order.index(win.page)
        idx = sum(1 for k in range(self.tabs.count()) if order.index(self.tabs.widget(k)) < pos)
        self.tabs.insertTab(idx, win.page, win.title)
        self.tabs.setCurrentWidget(win.page)

    def reattach_all(self):
        for w in list(self._detached):
            w.close()

    def show_page(self, page):
        """đưa một tab ra trước, dù đang gắn hay đã tách."""
        for w in self._detached:
            if w.page is page:
                w.raise_()
                w.activateWindow()
                return
        self.tabs.setCurrentWidget(page)

    def closeEvent(self, e):
        self.reattach_all()
        try:
            self.save_project(AUTOSAVE)
        except OSError:
            pass
        self.hse.stop()
        self.view.close()
        super().closeEvent(e)

    # ------------------------------------------------------------ lệnh từ giao diện
    def act(self, name, *a):
        y = self.y
        try:
            if name == "set_mode":
                y.set_mode(a[0])
            elif name == "servo_on_ready":
                y.servo_on_ready()
            elif name == "enable":
                y.set_enable(a[0])
            elif name == "toggle_estop":
                y.set_estop(not y.estop)
            elif name == "reset_alarm":
                y.reset_alarm()
            elif name == "start_play":
                self._save_job_text()
                y.start("play")
            elif name == "hold":
                y.hold(True)
            elif name == "set_coord":
                y.coord = a[0]
            elif name == "set_uf":
                y.uf_no = a[0]
            elif name == "set_speed":
                y.speed = a[0]
            elif name == "high_speed":
                y.high_speed = a[0]
            elif name == "jog":
                y.jog(a[0], a[1])
            elif name in ("work_home", "second_home", "release_manual", "test_release", "abort"):
                getattr(y, name)()
            elif name == "toggle_out":
                y.toggle_out(a[0])
        except (YRCError, MotionError, ValueError) as e:
            self.log(f"[!] {e}")
            self.statusBar().showMessage(str(e), 4000)

    def log(self, msg):
        self.logs.append(f"{time.strftime('%H:%M:%S')}  {msg}")
        del self.logs[:-500]

    # ------------------------------------------------------------ tab JOB
    def _tab_job(self):
        w = QWidget()
        v = QVBoxLayout(w)
        h = QHBoxLayout()
        self.cb_job = QComboBox()
        self.cb_job.currentTextChanged.connect(self._job_changed)
        h.addWidget(QLabel("JOB:"))
        h.addWidget(self.cb_job, 1)
        for t, fn in (("Tạo mới", self.job_new), ("Đổi tên", self.job_rename), ("Xoá", self.job_delete),
                      ("Đặt làm JOB chạy (Select Job)", self.job_select)):
            h.addWidget(QPushButton(t, clicked=fn))
        v.addLayout(h)
        h = QHBoxLayout()
        b = QPushButton("INFORM LIST ▾")
        menu = QMenu(b)
        for grp, items in inform.INFORM_LIST.items():
            sm = menu.addMenu(grp)
            for it in items:
                sm.addAction(it, lambda it=it: self.ed.insert_after_cursor(it))
        b.setMenu(menu)
        h.addWidget(b)
        h.addWidget(QPushButton("Chèn MOVJ tại vị trí robot", clicked=lambda: self.insert_move("MOVJ")))
        h.addWidget(QPushButton("Chèn MOVL tại vị trí robot", clicked=lambda: self.insert_move("MOVL")))
        h.addWidget(QPushButton("Kiểm tra", clicked=self.check_job))
        v.addLayout(h)
        self.ed = CodeEditor()
        self.hl = InformHighlighter(self.ed.document())
        v.addWidget(self.ed, 1)
        h = QHBoxLayout()
        h.addWidget(hold_button("INTERLOCK + TEST START (giữ)", self.test_start, lambda: self.act("test_release"),
                                "background:#ffe0b2"))
        h.addWidget(hold_button("FWD (giữ)", lambda: self.step_line(1), lambda: self.act("release_manual")))
        h.addWidget(hold_button("BWD (giữ)", lambda: self.step_line(-1), lambda: self.act("release_manual")))
        h.addWidget(QPushButton("Huỷ chạy", clicked=lambda: self.act("abort")))
        gb = QGroupBox("Chu trình")
        gh = QHBoxLayout(gb)
        self.cycle_grp = QButtonGroup(self)
        for c in ("STEP", "1CYCLE", "AUTO"):
            r = QRadioButton(c)
            r.setChecked(c == "AUTO")
            r.toggled.connect(lambda on, c=c: on and setattr(self.y, "cycle", c))
            self.cycle_grp.addButton(r)
            gh.addWidget(r)
        h.addWidget(gb)
        v.addLayout(h)
        v.addWidget(QLabel("Chạy thử: TEACH → SERVO ON READY → giữ SPACE (Enable) → giữ nút TEST START. "
                           "Đang gõ code thì bấm Esc trước khi dùng SPACE."))
        self._load_jobs()
        return w

    def _load_jobs(self):
        if not hasattr(self, "cb_job"):
            return
        self.cb_job.blockSignals(True)
        self.cb_job.clear()
        self.cb_job.addItems(sorted(self.y.jobs))
        if self.cur_job not in self.y.jobs:
            self.cur_job = sorted(self.y.jobs)[0]
        self.cb_job.setCurrentText(self.cur_job)
        self.cb_job.blockSignals(False)
        self.ed.setPlainText(self.y.jobs[self.cur_job])

    def _save_job_text(self):
        if self.cur_job in self.y.jobs:
            self.y.jobs[self.cur_job] = self.ed.toPlainText()

    def _job_changed(self, name):
        if not name:
            return
        self._save_job_text()
        self.cur_job = name
        self.ed.setPlainText(self.y.jobs[name])
        self.y.cursor = (name, 0)

    def _ask_name(self, title, default=""):
        n, ok = QInputDialog.getText(self, title, "Tên JOB (tối đa 32 ký tự: chữ, số, _ -):", text=default)
        n = n.strip().upper()
        if not ok or not n:
            return None
        if not re.fullmatch(r"[A-Z0-9_\-]{1,32}", n) or n in self.y.jobs:
            QMessageBox.warning(self, title, "Tên không hợp lệ hoặc đã có")
            return None
        return n

    def job_new(self):
        n = self._ask_name("Create new job")
        if n:
            self._save_job_text()
            self.y.jobs[n] = "NOP\nEND"
            self.cur_job = n
            self._load_jobs()

    def job_rename(self):
        n = self._ask_name("Đổi tên JOB", self.cur_job)
        if n:
            self._save_job_text()
            self.y.jobs[n] = self.y.jobs.pop(self.cur_job)
            if self.y.job_sel == self.cur_job:
                self.y.job_sel = n
            self.cur_job = n
            self._load_jobs()

    def job_delete(self):
        if len(self.y.jobs) <= 1:
            return
        if QMessageBox.question(self, "Xoá JOB", f"Xoá JOB {self.cur_job}?") == QMessageBox.Yes:
            self.y.jobs.pop(self.cur_job)
            self.cur_job = sorted(self.y.jobs)[0]
            self._load_jobs()

    def job_select(self):
        self._save_job_text()
        self.y.job_sel = self.cur_job
        self.log(f"[YRC] JOB chay: {self.cur_job}")

    def insert_move(self, op):
        used = set(self.y.pvars)
        n = next(i for i in range(128) if i not in used)
        self.y.pvar_modify(n)
        self.ed.insert_after_cursor(f"MOVJ P{n:03d} VJ=10.00" if op == "MOVJ" else f"MOVL P{n:03d} V=50.0")
        self._save_job_text()

    def check_job(self):
        self._save_job_text()
        errs = self.y.check_jobs()
        mine = {a: m for j, a, m in errs if j == self.cur_job}
        self.ed.mark(None, mine)
        if errs:
            j, a, m = errs[0]
            QMessageBox.warning(self, "Kiểm tra", f"{len(errs)} lỗi. Đầu tiên: JOB {j} dòng {a:04d}: {m}")
        else:
            QMessageBox.information(self, "Kiểm tra", "Không có lỗi")

    def test_start(self):
        self._save_job_text()
        self.y.cursor = (self.cur_job, self.ed.cursor_line())
        try:
            self.y.start("test")
        except (YRCError, MotionError) as e:
            self.log(f"[!] {e}")
            self.statusBar().showMessage(str(e), 4000)

    def step_line(self, d):
        self._save_job_text()
        self.y.cursor = (self.cur_job, self.ed.cursor_line())
        try:
            self.y.step_line(d)
        except (YRCError, MotionError) as e:
            self.log(f"[!] {e}")
            self.statusBar().showMessage(str(e), 4000)

    # ------------------------------------------------------------ tab biến vị trí
    def _tab_pos(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.ptab = PosTable()
        v.addWidget(self.ptab, 1)
        h = QHBoxLayout()
        h.addWidget(QPushButton("MODIFY + ENTER (ghi vị trí hiện tại)", clicked=self.p_modify))
        h.addWidget(hold_button("FWD (giữ: đi tới điểm)", self.p_fwd, lambda: self.act("release_manual")))
        h.addWidget(QPushButton("Data → Clear data", clicked=self.p_clear))
        h.addWidget(QPushButton("Nhập giá trị…", clicked=self.p_edit))
        v.addLayout(h)
        g = QGroupBox("Dạy hệ toạ độ USER từ 3 điểm (ORG, XX, XY)")
        gl = QGridLayout(g)
        self.uf_spin = [QSpinBox() for _ in range(4)]
        for i, (lab, sp) in enumerate(zip(("UF số", "P ORG", "P XX", "P XY"), self.uf_spin)):
            sp.setRange(1 if i == 0 else 0, 63 if i == 0 else 127)
            gl.addWidget(QLabel(lab), 0, i)
            gl.addWidget(sp, 1, i)
        gl.addWidget(QPushButton("Dạy hệ USER", clicked=self.teach_uf), 1, 4)
        v.addWidget(g)
        return w

    def p_modify(self):
        self.y.pvar_modify(self.ptab.current())

    def p_fwd(self):
        try:
            self.y.pvar_goto(self.ptab.current())
        except (YRCError, MotionError) as e:
            self.statusBar().showMessage(str(e), 4000)

    def p_clear(self):
        self.y.pvar_clear(self.ptab.current())

    def p_edit(self):
        n = self.ptab.current()
        cur = self.y.pvar_get(n) or [200, 0, 150, 180, 0, 0]
        txt, ok = QInputDialog.getText(self, f"P{n:03d}", "X Y Z Rx Ry Rz (mm, độ):", text=" ".join(f"{v:.3f}" for v in cur))
        if ok:
            try:
                v = [float(x) for x in txt.replace(",", " ").split()]
                assert len(v) == 6
                self.y.pvar_set(n, v)
            except (ValueError, AssertionError):
                QMessageBox.warning(self, "Nhập", "Cần 6 số")

    def teach_uf(self):
        no, a, b, c = (s.value() for s in self.uf_spin)
        try:
            self.y.teach_user_frame(no, a, b, c)
        except (TypeError, ZeroDivisionError, ValueError) as e:
            QMessageBox.warning(self, "Hệ USER", f"Chưa dạy đủ 3 điểm hợp lệ: {e}")
            return
        self.pendant.uf.clear()
        self.pendant.uf.addItems([f"UF{k}" for k in sorted(self.y.user_frames)])

    # ------------------------------------------------------------ tab nhật ký
    def _tab_log(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.lbl_net = QLabel()
        v.addWidget(self.lbl_net)
        self.txt_log = QPlainTextEdit(readOnly=True)
        self.txt_log.setFont(MONO)
        v.addWidget(self.txt_log, 1)
        self._log_n = 0
        return w

    # ------------------------------------------------------------ chu kỳ 20 ms
    def reset_system(self, ask=True):
        if ask and QMessageBox.question(
                self, "Reset hệ thống",
                "Đưa cả trạm về trạng thái ban đầu như lúc vừa nạp code?\n\n"
                "• Robot về vị trí 0, servo OFF, xoá alarm, mọi IN / OT = 0\n"
                "• Bày lại vật của bài đang làm, băng tải / MAG2 tắt\n"
                "• Mâm xoay, thanh trượt về vị trí lúc bật máy (chưa về zero), MP3300 STOP\n\n"
                "Giữ nguyên: JOB, biến vị trí P, ladder / Motion, thông số trục.") != QMessageBox.Yes:
            return
        self._save_job_text()
        self.st.reset_system()
        # đồng bộ các nút bật / tắt trên giao diện
        for b in self.panel_tab.sw + self.panel_tab.box:
            b.setChecked(False)
        d = self.dev_tab
        for b in (d.b_conv, d.b_mag, d.auto):
            b.setChecked(False)
        t = self.mpe_tab
        t.tr_en.blockSignals(True)
        t.tr_en.setChecked(False)
        t.tr_en.blockSignals(False)
        t.reload()
        self.cur_job = self.y.job_sel
        self._load_jobs()
        self.statusBar().showMessage("Đã reset hệ thống về trạng thái ban đầu", 4000)

    def load_sample(self, jobs, teach, setup):
        self._save_job_text()
        self.y.abort()
        self.y.jobs.update(jobs)
        self.y.job_sel = "MAIN" if "MAIN" in jobs else next(iter(jobs))
        teach(self.y)
        if setup in ("A1A2", "A1A2A3", "CONV"):
            self.st.setup(setup)
        self.cur_job = self.y.job_sel
        self._load_jobs()
        self.log(f"[nhiem vu] da nap JOB mau: {', '.join(jobs)} - JOB chay: {self.y.job_sel}")
        QMessageBox.information(self, "Code mẫu", "Đã nạp. Cách chạy: Mode PLAY → SERVO ON READY → START "
                                "(hoặc TEACH + giữ SPACE + giữ TEST START ở tab JOB).")

    def load_mc_sample(self, body, vars_text, spec, kind="ladder"):
        """nạp code mẫu vào MP3300: ladder (spec 'H01' / 'H02+ETH'), motion (spec 'MPM001'), mcset (trọn bộ)."""
        mc = self.st.mc
        parts = spec.split("+")
        name = parts[0]
        if kind == "mcset":
            from ..mc.mp3300 import apply_set
            apply_set(mc, body)
            mc.stop()
            self.mpe_tab.cur = next(iter(body["ladder"]))
            self.mpe_tab.reload()
            errs = self.mpe_tab.compile()
            self.log(f"[nhiem vu] da nap tron bo {spec} vao MP3300" + (f" - {len(errs)} loi" if errs else ""))
            QMessageBox.information(self, "Code mẫu", "Đã nạp ladder, chương trình Motion và thông số trục vào MP3300.\n"
                                    "Bấm RUN ở tab MPE720 để chạy.")
            return
        if kind == "motion":
            mc.set_motion(name, body)
        else:
            mc.set_program(name, name[0] if name[0] in "HLA" else "F", body)
        if vars_text:
            have = {ln.split(":")[0].strip() for ln in mc.vars_text.splitlines() if ":" in ln.split("//")[0]}
            add = [ln for ln in vars_text.splitlines()
                   if ":" not in ln.split("//")[0] or ln.split(":")[0].strip() not in have]
            mc.vars_text = (mc.vars_text.rstrip() + "\n" if mc.vars_text.strip() else "") + "\n".join(add) + "\n"
        if "ETH" in parts and not any(int(c.get("cno", 0)) == 1 for c in mc.cfg["conns"]):
            from ..mc.mp3300 import ROBOT_IP
            mc.cfg["conns"].insert(0, {"cno": 1, "local_port": 10001, "node_ip": ROBOT_IP, "node_port": 10040,
                                       "type": "UDP", "code": "BIN", "proto": "None"})
        mc.stop()
        mc.compiled = False
        self.mpe_tab.cur = name
        self.mpe_tab.reload()
        errs = self.mpe_tab.compile()
        self.log(f"[nhiem vu] da nap ladder mau {name} vao MP3300" + (f" - {len(errs)} loi" if errs else ""))
        QMessageBox.information(self, "Code mẫu", f"Đã nạp {name} vào tab MPE720 (MP3300).\n"
                                "Bấm RUN ở tab MPE720 để chạy." + ("\nĐã thêm kết nối 218IFD CNO 1 tới robot (UDP 10040)."
                                                                 if "ETH" in parts else ""))

    def tick(self):
        self.st.tick()
        self.dev_tab.tick(DT)
        self._n += 1
        if self._n % 2:
            return
        s = self.y.snapshot()
        s["t"] = self.y.t
        self.scene.update_robot(self.y.q, bool(self.y.OT[1]))
        self.lab3d.update(self.st.plant, self.st.plant.conv_on, bool(self.st.mc_do[5]) if self.st.mc.running else self.st.dev.mag2)
        self.guide.update(self.st)
        self.scene.render()
        # tab đang hiện (trong cửa sổ chính hoặc đã tách ra) mới cần vẽ lại
        if self.panel_tab.isVisible():
            self.panel_tab.refresh()
        if self.dev_tab.isVisible():
            self.dev_tab.refresh()
        if self.mpe_tab.isVisible() and self._n % 4 == 0:
            self.mpe_tab.refresh()
        self.pendant.refresh(s)
        if self.ptab.isVisible():
            self.ptab.refresh(self.y.pvars)
        job, line = self.y.cursor
        if self.y.state in ("RUN", "HOLD") and job == self.cur_job:
            self.ed.mark(line)
        elif self.ed.run_line is not None:
            self.ed.mark(None)
        if len(self.logs) != self._log_n:
            self.txt_log.setPlainText("\n".join(self.logs[-300:]))
            self.txt_log.verticalScrollBar().setValue(self.txt_log.verticalScrollBar().maximum())
            self._log_n = len(self.logs)
            if self.logs:
                self.statusBar().showMessage(self.logs[-1], 5000)
        self.lbl_net.setText(f"High-Speed Ethernet Server: UDP {self.hse.host}:{self.hse.port} "
                             f"({'đang nghe' if self.hse.alive else 'KHÔNG mở được'}) – {len(self.hse.traffic)} gói")
        self.status.setText(f"{s['mode']}  |  servo {'ON' if s['servo'] else 'OFF'}  |  {s['state']}  |  "
                            f"{s['coord']} / {s['speed']}  |  JOB chạy: {s['job_sel']}"
                            + (f"  |  ALARM: {s['alarm']}" if s['alarm'] else ""))


def main():
    app = QApplication(sys.argv)
    w = MainWindow(lan="--lan" in sys.argv)
    w.show()
    sys.exit(app.exec())
