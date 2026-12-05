"""Các tab phụ: Nhiệm vụ (4 bài), Control Panel & I/O Box, Thiết bị."""
import json
import os

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox, QPushButton, QLabel,
                               QTreeWidget, QTreeWidgetItem, QSplitter, QPlainTextEdit, QComboBox, QMessageBox,
                               QProgressBar, QTextBrowser, QCheckBox, QDoubleSpinBox)

import html
import re

from ..labs import tasks as T
from ..plant import layout as L
from .editors import MONO
from .pendant import Lamp, hold_button


# =================================================================== Nhiệm vụ
def rich(text, blocks=None):
    """chữ đề bài / hướng dẫn -> HTML: '## ' đầu dòng = tiêu đề nhỏ, **đậm**, `mã`, '- ' = gạch đầu dòng,
    khối giữa hai dòng ``` = đoạn mã dán được (giữ nguyên từng dòng). Nếu có danh sách blocks thì mỗi khối
    được thêm vào đó và có link 'copy:<số>' để chép cả khối vào clipboard."""
    out = []
    code = None   # đang trong khối ``` : danh sách dòng mã
    for ln in text.split("\n"):
        if ln.strip().startswith("```"):
            if code is None:
                code = []
            else:
                body = "\n".join(html.escape(c) for c in code)
                if blocks is not None:
                    blocks.append("\n".join(code) + "\n")
                    out.append(f"<div style='margin:6px 0 0 14px'><a href='copy:{len(blocks) - 1}'>"
                               "📋 Chép đoạn mã này</a> <span style='color:#607d8b'>(rồi Ctrl+V vào ô soạn)</span></div>")
                out.append("<table width='100%' cellpadding='6' style='margin:4px 0 6px 14px;"
                           "background:#263238'><tr><td><pre style='color:#e0f2f1;"
                           "font-family:Consolas,monospace;margin:0'>" + body + "</pre></td></tr></table>")
                code = None
            continue
        if code is not None:
            code.append(ln)
            continue
        e = html.escape(ln)
        e = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", e)
        e = re.sub(r"`(.+?)`", r"<code style='background:#eceff1'>\1</code>", e)
        if len(e) > 2 and e.startswith("_") and e.endswith("_"):
            out.append(f"<div style='color:#607d8b'><i>{e[1:-1]}</i></div>")
        elif e.startswith("## "):
            out.append(f"<p style='margin:8px 0 2px 0'><b><u>{e[3:]}</u></b></p>")
        elif e.startswith("- "):
            out.append(f"<div style='margin-left:14px'>• {e[2:]}</div>")
        elif e.strip():
            out.append(f"<div>{e}</div>")
        else:
            out.append("<div style='height:6px'></div>")
    return "".join(out)


