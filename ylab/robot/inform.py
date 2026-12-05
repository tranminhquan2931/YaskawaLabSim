"""Ngôn ngữ INFORM (Yaskawa) cho tủ YRC1000micro ảo: dịch từng dòng và chạy JOB.

Tập lệnh (Bảng 4 - Bài 1, bổ sung các lệnh hay dùng):
  Di chuyển : MOVJ Pxxx VJ=..  MOVL Pxxx V=.. | VR=..  MOVC Pxxx V=..  MOVS Pxxx V=..  SPEED VJ=.. | V=..
              tham số thêm: PL=0..8, ACC=, DEC=, UNTIL <điều kiện>
  Vào / ra  : DOUT OT#(n) ON|OFF|Bxxx   DOUT OG#(n) Bxxx   PULSE OT#(n) [T=s]
              DIN Bxxx IN#(n) | IG#(n)   WAIT <điều kiện> [T=s]
  Cấu trúc  : *NHAN  JUMP *NHAN | JOB:TEN [IF ..]  CALL JOB:TEN [IF ..]  RET [IF ..]  END  NOP
              TIMER T=s  PAUSE [IF ..]  'chú thích  MSG "chuỗi"
              IF <đk> THEN / ELSEIF <đk> THEN / ELSE / ENDIF    WHILE <đk> / ENDWHILE
  Tính toán : ADD SUB MUL DIV SET AND OR XOR NOT INC DEC CLEAR  SETE Pxxx (k) v  GETE Dxxx Pxxx (k)
              SET / ADD / SUB dùng được cho biến P.  Chấp nhận cả dạng "SET B004=1".
Biến: B000-B099 (0..255), I000-I099 (-32768..32767), D000-D099 (32 bit), R000-R099 (thực), P000-P127.
Điều kiện: IN#(n)=ON, OT#(n)=OFF, B001=1, I002>=5, IN#(2)=B002 ... nối bằng AND / OR, có ngoặc.
Có thể dán cả số địa chỉ đầu dòng ("0003 MOVJ P002 VJ=5.00") như trên màn hình bộ lập trình.
"""
import re

N_VAR = 100
N_POS = 128
N_IO = 64
VAR_RANGE = {"B": (0, 255), "I": (-32768, 32767), "D": (-2 ** 31, 2 ** 31 - 1)}
MOVES = ("MOVJ", "MOVL", "MOVC", "MOVS")


class InformError(Exception):
    def __init__(self, job, addr, msg):
        super().__init__(f"JOB {job} dong {addr:04d}: {msg}")
        self.job, self.addr, self.msg = job, addr, msg


class SyntaxErr(ValueError):
    pass


# =================================================================== toán hạng / điều kiện
_TOK = re.compile(r"\s*(#?(?:IN|OT|IG|OG)#?\(\s*\d+\s*\)|[BIDR]\d{3}\b|-?\d+(?:\.\d+)?|ON\b|OFF\b|AND\b|OR\b|"
                  r"<>|<=|>=|=|<|>|\(|\))", re.I)


def operand(t):
    t = re.sub(r"\s+", "", t.upper())
    m = re.fullmatch(r"#?(IN|OT|IG|OG)#?\((\d+)\)", t)
    if m:
        n = int(m.group(2))
        if not 1 <= n <= N_IO:
            raise SyntaxErr(f"{m.group(1)}#({n}) ngoai pham vi 1..{N_IO}")
        return ("io", m.group(1), n)
    m = re.fullmatch(r"([BIDR])(\d{3})", t)
    if m:
        n = int(m.group(2))
        if n >= N_VAR:
            raise SyntaxErr(f"bien {t} ngoai pham vi {m.group(1)}000..{m.group(1)}{N_VAR - 1:03d}")
        return ("var", m.group(1), n)
    if t in ("ON", "OFF"):
        return ("const", 1 if t == "ON" else 0)
    try:
        return ("const", float(t) if "." in t else int(t))
    except ValueError:
        raise SyntaxErr(f"toan hang khong hop le '{t}'")


