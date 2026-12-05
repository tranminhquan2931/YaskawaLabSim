"""Bảng biến của MP3300: tên DI_nn / DO_nn theo LIO-04, biến hệ thống, biến người dùng và struct.

Khai báo (tab "Biến" của MP3300), mỗi dòng:
    Ten : KIEU [AT DIA_CHI]      // chú thích
    Hdr    : HSE_HEADER AT MW00300
    DuLieu : L AT ML00316
    Snd    : MSG_SNDE
    SndPar : MSG_PARAM
KIEU là B W L Q F D hoặc một struct: HSE_HEADER, MSG_SNDE, MSG_PARAM, MSEE_DATA.
Không ghi AT thì biến được cấp chỗ trong vùng nhớ ẩn của bộ điều khiển.
"""
import re

from .regs import Addr, parse, fmt, NWORDS, AddrError

# struct: tên trường -> (kiểu, word lệch, bit)
STRUCTS = {
    # header 32 byte của High Speed Ethernet Server + 4 byte dữ liệu ngay sau (word 16..17)
    "HSE_HEADER": {
        "Identifier": ("L", 0, None),          # 'YERC' = 0x43524559
        "HeaderSize": ("W", 2, None),          # 0x0020
        "DataSize": ("W", 3, None),            # số byte dữ liệu
        "Reserve1_Division": ("W", 4, None),   # 0x0103: reserve1 = 3, processing division = 1
        "Ack_RequestID": ("W", 5, None),       # 0
        "BlockNo": ("L", 6, None),             # 0
        "Reserve2": ("Q", 8, None),            # 0x3939393939393939 ('99999999')
        "Command": ("W", 12, None),
        "Instance": ("W", 13, None),
        "Attribute_Service": ("W", 14, None),  # attribute (byte thấp) + service (byte cao)
        "Padding": ("W", 15, None),
    },
    "MSG_SNDE": {
        "Execute": ("B", 0, 0), "Abort": ("B", 0, 1), "Busy": ("B", 0, 2), "Complete": ("B", 0, 3), "Error": ("B", 0, 4),
    },
    "MSG_PARAM": {
        "ST_NO": ("W", 0, None),
        "SENDER_DATA_ADR_HIGH": ("W", 1, None),
        "SENDER_DATA_ADR_LOW": ("W", 2, None),
        "SENDER_DATA_TYPE": ("W", 3, None),     # 0 = thanh ghi M
        "DATA_SIZE": ("W", 4, None),            # số word
        "RESULT": ("W", 5, None),               # mã kết quả lần gửi cuối (0 = tốt)
        "STATUS": ("W", 6, None),               # trạng thái trả về từ robot
    },
    "MSEE_DATA": {
        "Status": ("W", 0, None),
        "Status.Run": ("B", 0, 0), "Status.Pause": ("B", 0, 1), "Status.Stop": ("B", 0, 2),
        "Status.Alarm": ("B", 0, 3), "Status.SystemPause": ("B", 0, 4),
        "Control": ("W", 1, None),
        "Control.Run": ("B", 1, 0), "Control.Pause": ("B", 1, 1), "Control.Stop": ("B", 1, 2),
        "Control.AlarmReset": ("B", 1, 3),
        "AlarmCode": ("W", 2, None),
        "Line": ("W", 3, None),
    },
}
STRUCT_WORDS = {"HSE_HEADER": 16, "MSG_SNDE": 1, "MSG_PARAM": 8, "MSEE_DATA": 4}

SYSTEM = {
    "SB000001": "SB000001", "SB000003": "SB000003", "SB000004": "SB000004", "SB000005": "SB000005",
    "CPU.Status.Alarm": "SB000402", "CPU.Status.Error": "SB000403",
}
SYS_DOC = [("SB000001", "ON trong lần quét High-speed đầu tiên"),
           ("SB000003", "ON trong lần quét Low-speed đầu tiên"),
           ("SB000004", "luôn ON"), ("SB000005", "luôn OFF"),
           ("SB000030", "nhịp 0,5 s"), ("SB000031", "nhịp 1 s"), ("SB000032", "nhịp 2 s"),
           ("SB000402", "CPU.Status.Alarm"), ("SB000403", "CPU.Status.Error")]