class TasksTab(QWidget):
    def __init__(self, win, progress_file):
        super().__init__()
        self.w = win
        self.file = progress_file
        self.done = self._load()
        v = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Tiến độ:"))
        self.bar = QProgressBar()
        top.addWidget(self.bar, 1)
        v.addLayout(top)
        sp = QSplitter(Qt.Horizontal)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.items = {}
        self.labs = []
        for lab in T.TASKS:
            li = QTreeWidgetItem([lab["title"]])
            f = li.font(0)
            f.setBold(True)
            li.setFont(0, f)
            self.tree.addTopLevelItem(li)
            self.labs.append((li, lab))
            for it in lab["items"]:
                ci = QTreeWidgetItem([it["title"]])
                ci.setToolTip(0, it["title"])
                ci.setFlags(ci.flags() | Qt.ItemIsUserCheckable)
                ci.setCheckState(0, Qt.Checked if self.done.get(it["id"]) else Qt.Unchecked)
                ci.setData(0, Qt.UserRole, it["id"])
                li.addChild(ci)
                self.items[it["id"]] = (ci, it)
            li.setExpanded(lab["lab"] == 1)
        self.tree.itemChanged.connect(self._changed)
        self.tree.currentItemChanged.connect(lambda cur, _: self._show(cur))
        sp.addWidget(self.tree)
        right = QWidget()
        rv = QVBoxLayout(right)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setStyleSheet("font-size: 14px; font-weight: bold")
        rv.addWidget(self.title)
        self.text = QTextBrowser()
        self.text.setOpenLinks(False)
        self.text.anchorClicked.connect(self._copy_block)
        self.blocks = []
        rsp = QSplitter(Qt.Vertical)              # kéo vạch ngăn để chia chỗ giữa hướng dẫn và code mẫu
        rsp.addWidget(self.text)
        low = QWidget()
        lv = QVBoxLayout(low)
        lv.setContentsMargins(0, 0, 0, 0)
        h = QHBoxLayout()
        h.addWidget(QLabel("Code mẫu:"))
        self.cb_sample = QComboBox()
        self.cb_sample.currentIndexChanged.connect(self._show_sample)
        h.addWidget(self.cb_sample, 1)
        self.b_load = QPushButton("Nạp vào robot (JOB + điểm + bày vật)", clicked=self._load_sample)
        h.addWidget(self.b_load)
        h.addWidget(QPushButton("Sao chép", clicked=lambda: QGuiApplication.clipboard().setText(self.code.toPlainText())))
        lv.addLayout(h)
        self.code = QPlainTextEdit(readOnly=True)
        self.code.setFont(MONO)
        lv.addWidget(self.code, 1)
        rsp.addWidget(low)
        rsp.setStretchFactor(0, 3)
        rsp.setStretchFactor(1, 2)
        rsp.setSizes([560, 320])
        rv.addWidget(rsp, 1)
        self.chk = QCheckBox("Đã hoàn thành nhiệm vụ này")
        self.chk.toggled.connect(self._chk_toggled)
        rv.addWidget(self.chk)
        sp.addWidget(right)
        sp.setSizes([400, 480])
        v.addWidget(sp, 1)
        self.cur = None
        self._update_progress()
        first = self.labs[0][0].child(0)
        self.tree.setCurrentItem(first)

    # ---- lưu tiến độ
    def _load(self):
        try:
            with open(self.file, encoding="utf-8") as fh:
                return dict(json.load(fh))
        except (OSError, ValueError):
            return {}

    def _save(self):
        os.makedirs(os.path.dirname(self.file), exist_ok=True)
        with open(self.file, "w", encoding="utf-8") as fh:
            json.dump(self.done, fh, ensure_ascii=False, indent=1)

    def _changed(self, item, col):
        tid = item.data(0, Qt.UserRole)
        if not tid:
            return
        on = item.checkState(0) == Qt.Checked
        if bool(self.done.get(tid)) != on:
            self.done[tid] = on
            self._save()
            self._update_progress()
        if self.cur and self.cur["id"] == tid:
            self.chk.blockSignals(True)
            self.chk.setChecked(on)
            self.chk.blockSignals(False)

    def _chk_toggled(self, on):
        if self.cur:
            self.items[self.cur["id"]][0].setCheckState(0, Qt.Checked if on else Qt.Unchecked)

    def _update_progress(self):
        ids = T.all_ids()
        n = sum(1 for i in ids if self.done.get(i))
        self.bar.setMaximum(len(ids))
        self.bar.setValue(n)
        self.bar.setFormat(f"{n} / {len(ids)} nhiệm vụ")
        for li, lab in self.labs:
            k = sum(1 for it in lab["items"] if self.done.get(it["id"]))
            li.setText(0, f"{lab['title']}   ({k}/{len(lab['items'])})")

    # ---- hiển thị
    def _show(self, item):
        if item is None:
            return
        tid = item.data(0, Qt.UserRole)
        if not tid:
            return
        it = self.items[tid][1]
        self.cur = it
        self.title.setText(it["title"])
        self.blocks = []
        self.text.setHtml(f"<h3 style='color:#1565c0'>Yêu cầu</h3>{rich(it['task'], self.blocks)}"
                          f"<h3 style='color:#2e7d32'>Hướng dẫn làm (trên YaskawaLabSim)</h3>"
                          f"{rich(it.get('guide', ''), self.blocks)}")
        self.cb_sample.blockSignals(True)
        self.cb_sample.clear()
        for s in it.get("samples", []):
            self.cb_sample.addItem(s[0])
        self.cb_sample.blockSignals(False)
        self._show_sample()
        self.chk.blockSignals(True)
        self.chk.setChecked(bool(self.done.get(tid)))
        self.chk.blockSignals(False)

    def _sample(self):
        if not self.cur:
            return None
        ss = self.cur.get("samples", [])
        i = self.cb_sample.currentIndex()
        return ss[i] if 0 <= i < len(ss) else None

    def _copy_block(self, url):
        s = url.toString()
        if s.startswith("copy:"):
            i = int(s[5:])
            if 0 <= i < len(self.blocks):
                QGuiApplication.clipboard().setText(self.blocks[i])
                n = self.blocks[i].count("\n")
                self.w.statusBar().showMessage(f"Đã chép {n} dòng mã. Dán (Ctrl+V) vào ô soạn tương ứng.", 5000)

    def _show_sample(self):
        s = self._sample()
        if s is None:
            self.code.setPlainText("(nhiệm vụ này không cần code)")
            self.b_load.setEnabled(False)
            return
        _, kind, body, _, _ = s
        if kind == "inform":
            txt = "\n\n".join(f"JOB: {n}\n" + "\n".join(f"{a:04d} {ln}" for a, ln in enumerate(t.splitlines()))
                              for n, t in body.items())
        elif kind == "mcset":
            parts = [f"===== Ladder {n} =====\n{t}" for n, t in body["ladder"].items()]
            parts += [f"===== Motion {n} =====\n{t}" for n, t in body["motions"].items()]
            if body.get("axes"):
                parts.append("===== Thông số trục =====\n" + "\n".join(f"{n}: {v}" for n, v in body["axes"].items()))
            txt = "\n".join(parts)
        else:
            txt = body
        self.code.setPlainText(txt)
        ok = kind == "inform" or (kind in ("ladder", "motion", "mcset") and s[4])
        self.b_load.setEnabled(bool(ok))
        self.b_load.setText("Nạp vào MP3300 (tab MPE720)" if kind in ("ladder", "motion", "mcset")
                            else "Nạp vào robot (JOB + điểm + bày vật)")
        self.b_load.setToolTip("" if ok else "Motion nạp được ở bản cập nhật Bài 3; Qt C++ dùng trong Qt Creator; "
                               "biến: dán vào tab MPE720 → Biến / Struct (nạp ladder mẫu sẽ tự thêm)")

    def _load_sample(self):
        s = self._sample()
        if s and s[1] in ("ladder", "motion", "mcset") and s[4]:
            name, kind, body, vars_text, spec = s
            what = {"ladder": f"thành bản vẽ ladder {spec.split('+')[0]}", "motion": f"thành chương trình Motion {spec}",
                    "mcset": "(ladder, Motion, thông số trục)"}[kind]
            if QMessageBox.question(self, "Nạp code mẫu",
                                    f"Nạp '{name}' vào MP3300 {what}?\n"
                                    "(ghi đè chương trình cùng tên; biến mẫu được thêm vào bảng biến)") == QMessageBox.Yes:
                self.w.load_mc_sample(body, vars_text, spec, kind)
            return
        if not s or s[1] != "inform":
            return
        name, _, jobs, pts, setup = s
        if QMessageBox.question(self, "Nạp code mẫu",
                                f"Nạp '{name}'?\n- Ghi đè các JOB: {', '.join(jobs)}\n- Dạy lại điểm mẫu ({pts})\n"
                                f"- Bày lại vật trên palette / băng tải") != QMessageBox.Yes:
            return
        self.w.load_sample(jobs, T.POINT_FUNCS[pts], setup)


