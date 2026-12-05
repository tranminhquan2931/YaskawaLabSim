"""Thanh ghi MP3300 (MP3000 series) và cách đánh địa chỉ.

  Loại   S (hệ thống) M (dữ liệu, giữ khi mất điện) G (toàn cục, mất khi tắt) I (vào) O (ra) C (hằng) D (cục bộ)
  Kiểu   B bit, W 16 bit có dấu, L 32 bit, Q 64 bit, F số thực 32 bit, D số thực 64 bit, A địa chỉ
  Địa chỉ  M S G C D: số word thập phân, I O: số word hex. Bit = word + 1 chữ số hex cuối.
           MW00300, ML00316, MB0003000 (= MW00300 bit 0), MB00000B (MW00000 bit B), IB0C40C (IW0C40 bit C), OW0C44.
  L Q F D chiếm 2 / 4 / 2 / 4 word liên tiếp, word thấp ở địa chỉ nhỏ (little-endian).
"""
import re
import struct

import numpy as np

SIZES = {"S": 65536, "M": 1 << 20, "G": 1 << 20, "I": 0x10000, "O": 0x10000, "C": 16384, "D": 16384,
         "X": 1 << 16}   # X: vùng ẩn cho biến / struct không gán địa chỉ (AT)
HEX_AREAS = ("I", "O")
NWORDS = {"W": 1, "L": 2, "Q": 4, "F": 2, "D": 4, "B": 1, "A": 1}
ADDR_RE = re.compile(r"^([SMGIOCD])([BWLQFDA])([0-9A-Fa-f]+)$")


class AddrError(ValueError):
    pass


class Addr:
    __slots__ = ("area", "typ", "word", "bit")

    def __init__(self, area, typ, word, bit=None):
        self.area, self.typ, self.word, self.bit = area, typ, word, bit

    def __repr__(self):
        return fmt(self)

    def offset(self, dw):
        return Addr(self.area, self.typ, self.word + dw, self.bit)


def parse(s):
    """'MB000100' -> Addr('M','B',10,0); 'IB0C40C' -> Addr('I','B',0x0C40,12)."""
    m = ADDR_RE.match(s.strip().upper())
    if not m:
        raise AddrError(f"dia chi sai: {s}")
    area, typ, num = m.groups()
    if typ == "B":
        wtxt, btxt = num[:-1] or "0", num[-1]
        bit = int(btxt, 16)
    else:
        wtxt, bit = num, None
    try:
        word = int(wtxt, 16) if area in HEX_AREAS else int(wtxt, 10)
    except ValueError:
        raise AddrError(f"dia chi sai: {s} (thanh ghi {area} danh so {'hex' if area in HEX_AREAS else 'thap phan'})")
    if word + NWORDS[typ] > SIZES[area]:
        raise AddrError(f"dia chi vuot vung nho: {s}")
    return Addr(area, typ, word, bit)


def fmt(a):
    w = f"{a.word:04X}" if a.area in HEX_AREAS else f"{a.word:05d}"
    if a.typ == "B":
        return f"{a.area}B{w}{a.bit:X}"
    return f"{a.area}{a.typ}{w}"


class Registers:
    def __init__(self):
        self.mem = {k: np.zeros(n, np.uint16) for k, n in SIZES.items()}

    def clear(self, areas=("G", "I", "O", "D", "X")):
        for k in areas:
            self.mem[k][:] = 0

    # ------------------------------------------------------------ đọc / ghi
    def get(self, a):
        m = self.mem[a.area]
        w = a.word
        t = a.typ
        if t == "B":
            return (int(m[w]) >> a.bit) & 1
        if t == "W":
            return int(np.int16(m[w]))
        if t == "A":
            return w
        raw = m[w:w + NWORDS[t]].astype("<u2").tobytes()
        return struct.unpack({"L": "<i", "Q": "<q", "F": "<f", "D": "<d"}[t], raw)[0]

    def set(self, a, v):
        m = self.mem[a.area]
        w = a.word
        t = a.typ
        if t == "B":
            if v:
                m[w] |= (1 << a.bit)
            else:
                m[w] &= ~np.uint16(1 << a.bit)
            return
        if t == "A":
            raise AddrError("thanh ghi dia chi (A) chi doc")
        if t == "W":
            m[w] = int(v) & 0xFFFF
            return
        if t in ("L", "Q"):
            bits = 32 if t == "L" else 64
            v = int(v) & ((1 << bits) - 1)
            raw = v.to_bytes(bits // 8, "little")
        else:
            raw = struct.pack("<f" if t == "F" else "<d", float(v))
        m[w:w + NWORDS[t]] = np.frombuffer(raw, "<u2")

    def words(self, area, start, n):
        return self.mem[area][start:start + n].copy()

    def read(self, s):
        return self.get(parse(s))

    def write(self, s, v):
        self.set(parse(s), v)

    def to_dict(self):
        """chỉ lưu M và C (giữ khi mất điện)."""
        out = {}
        for k in ("M", "C"):
            nz = np.nonzero(self.mem[k])[0]
            out[k] = {int(i): int(self.mem[k][i]) for i in nz}
        return out

    def from_dict(self, d):
        for k in ("M", "C"):
            self.mem[k][:] = 0
            for i, v in d.get(k, {}).items():
                self.mem[k][int(i)] = int(v)