AXES = ("A1", "B1", "C1")
AXIS_BASE = {"A1": 0x8000, "B1": 0x8080, "C1": 0x8100}
# trường biến trục: (vùng, kiểu, lệch word hex, bit)
AXIS_FIELDS = {
    "ServoOn": ("O", "B", 0x00, 0x0),
    "AlarmClear": ("O", "B", 0x00, 0xF),
    "ZeroPointReturn.InputSignal": ("O", "B", 0x05, 0x0),
    "Ready": ("I", "B", 0x00, 0x0),
    "Running": ("I", "B", 0x00, 0x1),
    "Warning": ("I", "L", 0x02, None),
    "Alarm": ("I", "L", 0x04, None),
    "Busy": ("I", "B", 0x0C, 0x0),
    "PositioningCompleted": ("I", "B", 0x0C, 0x1),
    "ZeroPointReturnCompleted": ("I", "B", 0x0C, 0x5),
    "CommandPosition": ("I", "L", 0x10, None),
    "Position": ("I", "L", 0x16, None),
    "Speed": ("I", "L", 0x18, None),
}



def axis_addr(name, field):
    if name not in AXIS_BASE or field not in AXIS_FIELDS:
        return None
    area, typ, off, bit = AXIS_FIELDS[field]
    return Addr(area, typ, AXIS_BASE[name] + off, bit)



DECL_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*([A-Za-z_][A-Za-z0-9_\-]*)\s*(?:AT\s+([^\s;]+))?\s*;?$", re.I)
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$")


class SymbolError(ValueError):
    pass


# tên kiểu khác nhau mà sinh viên hay gõ (theo MPE720 / IEC 61131) -> kiểu của mô phỏng
TYPE_ALIASES = {
    "BOOL": "B", "BIT": "B", "INT": "W", "WORD": "W", "UINT": "W", "DINT": "L", "DWORD": "L", "UDINT": "L",
    "LINT": "Q", "LWORD": "Q", "REAL": "F", "FLOAT": "F", "LREAL": "D", "DOUBLE": "D",
    "HEADER": "HSE_HEADER", "HSEHEADER": "HSE_HEADER", "HIGHSPEEDETHERNETFUNCTIONHEADER": "HSE_HEADER",
    "HIGHSPEEDETHERNETHEADER": "HSE_HEADER", "YERC_HEADER": "HSE_HEADER",
    "MSGSNDE": "MSG_SNDE", "MSG_SND": "MSG_SNDE", "MSG_SNDE_DATA": "MSG_SNDE",
    "MSGPARAM": "MSG_PARAM", "MSG_SNDE_PARAM": "MSG_PARAM", "MSG_PRM": "MSG_PARAM", "PARAM": "MSG_PARAM",
    "MSEE": "MSEE_DATA", "MSEEDATA": "MSEE_DATA", "MOTION_CALL": "MSEE_DATA", "MOTIONCALL": "MSEE_DATA",
    "CALLMOTION": "MSEE_DATA", "CALL_MOTION": "MSEE_DATA", "MOTION": "MSEE_DATA", "MSEE_STRUCT": "MSEE_DATA",
}


