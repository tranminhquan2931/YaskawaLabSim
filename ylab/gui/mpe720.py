"""Tab MPE720 ảo cho machine controller MP3300: Module Configuration, Ladder (soạn + sơ đồ thang theo dõi trực tiếp),
bảng biến, theo dõi thanh ghi, nhật ký MSG-SNDE."""
import re

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (QPainter, QPen, QColor, QFont, QBrush, QSyntaxHighlighter, QTextCharFormat, QShortcut,
                           QKeySequence)
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTabWidget, QTreeWidget,
                               QTreeWidgetItem, QSplitter, QPlainTextEdit, QTableWidget, QTableWidgetItem, QLineEdit,
                               QGroupBox, QGridLayout, QSpinBox, QInputDialog, QMessageBox, QScrollArea,
                               QHeaderView, QComboBox, QMenu, QCheckBox, QDoubleSpinBox)

from ..mc.mp3300 import KINDS, ROBOT_IP, struct_doc
from ..mc.motion import AXES, FIXED, SETTING, PARAM_DOC, AL_TEXT, PA_TEXT
from ..mc.regs import parse, fmt, AddrError
from ..mc.symbols import SYS_DOC, SymbolError
from .editors import CodeEditor, MONO

GREEN = QColor("#2e7d32")
GREEN_FILL = QColor("#c8e6c9")
OFF_FILL = QColor("#ffffff")
LINE = QColor("#37474f")
NAMES = {"H": "High-speed", "L": "Low-speed", "A": "Start", "F": "Function", "M": "Motion (MPM)"}


class LadderHighlighter(QSyntaxHighlighter):
    RULES = [(r"^\s*(LD|LDN|LDP|LDF|AND|ANDN|ANDP|ANDF|OR|ORN|ORP|ORF)\b", "#1565c0", True),
             (r"^\s*(ANB|ANDB|ORB|NOT|MPS|MRD|MPP)\b", "#6a1b9a", True),
             (r"^\s*(OUT|OUTN|SET|RST|TON|TOF|CTU|CRST|CALC|MSG-SNDE|MSEE|SEE)\b", "#2e7d32", True),
             (r"\b(DI|DO)_\d{1,2}\b", "#e65100", False),
             (r"\b[SMGIOCD][BWLQFDA][0-9A-Fa-f]{4,8}\b", "#00838f", False),
             (r"\[.*\]", "#ad1457", False),
             (r"//.*$", "#888888", False)]

    def __init__(self, doc):
        super().__init__(doc)
        self.rules = []
        for pat, col, bold in self.RULES:
            f = QTextCharFormat()
            f.setForeground(QColor(col))
            if bold:
                f.setFontWeight(QFont.Bold)
            self.rules.append((re.compile(pat, re.I), f))

    def highlightBlock(self, text):
        for rx, f in self.rules:
            for m in rx.finditer(text):
                self.setFormat(m.start(), m.end() - m.start(), f)


class MotionHighlighter(LadderHighlighter):
    RULES = [(r"\b(MOV|MVS|ZRN|POS)\b", "#1565c0", True),
             (r"\b(ABS|INC|IOW|TIM1MS|TIM|END|VAR|END_VAR)\b", "#6a1b9a", True),
             (r"\b(WHILE|WEND|IF|ELSE|IEND)\b", "#2e7d32", True),
             (r"\[[ABC]1\]", "#e65100", True),
             (r"\b(DI|DO)_\d{1,2}\b", "#e65100", False),
             (r"\b[SMGIOCD][BWLQFDA][0-9A-Fa-f]{4,8}\b", "#00838f", False),
             (r"//.*$", "#888888", False)]


# =================================================================== sơ đồ thang
CW, CH = 96, 54          # ô tiếp điểm
OUT_W = 230


def _size(n):
    k = n[0]
    if k == "c":
        return 1, 1
    if k == "n":
        w, h = _size(n[1])
        return w + 1, h
    if k == "s":
        ws = [_size(x) for x in n[1]]
        return sum(w for w, _ in ws), max(h for _, h in ws)
    ws = [_size(x) for x in n[1]]
    return max(w for w, _ in ws), sum(h for _, h in ws)


