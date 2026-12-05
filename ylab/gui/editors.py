"""Ô soạn thảo có cột địa chỉ (0000, 0001 ...) và tô dòng đang chạy / dòng lỗi; bảng biến vị trí."""
from PySide6.QtCore import Qt, QRect, QSize
from PySide6.QtGui import QColor, QPainter, QTextFormat, QFont, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtWidgets import (QPlainTextEdit, QWidget, QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
                               QAbstractItemView)
import re

MONO = QFont("Consolas")
MONO.setStyleHint(QFont.Monospace)
MONO.setPointSize(10)


class _Gutter(QWidget):
    def __init__(self, ed):
        super().__init__(ed)
        self.ed = ed

    def sizeHint(self):
        return QSize(self.ed.gutter_width(), 0)

    def paintEvent(self, e):
        self.ed.paint_gutter(e)


class InformHighlighter(QSyntaxHighlighter):
    RULES = [
        (r"\b(MOVJ|MOVL|MOVC|MOVS|SPEED)\b", "#1565c0", True),
        (r"\b(DOUT|PULSE|DIN|WAIT)\b", "#2e7d32", True),
        (r"\b(JUMP|CALL|RET|END|NOP|TIMER|PAUSE|IF|THEN|ELSEIF|ELSE|ENDIF|WHILE|ENDWHILE|UNTIL|MSG|JOB)\b", "#6a1b9a", True),
        (r"\b(ADD|SUB|MUL|DIV|SET|INC|DEC|AND|OR|XOR|NOT|CLEAR|SETE|GETE)\b", "#ad1457", True),
        (r"\bP\d{3}\b", "#e65100", False),
        (r"#?\b(IN|OT|IG|OG)#\(\s*\d+\s*\)", "#00838f", False),
        (r"\b[BIDR]\d{3}\b", "#5d4037", False),
        (r"^\s*\*\S+", "#c62828", True),
        (r"^\s*['‘].*$", "#888888", False),
    ]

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


class CodeEditor(QPlainTextEdit):
    def __init__(self, first=0, digits=4):
        super().__init__()
        self.first, self.digits = first, digits
        self.setFont(MONO)
        self.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.gutter = _Gutter(self)
        self.blockCountChanged.connect(lambda _: self.setViewportMargins(self.gutter_width(), 0, 0, 0))
        self.updateRequest.connect(self._upd)
        self.setViewportMargins(self.gutter_width(), 0, 0, 0)
        self.run_line, self.err_lines = None, {}

    def gutter_width(self):
        return 10 + self.fontMetrics().horizontalAdvance("9") * self.digits

    def _upd(self, rect, dy):
        if dy:
            self.gutter.scroll(0, dy)
        else:
            self.gutter.update(0, rect.y(), self.gutter.width(), rect.height())

    def resizeEvent(self, e):
        super().resizeEvent(e)
        cr = self.contentsRect()
        self.gutter.setGeometry(QRect(cr.left(), cr.top(), self.gutter_width(), cr.height()))

    def paint_gutter(self, e):
        p = QPainter(self.gutter)
        p.fillRect(e.rect(), QColor("#e8eaf0"))
        b = self.firstVisibleBlock()
        n = b.blockNumber()
        top = round(self.blockBoundingGeometry(b).translated(self.contentOffset()).top())
        h = round(self.blockBoundingRect(b).height())
        while b.isValid() and top <= e.rect().bottom():
            if b.isVisible():
                col = "#c62828" if n in self.err_lines else "#555"
                p.setPen(QColor(col))
                p.drawText(0, top, self.gutter.width() - 4, h, Qt.AlignRight, f"{n + self.first:0{self.digits}d}")
            b = b.next()
            top += h
            n += 1

    def mark(self, run_line=None, err_lines=None):
        self.run_line = run_line
        self.err_lines = err_lines or {}
        sels = []
        for ln, col in [(k, "#ffcdd2") for k in self.err_lines] + ([(run_line, "#fff59d")] if run_line is not None else []):
            blk = self.document().findBlockByNumber(ln)
            if not blk.isValid():
                continue
            s = QTextEdit.ExtraSelection()
            s.format.setBackground(QColor(col))
            s.format.setProperty(QTextFormat.FullWidthSelection, True)
            s.cursor = self.textCursor()
            s.cursor.setPosition(blk.position())
            sels.append(s)
        self.setExtraSelections(sels)
        self.gutter.update()

    def cursor_line(self):
        return self.textCursor().blockNumber()

    def insert_after_cursor(self, text):
        c = self.textCursor()
        c.movePosition(c.MoveOperation.EndOfBlock)
        c.insertText("\n" + text)
        self.setTextCursor(c)


class PosTable(QTableWidget):
    COLS = ("Biến", "X", "Y", "Z", "Rx", "Ry", "Rz")

    def __init__(self, n=128):
        super().__init__(n, len(self.COLS))
        self.setHorizontalHeaderLabels(self.COLS)
        self.verticalHeader().setVisible(False)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.setFont(MONO)
        for i in range(n):
            self.setItem(i, 0, QTableWidgetItem(f"P{i:03d}"))
        self._cache = {}

    def refresh(self, pvars):
        for i in range(self.rowCount()):
            d = pvars.get(i)
            key = None if d is None else tuple(round(x, 3) for x in d["v"])
            if self._cache.get(i, "x") == key:
                continue
            self._cache[i] = key
            for k in range(6):
                txt = "" if d is None else f"{d['v'][k]:.3f}"
                self.setItem(i, k + 1, QTableWidgetItem(txt))

    def current(self):
        r = self.currentRow()
        return r if r >= 0 else 0
