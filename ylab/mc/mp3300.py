"""Machine controller MP3300 ảo (CPU301 + 218IFD + LIO-04 + SVC 3 trục A1 B1 C1).

Chu kỳ: Station gọi scan(dt, di) mỗi 20 ms. Bên trong chạy các bản vẽ High-speed mỗi h_ms, Low-speed mỗi l_ms,
bản vẽ Start một lần khi chuyển sang RUN. Đầu vào DI_00..31 ghi vào IW(lio_in), IW(lio_in+1);
đầu ra lấy từ OW(lio_out), OW(lio_out+1).
"""
import copy
import struct

from .regs import Registers, Addr, AddrError
from .symbols import Symbols, SymbolError, STRUCTS
from .ladder import Drawing, prepass_names
from .expr import ExprError
from .motion import MotionEngine, DEFAULT_AXES

KINDS = {"H": "High-speed", "L": "Low-speed", "A": "Start", "F": "Function"}

DEFAULT_CFG = {
    "lio_in": 0x0C40, "lio_out": 0x0C44,
    "ip": "192.168.1.1", "mask": "255.255.255.0",
    "conns": [],                  # [{cno, local_port, node_ip, node_port, type, code, proto}]
    "h_ms": 10, "l_ms": 40,
    "axes": DEFAULT_AXES,
}
MECH0 = {"A1": 37.0, "B1": -30.0, "C1": -20.0}      # vị trí cơ khí lúc bật máy (trục chưa về zero)
ROBOT_IP = "192.168.1.11"
ROBOT_PORT = 10040

# mã kết quả MSG-SNDE (ghi vào PARAM.RESULT) - đặt cho mô phỏng, kèm mô tả
RES_OK, RES_DEV, RES_PRO, RES_CIR, RES_CH, RES_CONN, RES_TYPE, RES_SIZE, RES_TIMEOUT, RES_ROBOT = \
    0, 0x81, 0x82, 0x83, 0x84, 0x85, 0x86, 0x87, 0x88, 0x89
RES_TEXT = {RES_DEV: "Dev-Type phai la 16 (218IFD)", RES_PRO: "Pro-Type phai la 2 (khong giao thuc)",
            RES_CIR: "Cir-No phai la 1 (218IFD circuit 1)", RES_CH: "Ch-No phai trong 1..10",
            RES_CONN: "ST_NO khong co trong bang ket noi 218IFD (Module Configuration)",
            RES_TYPE: "ket noi phai la UDP, code BIN; SENDER_DATA_TYPE = 0 (thanh ghi M)",
            RES_SIZE: "DATA_SIZE sai (1..1024 word) hoac dia chi vuot vung M",
            RES_TIMEOUT: "khong co tra loi (sai IP / cong cua robot)",
            RES_ROBOT: "robot tra loi loi (xem STATUS; vd. chua o che do REMOTE)"}


