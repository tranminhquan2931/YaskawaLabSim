"""High-Speed Ethernet Server của tủ YRC1000micro ảo (UDP, cổng 10040) - Bài 2 và Bài 4.

Gói tin (little-endian), theo "YRC1000micro Instructions for Ethernet Function":
  Header 32 byte: "YERC" | header size 0x0020 (2) | data size (2) | reserve1 = 3 (1) | processing division = 1 (1)
                  | ACK: 0 yêu cầu / 1 trả lời (1) | request ID (1) | block no (4) | reserve2 "99999999" (8)
  Yêu cầu  (byte 24..31): command no (2) | instance (2) | attribute (1) | service (1) | padding (2)
  Trả lời  (byte 24..31): service + 0x80 (1) | status (1) | added status size (1) | padding (1)
                          | added status (2) | padding (2)
Lệnh: 0x70 alarm, 0x72 trạng thái, 0x73 JOB đang chạy, 0x75 vị trí, 0x78 I/O, 0x7A..0x7D biến B I D R,
      0x7F biến P, 0x82 reset alarm, 0x83 HOLD / servo, 0x84 chu trình, 0x85 chuỗi, 0x86 START, 0x87 chọn JOB,
      0x8A di chuyển Descartes, 0x8B di chuyển theo xung.
"""
import queue
import socket
import time
import struct
import threading

import numpy as np

from ..core import kinematics as K
from ..core.mathx import pose_to_T, T_to_pose, axis_angle_R
from ..core.motion import plan_joint, plan_linear

PORT = 10040
ST_OK, ST_NOCMD, ST_ELEM, ST_SIZE, ST_INST, ST_ERR = 0x00, 0x08, 0x09, 0x14, 0x28, 0x1F
A_RUNNING, A_HOLD, A_ALARM, A_SERVO_OFF, A_REMOTE, A_NOJOB, A_RANGE, A_DATA = \
    0x2010, 0x2020, 0x2060, 0x2070, 0x2100, 0x4040, 0xA001, 0xB008


def header(data_len, ack, req_id, block=0):
    return b"YERC" + struct.pack("<HHBBBBI", 0x20, data_len, 3, 1, ack, req_id, block) + b"99999999"


def request(cmd, inst, attr, service, data=b"", req_id=0):
    return header(len(data), 0, req_id) + struct.pack("<HHBBH", cmd, inst, attr, service, 0) + data


def parse(p):
    if len(p) < 32 or p[:4] != b"YERC":
        raise ValueError("khong phai goi YERC")
    _, dsize, _, _, ack, rid, blk = struct.unpack_from("<HHBBBBI", p, 4)
    cmd, inst, attr, serv, _ = struct.unpack_from("<HHBBH", p, 24)
    return {"dsize": dsize, "ack": ack, "rid": rid, "cmd": cmd, "inst": inst, "attr": attr, "serv": serv,
            "data": p[32:32 + dsize], "short": len(p) - 32 < dsize}


def response(req, status=ST_OK, added=0, data=b""):
    return (header(len(data), 1, req["rid"], 0x80000000) +
            struct.pack("<BBBBHH", (req["serv"] + 0x80) & 0xFF, status, 2 if added else 0, 0, added, 0) + data)


def parse_response(p):
    _, dsize, _, _, ack, rid, blk = struct.unpack_from("<HHBBBBI", p, 4)
    serv, status, asz, _, added, _ = struct.unpack_from("<BBBBHH", p, 24)
    return {"rid": rid, "service": serv, "status": status, "added": added, "data": p[32:32 + dsize]}