class LadderView(QWidget):
    """vẽ các rung của một bản vẽ; tiếp điểm / cuộn dây đang thông được tô xanh khi MC RUN."""

    def __init__(self, mc):
        super().__init__()
        self.mc = mc
        self.drawing = None
        self.font = QFont("Segoe UI", 8)
        self.setMinimumSize(600, 200)
        self.setAutoFillBackground(True)
        self.setStyleSheet("background:white")

    def set_drawing(self, d):
        self.drawing = d
        self._layout()
        self.update()

    def _layout(self):
        d = self.drawing
        y = 10
        self.items = []
        maxw = 1
        if d is None:
            self.setMinimumSize(600, 200)
            return
        for r in d.rungs:
            hdr = 18 if r["comment"] else 4
            if r["text_only"] or r.get("tree") is None:
                lines = [d.ins[i].text for i in range(r["first"], (r["outs"][-1] + 1) if r["outs"] else r["first"] + 1)]
                h = 16 * len(lines) + 10
                self.items.append(("t", y, hdr, r, lines, h))
                y += hdr + h + 8
                continue
            w, hc = _size(r["tree"])
            maxw = max(maxw, w)
            h = max(hc, len(r["outs"])) * CH
            self.items.append(("r", y, hdr, r, None, h))
            y += hdr + h + 10
        self.cols = maxw
        self.setMinimumSize(40 + maxw * CW + OUT_W + 40, y + 20)

    def _lab(self, ins):
        p = ins.text.split(None, 1)
        return p[1] if len(p) > 1 else ""

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setFont(self.font)
        d = self.drawing
        if d is None:
            p.drawText(20, 30, "Chưa có bản vẽ. Chọn hoặc tạo bản vẽ ở bên trái.")
            return
        if not d.rungs:
            p.drawText(20, 30, "Bản vẽ rỗng hoặc có lỗi biên dịch (xem dòng lỗi phía dưới).")
            return
        live = self.mc.running and self.mc.drawings.get(d.name) is d
        x0 = 20
        xr = x0 + self.cols * CW + 20           # cột đầu ra
        right = xr + OUT_W
        for no, (kind, y, hdr, r, lines, h) in enumerate(self.items):
            p.setPen(QColor("#555"))
            p.drawText(2, y + 12, f"{no:03d}")
            if r["comment"]:
                p.setPen(QColor("#2e7d32"))
                p.drawText(x0 + 10, y + 12, r["comment"][:140])
            top = y + hdr
            p.setPen(QPen(LINE, 2))
            p.drawLine(x0, top, x0, top + h)
            p.drawLine(right, top, right, top + h)
            if kind == "t":
                p.setPen(QColor("#333"))
                p.setFont(QFont("Consolas", 9))
                for k, ln in enumerate(lines):
                    p.drawText(x0 + 12, top + 16 + 16 * k, ln)
                p.setFont(self.font)
                continue
            mid = top + CH // 2
            end_x = self._draw(p, r["tree"], x0, top, live)
            p.setPen(QPen(LINE, 1.5))
            p.drawLine(end_x, mid, xr, mid)
            for k, oi in enumerate(r["outs"]):
                ins = d.ins[oi]
                oy = top + k * CH + CH // 2
                if k:
                    p.drawLine(xr - 10, mid, xr - 10, oy)
                    p.drawLine(xr - 10, oy, xr, oy)
                self._coil(p, ins, xr, oy, right, live and d.mon[oi])

    def _draw(self, p, n, x, y, live):
        k = n[0]
        if k == "c":
            ins = self.drawing.ins[n[1]]
            self._contact(p, ins, x, y, live and self.drawing.mon[n[1]])
            return x + CW
        if k == "n":
            xe = self._draw(p, n[1], x, y, live)
            p.setPen(QPen(LINE, 1.5))
            p.drawLine(xe, y + CH // 2, xe + 20, y + CH // 2)
            p.drawRect(xe + 20, y + CH // 2 - 10, 44, 20)
            p.drawText(QRectF(xe + 20, y + CH // 2 - 10, 44, 20), Qt.AlignCenter, "NOT")
            p.drawLine(xe + 64, y + CH // 2, xe + CW, y + CH // 2)
            return xe + CW
        if k == "s":
            for c in n[1]:
                x = self._draw(p, c, x, y, live)
            return x
        w, _ = _size(n)
        xe = x + w * CW
        yy = y
        p.setPen(QPen(LINE, 1.5))
        first_mid = y + CH // 2
        last_mid = first_mid
        for c in n[1]:
            cw, chh = _size(c)
            end = self._draw(p, c, x, yy, live)
            p.setPen(QPen(LINE, 1.5))
            if end < xe:
                p.drawLine(end, yy + CH // 2, xe, yy + CH // 2)
            last_mid = yy + CH // 2
            yy += chh * CH
        p.drawLine(x, first_mid, x, last_mid)
        p.drawLine(xe, first_mid, xe, last_mid)
        return xe

    def _contact(self, p, ins, x, y, on):
        mid = y + CH // 2
        p.setPen(QPen(LINE, 1.5))
        cx = x + CW // 2
        if ins.expr is not None:                   # so sánh
            r = QRectF(x + 6, mid - 12, CW - 12, 24)
            p.drawLine(x, mid, x + 6, mid)
            p.drawLine(x + CW - 6, mid, x + CW, mid)
            p.setBrush(QBrush(GREEN_FILL if on else OFF_FILL))
            p.drawRect(r)
            p.setBrush(Qt.NoBrush)
            p.drawText(r, Qt.AlignCenter, self._lab(ins).strip("[] ")[:16])
            return
        p.drawLine(x, mid, cx - 8, mid)
        p.drawLine(cx + 8, mid, x + CW, mid)
        if on:
            p.fillRect(QRectF(cx - 8, mid - 11, 16, 22), GREEN_FILL)
        p.setPen(QPen(GREEN if on else LINE, 2))
        p.drawLine(cx - 8, mid - 11, cx - 8, mid + 11)
        p.drawLine(cx + 8, mid - 11, cx + 8, mid + 11)
        if ins.kind == "nc":
            p.drawLine(cx - 10, mid + 10, cx + 10, mid - 10)
        elif ins.kind in ("rise", "fall"):
            p.drawText(QRectF(cx - 8, mid - 11, 16, 22), Qt.AlignCenter, "↑" if ins.kind == "rise" else "↓")
        p.setPen(QColor("#0d47a1"))
        lab = self._lab(ins)
        p.drawText(QRectF(x, y + 1, CW, 14), Qt.AlignCenter, lab[:18])
        try:
            a = ins.a
            alt = self.mc.sym.name_of(a) if a is not None else ""
            if alt and alt.upper() != lab.upper():
                p.setPen(QColor("#888"))
                p.drawText(QRectF(x, y + CH - 15, CW, 14), Qt.AlignCenter, alt)
        except (AttributeError, ValueError):
            pass

    def _coil(self, p, ins, x, y, right, on):
        p.setPen(QPen(LINE, 1.5))
        op = ins.op
        lab = self._lab(ins)
        if op in ("OUT", "OUTN", "SET", "RST"):
            cx = x + 30
            p.drawLine(x, y, cx - 12, y)
            p.drawLine(cx + 12, y, right, y)
            if on:
                p.setBrush(QBrush(GREEN_FILL))
            p.setPen(QPen(GREEN if on else LINE, 2))
            p.drawEllipse(QPointF(cx, y), 12, 12)
            p.setBrush(Qt.NoBrush)
            t = {"OUT": "", "OUTN": "/", "SET": "S", "RST": "R"}[op]
            p.drawText(QRectF(cx - 12, y - 12, 24, 24), Qt.AlignCenter, t)
            p.setPen(QColor("#0d47a1"))
            p.drawText(QRectF(cx + 16, y - 16, right - cx - 20, 14), Qt.AlignLeft, lab[:30])
            try:
                alt = self.mc.sym.name_of(ins.a)
                if alt.upper() != lab.upper():
                    p.setPen(QColor("#888"))
                    p.drawText(QRectF(cx + 16, y + 3, right - cx - 20, 14), Qt.AlignLeft, alt)
            except (AttributeError, ValueError):
                pass
            return
        r = QRectF(x + 4, y - 14, right - x - 10, 28)
        p.drawLine(x, y, x + 4, y)
        p.setBrush(QBrush(GREEN_FILL if on else QColor("#f5f5f5")))
        p.drawRect(r)
        p.setBrush(Qt.NoBrush)
        p.setPen(QColor("#1b5e20") if op != "CALC" else QColor("#4a148c"))
        txt = f"{op} {lab}"
        p.drawText(r.adjusted(4, 0, -2, 0), Qt.AlignVCenter | Qt.AlignLeft, txt[:40])


# =================================================================== tab chính
class MPE720Tab(QWidget):
    def __init__(self, st, log):
        super().__init__()
        self.st = st
        self.mc = st.mc
        self.log = log
        self.cur = None
        v = QVBoxLayout(self)
        bar = QHBoxLayout()
        self.lbl = QLabel()
        self.lbl.setStyleSheet("font-weight:bold")
        bar.addWidget(self.lbl, 1)
        for t, fn, tip in (("Biên dịch (F4)", self.compile, "Dịch bảng biến và tất cả bản vẽ"),
                           ("RUN", self.run, "Nạp xuống và chạy (như Save to Flash + RUN)"),
                           ("STOP", self.stop, "Dừng MC: mọi đầu ra DO về 0")):
            b = QPushButton(t, clicked=fn, toolTip=tip)
            bar.addWidget(b)
        v.addLayout(bar)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._tab_ladder(), "Ladder")
        self.tabs.addTab(self._tab_vars(), "Biến / Struct")
        self.tabs.addTab(self._tab_config(), "Module Configuration")
        self.tabs.addTab(self._tab_regs(), "Thanh ghi")
        self.tabs.addTab(self._tab_msg(), "Ethernet (MSG)")
        self.tabs.addTab(self._tab_test(), "Test Run")
        v.addWidget(self.tabs, 1)
        self.err = QPlainTextEdit(readOnly=True, maximumHeight=70)
        self.err.setFont(MONO)
        v.addWidget(self.err)
        sc = QShortcut(QKeySequence("F4"), self, self.compile)
        sc.setContext(Qt.WidgetWithChildrenShortcut)
        self.reload()

    # ------------------------------------------------------------ Ladder
    def _tab_ladder(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(2, 2, 2, 2)
        left = QVBoxLayout()
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemSelectionChanged.connect(self._select)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._tree_menu)
        left.addWidget(self.tree, 1)
        hb = QHBoxLayout()
        hb.addWidget(QPushButton("Mới…", clicked=self.new_prog))
        hb.addWidget(QPushButton("Xoá", clicked=self.del_prog))
        left.addLayout(hb)
        lw = QWidget()
        lw.setLayout(left)
        lw.setMaximumWidth(170)
        h.addWidget(lw)
        right = QTabWidget()
        self.view = LadderView(self.mc)
        sc = QScrollArea()
        sc.setWidget(self.view)
        sc.setWidgetResizable(True)
        right.addTab(sc, "Sơ đồ thang (theo dõi)")
        ew = QWidget()
        ev = QVBoxLayout(ew)
        ev.setContentsMargins(0, 0, 0, 0)
        ins_bar = QHBoxLayout()
        for t, s in (("LD", "LD "), ("AND", "AND "), ("OR", "OR "), ("ANDN", "ANDN "), ("LDP", "LDP "), ("ORB", "ORB"),
                     ("OUT", "OUT "), ("SET", "SET "), ("RST", "RST "), ("TON", "TON T0 500"),
                     ("CALC", "CALC MW00000 = "), ("[ ]", "AND [MW00000 >= 1]"),
                     ("MSG-SNDE", "MSG-SNDE Snd DEV=16 PRO=2 CIR=1 CH=1 PARAM=SndPar")):
            b = QPushButton(t, clicked=lambda _=False, s=s: self._insert(s))
            b.setMaximumWidth(80 if len(t) > 4 else 44)
            ins_bar.addWidget(b)
        ins_bar.addStretch(1)
        ev.addLayout(ins_bar)
        self.ed = CodeEditor(first=1)
        self._hl = LadderHighlighter(self.ed.document())
        self.ed.textChanged.connect(self._edited)
        ev.addWidget(self.ed, 1)
        hint = QLabel("Mỗi dòng một lệnh. Rung mới bắt đầu bằng LD sau lệnh đầu ra. Bấm Biên dịch (F4) để vẽ lại sơ đồ. "
                      "Tiếp điểm: LD/AND/OR + N (thường đóng), P (cạnh lên), F (cạnh xuống); so sánh [MW00010 >= 5]. "
                      "Đầu ra: OUT SET RST TON TOF CTU CALC MSG-SNDE MSEE SEE.")
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#555")
        ev.addWidget(hint)
        right.addTab(ew, "Danh sách lệnh (soạn)")
        self.rtabs = right
        h.addWidget(right, 1)
        return w

    def _insert(self, s):
        c = self.ed.textCursor()
        c.movePosition(c.EndOfLine)
        c.insertText("\n" + s)
        self.ed.setTextCursor(c)
        self.ed.setFocus()
        self.rtabs.setCurrentIndex(1)

    def _fill_tree(self):
        self.tree.blockSignals(True)
        self.tree.clear()
        groups = {}
        for k in ("H", "L", "A", "F", "M"):
            it = QTreeWidgetItem([NAMES[k]])
            it.setData(0, Qt.UserRole, None)
            it.setData(0, Qt.UserRole + 1, k)
            self.tree.addTopLevelItem(it)
            groups[k] = it
            it.setExpanded(True)
        sel = None
        for p in self.mc.programs + [dict(m, kind="M") for m in self.mc.motions]:
            it = QTreeWidgetItem([p["name"] + ("" if p.get("enabled", True) else "  (Disable)")])
            it.setData(0, Qt.UserRole, p["name"])
            groups[p["kind"]].addChild(it)
            if p["name"] == self.cur:
                sel = it
        self.tree.blockSignals(False)
        if sel is not None:
            self.tree.setCurrentItem(sel)
        elif self.mc.programs:
            self.tree.setCurrentItem(groups[self.mc.programs[0]["kind"]].child(0))
        elif self.mc.motions:
            self.tree.setCurrentItem(groups["M"].child(0))
        else:
            self.cur = None
            self.ed.blockSignals(True)
            self.ed.setPlainText("")
            self.ed.blockSignals(False)
            self.view.set_drawing(None)

    def _prog(self, name):
        for p in self.mc.programs + self.mc.motions:
            if p["name"] == name:
                return p
        return None

    def _is_motion(self, name):
        return any(m["name"] == name for m in self.mc.motions)

    def _select(self):
        it = self.tree.currentItem()
        name = it.data(0, Qt.UserRole) if it else None
        if not name:
            return
        self.cur = name
        p = self._prog(name)
        self.ed.blockSignals(True)
        self.ed.setPlainText(p["src"])
        self.ed.blockSignals(False)
        motion = self._is_motion(name)
        self._hl.setDocument(None)
        self._hl = (MotionHighlighter if motion else LadderHighlighter)(self.ed.document())
        self.view.set_drawing(None if motion else self.mc.drawings.get(name))
        if motion:
            self.rtabs.setCurrentIndex(1)

    def _edited(self):
        p = self._prog(self.cur) if self.cur else None
        if p is not None and p["src"] != self.ed.toPlainText():
            p["src"] = self.ed.toPlainText()
            self.mc.compiled = False

    def _tree_menu(self, pos):
        m = QMenu(self)
        m.addAction("Bản vẽ / chương trình mới…", self.new_prog)
        m.addAction("Xoá", self.del_prog)
        if self.cur and not self._is_motion(self.cur):
            m.addAction("Enable / Disable", self.toggle_enable)
        m.exec(self.tree.mapToGlobal(pos))

    def toggle_enable(self):
        p = self._prog(self.cur)
        if p is None or self._is_motion(self.cur):
            return
        p["enabled"] = not p.get("enabled", True)
        self.log(f"[MP3300] ban ve {p['name']}: {'Enable' if p['enabled'] else 'Disable'}")
        self._fill_tree()

    def new_prog(self):
        it = self.tree.currentItem()
        kind = "H"
        if it is not None:
            kind = it.data(0, Qt.UserRole + 1) or (it.parent().data(0, Qt.UserRole + 1) if it.parent() else "H")
        order = ["H", "L", "A", "F", "M"]
        kinds = [f"{k} – {NAMES[k]}" for k in order]
        k, ok = QInputDialog.getItem(self, "Chương trình mới", "Loại:", kinds, order.index(kind), False)
        if not ok:
            return
        kind = k[0]
        if kind == "M":
            n = 1 + len(self.mc.motions)
            default = f"MPM{n:03d}"
        else:
            n = 1 + sum(1 for p in self.mc.programs if p["kind"] == kind)
            default = f"F{n:04d}" if kind == "F" else f"{kind}{n:02d}"
        name, ok = QInputDialog.getText(self, "Chương trình mới",
                                        "Tên (Motion: MPM001, MPM002…; Ladder: H01, L01, A01, F0001):", text=default)
        name = name.strip().upper() if kind == "M" else name.strip()
        if not ok or not name:
            return
        if self._prog(name):
            QMessageBox.warning(self, "Chương trình mới", f"Đã có {name}")
            return
        if kind == "M":
            if not re.match(r"^MPM\d{3}$", name):
                QMessageBox.warning(self, "Chương trình mới", "Tên chương trình Motion phải dạng MPMxxx (vd. MPM001)")
                return
            self.mc.set_motion(name, "VAR;\nEND_VAR;\nABS;\n\nEND;\n")
        else:
            self.mc.set_program(name, kind, f"// {name} ({NAMES[kind]})\n")
        self.cur = name
        self._fill_tree()
        self.rtabs.setCurrentIndex(1)

    def del_prog(self):
        if not self.cur:
            return
        if QMessageBox.question(self, "Xoá", f"Xoá bản vẽ {self.cur}?") != QMessageBox.Yes:
            return
        self.mc.remove_program(self.cur)
        self.cur = None
        self._fill_tree()

    # ------------------------------------------------------------ biến
    def _tab_vars(self):
        w = QWidget()
        h = QHBoxLayout(w)
        self.ed_vars = CodeEditor(first=1)
        LadderHighlighter(self.ed_vars.document())
        self.ed_vars.textChanged.connect(self._vars_edited)
        h.addWidget(self.ed_vars, 3)
        doc = QPlainTextEdit(readOnly=True)
        doc.setFont(MONO)
        doc.setPlainText(
            "Khai báo:  Ten : KIEU [AT DIA_CHI]   // chú thích\n"
            "  Hdr    : HSE_HEADER AT MW00300\n  DuLieu : L AT ML00316\n  Snd    : MSG_SNDE\n  Den    : B AT MB000100\n\n"
            "Kiểu: B W L Q F D và các struct:\n" + struct_doc().replace("), ", "),\n    ") +
            "\n\nTên sẵn có:\n  DI_00..DI_31, DO_00..DO_31 (theo LIO-04)\n" +
            "\n".join(f"  {a:10s} {t}" for a, t in SYS_DOC) +
            "\n  T0..T999 (timer), C0..C999 (counter)")
        h.addWidget(doc, 2)
        return w

    def _vars_edited(self):
        t = self.ed_vars.toPlainText()
        if t != self.mc.vars_text:
            self.mc.vars_text = t
            self.mc.compiled = False

    # ------------------------------------------------------------ cấu hình
    def _tab_config(self):
        outer = QScrollArea()
        outer.setWidgetResizable(True)
        w = QWidget()
        outer.setWidget(w)
        v = QVBoxLayout(w)
        v.addWidget(QLabel("Rack: CPU301 (16 trục)  |  khe 01: LIO-04 (32 vào / 32 ra)  |  218IFD (Ethernet)  |  "
                           "SVC: Axis0101 A1, Axis0102 B1, Axis0103 C1 (servopack 03H, 04H, 05H)"))
        g = QGroupBox("218IFD – Ethernet")
        gl = QGridLayout(g)
        gl.addWidget(QLabel("IP của MC:"), 0, 0)
        self.ip = QLineEdit()
        self.ip.editingFinished.connect(lambda: self.mc.cfg.__setitem__("ip", self.ip.text().strip()))
        gl.addWidget(self.ip, 0, 1)
        gl.addWidget(QLabel("Subnet Mask:"), 0, 2)
        self.mask = QLineEdit()
        self.mask.editingFinished.connect(lambda: self.mc.cfg.__setitem__("mask", self.mask.text().strip()))
        gl.addWidget(self.mask, 0, 3)
        self.conns = QTableWidget(0, 7)
        self.conns.setHorizontalHeaderLabels(["CNO", "Local Port", "Node IP Address", "Node Port", "Connect Type",
                                              "Code", "Protocol"])
        self.conns.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.conns.itemChanged.connect(self._conns_changed)
        gl.addWidget(self.conns, 1, 0, 1, 4)
        hb = QHBoxLayout()
        hb.addWidget(QPushButton("Thêm kết nối", clicked=self._conn_add))
        hb.addWidget(QPushButton("Xoá dòng chọn", clicked=self._conn_del))
        hb.addWidget(QLabel(f"Robot ảo: IP {ROBOT_IP}, cổng 10040 (High Speed Ethernet Server). "
                            "Connect Type UDP, Code BIN, Protocol None."))
        hb.addStretch(1)
        gl.addLayout(hb, 2, 0, 1, 4)
        v.addWidget(g)
        g = QGroupBox("LIO-04 – thanh ghi I/O")
        gl = QGridLayout(g)
        gl.addWidget(QLabel("Thanh ghi vào đầu (IW, hex):"), 0, 0)
        self.lio_in = QLineEdit()
        self.lio_in.editingFinished.connect(lambda: self._lio("lio_in", self.lio_in))
        gl.addWidget(self.lio_in, 0, 1)
        gl.addWidget(QLabel("Thanh ghi ra đầu (OW, hex):"), 0, 2)
        self.lio_out = QLineEdit()
        self.lio_out.editingFinished.connect(lambda: self._lio("lio_out", self.lio_out))
        gl.addWidget(self.lio_out, 0, 3)
        self.lio_map = QLabel()
        self.lio_map.setFont(MONO)
        gl.addWidget(self.lio_map, 1, 0, 1, 4)
        note = QLabel("Địa chỉ mặc định IW0C40 / OW0C44 khớp đề Bài 3 (IB0C40C = DI_12 = OT#3 robot). "
                      "Nếu lab dùng địa chỉ khác, xem Module Configuration trên MPE720 thật rồi sửa ở đây.")
        note.setWordWrap(True)
        gl.addWidget(note, 2, 0, 1, 4)
        v.addWidget(g)
        g = QGroupBox("SVC – trục servo (SGD7S, Mechatrolink) – Fixed / Setting Parameter")
        gl = QVBoxLayout(g)
        hb = QHBoxLayout()
        hb.addWidget(QLabel("Trục:"))
        self.ax_sel = QComboBox()
        self.ax_sel.addItems([f"{n}  (Axis01{k + 1:02d}, {d})" for k, (n, d) in
                              enumerate(zip(AXES, ("mâm xoay", "thanh trượt ngang B", "thanh trượt đứng C")))])
        self.ax_sel.currentIndexChanged.connect(self._fill_params)
        hb.addWidget(self.ax_sel)
        hb.addStretch(1)
        hb.addWidget(QPushButton("Save to Flash + tắt / bật nguồn MC", clicked=self._power_cycle,
                                 toolTip="Thông số Fixed có hiệu lực sau khi tắt / bật nguồn. Bộ mã hoá tương đối: "
                                         "trục mất gốc toạ độ, phải về zero lại."))
        gl.addLayout(hb)
        self.params = QTableWidget(0, 3)
        self.params.setHorizontalHeaderLabels(["Tham số", "Giá trị", "Ý nghĩa"])
        self.params.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.params.setMinimumHeight(240)
        self.params.itemChanged.connect(self._param_changed)
        gl.addWidget(self.params)
        v.addWidget(g)
        g = QGroupBox("CPU – chu kỳ quét")
        gl = QHBoxLayout(g)
        gl.addWidget(QLabel("High-speed (ms):"))
        self.h_ms = QSpinBox(minimum=2, maximum=100, singleStep=2)
        self.h_ms.valueChanged.connect(lambda x: self.mc.cfg.__setitem__("h_ms", x))
        gl.addWidget(self.h_ms)
        gl.addWidget(QLabel("Low-speed (ms):"))
        self.l_ms = QSpinBox(minimum=10, maximum=1000, singleStep=10)
        self.l_ms.valueChanged.connect(lambda x: self.mc.cfg.__setitem__("l_ms", x))
        gl.addWidget(self.l_ms)
        gl.addStretch(1)
        v.addWidget(g)
        v.addStretch(1)
        return outer

    def _cur_axis(self):
        return AXES[max(self.ax_sel.currentIndex(), 0)]

    def _fill_params(self):
        n = self._cur_axis()
        p = self.mc.cfg["axes"][n]
        rows = [("— Fixed Parameter —", None)] + [(k, k) for k in FIXED] + [("— Setting Parameter —", None)] + \
            [(k, k) for k in SETTING]
        self.params.blockSignals(True)
        self.params.setRowCount(len(rows))
        for r, (lab, key) in enumerate(rows):
            a = QTableWidgetItem(lab)
            a.setFlags(a.flags() & ~Qt.ItemIsEditable)
            self.params.setItem(r, 0, a)
            if key is None:
                a.setBackground(QColor("#e3f2fd"))
                for c in (1, 2):
                    it = QTableWidgetItem("")
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                    it.setBackground(QColor("#e3f2fd"))
                    self.params.setItem(r, c, it)
                continue
            val = p[key]
            it = QTableWidgetItem(str(val))
            it.setData(Qt.UserRole, key)
            self.params.setItem(r, 1, it)
            unit = p["unit"]
            doc = PARAM_DOC.get(key, "").replace("(/s)", f"({unit}/s)").replace("(/s²)", f"({unit}/s²)")
            if key in ("soft_pos", "soft_neg", "zrn_travel", "travel_per_rev"):
                doc += f" ({unit})"
            d = QTableWidgetItem(doc)
            d.setFlags(d.flags() & ~Qt.ItemIsEditable)
            self.params.setItem(r, 2, d)
        self.params.resizeColumnToContents(0)
        self.params.blockSignals(False)

    def _param_changed(self, item):
        key = item.data(Qt.UserRole)
        if not key:
            return
        p = self.mc.cfg["axes"][self._cur_axis()]
        old = p[key]
        txt = item.text().strip()
        try:
            if isinstance(old, bool):
                val = txt.lower() in ("1", "true", "on", "yes", "co", "có", "x")
            elif isinstance(old, int):
                val = int(float(txt))
            elif isinstance(old, float):
                val = float(txt)
            else:
                val = txt
        except ValueError:
            val = old
        if key == "zrn_type" and val != 19:
            QMessageBox.information(self, "Về zero", "Với cách nối cảm biến của lab chỉ dùng được kiểu 19 "
                                    "(chỉ dùng tín hiệu Input Signal). Kiểu khác sẽ báo alarm khi ZRN.")
        p[key] = val
        self.params.blockSignals(True)
        item.setText(str(val))
        self.params.blockSignals(False)

    def _power_cycle(self):
        self.mc.stop()
        self.mc.motion.power_cycle()
        self.mc.motion.test_end()
        self.log("[MP3300] Save to Flash, tat / bat nguon: thong so co hieu luc, cac truc chua ve zero")
        self._status()

    def _lio(self, key, edit):
        try:
            val = int(edit.text().strip().upper().lstrip("IOW"), 16)
        except ValueError:
            edit.setText(f"{self.mc.cfg[key]:04X}")
            return
        self.mc.cfg[key] = val
        self.mc.compiled = False
        self._lio_text()

    def _lio_text(self):
        sym = self.mc.sym
        sym.cfg = self.mc.cfg
        rows = [f"DI_00..15 = IW{self.mc.cfg['lio_in']:04X} bit 0..F   DI_16..31 = IW{self.mc.cfg['lio_in'] + 1:04X}",
                f"DO_00..15 = OW{self.mc.cfg['lio_out']:04X} bit 0..F   DO_16..31 = OW{self.mc.cfg['lio_out'] + 1:04X}",
                f"vd. DI_11 cảm biến băng tải = {fmt(sym.di(11))}, DI_12 (OT#3) = {fmt(sym.di(12))}, "
                f"DO_00 băng tải = {fmt(sym.do(0))}, DO_05 MAG2 = {fmt(sym.do(5))}"]
        self.lio_map.setText("\n".join(rows))

    def _conn_add(self):
        n = len(self.mc.cfg["conns"]) + 1
        self.mc.cfg["conns"].append({"cno": n, "local_port": 10000 + n, "node_ip": ROBOT_IP, "node_port": 10040,
                                     "type": "UDP", "code": "BIN", "proto": "None"})
        self._fill_conns()

    def _conn_del(self):
        r = self.conns.currentRow()
        if 0 <= r < len(self.mc.cfg["conns"]):
            del self.mc.cfg["conns"][r]
            self._fill_conns()

    def _fill_conns(self):
        self.conns.blockSignals(True)
        cs = self.mc.cfg["conns"]
        self.conns.setRowCount(len(cs))
        keys = ["cno", "local_port", "node_ip", "node_port", "type", "code", "proto"]
        for r, c in enumerate(cs):
            for k, key in enumerate(keys):
                self.conns.setItem(r, k, QTableWidgetItem(str(c.get(key, ""))))
        self.conns.blockSignals(False)

    def _conns_changed(self, item):
        keys = ["cno", "local_port", "node_ip", "node_port", "type", "code", "proto"]
        r, k = item.row(), item.column()
        if r >= len(self.mc.cfg["conns"]):
            return
        txt = item.text().strip()
        if keys[k] in ("cno", "local_port", "node_port"):
            try:
                txt = int(txt)
            except ValueError:
                return
        self.mc.cfg["conns"][r][keys[k]] = txt

    # ------------------------------------------------------------ thanh ghi
    WATCH = ["DI_00", "DI_11", "DI_12", "DO_00", "DO_01", "DO_02", "MB000100", "MW00010", "MW00300", "ML00316",
             "Hdr.Command", "Snd.Busy", "Snd.Complete", "Snd.Error", "SndPar.RESULT", "SndPar.STATUS", "", "", "", ""]

    def _tab_regs(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("Gõ địa chỉ hoặc tên biến ở cột 1 (vd. MW00010, ML00316, MF00002, IB0C40C, Hdr.Command). "
                           "Sửa cột 'Ghi giá trị' rồi Enter để ghi (số thập phân hoặc Hxxxx)."))
        self.watch = QTableWidget(len(self.WATCH), 4)
        self.watch.setHorizontalHeaderLabels(["Địa chỉ / biến", "Giá trị", "Hex", "Ghi giá trị"])
        self.watch.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for r, a in enumerate(self.WATCH):
            self.watch.setItem(r, 0, QTableWidgetItem(a))
            for c in (1, 2):
                it = QTableWidgetItem("")
                it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                self.watch.setItem(r, c, it)
            self.watch.setItem(r, 3, QTableWidgetItem(""))
        self.watch.itemChanged.connect(self._watch_write)
        v.addWidget(self.watch)
        return w

    def _resolve(self, txt):
        try:
            return self.mc.sym.resolve(txt)
        except (SymbolError, AddrError, ValueError):
            return None

    def _watch_write(self, item):
        if item.column() != 3 or not item.text().strip():
            return
        a = self._resolve(self.watch.item(item.row(), 0).text())
        txt = item.text().strip()
        self.watch.blockSignals(True)
        item.setText("")
        self.watch.blockSignals(False)
        if a is None:
            return
        try:
            v = int(txt[1:], 16) if txt[0] in "Hh" else (float(txt) if "." in txt else int(txt))
            self.mc.regs.set(a, v)
        except (ValueError, AddrError):
            pass

    def _refresh_watch(self):
        self.watch.blockSignals(True)
        for r in range(self.watch.rowCount()):
            t = self.watch.item(r, 0).text().strip()
            a = self._resolve(t) if t else None
            if a is None:
                v, hx = ("?" if t else ""), ""
            else:
                try:
                    v = self.mc.regs.get(a)
                    n = {"B": 1, "W": 4, "L": 8, "Q": 16, "A": 4}.get(a.typ)
                    if a.typ in ("F", "D"):
                        hx = ""
                        v = f"{v:.6g}"
                    else:
                        hx = f"{int(v) & ((1 << (4 * n)) - 1):0{n}X}" if a.typ != "B" else ""
                except AddrError:
                    v, hx = "?", ""
            self.watch.item(r, 1).setText(str(v))
            self.watch.item(r, 2).setText(hx)
        self.watch.blockSignals(False)

    # ------------------------------------------------------------ Test Run
    def _tab_test(self):
        w = QWidget()
        v = QVBoxLayout(w)
        note = QLabel("Test Run (như MPE720 → Start → Test Run): dùng khi MP3300 STOP hoặc mọi bản vẽ ladder đã Disable "
                      "(chuột phải bản vẽ → Enable / Disable). Luôn đưa trục đứng C1 tới chỗ an toàn rồi mới chạy B1.")
        note.setWordWrap(True)
        v.addWidget(note)
        hb = QHBoxLayout()
        hb.addWidget(QLabel("Trục:"))
        self.tr_ax = QComboBox()
        self.tr_ax.addItems(list(AXES))
        hb.addWidget(self.tr_ax)
        self.tr_en = QCheckBox("Enable (Servo ON)")
        self.tr_en.toggled.connect(self._tr_enable)
        hb.addWidget(self.tr_en)
        hb.addWidget(QLabel("Tốc độ jog (/s):"))
        self.tr_speed = QDoubleSpinBox(minimum=0.1, maximum=10.0, value=5.0, singleStep=1.0)
        hb.addWidget(self.tr_speed)
        hb.addWidget(QPushButton("Set", clicked=self._tr_set_speed))
        hb.addStretch(1)
        v.addLayout(hb)
        hb = QHBoxLayout()
        from .pendant import hold_button
        hb.addWidget(hold_button("◀  Backward (giữ)", lambda: self._tr_jog(-1), lambda: self._tr_jog(0),
                                 "min-height:40px; background:#e3f2fd"))
        hb.addWidget(hold_button("Forward (giữ)  ▶", lambda: self._tr_jog(1), lambda: self._tr_jog(0),
                                 "min-height:40px; background:#e3f2fd"))
        hb.addWidget(QPushButton("Alarm Clear", clicked=self._tr_clear))
        hb.addWidget(QPushButton("Kết thúc Test Run", clicked=self._tr_end))
        v.addLayout(hb)
        self.tr_info = QLabel()
        self.tr_info.setFont(MONO)
        v.addWidget(self.tr_info)
        v.addStretch(1)
        return w

    def _tr_enable(self, on):
        n = self.tr_ax.currentText()
        mo = self.mc.motion
        if on and not mo.test_begin():
            QMessageBox.warning(self, "Test Run", "MP3300 đang RUN với ladder Enable. Hãy STOP MC hoặc Disable các bản vẽ ladder.")
            self.tr_en.blockSignals(True)
            self.tr_en.setChecked(False)
            self.tr_en.blockSignals(False)
            return
        mo.test_set_servo(n, on)

    def _tr_set_speed(self):
        n = self.tr_ax.currentText()
        self.mc.cfg["axes"][n]["jog"] = self.tr_speed.value()

    def _tr_jog(self, d):
        n = self.tr_ax.currentText()
        self.mc.cfg["axes"][n]["jog"] = self.tr_speed.value()
        if not self.mc.motion.test_jog(n, d) and d:
            self.log("[Test Run] chua Enable servo truc " + n)

    def _tr_clear(self):
        ax = self.mc.motion.axes[self.tr_ax.currentText()]
        ax.alarm, ax.warning = 0, 0

    def _tr_end(self):
        self.mc.motion.test_end()
        self.tr_en.blockSignals(True)
        self.tr_en.setChecked(False)
        self.tr_en.blockSignals(False)

    def _refresh_test(self):
        mo = self.mc.motion
        rows = [f"Test Run: {'ĐANG GIỮ TRỤC' if mo.test_run else 'tắt'}",
                "Trục  Servo  Vị trí (đơn vị)   Vị trí (ref unit)  Tốc độ   Zero  Alarm"]
        for n in AXES:
            ax = mo.axes[n]
            al = ", ".join(t for c, t in AL_TEXT.items() if ax.alarm & c) or "-"
            rows.append(f"{n:4s}  {'ON ' if ax.servo else 'OFF'}   {ax.pos():10.2f} {ax.p['unit']:3s}   "
                        f"{int(round(ax.pos() * ax.scale)):10d}   {ax.v:7.1f}   {'xong' if ax.zrn_done else 'chưa'}  {al}")
        for name, r in mo.runners.items():
            st = "chạy" if r.running else ("kết thúc" if r.ended else "dừng (chờ Control.Run)")
            if r.running and r.wait is not None and r.wait[0] == "iow":
                st = "chạy, đang chờ điều kiện IOW"
            elif r.syspause and not r.running:
                st = "bị Stop (SystemPause), chờ Control.Run"
            if r.paused:
                st = "tạm dừng"
            if r.alarm:
                st = f"ALARM {r.alarm}: {PA_TEXT.get(r.alarm, '')}"
            ln = r.prog.st[min(r.pc, len(r.prog.st) - 1)][1] if r.prog.st else 0
            rows.append(f"Motion {r.prog.name} ({name}): {st}, dòng {ln}")
        self.tr_info.setText("\n".join(rows))

    # ------------------------------------------------------------ MSG
    def _tab_msg(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("Khung UDP MP3300 (218IFD) ↔ robot (High Speed Ethernet Server), mới nhất ở dưới:"))
        self.msg = QPlainTextEdit(readOnly=True)
        self.msg.setFont(MONO)
        v.addWidget(self.msg)
        self._nmsg = -1
        return w

    def _refresh_msg(self):
        lg = self.mc.msg_log
        if len(lg) == self._nmsg:
            return
        self._nmsg = len(lg)
        out = []
        for t, d, b in lg[-40:]:
            out.append(f"{t:9.2f}s {'MC -> robot' if d == '->' else 'robot -> MC'} ({len(b)} byte)")
            for k in range(0, len(b), 16):
                out.append("    " + " ".join(f"{x:02X}" for x in b[k:k + 16]))
        self.msg.setPlainText("\n".join(out))
        self.msg.verticalScrollBar().setValue(self.msg.verticalScrollBar().maximum())

    # ------------------------------------------------------------ lệnh
    def compile(self):
        errs = self.mc.compile()
        self.view.set_drawing(self.mc.drawings.get(self.cur))
        self.err.setPlainText("\n".join(errs) if errs else
                              f"Biên dịch xong: {len(self.mc.programs)} bản vẽ ladder, {len(self.mc.motions)} chương trình Motion, "
                              f"{len(self.mc.sym.vars)} biến. Không có lỗi.")
        self._status()
        return errs

    def run(self):
        errs = self.compile()
        if errs:
            QMessageBox.warning(self, "MP3300", f"Có {len(errs)} lỗi biên dịch, chưa RUN được.")
            return
        self.mc.run()
        self.view.set_drawing(self.mc.drawings.get(self.cur))
        self._status()

    def stop(self):
        self.mc.stop()
        self._status()

    def _status(self):
        m = self.mc
        self.lbl.setText(f"MP3300: {'RUN' if m.running else 'STOP'}   |   "
                         f"{'đã biên dịch' if m.compiled else 'chưa biên dịch (bấm F4)'}   |   "
                         f"{len(m.programs)} bản vẽ   |   IP {m.cfg['ip']}")
        self.lbl.setStyleSheet("font-weight:bold; color:" + ("#2e7d32" if m.running else "#b71c1c"))

    def reload(self):
        """đọc lại toàn bộ từ MC (sau khi mở dự án / nạp code mẫu)."""
        c = self.mc.cfg
        self.ip.setText(c["ip"])
        self.mask.setText(c["mask"])
        self.lio_in.setText(f"{c['lio_in']:04X}")
        self.lio_out.setText(f"{c['lio_out']:04X}")
        self.h_ms.setValue(c["h_ms"])
        self.l_ms.setValue(c["l_ms"])
        self._fill_conns()
        self._lio_text()
        self._fill_params()
        self.ed_vars.blockSignals(True)
        self.ed_vars.setPlainText(self.mc.vars_text)
        self.ed_vars.blockSignals(False)
        if self.mc.programs or self.mc.motions:
            self.mc.compile()
        self._fill_tree()
        self._status()

    def refresh(self):
        self._status()
        if self.tabs.currentIndex() == 0 and self.rtabs.currentIndex() == 0:
            self.view.update()
        elif self.tabs.currentIndex() == 3:
            self._refresh_watch()
        elif self.tabs.currentIndex() == 4:
            self._refresh_msg()
        elif self.tabs.currentIndex() == 5:
            self._refresh_test()