# =================================================================== Control Panel & I/O Box
class PanelTab(QWidget):
    def __init__(self, st):
        super().__init__()
        self.st = st
        v = QVBoxLayout(self)
        g = QGroupBox("Control Panel (nút giữ chuột = đang nhấn)")
        gl = QGridLayout(g)
        for i, nm in enumerate(("START", "STOP", "Servo_ON", "Robot_ON")):
            b = hold_button(f"{nm}\n(DI_{i:02d})", lambda i=i: self._btn(i, 1), lambda i=i: self._btn(i, 0),
                            "background:#e3f2fd; min-height:36px")
            gl.addWidget(b, 0, i * 2, 1, 2)
        self.sw, self.lamp = [], []
        for i in range(8):
            b = QPushButton(f"I{i}\nOFF")
            b.setCheckable(True)
            b.toggled.connect(lambda on, i=i, b=b: self._sw("sw", i, on, b))
            gl.addWidget(b, 1, i)
            self.sw.append(b)
            lp = Lamp(f"Q{i}")
            lp.setMinimumWidth(40)
            gl.addWidget(lp, 2, i)
            self.lamp.append(lp)
        gl.addWidget(QLabel("I4..I7 → robot IN#5..IN#8;  robot OT#5..OT#8 → Q4..Q7;  I0..I7 → MC DI_16..23;  "
                            "MC DO_16..23 → Q0..Q7"), 3, 0, 1, 8)
        v.addWidget(g)
        g = QGroupBox("I/O Box")
        gl = QGridLayout(g)
        self.box, self.boxlamp = [], []
        for i in range(8):
            b = QPushButton(f"I{i}\nOFF")
            b.setCheckable(True)
            b.toggled.connect(lambda on, i=i, b=b: self._sw("box", i, on, b))
            gl.addWidget(b, 0, i)
            self.box.append(b)
            lp = Lamp(f"Q{i}")
            lp.setMinimumWidth(40)
            gl.addWidget(lp, 1, i)
            self.boxlamp.append(lp)
        gl.addWidget(QLabel("I0..I7 → MC DI_24..31;  MC DO_24..31 → Q0..Q7"), 2, 0, 1, 8)
        v.addWidget(g)
        g = QGroupBox("Trạng thái I/O")
        gv = QVBoxLayout(g)
        self.io = QLabel()
        self.io.setFont(MONO)
        gv.addWidget(self.io)
        v.addWidget(g)
        v.addStretch(1)

    def _btn(self, i, v):
        self.st.panel["btn"][i] = v

    def _sw(self, where, i, on, b):
        self.st.panel[where][i] = 1 if on else 0
        b.setText(f"I{i}\n{'ON' if on else 'OFF'}")
        b.setStyleSheet("background:#ffe082" if on else "")

    def refresh(self):
        st = self.st
        for i, v in enumerate(st.panel_lamps()):
            self.lamp[i].set("amber" if v else "off")
        for i, v in enumerate(st.box_lamps()):
            self.boxlamp[i].set("amber" if v else "off")
        y = st.yrc

        def bits(arr, a, b):
            return " ".join("".join("1" if arr[k] else "0" for k in range(j, min(j + 8, b))) for j in range(a, b, 8))

        self.io.setText(f"Robot IN#1..16 : {bits(y.IN, 1, 17)}\nRobot OT#1..16 : {bits(y.OT, 1, 17)}\n"
                        f"MC DI_00..31   : {bits(st.mc_di, 0, 32)}\nMC DO_00..31   : {bits(st.mc_do, 0, 32)}\n"
                        f"(DI_04..11 = POT_B NOT_B HOME_B POT_C NOT_C HOME_C HOME_A Conveyor; DI_12 = robot OT#3)")


