"""Biểu thức dùng trong CALC, so sánh [ ... ] của Ladder và lệnh gán / điều kiện của chương trình Motion.

Toán hạng: địa chỉ (MW00010, ML00316, IB0C40C ...), tên biến (Hdr.Command, DI_11), số (12, -3.5, H00FF, 0x1F).
Phép toán: + - * / % & | ^ ~ << >>  so sánh == != <> < <= > >=  logic AND OR NOT (hoặc && || !).
Chia hai số nguyên thì lấy phần nguyên (như MP3300).
"""
import ast
import re

TOKEN_RE = re.compile(r"""
    (?P<num>\b(?:H[0-9A-Fa-f]+|0x[0-9A-Fa-f]+|\d+\.\d*(?:[eE][-+]?\d+)?|\d+(?:[eE][-+]?\d+)?)\b)
  | (?P<name>[A-Za-z_#][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)
  | (?P<op><>|==|!=|<=|>=|<<|>>|&&|\|\||[-+*/%&|^~()<>!])
  | (?P<ws>\s+)
""", re.X)
WORD_OPS = {"AND": "and", "OR": "or", "NOT": "not"}
ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Name, ast.Load, ast.Constant,
           ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Mod, ast.BitAnd, ast.BitOr, ast.BitXor, ast.Invert,
           ast.LShift, ast.RShift, ast.USub, ast.UAdd, ast.Not, ast.And, ast.Or,
           ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE)


class ExprError(ValueError):
    pass


class Expr:
    """biểu thức đã dịch: .refs là danh sách Addr, gọi .eval(regs) để tính."""

    def __init__(self, text, resolve):
        self.text = text.strip()
        out, self.refs = [], []
        pos = 0
        for m in TOKEN_RE.finditer(self.text):
            if m.start() != pos:
                raise ExprError(f"khong hieu '{self.text[pos:m.start()]}' trong '{self.text}'")
            pos = m.end()
            k = m.lastgroup
            v = m.group()
            if k == "ws":
                out.append(" ")
            elif k == "num":
                if v[0] in "Hh" and not v.lower().startswith("0x"):
                    out.append(str(int(v[1:], 16)))
                else:
                    out.append(v)
            elif k == "name":
                if v.upper() in WORD_OPS:
                    out.append(f" {WORD_OPS[v.upper()]} ")
                else:
                    try:
                        a = resolve(v)
                    except ValueError as e:
                        raise ExprError(str(e))
                    out.append(f"_v{len(self.refs)}")
                    self.refs.append(a)
            else:
                out.append({"<>": "!=", "&&": " and ", "||": " or ", "!": " not "}.get(v, v))
        if pos != len(self.text):
            raise ExprError(f"khong hieu '{self.text[pos:]}'")
        src = "".join(out).strip()
        if not src:
            raise ExprError("bieu thuc rong")
        try:
            tree = ast.parse(src, mode="eval")
        except SyntaxError:
            raise ExprError(f"sai cu phap bieu thuc '{self.text}'")
        for node in ast.walk(tree):
            if not isinstance(node, ALLOWED):
                raise ExprError(f"khong dung duoc '{type(node).__name__}' trong '{self.text}'")
        self.tree = tree.body

    def eval(self, regs):
        vals = [regs.get(a) for a in self.refs]
        return _ev(self.tree, vals)


def _num(v):
    return int(v) if isinstance(v, bool) else v


def _ev(n, vals):
    if isinstance(n, ast.Constant):
        return n.value
    if isinstance(n, ast.Name):
        return vals[int(n.id[2:])]
    if isinstance(n, ast.UnaryOp):
        v = _ev(n.operand, vals)
        if isinstance(n.op, ast.Not):
            return not v
        if isinstance(n.op, ast.USub):
            return -_num(v)
        if isinstance(n.op, ast.Invert):
            return ~int(v)
        return v
    if isinstance(n, ast.BoolOp):
        if isinstance(n.op, ast.And):
            return all(_ev(x, vals) for x in n.values)
        return any(_ev(x, vals) for x in n.values)
    if isinstance(n, ast.Compare):
        left = _ev(n.left, vals)
        for op, c in zip(n.ops, n.comparators):
            right = _ev(c, vals)
            ok = {ast.Eq: left == right, ast.NotEq: left != right, ast.Lt: left < right, ast.LtE: left <= right,
                  ast.Gt: left > right, ast.GtE: left >= right}[type(op)]
            if not ok:
                return False
            left = right
        return True
    if isinstance(n, ast.BinOp):
        a, b = _num(_ev(n.left, vals)), _num(_ev(n.right, vals))
        op = type(n.op)
        if op is ast.Div:
            if b == 0:
                return 0
            if isinstance(a, int) and isinstance(b, int):
                q = abs(a) // abs(b)
                return q if (a >= 0) == (b >= 0) else -q
            return a / b
        if op is ast.Mod:
            if b == 0:
                return 0
            if isinstance(a, int) and isinstance(b, int):
                return a - b * int(a / b)
            return a % b
        return {ast.Add: lambda: a + b, ast.Sub: lambda: a - b, ast.Mult: lambda: a * b,
                ast.BitAnd: lambda: int(a) & int(b), ast.BitOr: lambda: int(a) | int(b),
                ast.BitXor: lambda: int(a) ^ int(b), ast.LShift: lambda: int(a) << int(b),
                ast.RShift: lambda: int(a) >> int(b)}[op]()
    raise ExprError("bieu thuc sai")