class MP3300:
    def __init__(self, log=print, mech0=None):
        self.log = log
        self.cfg = copy.deepcopy(DEFAULT_CFG)
        self.regs = Registers()
        self.programs = []                    # [{"name": "H01", "kind": "H", "src": "...", "enabled": True}]
        self.motions = []                     # [{"name": "MPM001", "src": "..."}]
        self.vars_text = ""
        self.sym = Symbols(self.cfg)
        self.drawings = {}
        self.errors = []
        self.compiled = False
        self.running = False
        self.timers, self.counters = {}, {}
        self.t = 0.0
        self._acc_h = self._acc_l = 0.0
        self._first_h = self._first_l = False
        self._msg = {}
        self.send = None                      # hàm(ip, port, bytes) -> bytes | None, do trạm gắn vào
        self.msg_log = []                     # [(t, "->"/"<-", bytes)]
        self.motion = MotionEngine(self, mech0 or MECH0)
        self._warned = set()

    # ================================================================ chương trình
    def set_program(self, name, kind, src):
        for p in self.programs:
            if p["name"] == name:
                p["kind"], p["src"] = kind, src
                break
        else:
            self.programs.append({"name": name, "kind": kind, "src": src})
        self.compiled = False

    def remove_program(self, name):
        self.programs = [p for p in self.programs if p["name"] != name]
        self.motions = [p for p in self.motions if p["name"] != name]
        self.compiled = False

    def set_motion(self, name, src):
        name = name.upper()
        for p in self.motions:
            if p["name"] == name:
                p["src"] = src
                break
        else:
            self.motions.append({"name": name, "src": src})
            self.motions.sort(key=lambda p: p["name"])
        self.compiled = False

    def compile(self):
        """F4: dịch bảng biến và mọi bản vẽ. Trả về danh sách lỗi."""
        self.sym = Symbols(self.cfg)
        errs = list(self.sym.load(self.vars_text))
        for p in self.programs:
            for nm, typ in prepass_names(p["src"]):
                try:
                    self.sym.ensure(nm, typ)
                except SymbolError as e:
                    errs.append(f"{p['name']}: {e}")
        self.drawings = {}
        for p in self.programs:
            d = Drawing(p["name"], p["src"], self.sym)
            errs += d.errors
            self.drawings[p["name"]] = d
        errs += self.motion.compile(self.motions, self.sym)
        for d in self.drawings.values():
            for ins in d.ins:
                if ins.op == "MSEE" and ins.arg[0] not in self.motion.progs:
                    errs.append(f"{d.name} dong {ins.line}: MSEE goi {ins.arg[0]} nhung chua co chuong trinh Motion nay "
                                f"(tao bang nut Moi… -> M – Motion, hoac nap mau Motion {ins.arg[0]} o tab Nhiem vu truoc)")
        self.errors = errs
        self.compiled = not errs
        return errs

    # ================================================================ RUN / STOP
    def run(self):
        errs = self.compile() if not self.compiled else []
        if errs:
            self.log(f"[MP3300] loi bien dich ({len(errs)}), khong RUN duoc")
            return False
        self.running = True
        self.motion.test_run = False
        self.motion.runners, self.motion.prev_ctl = {}, {}
        self.timers, self.counters, self._msg = {}, {}, {}
        self.regs.clear(("G", "O", "D", "X"))
        self._first_h = self._first_l = True
        self._acc_h = self._acc_l = 0.0
        for p in self.programs:
            if p["kind"] == "A" and p.get("enabled", True):
                self.drawings[p["name"]].scan(self, 0.0)
        self.log("[MP3300] RUN")
        return True

    def stop(self):
        if self.running:
            self.log("[MP3300] STOP - tat ca dau ra ve 0")
        self.running = False
        self.regs.clear(("O",))

    # ================================================================ chu kỳ
    def _write_inputs(self, di):
        base = self.cfg["lio_in"]
        m = self.regs.mem["I"]
        m[base] = sum((1 << i) for i in range(16) if di[i])
        m[base + 1] = sum((1 << i) for i in range(16) if di[16 + i])

    def outputs(self):
        if not self.running:
            return [0] * 32
        base = self.cfg["lio_out"]
        m = self.regs.mem["O"]
        w0, w1 = int(m[base]), int(m[base + 1])
        return [(w0 >> i) & 1 for i in range(16)] + [(w1 >> i) & 1 for i in range(16)]

    def _system(self):
        S = self.regs.mem["S"]
        s0 = (1 << 4)                                 # SB000004 luôn ON
        if self._first_h:
            s0 |= (1 << 1)
        if self._first_l:
            s0 |= (1 << 3)
        S[0] = s0
        t = self.t
        S[3] = (int(t / 0.25) % 2) | ((int(t / 0.5) % 2) << 1) | ((int(t / 1.0) % 2) << 2)   # SB000030..32
        S[40] = 0                                     # SB000402 / 403: không có lỗi CPU mô phỏng

    def scan(self, dt, di):
        self.t += dt
        self._write_inputs(di)
        if not self.running:
            self.motion.tick(dt)
            return [0] * 32
        h, l_ = self.cfg["h_ms"] / 1000.0, self.cfg["l_ms"] / 1000.0
        self._acc_h += dt
        self._acc_l += dt
        while self._acc_h >= h - 1e-9:
            self._acc_h -= h
            self._system()
            for p in self.programs:
                if p["kind"] == "H" and p.get("enabled", True):
                    self.drawings[p["name"]].scan(self, h)
            self._first_h = False
            self.motion.tick(h)
        while self._acc_l >= l_ - 1e-9:
            self._acc_l -= l_
            self._system()
            for p in self.programs:
                if p["kind"] == "L" and p.get("enabled", True):
                    self.drawings[p["name"]].scan(self, l_)
            self._first_l = False
        return self.outputs()

    def see(self, name, dt):
        d = self.drawings.get(name)
        if d is None:
            if name not in self._warned:
                self._warned.add(name)
                self.log(f"[MP3300] SEE {name}: khong co ban ve Function nay")
            return
        d.scan(self, dt)

    def msee(self, ins):
        self.motion.msee(ins)

    # ================================================================ MSG-SNDE
    def _conn(self, cno):
        for c in self.cfg["conns"]:
            if int(c.get("cno", 0)) == cno:
                return c
        return None

    def msg_snde(self, ins):
        fb_name, par_name, pbase, dev, pro, cir, ch = ins.arg
        r = self.regs
        fb = ins.a
        f = {k: Addr(fb.area, "B", fb.word + off, bit) for k, (_, off, bit) in STRUCTS["MSG_SNDE"].items()}
        p = {k: Addr(pbase.area, t, pbase.word + off) for k, (t, off, _) in STRUCTS["MSG_PARAM"].items()}
        st = self._msg.setdefault(fb_name, {"phase": "idle", "n": 0, "pkt": b"", "conn": None, "res": 0})
        if st["phase"] == "done":                        # Complete / Error chỉ ON một lần quét
            r.set(f["Complete"], 0)
            r.set(f["Error"], 0)
            st["phase"] = "idle"
        if r.get(f["Abort"]):
            if st["phase"] == "busy":
                self.log(f"[MP3300] {fb_name}: Abort")
            st["phase"] = "idle"
            r.set(f["Busy"], 0)
            return
        if st["phase"] == "idle":
            if not r.get(f["Execute"]):
                return
            res, pkt, conn = self._msg_prepare(r, p, dev, pro, cir, ch)
            if res:
                self._msg_finish(fb_name, st, f, p, res, 0)
                return
            st.update(phase="busy", n=2, pkt=pkt, conn=conn)
            r.set(f["Busy"], 1)
            return
        if st["phase"] == "busy":
            st["n"] -= 1
            if st["n"] > 0:
                return
            c = st["conn"]
            self.msg_log.append((self.t, "->", st["pkt"]))
            resp = self.send(c["node_ip"], int(c["node_port"]), st["pkt"]) if self.send else None
            if resp is None:
                self._msg_finish(fb_name, st, f, p, RES_TIMEOUT, 0)
                return
            self.msg_log.append((self.t, "<-", resp))
            self.msg_log = self.msg_log[-200:]
            status = resp[25] if len(resp) > 25 else 0xFF
            added = struct.unpack_from("<H", resp, 28)[0] if len(resp) >= 30 else 0
            self._msg_finish(fb_name, st, f, p, RES_OK if status == 0 else RES_ROBOT, status | (added << 8 if status else 0))

    def _msg_prepare(self, r, p, dev, pro, cir, ch):
        if dev != 16:
            return RES_DEV, b"", None
        if pro != 2:
            return RES_PRO, b"", None
        if cir != 1:
            return RES_CIR, b"", None
        if not 1 <= ch <= 10:
            return RES_CH, b"", None
        conn = self._conn(r.get(p["ST_NO"]))
        if conn is None:
            return RES_CONN, b"", None
        if str(conn.get("type", "")).upper() != "UDP" or str(conn.get("code", "")).upper() != "BIN" \
                or r.get(p["SENDER_DATA_TYPE"]) != 0:
            return RES_TYPE, b"", conn
        adr = (r.get(p["SENDER_DATA_ADR_HIGH"]) & 0xFFFF) * 65536 + (r.get(p["SENDER_DATA_ADR_LOW"]) & 0xFFFF)
        n = r.get(p["DATA_SIZE"])
        if not 1 <= n <= 1024 or adr + n > len(r.mem["M"]):
            return RES_SIZE, b"", conn
        pkt = r.words("M", adr, n).astype("<u2").tobytes()
        return RES_OK, pkt, conn

    def _msg_finish(self, name, st, f, p, res, status):
        r = self.regs
        r.set(f["Busy"], 0)
        r.set(f["Complete" if res == RES_OK else "Error"], 1)
        r.set(p["RESULT"], res)
        r.set(p["STATUS"], status & 0x7FFF)
        st["phase"] = "done"
        if res != RES_OK:
            self.log(f"[MP3300] {name}: LOI {res:#04x} - {RES_TEXT.get(res, '')}"
                     + (f" (status robot {status & 0xFF:#04x}, added {status >> 8:#06x})" if res == RES_ROBOT else ""))

    # ================================================================ lưu
    def to_dict(self):
        return {"cfg": self.cfg, "programs": self.programs, "motions": self.motions, "vars": self.vars_text,
                "regs": self.regs.to_dict()}

    def from_dict(self, d):
        self.stop()
        cfg = copy.deepcopy(DEFAULT_CFG)
        src = d.get("cfg", {})
        for k, v in src.items():
            if k == "axes":
                for n, pv in v.items():
                    if n in cfg["axes"]:
                        cfg["axes"][n].update(pv)
            else:
                cfg[k] = v
        self.cfg.clear()
        self.cfg.update(cfg)
        self.programs = [dict(p) for p in d.get("programs", [])]
        self.motions = [dict(p) for p in d.get("motions", [])]
        self.vars_text = d.get("vars", "")
        self.regs.from_dict(d.get("regs", {}))
        self.compiled = False


def apply_set(mc, body):
    """nạp trọn bộ mẫu: {"ladder": {ten: src}, "motions": {ten: src}, "axes": {truc: {tham_so: gia_tri}}, "vars": str}."""
    for n, src in body.get("ladder", {}).items():
        mc.set_program(n, n[0] if n[0] in "HLA" else "F", src)
    for n, src in body.get("motions", {}).items():
        mc.set_motion(n, src)
    for n, pv in body.get("axes", {}).items():
        mc.cfg["axes"][n].update(pv)
    if body.get("vars"):
        mc.vars_text = body["vars"]
    mc.compiled = False


def struct_doc():
    lines = []
    for nm, fields in STRUCTS.items():
        lines.append(nm + ": " + ", ".join(f"{k} ({t}{'' if b is None else ' bit'} +{o})" for k, (t, o, b) in fields.items()))
    return "\n".join(lines)


__all__ = ["MP3300", "KINDS", "ROBOT_IP", "ROBOT_PORT", "AddrError", "ExprError", "struct_doc"]
