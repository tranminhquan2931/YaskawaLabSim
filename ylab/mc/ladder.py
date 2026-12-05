"""Ladder của MP3300 viết dạng danh sách lệnh (mỗi dòng một lệnh), vẽ lại thành sơ đồ thang trong giao diện.

Tiếp điểm  LD LDN LDP LDF   AND ANDN ANDP ANDF   OR ORN ORP ORF   toán hạng: bit (DI_11, MB000100, Snd.Busy, T0)
           hoặc so sánh trong ngoặc vuông: LD [MW00010 >= 5]  AND [A1.Alarm <> 0]
           P = cạnh lên, F = cạnh xuống, N = tiếp điểm thường đóng.
Khối       ANB (ANDB)  ORB  NOT  MPS MRD MPP
Đầu ra     OUT x   OUTN x   SET x   RST x
           TON Tn ms   TOF Tn ms           (bit Tn = timer xong; n = 0..999)
           CTU Cn dat  CRST Cn             (bit Cn = đếm đủ)
           CALC dich = bieu_thuc           (vd. CALC Hdr.Command = H0083, CALC MW00010 = MW00010 + 1)
           MSG-SNDE Snd DEV=16 PRO=2 CIR=1 CH=1 PARAM=SndPar
           MSEE MPM001 Data                (gọi chương trình Motion)
           SEE F0001                       (gọi bản vẽ Function)
Một rung bắt đầu bằng LD.. sau lệnh đầu ra trước đó. Dòng bắt đầu bằng // là chú thích.
"""
import re

from .expr import Expr, ExprError
from .symbols import SymbolError

CONTACTS = {}
for _base, _mode in (("LD", "ld"), ("AND", "and"), ("OR", "or")):
    for _suf, _kind in (("", "no"), ("N", "nc"), ("P", "rise"), ("F", "fall")):
        CONTACTS[_base + _suf] = (_mode, _kind)
BLOCK = {"ANB": "anb", "ANDB": "anb", "ORB": "orb", "NOT": "not", "MPS": "mps", "MRD": "mrd", "MPP": "mpp"}
OUTS = ("OUT", "OUTN", "SET", "RST", "TON", "TOF", "CTU", "CRST", "CALC", "MSG-SNDE", "MSEE", "SEE")
TIMER_RE = re.compile(r"^[TC]\d{1,3}$", re.I)
KV_RE = re.compile(r"^([A-Za-z\-]+)=(.+)$")


class LadderError(ValueError):
    pass


def prepass_names(text):
    """tên timer / counter / khối MSG / MSEE dùng trong bản vẽ (để khai báo trước khi dịch)."""
    out = []
    for raw in text.splitlines():
        p = raw.split("//")[0].split()
        if not p:
            continue
        op = p[0].upper()
        if op in ("TON", "TOF", "CTU") and len(p) > 1:
            out.append((p[1].upper(), "B"))
        elif op == "MSG-SNDE" and len(p) > 1:
            out.append((p[1], "MSG_SNDE"))
            for a in p[2:]:
                m = KV_RE.match(a)
                if m and m.group(1).upper() == "PARAM":
                    out.append((m.group(2), "MSG_PARAM"))
            if len(p) >= 7 and "=" not in p[6]:
                out.append((p[6], "MSG_PARAM"))
        elif op == "MSEE" and len(p) > 2:
            out.append((p[2], "MSEE_DATA"))
    return out


class Ins:
    __slots__ = ("op", "kind", "a", "expr", "arg", "line", "text")

    def __init__(self, op, line, text, kind=None, a=None, expr=None, arg=None):
        self.op, self.line, self.text, self.kind, self.a, self.expr, self.arg = op, line, text, kind, a, expr, arg