def parse_cond(s):
    s = s.strip()
    toks, i = [], 0
    while i < len(s):
        m = _TOK.match(s, i)
        if not m:
            raise SyntaxErr(f"dieu kien: khong hieu '{s[i:].strip()}'")
        toks.append(m.group(1).upper())
        i = m.end()
    if not toks:
        raise SyntaxErr("thieu dieu kien")
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def take():
        t = peek()
        if t is None:
            raise SyntaxErr("dieu kien bi cut ngang")
        pos[0] += 1
        return t

    def expr():
        node = term()
        while peek() in ("AND", "OR"):
            op = take()
            node = (op, node, term())
        return node

    def term():
        if peek() == "(":
            take()
            n = expr()
            if take() != ")":
                raise SyntaxErr("thieu ')'")
            return n
        a = operand(take())
        op = take()
        if op not in ("=", "<>", "<", ">", "<=", ">="):
            raise SyntaxErr(f"can phep so sanh (= <> < > <= >=), gap '{op}'")
        return ("cmp", op, a, operand(take()))

    n = expr()
    if peek() is not None:
        raise SyntaxErr(f"thua '{peek()}' trong dieu kien")
    return n


def _split_kw(rest, kw):
    m = re.search(r"\b" + kw + r"\b(.*)$", rest, re.I)
    if m:
        return rest[:m.start()].strip(), parse_cond(m.group(1))
    return rest.strip(), None


def _pvar(t):
    m = re.fullmatch(r"P(\d{3})", t.strip(), re.I)
    if not m:
        raise SyntaxErr(f"can bien vi tri Pxxx, gap '{t}'")
    n = int(m.group(1))
    if n >= N_POS:
        raise SyntaxErr(f"P{n:03d} ngoai pham vi P000..P{N_POS - 1:03d}")
    return n


def _val(t):
    o = operand(t)
    if o[0] == "io":
        raise SyntaxErr(f"khong dung I/O o day: '{t}'")
    return o


_TAG = re.compile(r"\b(VJ|VL|VR|V|PL|ACC|DEC|T)\s*=\s*(-?\d+(?:\.\d+)?|[BIDR]\d{3})", re.I)


def _tags(s):
    tags = {}
    for k, v in _TAG.findall(s):
        k = k.upper()
        tags["V" if k == "VL" else k] = v.upper()
    left = _TAG.sub("", s).strip()
    return tags, left