class Symbols:
    def __init__(self, cfg):
        self.cfg = cfg                       # cấu hình module (địa chỉ đầu LIO-04)
        self.vars = {}                       # tên -> (kiểu, Addr gốc)
        self.errors = []
        self._xnext = 0

    # ------------------------------------------------------------ khai báo
    def load(self, text):
        self.vars, self.errors, self._xnext = {}, [], 0
        for k, raw in enumerate(text.splitlines(), 1):
            line = raw.split("//")[0].strip()
            if not line or line.upper() in ("VAR;", "END_VAR;", "VAR", "END_VAR"):
                continue
            m = DECL_RE.match(line)
            if not m:
                self.errors.append(f"Bien dong {k}: sai cu phap '{line}' (dung: Ten : KIEU [AT DIA_CHI])")
                continue
            name, typ, at = m.group(1), m.group(2).upper(), m.group(3)
            try:
                self.declare(name, typ, at)
            except (SymbolError, AddrError) as e:
                self.errors.append(f"Bien dong {k}: {e}")
        return self.errors

    def declare(self, name, typ, at=None):
        typ = typ.upper().replace("-", "_").replace(" ", "")
        typ = TYPE_ALIASES.get(typ, typ)
        if typ not in NWORDS and typ not in STRUCTS:
            raise SymbolError(f"kieu '{typ}' khong co. Dung: B (BOOL), W (INT), L (DINT), Q, F (REAL), D (LREAL), "
                              f"hoac struct {', '.join(STRUCTS)}")
        if name in self.vars:
            raise SymbolError(f"bien '{name}' khai bao 2 lan")
        if at:
            a = parse(at)
            if typ in STRUCTS:
                a = Addr(a.area, "W", a.word)            # struct đặt ở MWxxxxx / MAxxxxx
            elif a.typ != typ and not (typ != "B" and a.typ == "A"):
                raise SymbolError(f"'{name}': kieu {typ} nhung dia chi {at}")
            elif a.typ == "A":
                a = Addr(a.area, typ, a.word)
        else:
            n = STRUCT_WORDS.get(typ, NWORDS.get(typ, 1))
            a = Addr("X", "B" if typ == "B" else ("W" if typ in STRUCTS else typ), self._xnext, 0 if typ == "B" else None)
            self._xnext += max(n, 1)
        self.vars[name] = (typ, a)
        return a

    def ensure(self, name, typ):
        typ = TYPE_ALIASES.get(typ, typ)
        """biến dùng trong lệnh (vd. MSG-SNDE Snd) mà chưa khai báo: tự tạo trong vùng ẩn."""
        if name not in self.vars:
            self.declare(name, typ)
        elif self.vars[name][0] != typ:
            raise SymbolError(f"'{name}' phai co kieu {typ}")

    # ------------------------------------------------------------ tra địa chỉ
    def di(self, n):
        base = self.cfg["lio_in"]
        return Addr("I", "B", base + n // 16, n % 16)

    def do(self, n):
        base = self.cfg["lio_out"]
        return Addr("O", "B", base + n // 16, n % 16)

    def resolve(self, tok):
        """tên / địa chỉ -> Addr."""
        t = tok.strip()
        u = t.upper()
        m = re.match(r"^(DI|DO)[_-]?(\d{1,2})$", u)
        if m:
            n = int(m.group(2))
            if n > 31:
                raise SymbolError(f"{t}: LIO-04 chi co 32 ngo")
            return self.di(n) if m.group(1) == "DI" else self.do(n)
        if t in SYSTEM:
            return parse(SYSTEM[t])
        if "." in t and t.split(".", 1)[0].upper() in AXIS_BASE:
            base, field = t.split(".", 1)
            a = axis_addr(base.upper(), field)
            if a is None:
                raise SymbolError(f"'{t}': truc {base} khong co truong '{field}' ({', '.join(AXIS_FIELDS)})")
            return a
        if t in self.vars:
            typ, a = self.vars[t]
            if typ in STRUCTS:
                raise SymbolError(f"'{t}' la struct {typ}, can ghi ten truong (vd. {t}.{next(iter(STRUCTS[typ]))})")
            return a
        if "." in t:
            base, field = t.split(".", 1)
            if base in self.vars:
                typ, a = self.vars[base]
                fields = STRUCTS.get(typ)
                if not fields or field not in fields:
                    raise SymbolError(f"'{t}': {typ} khong co truong '{field}'")
                ft, off, bit = fields[field]
                return Addr(a.area, ft, a.word + off, bit)
        try:
            return parse(t)
        except AddrError:
            raise SymbolError(f"khong hieu '{t}' (chua khai bao bien hoac sai dia chi)")

    def name_of(self, a):
        """tên hiển thị DI_nn / DO_nn cho địa chỉ LIO."""
        if a.typ == "B" and a.area in ("I", "O"):
            base = self.cfg["lio_in" if a.area == "I" else "lio_out"]
            k = (a.word - base) * 16 + a.bit
            if 0 <= k < 32:
                return f"{'DI' if a.area == 'I' else 'DO'}_{k:02d}"
        return fmt(a)