class Drawing:
    """một bản vẽ Ladder đã dịch."""

    def __init__(self, name, text, sym):
        self.name, self.text = name, text
        self.ins, self.errors, self.rungs = [], [], []
        self._compile(sym)
        self.prev = [0] * len(self.ins)
        self.mon = [0] * len(self.ins)

    # ------------------------------------------------------------------ dịch
    def _operand(self, tok, sym):
        tok = tok.strip()
        if tok.startswith("["):
            if not tok.endswith("]"):
                raise LadderError(f"thieu ']' trong {tok}")
            return None, Expr(tok[1:-1], sym.resolve)
        if TIMER_RE.match(tok):
            tok = tok.upper()
        a = sym.resolve(tok)
        if a.typ != "B":
            raise LadderError(f"tiep diem can bit, '{tok}' la kieu {a.typ} (dung [ {tok} <> 0 ] de so sanh)")
        return a, None

    def _compile(self, sym):
        comment = []
        cur = None            # rung đang dựng: {"tree": stack, "outs": [], ...}
        tree = []
        last_out = True
        for ln, raw in enumerate(self.text.splitlines(), 1):
            s = raw.strip()
            if not s:
                continue
            if s.startswith("//"):
                comment.append(s[2:].strip())
                continue
            code = s.split("//")[0].strip()
            parts = code.split(None, 1)
            op = parts[0].upper()
            rest = parts[1].strip() if len(parts) > 1 else ""
            try:
                if op in CONTACTS:
                    mode, kind = CONTACTS[op]
                    if not rest:
                        raise LadderError(f"{op} thieu toan hang")
                    a, ex = self._operand(rest, sym)
                    idx = len(self.ins)
                    self.ins.append(Ins(mode, ln, code, kind=kind, a=a, expr=ex))
                    node = ("c", idx)
                    if mode == "ld":
                        if last_out or cur is None:
                            cur = {"line": ln, "comment": " / ".join(comment), "outs": [], "text_only": False,
                                   "first": idx}
                            self.rungs.append(cur)
                            comment = []
                            tree = []
                            last_out = False
                            self.ins[-1].arg = "new"
                        tree.append(node)
                    else:
                        if cur is None or not tree:
                            raise LadderError(f"{op} phai sau LD")
                        if last_out:
                            raise LadderError(f"{op} sau lenh dau ra: bat dau rung moi bang LD")
                        top = tree.pop()
                        tree.append(("s", [top, node]) if mode == "and" else ("p", [top, node]))
                elif op in BLOCK:
                    b = BLOCK[op]
                    idx = len(self.ins)
                    self.ins.append(Ins(b, ln, code))
                    if cur is None:
                        raise LadderError(f"{op} phai nam trong rung")
                    if b in ("anb", "orb"):
                        if len(tree) < 2:
                            raise LadderError(f"{op} can 2 khoi (2 lenh LD)")
                        y2, y1 = tree.pop(), tree.pop()
                        tree.append(("s", [y1, y2]) if b == "anb" else ("p", [y1, y2]))
                    elif b == "not":
                        tree.append(("n", tree.pop()))
                    else:
                        cur["text_only"] = True
                elif op in OUTS:
                    if cur is None:
                        raise LadderError(f"{op}: chua co dieu kien (LD ...) truoc lenh dau ra")
                    ins = self._out(op, rest, ln, code, sym)
                    idx = len(self.ins)
                    self.ins.append(ins)
                    if not last_out:
                        if len(tree) != 1:
                            cur["text_only"] = True
                        cur["tree"] = tree[0] if tree else None
                    cur["outs"].append(idx)
                    last_out = True
                else:
                    raise LadderError(f"lenh '{parts[0]}' khong co")
            except (LadderError, SymbolError, ExprError) as e:
                self.errors.append(f"{self.name} dong {ln}: {e}")
        if cur is not None and not last_out:
            self.errors.append(f"{self.name}: rung cuoi (dong {cur['line']}) chua co lenh dau ra")
            self.rungs.pop()

    def _out(self, op, rest, ln, code, sym):
        if op in ("OUT", "OUTN", "SET", "RST"):
            a = sym.resolve(rest)
            if a.typ != "B":
                raise LadderError(f"{op} can bit, '{rest}' la kieu {a.typ}")
            return Ins(op, ln, code, a=a)
        if op in ("TON", "TOF"):
            p = rest.split()
            if len(p) != 2 or not TIMER_RE.match(p[0]) or p[0][0].upper() != "T":
                raise LadderError(f"{op} Tn thoi_gian_ms (vd. {op} T0 500)")
            return Ins(op, ln, code, a=sym.resolve(p[0].upper()), arg=(p[0].upper(), _const(p[1], sym)))
        if op == "CTU":
            p = rest.split()
            if len(p) != 2 or not TIMER_RE.match(p[0]) or p[0][0].upper() != "C":
                raise LadderError("CTU Cn so_dat (vd. CTU C0 3)")
            return Ins(op, ln, code, a=sym.resolve(p[0].upper()), arg=(p[0].upper(), _const(p[1], sym)))
        if op == "CRST":
            if not TIMER_RE.match(rest) or rest[0].upper() != "C":
                raise LadderError("CRST Cn")
            return Ins(op, ln, code, a=sym.resolve(rest.upper()), arg=rest.upper())
        if op == "CALC":
            if "=" not in rest:
                raise LadderError("CALC dich = bieu_thuc")
            dst, ex = rest.split("=", 1)
            if ex.startswith("="):
                raise LadderError("CALC dung '=' (khong phai '==')")
            a = sym.resolve(dst.strip())
            if a.typ == "A":
                raise LadderError("khong ghi duoc thanh ghi dia chi (A)")
            return Ins(op, ln, code, a=a, expr=Expr(ex, sym.resolve))
        if op == "MSG-SNDE":
            p = rest.split()
            if not p:
                raise LadderError("MSG-SNDE Ten DEV=16 PRO=2 CIR=1 CH=1 PARAM=TenParam")
            fb = p[0]
            kv = {}
            pos = []
            for t in p[1:]:
                m = KV_RE.match(t)
                if m:
                    kv[m.group(1).upper().replace("-", "").replace("TYPE", "")] = m.group(2)
                else:
                    pos.append(t)
            names = ["DEV", "PRO", "CIR", "CH", "PARAM"]
            for n, v in zip(names, pos):
                kv.setdefault(n, v)
            alias = {"DEVTYP": "DEV", "DEVTYPE": "DEV", "PROTYP": "PRO", "CIRNO": "CIR", "CHNO": "CH"}
            kv = {alias.get(k, k): v for k, v in kv.items()}
            miss = [n for n in names if n not in kv]
            if miss:
                raise LadderError(f"MSG-SNDE thieu {', '.join(miss)}")
            sym.ensure(fb, "MSG_SNDE")
            sym.ensure(kv["PARAM"], "MSG_PARAM")
            fbase = sym.vars[fb][1]
            pbase = sym.vars[kv["PARAM"]][1]
            consts = tuple(_const(kv[n], sym) for n in names[:4])
            return Ins(op, ln, code, a=fbase, arg=(fb, kv["PARAM"], pbase) + consts)
        if op == "MSEE":
            p = rest.split()
            if len(p) != 2:
                raise LadderError("MSEE MPMxxx TenData (vd. MSEE MPM001 Data1)")
            if not re.match(r"^MPM\d{3}$", p[0].upper()):
                raise LadderError(f"ten chuong trinh Motion phai dang MPMxxx, khong phai '{p[0]}'")
            sym.ensure(p[1], "MSEE_DATA")
            return Ins(op, ln, code, a=sym.vars[p[1]][1], arg=(p[0].upper(), p[1]))
        if op == "SEE":
            if not rest:
                raise LadderError("SEE ten_ban_ve_Function")
            return Ins(op, ln, code, arg=rest.strip())
        raise LadderError(op)

    # ------------------------------------------------------------------ chạy
    def scan(self, ctx, dt):
        regs = ctx.regs
        st, mps = [], []
        mon, prev = self.mon, self.prev
        for i, ins in enumerate(self.ins):
            op = ins.op
            if op in ("ld", "and", "or"):
                if ins.a is not None:
                    v = regs.get(ins.a)
                else:
                    v = 1 if ins.expr.eval(regs) else 0
                k = ins.kind
                if k == "no":
                    c = v
                elif k == "nc":
                    c = 1 - v
                elif k == "rise":
                    c = 1 if (v and not prev[i]) else 0
                else:
                    c = 1 if (not v and prev[i]) else 0
                prev[i] = v
                mon[i] = c
                if op == "ld":
                    if ins.arg == "new":
                        st, mps = [], []
                    st.append(c)
                elif op == "and":
                    st[-1] = st[-1] & c
                else:
                    st[-1] = st[-1] | c
                continue
            if op == "anb":
                b = st.pop()
                st[-1] &= b
                continue
            if op == "orb":
                b = st.pop()
                st[-1] |= b
                continue
            if op == "not":
                st[-1] = 1 - st[-1]
                continue
            if op == "mps":
                mps.append(st[-1])
                continue
            if op == "mrd":
                st[-1] = mps[-1]
                continue
            if op == "mpp":
                st[-1] = mps.pop()
                continue
            rlo = st[-1] if st else 0
            mon[i] = rlo
            if op == "OUT":
                regs.set(ins.a, rlo)
            elif op == "OUTN":
                regs.set(ins.a, 1 - rlo)
            elif op == "SET":
                if rlo:
                    regs.set(ins.a, 1)
            elif op == "RST":
                if rlo:
                    regs.set(ins.a, 0)
            elif op in ("TON", "TOF"):
                name, preset = ins.arg
                tm = ctx.timers.setdefault(name, [0.0, 0])
                ms = preset.eval(regs) if hasattr(preset, "eval") else preset
                if op == "TON":
                    if rlo:
                        tm[0] = min(tm[0] + dt * 1000.0, 1e9)
                        done = tm[0] >= ms
                    else:
                        tm[0], done = 0.0, False
                else:
                    if rlo:
                        tm[0], done = 0.0, True
                    else:
                        tm[0] = min(tm[0] + dt * 1000.0, 1e9)
                        done = tm[0] < ms
                regs.set(ins.a, 1 if done else 0)
            elif op == "CTU":
                name, preset = ins.arg
                cn = ctx.counters.setdefault(name, [0, 0])
                if rlo and not cn[1]:
                    cn[0] += 1
                cn[1] = rlo
                n = preset.eval(regs) if hasattr(preset, "eval") else preset
                regs.set(ins.a, 1 if cn[0] >= n else 0)
            elif op == "CRST":
                if rlo:
                    ctx.counters[ins.arg] = [0, 0]
                    regs.set(ins.a, 0)
            elif op == "CALC":
                if rlo:
                    v = ins.expr.eval(regs)
                    regs.set(ins.a, int(v) if ins.a.typ in ("W", "L", "Q", "B") else float(v))
            elif op == "MSG-SNDE":
                if rlo:
                    ctx.msg_snde(ins)
            elif op == "MSEE":
                if rlo:
                    ctx.msee(ins)
            elif op == "SEE":
                if rlo:
                    ctx.see(ins.arg, dt)


def _const(tok, sym):
    tok = tok.strip()
    try:
        if tok[0] in "Hh" and len(tok) > 1:
            return int(tok[1:], 16)
        if tok.lower().startswith("0x"):
            return int(tok, 16)
        return int(tok) if re.match(r"^-?\d+$", tok) else float(tok)
    except ValueError:
        return Expr(tok, sym.resolve)