class HSEServer:
    def __init__(self, yrc, log=print, host="127.0.0.1", port=PORT):
        self.y = yrc
        self.log = log
        self.host, self.port = host, port
        self.q = queue.Queue()
        self.sock = None
        self.alive = False
        self.traffic = []             # (t, 'rx'|'tx', nguồn, bytes)
        self.on_cmd = None            # hàm(nguồn, cmd, inst, ok) - để tự chấm bài

    # ------------------------------------------------------------ mạng
    def start(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind((self.host, self.port))
            self.sock.settimeout(0.2)
            if hasattr(socket, "SIO_UDP_CONNRESET"):
                # Windows: khi client đã đóng (vd. tắt cửa sổ Qt) mà server vẫn trả lời gói cuối, hệ điều hành nhận
                # ICMP "port unreachable" và lần recvfrom sau báo WSAECONNRESET. Tắt hành vi này để server không chết.
                try:
                    self.sock.ioctl(socket.SIO_UDP_CONNRESET, False)
                except (OSError, ValueError):
                    pass
        except OSError as e:
            self.log(f"[Ethernet] khong mo duoc UDP {self.host}:{self.port}: {e}")
            self.sock = None
            return False
        self.alive = True
        threading.Thread(target=self._rx, daemon=True).start()
        self.log(f"[Ethernet] High-Speed Ethernet Server dang nghe UDP {self.host}:{self.port}")
        return True

    def stop(self):
        self.alive = False
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass

    def _rx(self):
        while self.alive:
            try:
                data, addr = self.sock.recvfrom(2048)
            except socket.timeout:
                continue
            except ConnectionError:              # Windows WSAECONNRESET: một client cũ đã đóng -> bỏ qua, nghe tiếp
                continue
            except OSError:
                if not self.alive:               # socket bị đóng khi tắt chương trình
                    break
                time.sleep(0.05)                 # lỗi tạm thời khác: nghe tiếp, không để server chết
                continue
            self.q.put((data, addr))

    def poll(self):
        """gọi ở luồng mô phỏng mỗi chu kỳ."""
        while True:
            try:
                data, addr = self.q.get_nowait()
            except queue.Empty:
                return
            r = self.handle(data, f"{addr[0]}:{addr[1]}")
            if r is not None and self.sock:
                try:
                    self.sock.sendto(r, addr)
                except OSError:
                    pass

    def _note(self, d, src, b):
        self.traffic.append((self.y.t, d, src, bytes(b)))
        del self.traffic[:-300]

    # ------------------------------------------------------------ xử lý
    def handle(self, packet, src="?"):
        self._note("rx", src, packet)
        try:
            req = parse(packet)
        except (ValueError, struct.error):
            return None
        if req["short"]:
            r = response(req, ST_SIZE)
        else:
            try:
                r = self._dispatch(req, src)
            except (struct.error, IndexError):
                r = response(req, ST_ERR, A_DATA)
            except Exception as e:                          # noqa: BLE001
                self.log(f"[Ethernet] loi lenh 0x{req['cmd']:02X}: {e}")
                r = response(req, ST_ERR, A_RANGE)
        self._note("tx", src, r)
        if self.on_cmd:
            self.on_cmd(src, req["cmd"], req["inst"], r[25] == 0, req["data"])
        return r

    def _dispatch(self, req, src):
        y = self.y
        c, inst, attr, serv, data = req["cmd"], req["inst"], req["attr"], req["serv"], req["data"]

        def R(st=ST_OK, ad=0, d=b""):
            return response(req, st, ad, d)

        def i32(k):
            return struct.unpack_from("<i", data, 4 * k)[0]

        def remote():
            return None if y.mode == "REMOTE" else R(ST_ERR, A_REMOTE)

        if c == 0x72:                                   # trạng thái
            d1 = {"STEP": 1, "1CYCLE": 2, "AUTO": 4}[y.cycle] | (8 if y.state == "RUN" else 0) \
                | {"TEACH": 32, "PLAY": 64, "REMOTE": 128}[y.mode]
            # data 2: bit1 hold (bộ lập trình), bit2 hold (ngoài), bit3 hold (lệnh), bit4 alarm, bit5 error, bit6 servo ON
            d2 = (2 if y.state == "HOLD" else 0) | (16 if y.alarm else 0) | (32 if y.estop else 0) | (64 if y.servo else 0)
            if serv == 0x01:
                return R(d=struct.pack("<II", d1, d2))
            return R(d=struct.pack("<I", d1 if attr == 1 else d2))
        if c == 0x70:                                   # alarm gần nhất
            name = (y.alarm or "").encode("ascii", "replace")[:32].ljust(32, b"\0")
            return R(d=struct.pack("<III", y.alarm_code if y.alarm else 0, 0, 0) + b"2026/01/01 00:00".ljust(16, b"\0") + name)
        if c == 0x73:                                   # JOB đang chạy
            job, line = y.cursor
            return R(d=job.encode()[:32].ljust(32, b"\0") + struct.pack("<III", line, 0, 100))
        if c == 0x75:                                   # vị trí
            if 1 <= inst <= 8:
                vals = [0, 0, 0, 0, 0] + [int(v) for v in K.to_pulse(y.q)] + [0, 0]
            elif 101 <= inst <= 108:
                pose = y.pose()
                form = 0 if y.q[4] >= 0 else 1
                vals = [16, form, y.tool_no, 0, 0] + [int(round(v * 1000)) for v in pose[:3]] + \
                       [int(round(v * 10000)) for v in pose[3:]] + [0, 0]
            else:
                return R(ST_INST)
            if serv == 0x0E:
                if not 1 <= attr <= 13:
                    return R(ST_ELEM)
                return R(d=struct.pack("<i", vals[attr - 1]))
            return R(d=struct.pack("<13i", *vals))
        if c == 0x78:                                   # I/O theo byte (8 tín hiệu)
            if 1 <= inst <= 8:
                bank, base = y.IN, (inst - 1) * 8
            elif 1001 <= inst <= 1008:
                bank, base = y.OT, (inst - 1001) * 8
            else:
                return R(ST_INST)
            if serv == 0x0E:
                return R(d=bytes([sum(1 << k for k in range(8) if bank[base + k + 1])]))
            if serv == 0x10:
                # Tủ thật chỉ cho ghi network input (2701..). Mô phỏng MỞ RỘNG: cho ghi OT#1..8 (instance 1001)
                # để nút "Tool On" của Bài 4 bật / tắt nam châm OT#1.
                if inst != 1001 or not data:
                    return R(ST_ERR, A_RANGE)
                for k in range(8):
                    y.OT[base + k + 1] = (data[0] >> k) & 1
                self.log(f"[Ethernet] {src}: ghi OT#1..8 = {data[0]:08b}")
                return R()
            return R(ST_NOCMD)
        if c in (0x7A, 0x7B, 0x7C, 0x7D):              # biến B I D R
            t = {0x7A: "B", 0x7B: "I", 0x7C: "D", 0x7D: "R"}[c]
            fmt = {"B": "<B", "I": "<h", "D": "<i", "R": "<f"}[t]
            if not 0 <= inst < len(y.vars[t]):
                return R(ST_INST)
            if serv in (0x0E, 0x01):
                v = y.vars[t][inst]
                return R(d=struct.pack(fmt, v if t == "R" else int(v)))
            if serv in (0x10, 0x02):
                y.var_set(t, inst, struct.unpack_from(fmt, data)[0])
                return R()
            return R(ST_NOCMD)
        if c == 0x7F:                                   # biến P
            if not 0 <= inst < 128:
                return R(ST_INST)
            if serv in (0x01, 0x0E):
                v = y.pvar_get(inst) or [0.0] * 6
                vals = [17, 0, 0, 0, 0] + [int(round(x * 1000)) for x in v[:3]] + [int(round(x * 10000)) for x in v[3:]] + [0, 0]
                return R(d=struct.pack("<13i", *vals))
            if serv in (0x02, 0x10):
                vals = struct.unpack_from("<13i", data)
                y.pvar_set(inst, [vals[5] / 1e3, vals[6] / 1e3, vals[7] / 1e3, vals[8] / 1e4, vals[9] / 1e4, vals[10] / 1e4])
                return R()
            return R(ST_NOCMD)
        if c == 0x82:                                   # reset alarm (inst 1) / huỷ lỗi (inst 2)
            y.reset_alarm()
            return R()
        if c == 0x83:                                   # HOLD / servo / HLOCK
            v = struct.unpack_from("<i", data)[0] if len(data) >= 4 else (data[0] if data else 0)
            if v not in (1, 2):
                return R(ST_ERR, A_DATA)
            on = v == 1
            if inst == 1:
                y.hold(on)
                return R()
            if inst == 2:
                r = remote()
                if r:
                    return r
                if on:
                    try:
                        y.servo_on_ready()
                    except Exception:                   # noqa: BLE001
                        return R(ST_ERR, A_ALARM)
                    self.log(f"[Ethernet] {src}: SERVO ON")
                else:
                    y.servo_off()
                    self.log(f"[Ethernet] {src}: SERVO OFF")
                return R()
            if inst == 3:
                return R()
            return R(ST_INST)
        if c == 0x84:                                   # chế độ chu trình
            v = struct.unpack_from("<i", data)[0] if len(data) >= 4 else 0
            if v not in (1, 2, 3):
                return R(ST_ERR, A_DATA)
            y.cycle = {1: "STEP", 2: "1CYCLE", 3: "AUTO"}[v]
            return R()
        if c == 0x85:                                   # hiện chuỗi trên bộ lập trình
            self.log(f"[Ethernet] {src}: tin nhan '{data.split(b'\\0')[0].decode('ascii', 'replace')}'")
            return R()
        if c == 0x86:                                   # START JOB
            r = remote()
            if r:
                return r
            if not y.servo:
                return R(ST_ERR, A_SERVO_OFF)
            if y.alarm:
                return R(ST_ERR, A_ALARM)
            if y.state == "RUN":
                return R(ST_ERR, A_RUNNING)
            try:
                y.start("remote")
            except Exception as e:                      # noqa: BLE001
                self.log(f"[Ethernet] START that bai: {e}")
                return R(ST_ERR, A_NOJOB)
            self.log(f"[Ethernet] {src}: START JOB {y.job_sel}")
            return R()
        if c == 0x87:                                   # chọn JOB
            r = remote()
            if r:
                return r
            name = data[:32].split(b"\0")[0].decode("ascii", "replace").strip().upper()
            if name not in {k.upper() for k in y.jobs}:
                return R(ST_ERR, A_NOJOB)
            y.job_sel = name
            line = struct.unpack_from("<I", data, 32)[0] if len(data) >= 36 else 0
            y.cursor = (name, line)
            self.log(f"[Ethernet] {src}: chon JOB {name}")
            return R()
        if c in (0x8A, 0x8B):                           # di chuyển
            r = remote()
            if r:
                return r
            if not y.servo:
                return R(ST_ERR, A_SERVO_OFF)
            if y.state == "RUN" or y.mc.busy():
                return R(ST_ERR, A_RUNNING)
            need = 4 * (26 if c == 0x8A else 22)
            if len(data) < 4 * 11:
                return R(ST_SIZE)
            data = data.ljust(need, b"\0")
            sp_cls, sp = i32(2), i32(3)
            try:
                if c == 0x8A:
                    coord = i32(4)
                    v = [i32(5) / 1e3, i32(6) / 1e3, i32(7) / 1e3, i32(8) / 1e4, i32(9) / 1e4, i32(10) / 1e4]
                    tool_no, uf_no = i32(15), i32(16)          # word 11, 12 dự trữ; 13 type; 14 expanded type
                    UF = y.user_frames.get(uf_no, y.user_frames[min(y.user_frames)])["T"] if coord == 18 else np.eye(4)
                    T0 = y.tcp()
                    if inst == 3:                          # MOVL tăng tiến
                        T = T0.copy()
                        if coord == 19:                    # hệ dụng cụ
                            Td = pose_to_T(v)
                            T = T0 @ Td
                        else:
                            Rf = UF[:3, :3]
                            T[:3, 3] += Rf @ np.array(v[:3])
                            dR = pose_to_T([0, 0, 0] + v[3:])[:3, :3]
                            T[:3, :3] = Rf @ dR @ Rf.T @ T0[:3, :3]
                    else:
                        T = UF @ pose_to_T(v) if coord == 18 else pose_to_T(v)
                    if inst == 1:                          # MOVJ tuyệt đối
                        vj = sp / 10000.0 if sp_cls == 0 else 0.1
                        q1 = K.tcp_ik(T, y.tool, y.q)
                        m = plan_joint(y.q, q1, vj)
                    else:
                        vl = sp / 10.0 if sp_cls == 1 else 50.0
                        vr = sp / 10.0 if sp_cls == 2 else None
                        m = plan_linear(y.q, T, y.tool, vl if sp_cls != 2 else 1000.0, vr)
                    self.log(f"[Ethernet] {src}: di chuyen toi " + ", ".join(f"{x:.1f}" for x in T_to_pose(T)))
                else:
                    pulses = np.array([i32(4 + k) for k in range(6)], float)
                    q1 = K.from_pulse(pulses)
                    if inst == 2:                          # (mở rộng) MOVL tới vị trí xung
                        m = plan_linear(y.q, K.fk(q1, y.tool), y.tool, sp / 10.0 if sp_cls == 1 else 50.0)
                    else:
                        m = plan_joint(y.q, q1, sp / 10000.0 if sp_cls == 0 else 0.1)
                    self.log(f"[Ethernet] {src}: di chuyen theo xung")
            except Exception as e:                      # noqa: BLE001
                self.log(f"[Ethernet] lenh di chuyen bi tu choi: {e}")
                return R(ST_ERR, A_RANGE)
            y.mc.start(m)
            y.run_kind = "remote"
            return R()
        return R(ST_NOCMD)