# =================================================================== dịch 1 dòng
def parse_line(line):
    s = line.strip()
    s = re.sub(r"^\d{4}\s+", "", s)                 # bỏ số địa chỉ đầu dòng nếu có
    if not s:
        return ("NOP", {"blank": True})
    if s.startswith(("'", "‘", "’")):
        return ("COMMENT", {"text": s[1:]})
    if s.startswith("*"):
        name = s[1:].strip().upper()
        if not re.fullmatch(r"[A-Z0-9_\-]{1,8}", name):
            raise SyntaxErr("ten nhan: toi da 8 ky tu chu / so / _ -")
        return ("LABEL", {"name": name})
    m = re.match(r"([A-Za-z]+)\b(.*)$", s)
    if not m:
        raise SyntaxErr("khong nhan ra lenh")
    op, rest = m.group(1).upper(), m.group(2).strip()

    if op in ("NOP", "END", "ELSE", "ENDIF", "ENDWHILE"):
        if rest:
            raise SyntaxErr(f"{op} khong co tham so")
        return (op, {})
    if op in MOVES:
        body, until = _split_kw(rest, "UNTIL")
        parts = body.split(None, 1)
        if not parts:
            raise SyntaxErr(f"{op} thieu bien vi tri, vd: {op} P001 " + ("VJ=10.00" if op == "MOVJ" else "V=50.0"))
        p = _pvar(parts[0])
        tags, left = _tags(parts[1] if len(parts) > 1 else "")
        if left:
            raise SyntaxErr(f"tham so khong hieu '{left}'")
        if op == "MOVJ" and ("V" in tags or "VR" in tags):
            raise SyntaxErr("MOVJ dung VJ= (% toc do khop)")
        if op != "MOVJ" and "VJ" in tags:
            raise SyntaxErr(f"{op} dung V= (mm/s) hoac VR= (do/s)")
        for k, lo, hi in (("VJ", 0.01, 100.0), ("V", 0.1, 1500.0), ("VR", 0.1, 720.0)):
            if k in tags and not tags[k][0].isalpha() and not lo <= float(tags[k]) <= hi:
                raise SyntaxErr(f"{k} phai trong {lo}..{hi}")
        if "PL" in tags and not (tags["PL"].isdigit() and 0 <= int(tags["PL"]) <= 8):
            raise SyntaxErr("PL phai la so nguyen 0..8")
        return (op, {"p": p, "tags": tags, "until": until})
    if op == "SPEED":
        tags, left = _tags(rest)
        if left or not any(k in tags for k in ("VJ", "V", "VR")):
            raise SyntaxErr("cu phap: SPEED VJ=.. hoac V=..")
        return (op, {"tags": tags})
    if op == "DOUT":
        m2 = re.fullmatch(r"#?(OT|OG)#?\(\s*(\d+)\s*\)\s+(ON|OFF|B\d{3}|\d+)", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: DOUT OT#(n) ON|OFF|Bxxx  hoac  DOUT OG#(n) Bxxx")
        return (op, {"io": operand(f"{m2.group(1)}#({m2.group(2)})"), "v": _val(m2.group(3))})
    if op == "PULSE":
        m2 = re.fullmatch(r"#?OT#?\(\s*(\d+)\s*\)(?:\s+T\s*=\s*(\d+(?:\.\d+)?))?", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: PULSE OT#(n) [T=0.30]")
        return (op, {"io": operand(f"OT#({m2.group(1)})"), "t": float(m2.group(2) or 0.3)})
    if op == "DIN":
        m2 = re.fullmatch(r"(B\d{3})\s+#?(IN|IG)#?\(\s*(\d+)\s*\)", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: DIN Bxxx IN#(n)  hoac  DIN Bxxx IG#(n)")
        return (op, {"dst": _val(m2.group(1)), "io": operand(f"{m2.group(2)}#({m2.group(3)})")})
    if op == "WAIT":
        m2 = re.fullmatch(r"(.*?)(?:\s+T\s*=\s*(\d+(?:\.\d+)?))?$", rest, re.I)
        return (op, {"cond": parse_cond(m2.group(1)), "t": float(m2.group(2)) if m2.group(2) else None})
    if op == "TIMER":
        m2 = re.fullmatch(r"T\s*=\s*(\d+(?:\.\d+)?)", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: TIMER T=1.000")
        return (op, {"t": float(m2.group(1))})
    if op in ("JUMP", "CALL"):
        body, cond = _split_kw(rest, "IF")
        m2 = re.fullmatch(r"JOB\s*:\s*([A-Za-z0-9_\-]+)", body, re.I)
        if m2:
            return (op, {"job": m2.group(1).upper(), "cond": cond})
        m2 = re.fullmatch(r"\*\s*([A-Za-z0-9_\-]+)", body)
        if op == "JUMP" and m2:
            return (op, {"label": m2.group(1).upper(), "cond": cond})
        raise SyntaxErr(f"cu phap: {op} JOB:TEN" + (" | JUMP *NHAN" if op == "JUMP" else "") + " [IF dieu kien]")
    if op in ("RET", "PAUSE"):
        body, cond = _split_kw(rest, "IF")
        if body:
            raise SyntaxErr(f"cu phap: {op} [IF dieu kien]")
        return (op, {"cond": cond})
    if op in ("IF", "ELSEIF"):
        m2 = re.fullmatch(r"(.*)\bTHEN", rest, re.I)
        if not m2:
            raise SyntaxErr(f"cu phap: {op} (dieu kien) THEN")
        return (op, {"cond": parse_cond(m2.group(1))})
    if op == "WHILE":
        return (op, {"cond": parse_cond(rest)})
    if op == "MSG":
        m2 = re.fullmatch(r'"(.*)"', rest)
        if not m2:
            raise SyntaxErr('cu phap: MSG "noi dung"')
        return (op, {"text": m2.group(1)})
    if op in ("ADD", "SUB", "MUL", "DIV", "SET", "AND", "OR", "XOR", "NOT"):
        a = [x for x in re.split(r"[\s=]+", rest) if x]
        if len(a) != 2:
            raise SyntaxErr(f"cu phap: {op} bien1 bien2|hang_so")
        if re.fullmatch(r"P\d{3}", a[0], re.I):
            if op not in ("SET", "ADD", "SUB"):
                raise SyntaxErr(f"{op} khong dung cho bien vi tri")
            return (op + "P", {"dst": _pvar(a[0]), "src": _pvar(a[1])})
        dst = _val(a[0])
        if dst[0] != "var":
            raise SyntaxErr(f"{op}: toan hang dau phai la bien")
        if op in ("AND", "OR", "XOR", "NOT") and dst[1] != "B":
            raise SyntaxErr(f"{op} chi dung cho bien B")
        return (op, {"dst": dst, "src": _val(a[1])})
    if op in ("INC", "DEC"):
        dst = _val(rest)
        if dst[0] != "var" or dst[1] == "R":
            raise SyntaxErr(f"cu phap: {op} Bxxx|Ixxx|Dxxx")
        return (op, {"dst": dst})
    if op == "CLEAR":
        m2 = re.fullmatch(r"([BIDR]\d{3})\s+(\d+|ALL)", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: CLEAR Bxxx so_luong|ALL")
        return (op, {"dst": _val(m2.group(1)), "n": m2.group(2).upper()})
    if op == "SETE":
        m2 = re.fullmatch(r"(P\d{3})\s*\(\s*([1-6])\s*\)\s+(\S+)", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: SETE Pxxx (k) gia_tri   (k = 1..6: X Y Z Rx Ry Rz)")
        return (op, {"p": _pvar(m2.group(1)), "k": int(m2.group(2)), "src": _val(m2.group(3))})
    if op == "GETE":
        m2 = re.fullmatch(r"([DR]\d{3})\s+(P\d{3})\s*\(\s*([1-6])\s*\)", rest, re.I)
        if not m2:
            raise SyntaxErr("cu phap: GETE Dxxx|Rxxx Pxxx (k)")
        return (op, {"dst": _val(m2.group(1)), "p": _pvar(m2.group(2)), "k": int(m2.group(3))})
    raise SyntaxErr(f"lenh '{op}' khong co (xem INFORM LIST)")


# =================================================================== JOB / chương trình
class Job:
    def __init__(self, name, text):
        self.name = name.upper()
        self.lines = text.splitlines() or [""]
        self.ins, self.errors, self.labels, self.jmp = [], [], {}, {}
        for a, ln in enumerate(self.lines):
            try:
                ins = parse_line(ln)
            except SyntaxErr as e:
                self.errors.append((a, str(e)))
                ins = ("ERR", {"msg": str(e)})
            if ins[0] == "LABEL":
                if ins[1]["name"] in self.labels:
                    self.errors.append((a, f"nhan *{ins[1]['name']} bi trung"))
                self.labels[ins[1]["name"]] = a
            self.ins.append(ins)
        self._blocks()
        for a, (op, arg) in enumerate(self.ins):
            if op == "JUMP" and "label" in arg and arg["label"] not in self.labels:
                self.errors.append((a, f"khong co nhan *{arg['label']}"))
        if not any(op == "END" for op, _ in self.ins):
            self.errors.append((len(self.ins) - 1, "JOB phai ket thuc bang END"))

    def _blocks(self):
        st = []
        for a, (op, _) in enumerate(self.ins):
            if op == "IF":
                st.append(["IF", a, a, []])
            elif op in ("ELSEIF", "ELSE"):
                if not st or st[-1][0] != "IF":
                    self.errors.append((a, f"{op} khong co IF"))
                    continue
                self.jmp[st[-1][2]] = a          # nhánh trước sai -> tới đây
                st[-1][3].append(a)
                st[-1][2] = a
            elif op == "ENDIF":
                if not st or st[-1][0] != "IF":
                    self.errors.append((a, "ENDIF khong co IF"))
                    continue
                _, _, last, mids = st.pop()
                self.jmp[last] = a
                for m in mids:
                    self.jmp[("end", m)] = a      # nhánh trước chạy xong -> ra sau ENDIF
            elif op == "WHILE":
                st.append(["WHILE", a])
            elif op == "ENDWHILE":
                if not st or st[-1][0] != "WHILE":
                    self.errors.append((a, "ENDWHILE khong co WHILE"))
                    continue
                w = st.pop()[1]
                self.jmp[w] = a + 1
                self.jmp[a] = w
        for b in st:
            self.errors.append((b[1], f"{b[0]} thieu {'ENDIF' if b[0] == 'IF' else 'ENDWHILE'}"))


class Program:
    def __init__(self, jobs):
        self.jobs = {n.upper(): Job(n, t) for n, t in jobs.items()}
        self.errors = [(j.name, a, m) for j in self.jobs.values() for a, m in j.errors]
        for j in self.jobs.values():
            for a, (op, arg) in enumerate(j.ins):
                if op in ("JUMP", "CALL") and "job" in arg and arg["job"] not in self.jobs:
                    self.errors.append((j.name, a, f"khong co JOB {arg['job']}"))

    @property
    def ok(self):
        return not self.errors


# =================================================================== chạy
def num(port, o):
    if o[0] == "const":
        return o[1]
    if o[0] == "var":
        return port.var_get(o[1], o[2])
    return port.io_get(o[1], o[2])


def cond_true(port, c):
    if c is None:
        return True
    if c[0] == "AND":
        return cond_true(port, c[1]) and cond_true(port, c[2])
    if c[0] == "OR":
        return cond_true(port, c[1]) or cond_true(port, c[2])
    _, op, a, b = c
    x, y = num(port, a), num(port, b)
    return {"=": x == y, "<>": x != y, "<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op]


class Executor:
    """máy chạy JOB. Gọi step(port) mỗi chu kỳ; trả 'run' (đang chờ / còn chạy), 'pause', 'end'.

    port cần: io_get(kind, n) io_set(kind, n, v) pulse(n, t) var_get(t, i) var_set(t, i, v)
              pvar_get(n) pvar_set(n, v) start_move(op, p, tags, arc=None) -> token
              move_state(token) -> 'run'|'done'|'interrupted'  stop_motion()  now()  log(msg)
              speed_default (dict)
    """
    MAX_PER_TICK = 200

    def __init__(self, prog, job, addr=0):
        self.prog = prog
        self.job = prog.jobs[job.upper()]
        self.pc = addr
        self.stack = []
        self.wait = None              # trạng thái chờ của lệnh hiện tại
        self.circ_prev = False
        self.timeout = False

    @property
    def where(self):
        return self.job.name, self.pc

    def _err(self, msg):
        return InformError(self.job.name, self.pc, msg)

    def step(self, port):
        n = 0
        while True:
            if self.pc >= len(self.job.ins):
                raise self._err("chay qua dong cuoi ma khong gap END")
            n += 1
            if n > self.MAX_PER_TICK:
                return "run"
            op, a = self.job.ins[self.pc]
            try:
                r = self._exec(port, op, a)
            except InformError:
                raise
            except Exception as e:                       # noqa: BLE001
                raise self._err(str(e))
            if r is not None:
                return r

    # trả None = đã xong lệnh, sang lệnh kế; 'run' = đang chờ; 'pause' / 'end'
    def _exec(self, port, op, a):
        nxt = self.pc + 1
        if op in ("NOP", "COMMENT", "LABEL"):
            pass
        elif op == "ERR":
            raise self._err(a["msg"])
        elif op == "END":
            if not self.stack:
                self.pc = 0
                return "end"
            self.job, nxt = self.stack.pop()
        elif op in MOVES:
            if self.wait is None:
                arc = None
                skip = 0
                if op == "MOVC" and self.circ_prev:
                    k = self.pc + 1
                    if k < len(self.job.ins) and self.job.ins[k][0] == "MOVC":
                        arc = self.job.ins[k][1]["p"]
                        skip = 1
                self.wait = {"token": port.start_move(op, a["p"], a["tags"], arc), "op": op, "arc": arc, "skip": skip}
            w = self.wait
            st = port.move_state(w["token"])
            if st == "run":
                if a["until"] is not None and cond_true(port, a["until"]):
                    port.stop_motion()
                else:
                    return "run"
            elif st == "interrupted":           # mất servo giữa chừng -> chạy lại tới đúng đích
                w["token"] = port.start_move(w["op"], a["p"], a["tags"], w["arc"])
                return "run"
            nxt = self.pc + 1 + w["skip"]
            self.circ_prev = op == "MOVC" and w["arc"] is None
            self.wait = None
            self.pc = nxt
            return None
        elif op == "SPEED":
            port.speed_default.update(a["tags"])
        elif op == "DOUT":
            port.io_set(a["io"][1], a["io"][2], int(num(port, a["v"])))
        elif op == "PULSE":
            port.pulse(a["io"][2], a["t"])
        elif op == "DIN":
            port.var_set("B", a["dst"][2], port.io_get(a["io"][1], a["io"][2]))
        elif op == "WAIT":
            if self.wait is None:
                self.wait = {"t0": port.now()}
            if not cond_true(port, a["cond"]):
                if a["t"] is None or port.now() - self.wait["t0"] < a["t"] - 1e-9:
                    return "run"
                self.timeout = True
            else:
                self.timeout = False
            self.wait = None
        elif op == "TIMER":
            if self.wait is None:
                self.wait = {"t0": port.now()}
            if port.now() - self.wait["t0"] < a["t"] - 1e-9:
                return "run"
            self.wait = None
        elif op == "JUMP":
            if cond_true(port, a["cond"]):
                if "job" in a:
                    self.job, nxt = self.prog.jobs[a["job"]], 0
                else:
                    nxt = self.job.labels[a["label"]]
        elif op == "CALL":
            if cond_true(port, a["cond"]):
                if len(self.stack) >= 16:
                    raise self._err("CALL long nhau qua 16 muc")
                self.stack.append((self.job, self.pc + 1))
                self.job, nxt = self.prog.jobs[a["job"]], 0
        elif op == "RET":
            if cond_true(port, a["cond"]):
                if not self.stack:
                    self.pc = 0
                    return "end"
                self.job, nxt = self.stack.pop()
        elif op == "PAUSE":
            if cond_true(port, a["cond"]):
                self.pc = nxt
                return "pause"
        elif op == "MSG":
            port.log(f"[MSG] {a['text']}")
        elif op in ("IF", "ELSEIF"):
            if op == "ELSEIF":
                nxt = self.job.jmp[("end", self.pc)] + 1
            elif not cond_true(port, a["cond"]):
                k = self.job.jmp[self.pc]
                while True:
                    kop, karg = self.job.ins[k]
                    if kop == "ELSEIF" and not cond_true(port, karg["cond"]):
                        k = self.job.jmp[k]
                        continue
                    nxt = k + 1
                    break
        elif op == "ELSE":
            nxt = self.job.jmp[("end", self.pc)] + 1
        elif op == "ENDIF":
            pass
        elif op == "WHILE":
            if not cond_true(port, a["cond"]):
                nxt = self.job.jmp[self.pc]
        elif op == "ENDWHILE":
            nxt = self.job.jmp[self.pc]
        elif op in ("SETP", "ADDP", "SUBP"):
            src = port.pvar_get(a["src"])
            if src is None:
                raise self._err(f"P{a['src']:03d} chua duoc day")
            if op == "SETP":
                port.pvar_set(a["dst"], list(src))
            else:
                dst = port.pvar_get(a["dst"])
                if dst is None:
                    raise self._err(f"P{a['dst']:03d} chua duoc day")
                k = 1 if op == "ADDP" else -1
                port.pvar_set(a["dst"], [d + k * s for d, s in zip(dst, src)])
        elif op == "SETE":
            v = list(port.pvar_get(a["p"]) or [0.0] * 6)
            v[a["k"] - 1] = float(num(port, a["src"]))
            port.pvar_set(a["p"], v)
        elif op == "GETE":
            v = port.pvar_get(a["p"])
            if v is None:
                raise self._err(f"P{a['p']:03d} chua duoc day")
            port.var_set(a["dst"][1], a["dst"][2], v[a["k"] - 1])
        elif op == "CLEAR":
            t, i0 = a["dst"][1], a["dst"][2]
            n = N_VAR - i0 if a["n"] == "ALL" else int(a["n"])
            for i in range(i0, min(N_VAR, i0 + n)):
                port.var_set(t, i, 0)
        elif op in ("ADD", "SUB", "MUL", "DIV", "SET", "AND", "OR", "XOR", "NOT", "INC", "DEC"):
            self._arith(port, op, a)
        else:
            raise self._err(f"lenh {op} chua ho tro")
        self.pc = nxt
        return None

    def _arith(self, port, op, a):
        t, i = a["dst"][1], a["dst"][2]
        x = port.var_get(t, i)
        y = 1 if op in ("INC", "DEC") else num(port, a["src"])
        if op in ("ADD", "INC"):
            r = x + y
        elif op in ("SUB", "DEC"):
            r = x - y
        elif op == "MUL":
            r = x * y
        elif op == "DIV":
            if y == 0:
                raise self._err("chia cho 0")
            r = x / y if t == "R" else int(x / y)
        elif op == "SET":
            r = y
        elif op == "AND":
            r = int(x) & int(y)
        elif op == "OR":
            r = int(x) | int(y)
        elif op == "XOR":
            r = int(x) ^ int(y)
        else:
            r = (~int(y)) & 0xFF
        if t in VAR_RANGE:
            r = int(r)
            lo, hi = VAR_RANGE[t]
            if not lo <= r <= hi:
                raise self._err(f"{t}{i:03d} = {r} vuot pham vi {lo}..{hi}")
        port.var_set(t, i, r)


INFORM_LIST = {
    "DI CHUYEN": ["MOVJ P000 VJ=10.00", "MOVL P000 V=50.0", "MOVL P000 V=20.0 PL=0", "MOVC P000 V=30.0",
                  "MOVS P000 V=50.0", "MOVL P000 V=10.0 UNTIL IN#(1)=ON", "SPEED VJ=20.00"],
    "VAO / RA": ["DOUT OT#(1) ON", "DOUT OT#(1) OFF", "PULSE OT#(5) T=1.000", "DIN B016 IN#(6)",
                 "WAIT IN#(1)=ON", "WAIT IN#(2)=ON T=10.000", "WAIT IN#(2)=B002"],
    "CAU TRUC": ["*LB1", "JUMP *LB1", "JUMP *LB1 IF IN#(5)=ON", "JUMP JOB:TEST1 IF IN#(4)=OFF", "CALL JOB:TEST1",
                 "CALL JOB:TEST1 IF IN#(5)=ON", "RET", "RET IF IN#(12)=OFF", "TIMER T=2.000", "PAUSE IF IN#(12)=OFF",
                 "IF (B001=1) THEN", "ELSEIF (B001=2) THEN", "ELSE", "ENDIF", "WHILE (B000<3)", "ENDWHILE",
                 "'chu thich", 'MSG "noi dung"', "NOP", "END"],
    "TINH TOAN": ["SET B004 1", "ADD I001 I002", "SUB D011 D012", "MUL I000 2", "DIV I000 2", "INC B000",
                  "DEC B000", "AND B000 B010", "OR B000 B010", "SET P004 P005", "ADD P010 P011",
                  "SETE P010 (3) D000", "GETE D000 P001 (3)", "CLEAR B000 10"],
}