# =================================================================== Thiết bị
class DevicesTab(QWidget):
    def __init__(self, st, log):
        super().__init__()
        self.st = st
        self.log = log
        v = QVBoxLayout(self)
        g = QGroupBox("Bày vật")
        gl = QGridLayout(g)
        acts = [("2 vật ở A1, A2 (YC 1.2a)", lambda: st.setup("A1A2")),
                ("3 vật ở A1, A2, A3 (YC 1.2b, 2.2)", lambda: st.setup("A1A2A3")),
                ("Xoá hết vật", lambda: st.setup("none")),
                ("Thêm vật lên đầu băng tải", lambda: st.plant.add_on_conveyor()),
                ("Lấy hết vật khỏi mâm xoay", lambda: st.plant.remove(lambda p: p.holder is None and st.plant.root(p) == "mam")),
                ("Dọn khay ra", lambda: st.plant.remove(lambda p: p.holder is None and st.plant.root(p) == "khay"))]
        for k, (t, fn) in enumerate(acts):
            gl.addWidget(QPushButton(t, clicked=fn), k // 3, k % 3)
        self.auto = QCheckBox("Tự cấp vật lên băng tải (mỗi 5 s khi băng tải chạy)")
        gl.addWidget(self.auto, 2, 0, 1, 3)
        v.addWidget(g)
        g = QGroupBox("Thiết bị bằng tay (khi MP3300 STOP; khi RUN thì băng tải theo DO_00, MAG2 theo DO_05)")
        gl = QGridLayout(g)
        self.b_conv = QPushButton("Băng tải: DỪNG")
        self.b_conv.setCheckable(True)
        self.b_conv.toggled.connect(self._conv)
        gl.addWidget(self.b_conv, 0, 0)
        self.b_mag = QPushButton("Nam châm MAG2: TẮT")
        self.b_mag.setCheckable(True)
        self.b_mag.toggled.connect(self._mag)
        gl.addWidget(self.b_mag, 0, 1)
        mo = st.mc.motion
        gl.addWidget(QLabel("Trục servo A (mâm), B, C thuộc MP3300. Khi MP3300 STOP có thể thử nhanh (như Test Run):"), 1, 0, 1, 3)
        gl.addWidget(QPushButton("Mâm xoay +90°", clicked=lambda: self._axis("A1", st.plant.a_deg + 90)), 2, 0)
        gl.addWidget(QLabel("Trục B (cơ khí, mm, −292..10):"), 3, 0)
        self.sb_b = QDoubleSpinBox(minimum=L.B_MECH[0], maximum=L.B_MECH[1], singleStep=10)
        gl.addWidget(self.sb_b, 3, 1)
        gl.addWidget(QPushButton("Đi tới", clicked=lambda: self._axis("B1", self.sb_b.value())), 3, 2)
        gl.addWidget(QLabel("Trục C (cơ khí, mm, −72..10):"), 4, 0)
        self.sb_c = QDoubleSpinBox(minimum=L.C_MECH[0], maximum=L.C_MECH[1], singleStep=5)
        gl.addWidget(self.sb_c, 4, 1)
        gl.addWidget(QPushButton("Đi tới", clicked=lambda: self._axis("C1", self.sb_c.value())), 4, 2)
        gl.addWidget(QPushButton("Kết thúc thử (tắt servo)", clicked=mo.test_end), 2, 1)
        v.addWidget(g)
        g = QGroupBox("Cảm biến / trạng thái")
        gv = QVBoxLayout(g)
        self.sens = QLabel()
        self.sens.setFont(MONO)
        gv.addWidget(self.sens)
        v.addWidget(g)
        v.addStretch(1)
        self._feed_t = 0.0

    def _axis(self, n, mech):
        if not self.st.mc.motion.test_move_mech(n, mech):
            self.log("[thiet bi] MP3300 dang RUN: truc servo do chuong trinh dieu khien (STOP MC de thu bang tay)")

    def _conv(self, on):
        self.st.dev.conv = on
        self.b_conv.setText(f"Băng tải: {'CHẠY' if on else 'DỪNG'}")

    def _mag(self, on):
        self.st.dev.mag2 = on
        self.b_mag.setText(f"Nam châm MAG2: {'BẬT' if on else 'TẮT'}")

    def tick(self, dt):
        conv = self.st.plant.conv_on
        if self.auto.isChecked() and conv:
            self._feed_t += dt
            if self._feed_t >= 5.0 and self.st.plant.add_on_conveyor() is not None:
                self._feed_t = 0.0

    def refresh(self):
        pl = self.st.plant
        s = pl.sensors()
        self.sens.setText(
            f"Mâm xoay A = {pl.a_deg:8.2f}°   Trục B = {pl.b_mm:8.2f} mm   Trục C = {pl.c_mm:8.2f} mm\n"
            + "   ".join(f"{k.upper()}={'1' if v else '0'}" for k, v in s.items()) +
            f"\nVật: palette A1 {pl.count_on('A1')}  A2 {pl.count_on('A2')}  A3 {pl.count_on('A3')}  B {pl.count_on('B')}  "
            f"C {pl.count_on('C')}  | băng tải {pl.count_on('bang tai')}  mâm {pl.count_on('mam')}  khay {pl.count_on('khay')}")
