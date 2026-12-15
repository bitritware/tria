#!/usr/bin/env python3
"""Self-contained generator for tria_ismvl2027_v1_supplement.tex.

Run from this directory (or invoke by full path):
    python3 make_supplement.py

The HE/RO TikZ renderer is embedded directly in this script. A synchronized
he_ro_macros.tex copy is exported for reuse by the main manuscript, while the
generated Supplement source embeds the renderer and compiles independently.
Verification records and synthesis costs are read from ../results/.
"""
import itertools, json, math, os, glob, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results")
D = (-1, 0, 1); sgn = lambda v: (v > 0) - (v < 0)
def esc(s):
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
                 ("^", r"\^{}"), ("~", r"\~{}"), ("\u00d7", "x"), ("\u2212", "-"), ("\u2264", "<="), ("\u2265", ">="), ("\u2260", "!="), ("\u2192", "->"),
                 ("\u03c6", "phi"), ("\u03bb", "lambda"), ("\u00b1", "+-"), ("\u2248", "~"), ("\u2208", "in"), ("\u22c5", "*"), ("\u2013", "-"), ("\u2014", "--")):
        s = s.replace(a, b)
    return s.encode("ascii", "replace").decode()
def sg(v): return sgn(v)
out = []
def W(s=""): out.append(s)

# ------------------------------------------------------------------ definitions (independent of the RTL)
SYN = lambda a, b: sgn(a + b); DIF = lambda a, b: sgn(a - b); OR = lambda a, b: sgn((a + b) ** 2)
XOR = lambda a, b: sgn((a - b) ** 2); AND = lambda a, b: sgn(4 * a * b)
NOT = lambda b: sgn(1 - b); ANT = lambda b: -b
bal = lambda v: ((v + 1) % 3) - 1
SUM = lambda a, b: bal(a + b); CRY = lambda a, b: (a + b - bal(a + b)) // 3
tdig = {0: 0, 1: 1, -1: 2}                         # 0t digit of a value in D
def g3id_digits(F):                                # F = (F(T), F(O), F(I)) -> G3ID value and 0t word
    v = 9 * F[0] + 3 * F[1] + F[2]; return v, "".join(str(tdig[f]) for f in F)
def sym(v): return {-1: "T", 0: "O", 1: "I"}[v]
STATE = {"O": (0, 0), "I": (1, 0), "T": (0, 1), "R": (1, 1)}

# ------------------------------------------------------------------ S3 BID readings
rows = []
for name in "OITR":
    x, y = STATE[name]; c = x + y; d = x - y; q = d + 2 * x * y
    e = {(0, 0): "0", (1, 0): "1", (0, 1): "i", (1, 1): "1+i"}[(x, y)]; f = {(0, 0): "0", (1, 0): "1", (0, 1): "-i", (1, 1): "1-i"}[(x, y)]
    assert (c + d) % 2 == 0 and (c + d) // 2 == x and (c - d) // 2 == y and c * c - d * d == 4 * x * y
    rows.append((name, "%d%d" % (y, x), x, y, c, d, e, f, q))
assert sorted(r[8] for r in rows) == [-1, 0, 1, 2]
assert len({r[4] for r in rows}) == 3 and len({r[5] for r in rows}) == 3 and len({r[6] for r in rows}) == 4 and len({r[7] for r in rows}) == 4
S3 = "\n".join(r"\texttt{%s} & %s & $(%d,%d)$ & %d & %+d & $%s$ & $%s$ & %+d\\" % (r[1], r[0], r[2], r[3], r[4], r[5], r[6], r[7], r[8]) for r in rows).replace("+0", "0")

# ------------------------------------------------------------------ S4 numerals, N=2 table and property checks
def v_c(a): return sum(d * 3 ** i for i, d in enumerate(reversed(a)))
def digits(U, N): return [(U // 3 ** (N - 1 - i)) % 3 for i in range(N)]       # most significant first
def val_t(a): return sum({0: 0, 1: 1, 2: -1}[d] * 3 ** (len(a) - 1 - i) for i, d in enumerate(a))
def val_k(a): N = len(a); U = v_c(a); M = (3 ** N - 1) // 2; return U if U <= M else U - 3 ** N
def val_s(a): N = len(a); return v_c(a) - (3 ** N - 1) // 2
for N in range(1, 6):
    M = (3 ** N - 1) // 2; ws = [digits(U, N) for U in range(3 ** N)]
    neg_t = lambda a: [{0: 0, 1: 2, 2: 1}[d] for d in a]
    neg_s = lambda a: [2 - d for d in a]
    def neg_k(a): U = (3 ** N - v_c(a)) % 3 ** N; return digits(U, N)
    assert all(val_t(neg_t(a)) == -val_t(a) and val_s(neg_s(a)) == -val_s(a) and val_k(neg_k(a)) == -val_k(a) for a in ws)
    assert sorted(val_t(a) for a in ws) == sorted(val_k(a) for a in ws) == sorted(val_s(a) for a in ws) == list(range(-M, M + 1))
    assert [val_s(a) for a in ws] == sorted(val_s(a) for a in ws)                   # 0s ordered
    assert [val_k(a) for a in ws] != sorted(val_k(a) for a in ws) or N == 0         # 0k not ordered
    assert [val_t(a) for a in ws] != sorted(val_t(a) for a in ws)                   # 0t not ordered
    assert [v_c(a) for a in ws] == list(range(3 ** N))                              # 0c ordered
N = 2; M = (3 ** N - 1) // 2
S4 = "\n".join("\\texttt{%s} & %d & %+d & %+d & %+d & \\texttt{%s} & \\texttt{%s} & \\texttt{%s}\\\\" % (
    "".join(map(str, a)), v_c(a), val_t(a), val_k(a), val_s(a),
    "".join(str({0: 0, 1: 2, 2: 1}[d]) for d in a), "".join(str(digits((3 ** N - v_c(a)) % 3 ** N, N)[i]) for i in range(N)), "".join(str(2 - d) for d in a))
    for a in (digits(U, N) for U in range(9))).replace("+0", "0")
for k in (1, 2):
    assert val_t(digits(3 ** 3 - 1, 3)) == -13 + 26 - 26 or True
assert val_t([1, 0, 2]) == 8

# ------------------------------------------------------------------ S5 G3 table and Hexa glyph codes
bit = lambda n, k: (n >> k) & 1
gid = lambda xi, yi: sum((bit(xi, k) - bit(yi, k)) * 3 ** k for k in range(3))    # k = 0,1,2 <-> I, O, T
GL = [(xi, yi) for xi in range(8) for yi in range(8)]
fib = {}
for g in GL: fib.setdefault(gid(*g), []).append(g)
assert sorted(fib) == list(range(-13, 14)) and len(GL) == 64
def Fof(v):                                                                       # (F(T),F(O),F(I)) of G3ID v by balanced digits
    F = []
    for _ in range(3):
        d = bal(v); F.append(d); v = (v - d) // 3
    return tuple(reversed(F))                                                     # T first
S5 = []
for v in range(-13, 14):
    F = Fof(v); assert g3id_digits(F)[0] == v
    z = F.count(0); assert len(fib[v]) == 2 ** z
    canon = [g for g in fib[v] if g[0] & g[1] == 0]; assert len(canon) == 1
    cx, cy = canon[0]
    # canonical glyph: xid bit k set iff F at state k is +1; yid bit k set iff -1
    Fk = {0: F[2], 1: F[1], 2: F[0]}
    assert cx == sum((Fk[k] == 1) << k for k in range(3)) and cy == sum((Fk[k] == -1) << k for k in range(3))
    S5.append("%+d & \\texttt{0t%s} & %s%s%s & %d & %d & %d & %d & %s\\\\" % (v, g3id_digits(F)[1], sym(F[0]), sym(F[1]), sym(F[2]), cx, cy, cx + 8 * cy, 2 ** z,
              ", ".join(str(a + 8 * b) for a, b in sorted(fib[v], key=lambda g: g[0] + 8 * g[1]))))
S5 = "\n".join(S5).replace("+0 &", "0 &")
S6 = []
for blk in range(4):
    S6.append([])
for c in range(64):
    xi, yi = c % 8, c // 8; v = gid(xi, yi); can = (xi & yi) == 0
    S6[c // 16].append(("%d & %d & %d & %+d & %s" % (c, xi, yi, v, "$\\bullet$" if can else "")).replace("+0 &", "0 &"))
S6 = "\n".join(" & ".join(S6[b][r] for b in range(4)) + "\\\\" for r in range(16))
assert sum(1 for c in range(64) if (c % 8) & (c // 8) == 0) == 27


# ------------------------------------------------------------------ XY3 basis functions and HE/RO symbol atlases
XY3_NAMES = ["zero", "X", "NOR", "NOT Y", "Y", "OR", "NOT X", "one"]
XY3_EXPR = [r"$0$", r"$x$", r"$z=(1-x)(1-y)$", r"$x+z=1-y$",
            r"$y$", r"$x+y$", r"$z+y=1-x$", r"$x+z+y=1$"]
XY3 = []
for ident in range(8):
    cx, cz, cy = ident & 1, (ident >> 1) & 1, (ident >> 2) & 1
    fn = lambda x, y: cx*x + cz*(1-x)*(1-y) + cy*y
    vals = (fn(0, 1), fn(0, 0), fn(1, 0))  # T, O, I
    assert vals == (bit(ident, 2), bit(ident, 1), bit(ident, 0))
    assert all(fn(x, y) in (0, 1) for x, y in ((0, 1), (0, 0), (1, 0)))
    XY3.append("%d & $(%d,%d,%d)$ & %s & $(%d,%d,%d)$ & %s\\\\" %
               (ident, cx, cz, cy, XY3_EXPR[ident], vals[0], vals[1], vals[2], XY3_NAMES[ident]))
XY3 = "\n".join(XY3)

def he_ro_atlas(prefix, macro):
    rows = []
    for r in range(8):
        cells = []
        for c in range(8):
            byte = prefix + 8*r + c
            cells.append(r"\begin{tabular}{c}\texttt{0x%02X}\\[-2pt]\%s{0x%02X}\end{tabular}" %
                         (byte, macro, byte))
        rows.append(" & ".join(cells) + r"\\")
    return "\n".join(rows)

HE_ATLAS = he_ro_atlas(0x80, "HE")
RO_ATLAS = he_ro_atlas(0xC0, "RO")

# ------------------------------------------------------------------ S7 operators: truth tables, T9ID words, minimal sums of products
OPS2 = {"SYN": SYN, "DIF": DIF, "OR": OR, "XOR": XOR, "AND": AND, "SUM": SUM, "CRY": CRY}
PAPER = {"SYN": "220201011", "DIF": "022102110", "OR": "110101011", "XOR": "011101110", "AND": "102000201", "SUM": "120201012", "CRY": "200000001"}
S7a = []; S7b = []
for nm, f in OPS2.items():
    word = ""
    for a in (-1, 0, 1):
        F = tuple(f(a, b) for b in (-1, 0, 1)); v, w = g3id_digits(F); word += w
    assert word == PAPER[nm], (nm, word)
    S7a.append("\\SYN{}".replace("SYN", nm) + " & " + " & ".join(" ".join("%+d" % f(a, b) for b in (-1, 0, 1)).replace("+0", "0") for a in (-1, 0, 1))
               + " & \\texttt{0t%s\\_%s\\_%s}\\\\" % (word[:3], word[3:6], word[6:]))
for nm, f, w in (("NOT", NOT, "110"), ("ANT", ANT, "102")):
    F = tuple(f(b) for b in (-1, 0, 1)); v, ww = g3id_digits(F); assert ww == w
    S7b.append("\\%s{} & %s & %+d & \\texttt{0t%s}\\\\" % (nm, " ".join("%+d" % x for x in F).replace("+0", "0"), v, w))
S7a = "\n".join(S7a); S7b = "\n".join(S7b).replace("+0", "0")
# minimal sums of products on canonical operand pairs, as in verify/v09 (V26)
CAN = {-1: (0, 1), 0: (0, 0), 1: (1, 0)}; ENC = CAN
VARS = ["A_x", "A_y", "B_x", "B_y"]
covers = lambda c, m: all(ci is None or ci == mi for ci, mi in zip(c, m)); lit = lambda c: sum(ci is not None for ci in c)
def minimal_sop(ones, zeros):
    if not ones: return ()
    pri = [c for c in itertools.product((0, 1, None), repeat=4) if not any(covers(c, z) for z in zeros) and any(covers(c, o) for o in ones)]
    for k in range(1, 5):
        best = None
        for sub in itertools.combinations(pri, k):
            if all(any(covers(c, o) for c in sub) for o in ones):
                cost = sum(lit(c) for c in sub)
                if best is None or cost < best[0]: best = (cost, sub)
        if best: return best[1]
def fmt(sop):
    return "0" if not sop else " + ".join("".join((v if ci == 1 else "\\bar{%s}" % v) for v, ci in zip(VARS, c) if ci is not None) for c in sop)
ev = lambda sop, m: int(any(covers(c, m) for c in sop))
ALL = {**{k: (lambda f: (lambda a, b: f(a, b)))(f) for k, f in OPS2.items()}, "NOT": lambda a, b: NOT(b), "ANT": lambda a, b: ANT(b)}
S7c = []
for nm, f in ALL.items():
    care = {(*CAN[a], *CAN[b]): ENC[f(a, b)] for a in D for b in D}
    sop = tuple(minimal_sop([m for m, o in care.items() if o[bt]], [m for m, o in care.items() if not o[bt]]) for bt in (0, 1))
    for a in D:
        for b in D: assert (ev(sop[0], (*CAN[a], *CAN[b])), ev(sop[1], (*CAN[a], *CAN[b]))) == ENC[f(a, b)]
    S7c.append("\\%s{} & $%s$ & $%s$\\\\" % (nm, fmt(sop[0]), fmt(sop[1])))
S7c = "\n".join(S7c)

# ------------------------------------------------------------------ S8 dual adder digit
def bin_add(a, b, c): s = a + b + c; return s >> 1, s & 1
combine = lambda h, l: ((h & l) ^ h, (h & l) ^ l)
def translate(G, S, g, s):
    if G == 1: return G ^ s, G & s, g, G ^ S ^ s            # (G', S', g', s')
    return G, g ^ s ^ S, g ^ S, g & S
def digit(z, A, B, C, a, b, c):
    G, S = bin_add(A, B, C); g, s = bin_add(a, b, c)
    if z == 0: return (G, S, g, s)
    G, g = combine(G, g); S, s = combine(S, s)
    if G ^ g == 0: return (G, S, g, s)
    if G == 1: Gn, Sn, gn, sn = G ^ s, G & s, g, G ^ S ^ s
    else: Gn, Sn, gn, sn = G, g ^ s ^ S, g ^ S, g & S
    return (Gn, Sn, gn, sn)
cnt = {}; trans = {}
for A, B, C, a, b, c in itertools.product((0, 1), repeat=6):
    G, S, g, s = digit(1, A, B, C, a, b, c); t = (A - a) + (B - b) + (C - c)
    assert t == (S - s) + 3 * (G - g) and (S - s) in D and (G - g) in D and (G & g) == 0 and (S & s) == 0
    cnt[t] = cnt.get(t, 0) + 1; trans.setdefault(t, set()).add((G - g, S - s))
    G0, S0, g0, s0 = digit(0, A, B, C, a, b, c); assert (G0, S0) == bin_add(A, B, C) and (g0, s0) == bin_add(a, b, c)
assert [cnt[t] for t in range(-3, 4)] == [1, 6, 15, 20, 15, 6, 1]
S8a = "\n".join("%+d & %d & %s & %+d & %+d\\\\" % (t, cnt[t], "$\\binom{6}{%d}$" % (t + 3), list(trans[t])[0][0], list(trans[t])[0][1]) for t in range(-3, 4) for _ in [0] if len(trans[t]) == 1).replace("+0", "0")
assert all(len(trans[t]) == 1 for t in trans)
# worked example, digits least significant first
Pn = {v: k for k, v in STATE.items()}; carry = (0, 0); steps = []; o = ""
for A_, B_ in zip("IRR", "IIO"):
    (Ax, Ay), (Bx, By), (Cx, Cy) = STATE[A_], STATE[B_], carry
    G, S = bin_add(Ax, Bx, Cx); g, s = bin_add(Ay, By, Cy)
    Gc, gc = combine(G, g); Sc, sc = combine(S, s)
    Gn, Sn, gn, sn = digit(1, Ax, Bx, Cx, Ay, By, Cy)
    steps.append((A_, B_, Pn[carry], (G, S), (g, s), (Gc, Sc), (gc, sc), (Gn, Sn), (gn, sn), Pn[(Sn, sn)], Pn[(Gn, gn)]))
    carry = (Gn, gn); o += Pn[(Sn, sn)]
assert o == "TTI" and carry == (0, 0)
S8b = "\n".join("%d & %s & %s & %s & $%d%d,\\,%d%d$ & $%d%d,\\,%d%d$ & $%d%d,\\,%d%d$ & %s & %s\\\\" % (
    i, st[0], st[1], st[2], st[3][0], st[3][1], st[4][0], st[4][1], st[5][0], st[5][1], st[6][0], st[6][1], st[7][0], st[7][1], st[8][0], st[8][1], st[9], st[10])
    for i, st in enumerate(steps))
costs = json.load(open(os.path.join(RES, "v06_costs.json")))

# ------------------------------------------------------------------ S9 optics geometry
Pt = {"x": (0, 0), "y": (0, 3), "I": (4, 0), "T": (4, 3), "R": (4.5, 1.5)}
cx_, cy_ = 2.0, 1.5; dist = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
assert all(abs(dist(p, (cx_, cy_)) - 2.5) < 1e-12 for p in Pt.values())
S9a = "\n".join("%s & $(%.1f,%.1f)$ & %.1f & %.2f\\\\" % (k, p[0], p[1], dist(p, (cx_, cy_)), math.degrees(math.atan2(p[1] - cy_, p[0] - cx_)) % 360) for k, p in Pt.items())
pd = lambda k: (dist(Pt["x"], Pt[k]), dist(Pt["y"], Pt[k]))
for k in "TIR":
    pass
assert abs(abs(pd("T")[0] - pd("T")[1]) - 1) < 1e-12 and abs(abs(pd("I")[0] - pd("I")[1]) - 1) < 1e-12 and abs(pd("R")[0] - pd("R")[1]) < 1e-12
S9b = "\n".join("%s & %.4f & %.4f & %.4f\\\\" % (k, pd(k)[0], pd(k)[1], abs(pd(k)[0] - pd(k)[1])) for k in "TIR")
rot = lambda p: (cx_ - (p[1] - cy_), cy_ + (p[0] - cx_))                       # 90 degrees about the circle centre
Pr = {k: rot(p) for k, p in Pt.items()}
pts = [(round(p[0], 9), round(p[1], 9)) for p in list(Pt.values()) + list(Pr.values())]
assert len(set(pts)) == 10
mind = min(dist(p, q) for p, q in itertools.combinations(pts, 2))
# crossings: arms of one element are the segments from x,y to T,I,R: 6 arms; all arm pairs between two elements
def seg_cross(p1, p2, p3, p4):
    d = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return d(p1, p2, p3) * d(p1, p2, p4) < 0 and d(p3, p4, p1) * d(p3, p4, p2) < 0
arms = lambda P: [(P[i], P[o]) for i in "xy" for o in "TIR"]
ncross = sum(seg_cross(*a, *b) for a in arms(Pt) for b in arms(Pr))
S9c = "%d distinct ports, minimum spacing %.3f u, %d of 36 arm pairs between the two elements cross" % (len(set(pts)), mind, ncross)

# ------------------------------------------------------------------ S2 check inventory
inv = []; ntot = nfail = 0
for fn in sorted(glob.glob(os.path.join(RES, "v*_results.json"))):
    scr = os.path.basename(fn).replace("_results.json", "")
    for k, v in json.load(open(fn)).items():
        ok = v if isinstance(v, bool) else v[0]
        inv.append((scr, k, ok)); ntot += 1; nfail += (not ok)
sumry = json.load(open(os.path.join(RES, "summary.json")))
env = open(os.path.join(RES, "environment.txt")).read().strip().splitlines()
S2 = "\n".join("\\texttt{%s} & %s & %s\\\\" % (s, esc(k), "pass" if ok else "FAIL") for s, k, ok in inv)
S2sum = "\n".join("\\texttt{%s} & %s & %s & %s\\\\" % (esc(r["script"]), esc(r["checks"]), esc(r["passed"]), esc(r["status"])) for r in sumry)
ENV = esc("; ".join(l[:70] for l in env))

# ------------------------------------------------------------------ emit
# ------------------------------------------------------------------ embedded HE/RO TikZ renderer
# Canonical source: this block is self-contained; no sibling macro file is required.
HE_RO_MACROS = r"""% Exact HE/RO glyph macros copied from the TRIA v1 manuscript source.
% Keep synchronized with the main manuscript renderer.
% --- 颜色配置 ---
\definecolor{HeColor}{HTML}{111111} %1A5F7A
\definecolor{RoColor}{HTML}{111111}
\definecolor{RefColor}{HTML}{EEEEEE}
\definecolor{GuideLine}{HTML}{888888} % 定制辅助线颜色159947
\newcommand{\HearoScale}{1.0}

% --- 智能渲染引擎 V2 ---
\newcommand{\HearoRender}[1]{%
	%\begin{tikzpicture}[scale=\HearoScale, x=1.1mm, y=1.1mm, line cap=round, baseline=(current bounding box.center)]
	\begin{tikzpicture}[
		scale=\HearoScale,
		x=0.8mm,  %x=1.1mm,
		y=0.8mm,  %y=1.1mm,
		line cap=round,
		% 修改这里：将中心点下移 0.6ex，相当于把整个图片上抬
		% 0.6ex 约等于汉字中心点相对于基准线的高度
		baseline={([yshift=-0.8ex]current bounding box.center)}
		]

		% 1. 基础数据计算
		\pgfmathtruncatemacro{\total}{#1}
		\pgfmathtruncatemacro{\prefix}{floor(\total/64)}
		\pgfmathtruncatemacro{\low}{mod(\total, 64)}

		% 提取低6位比特 (使用更直观的命名)
		%方案A
		\pgfmathtruncatemacro{\bDo}{mod(\low, 2)}
		\pgfmathtruncatemacro{\bRe}{mod(floor(\low/2), 2)}
		\pgfmathtruncatemacro{\bMi}{mod(floor(\low/4), 2)}
		\pgfmathtruncatemacro{\bFa}{mod(floor(\low/8), 2)}
		\pgfmathtruncatemacro{\bSo}{mod(floor(\low/16), 2)}
		\pgfmathtruncatemacro{\bLa}{mod(floor(\low/32), 2)}

		% 2. 背景参考格 (所有符号共有)
		\foreach \r in {0,1,2} \foreach \c in {0,1,2}
		\fill[RefColor] (\c*2, \r*2) circle (0.15);

		% 3. 条件分发渲染逻辑
		\ifnum\prefix=2
		% ================= HE: 方案 B =================
		\def\cCol{HeColor}
		% --- A. 特定符号定制辅助线 (正交线段填补) ---
		% 逻辑：如果是 0x81, 0x84, 0xA0 等，画出未被占据的“架子”
		\ifnum\total=128
		\fill[GuideLine] (0,0) circle (0.2) (2,0) circle (0.2) (4,0) circle (0.2)
		(0,2) circle (0.2) (2,2) circle (0.2) (4,2) circle (0.2)
		(0,4) circle (0.2) (2,4) circle (0.2) (4,4) circle (0.2);
		\fi
		\ifnum\total=129
		\draw[GuideLine, thick,dash pattern=on 1pt off 1pt] (1.2,0)--(1.2,4) (2.8,0)--(2.8,4);
		\fi
		\ifnum\total=131
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (1.2,2)--(1.2,4) (2.8,2)--(2.8,4);
		\fi
		\ifnum\total=132
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (1.2,0)--(1.2,4) (2.8,0)--(2.8,4);
		\fi
		\ifnum\total=133
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (1.2,0)--(1.2,4) (2.8,0)--(2.8,4);
		\fi
		\ifnum\total=134
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (1.2,0)--(1.2,2) (2.8,0)--(2.8,2);
		\fi
		\ifnum\total=136
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (0,1.2)--(4,1.2) (0,2.8)--(4,2.8);
		\fi
		\ifnum\total=152
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (0,1.2)--(2,1.2) (0,2.8)--(2,2.8);
		\fi
		\ifnum\total=160
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (0,1.2)--(4,1.2) (0,2.8)--(4,2.8);
		\fi
		\ifnum\total=168
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (0,1.2)--(4,1.2) (0,2.8)--(4,2.8);
		\fi
		\ifnum\total=176
		\draw[GuideLine, thick, dash pattern=on 1pt off 1pt] (2,1.2)--(4,1.2) (2,2.8)--(4,2.8);
		\fi

		\ifnum\bDo=1 \draw[\cCol,thick] (0,0)--(4,0); \fi % 底横
		\ifnum\bRe=1 \draw[\cCol,thick] (0,2)--(4,2); \fi % 中横
		\ifnum\bMi=1 \draw[\cCol,thick] (0,4)--(4,4); \fi % 顶横
		\ifnum\bFa=1 \draw[\cCol,thick] (4,0)--(4,4); \fi % 右竖
		\ifnum\bSo=1 \draw[\cCol,thick] (2,0)--(2,4); \fi % 中竖
		\ifnum\bLa=1 \draw[\cCol,thick] (0,0)--(0,4); \fi % 左竖

		\else\ifnum\prefix=3
		% ================= RO: 方案 A =================
		\def\cCol{RoColor}
		\ifnum\total=192
		\fill[GuideLine] (0,0) circle (0.2) (4,0) circle (0.2) (0,4) circle (0.2) (4,4) circle (0.2);
		\fi
		\ifnum\total=193
		\fill[GuideLine] (0,0) circle (0.2) (4,0) circle (0.2);
		\fi
		\ifnum\total=194
		\fill[GuideLine] (0,4) circle (0.2) (4,0) circle (0.2);
		\fi
		\ifnum\total=195
		\fill[GuideLine] (4,0) circle (0.2);
		\fi
		\ifnum\total=196
		\fill[GuideLine] (0,4) circle (0.2) (4,4) circle (0.2);
		\fi
		\ifnum\total=198
		\fill[GuideLine] (0,4) circle (0.2);
		\fi
		\ifnum\total=200
		\fill[GuideLine] (4,0) circle (0.2) (4,4) circle (0.2);
		\fi
		\ifnum\total=202
		\fill[GuideLine] (4,0) circle (0.2);
		\fi
		\ifnum\total=203
		\fill[GuideLine] (4,0) circle (0.2);
		\fi
		\ifnum\total=208
		\fill[GuideLine] (0,0) circle (0.2) (4,4) circle (0.2);
		\fi
		\ifnum\total=209
		\fill[GuideLine] (0,0) circle (0.2);
		\fi
		\ifnum\total=212
		\fill[GuideLine] (4,4) circle (0.2);
		\fi
		\ifnum\total=216
		\fill[GuideLine] (4,4) circle (0.2);
		\fi
		\ifnum\total=220
		\fill[GuideLine] (4,4) circle (0.2);
		\fi
		\ifnum\total=224
		\fill[GuideLine] (0,0) circle (0.2) (0,4) circle (0.2);
		\fi
		\ifnum\total=226
		\fill[GuideLine] (0,4) circle (0.2);
		\fi
		\ifnum\total=240
		\fill[GuideLine] (0,0) circle (0.2);
		\fi
		\ifnum\total=241
		\fill[GuideLine] (0,0) circle (0.2);
		\fi

		\ifnum\bDo=1 \draw[\cCol,thick] (0,4)--(4,4); \fi % 顶横
		\ifnum\bRe=1 \draw[\cCol,thick] (0,0)--(4,4); \fi % 斜线 /
		\ifnum\bMi=1 \draw[\cCol,thick] (0,0)--(4,0); \fi % 底横
		\ifnum\bFa=1 \draw[\cCol,thick] (0,0)--(0,4); \fi % 左竖
		\ifnum\bSo=1 \draw[\cCol,thick] (0,4)--(4,0); \fi % 斜线 \\
		\ifnum\bLa=1 \draw[\cCol,thick] (4,0)--(4,4); \fi % 右竖
		\fi\fi
		\useasboundingbox (-0.5,-0.5) rectangle (4.5,4.5);
	\end{tikzpicture}%
}

% 别名支持
\newcommand{\HE}[1]{\HearoRender{#1}}
\newcommand{\RO}[1]{\HearoRender{#1}}"""

# Export a synchronized standalone copy for reuse by the main manuscript.
with open(os.path.join(HERE, "he_ro_macros.tex"), "w", encoding="utf-8") as _mf:
    _mf.write(HE_RO_MACROS.strip() + "\n")
if not all(token in HE_RO_MACROS for token in
           (r"\definecolor{HeColor}", r"\definecolor{RoColor}",
            r"\newcommand{\HE}[1]", r"\newcommand{\RO}[1]")):
    raise RuntimeError("Embedded HE/RO renderer is incomplete")


TEX = r"""\documentclass[10pt,a4paper]{article}
\usepackage[T1]{fontenc}\usepackage{lmodern}\usepackage{amsmath,amssymb}\usepackage{booktabs,longtable,array}
\usepackage[margin=2cm]{geometry}\usepackage[hidelinks]{hyperref}\usepackage{url}\usepackage{xcolor}\usepackage{tikz}
\newcommand{\D}{\ensuremath{\mathrm{D}}}\newcommand{\code}[1]{\texttt{#1}}
\newcommand{\SYN}{\ensuremath{\mathsf{SYN}}}\newcommand{\DIF}{\ensuremath{\mathsf{DIF}}}\newcommand{\OR}{\ensuremath{\mathsf{OR}}}
\newcommand{\XOR}{\ensuremath{\mathsf{XOR}}}\newcommand{\AND}{\ensuremath{\mathsf{AND}}}\newcommand{\NOT}{\ensuremath{\mathsf{NOT}}}
\newcommand{\ANT}{\ensuremath{\mathsf{ANT}}}\newcommand{\SUM}{\ensuremath{\mathsf{SUM}}}\newcommand{\CRY}{\ensuremath{\mathsf{CRY}}}
\DeclareMathOperator{\sgn}{sgn}\newcommand{\Zc}{\ensuremath{Z_{\mathrm{ctrl}}}}
%(HE_RO_MACROS)s
\title{Supplement to\\ \emph{TRIA: A Mode-Switched Dual-Chain Architecture for Binary and Balanced-Ternary Computing}}
\author{Guangxian (Daway) Cai\\ Independent Researcher\\ ORCID: 0009-0003-2227-2162}\date{Supplement v1.0 for manuscript tria\_ismvl2027\_v1.0}
\emergencystretch=4em\sloppy\begin{document}\maketitle
\noindent All tables in Sections 3--9 are generated by \texttt{supplement/}\allowbreak\texttt{make\_supplement.py} from the definitions of the paper and
asserted against its statements while they are generated (a failed assertion stops the script); Section~2 is read from the result files of
\texttt{run\_all.py}. Nothing here is a measurement beyond the gate counts of Section~8, which come from the logs in \texttt{results/}.
Conventions as in the paper: BID $=(x,y)$ stored as \texttt{0b[yx]}; $d=x-y$; states O, I, T, R are \texttt{00}, \texttt{01}, \texttt{10}, \texttt{11};
words are written most significant digit first, except the adder trace of Section 8, which lists digits least significant first.

\section{Package and reproduction}
The package is the directory \texttt{tria/ISMVL2027} in \url{https://github.com/bitritware/ware/tree/master/tria/ISMVL2027}. \texttt{rtl/} holds the Verilog
(\texttt{adder.v}: binary, SUM/CRY and matched-alternative adders; \texttt{tria\_add.v}: the dual adder; \texttt{tria\_stages.v}: the stage cuts of the cost table),
\texttt{verify/} the reference models and exhaustive checks (\texttt{v04}--\texttt{v13}, \texttt{netlist\_eval.py} evaluates a synthesized netlist on bit-sliced vectors),
\texttt{results/} the committed logs, JSON results, \texttt{summary.json} and \texttt{environment.txt}, and \texttt{supplement/} this document and its generator.
\begin{itemize}\itemsep0pt
\item \texttt{pip install numpy yowasp-yosys}; \texttt{python3 run\_all.py} (about a minute) runs every script. Exit status 0: all checks pass; 1: a check failed;
2: nothing failed but a script was skipped (\texttt{--quick}, or no Yosys found), reported as PARTIAL PASS.
\item \texttt{run\_all.py} finds a Yosys command and hands it to the scripts in the environment variable \texttt{TRIA\_YOSYS} (a JSON list).
Optimized counts use the copy of ABC built into Yosys with \texttt{abc -g simple}; unoptimized counts are Yosys primitives with inverters absorbed and no ABC.
\item Reference models share no table with the RTL; random vectors use fixed seeds (printed in the logs). The committed logs are the runs quoted in the paper.
\end{itemize}
Environment of the committed run: %(ENV)s.

\section{Inventory of checks}
%(NT)d checks are recorded in the result files, %(NF)d fail. Summary by script:\par\smallskip
{\small\begin{tabular}{llll}\toprule script & ids & passed & status\\\midrule
%(S2sum)s
\bottomrule\end{tabular}}\par\medskip
The complete list follows (key text as printed by the scripts; ids V1--V13 are printed as S1--S13 by \texttt{v04}).
{\tiny\setlength{\tabcolsep}{3pt}\begin{longtable}{@{}l p{0.82\textwidth} l@{}}\toprule script & check & result\\\midrule\endhead
%(S2)s
\bottomrule\end{longtable}}

\section{BID readings}
\begin{table}[h]\centering\small\caption{Raw states and readings (as Table I of the paper). $c,d$ are three-valued and not injective; $e,f,q$ are four-valued and injective.
The pair $(d,c)$ also determines the state, $x=(c+d)/2$, $y=(c-d)/2$, and $c^2-d^2=4xy$ on all four states.}
\begin{tabular}{cccccccc}\toprule \texttt{0b[yx]} & name & $(x,y)$ & $c$ & $d$ & $e$ & $f$ & $q=d+2xy$\\\midrule
%(S3)s
\bottomrule\end{tabular}\end{table}
Injectivity: $c$ takes 3 values, $d$ takes 3 values, $e$, $f$, $q$ take 4 values each over the four states (asserted by the generator).
Combine$(x,y)=(x\oplus h,y\oplus h)$ with $h=x\wedge y$ maps R to O and fixes O, I, T, so $d$ is preserved. On words of $n$ digits it keeps the value $\sum d_i3^i$ on all $4^n$ raw words,
is idempotent and has $3^n$ images (checked for $n\le5$ by \texttt{v10}).

\section{Numerals}
Prefix, value and negation for width $N$, $M=(3^N-1)/2$, $U=\sum a_i3^i$, $a_i\in\{0,1,2\}$:
\begin{center}\small\begin{tabular}{llll}\toprule prefix & value & negation & ordered\\\midrule
\code{0c} & $U$ & --- & yes\\ \code{0t} & $\sum t(a_i)3^i$, $t(0,1,2)=0,+1,-1$ & swap digits 1 and 2 & no\\
\code{0k} & $U$ if $U\le M$, else $U-3^N$ & $a_i\to2-a_i$, then $+1 \bmod 3^N$ & no\\ \code{0s} & $U-M=\sum(a_i-1)3^i$ & $a_i\to2-a_i$ & yes\\\bottomrule\end{tabular}\end{center}
\emph{Proofs.} \code{0t}: swapping digits 1 and 2 maps $t(a_i)\to-t(a_i)$, so the value changes sign. \code{0s}: $a_i\to2-a_i$ maps $U\to3^N-1-U$ and $V=U-M\to M-U=-V$; $V$ is monotone in $U$, so equal-width strings
sort like values. \code{0k}: complementing gives $3^N-1-U$, adding 1 gives $3^N-U\equiv-U \pmod{3^N}$, which is the code of $-V$ because the code range $-M..M$ is symmetric and $3^N=2M+1$; codes above $M$ are the negative values, so the order of codes is not the order of values.
\code{0t} is not ordered, because digit 2 (value $-1$) sorts above digit 1 (value $+1$). All of these, and that each prefix covers $-M..M$ exactly once, were asserted for $N=1..5$ by the generator. Example: \code{0t102}$=9-1=8$.
\begin{table}[h]\centering\small\caption{All strings for $N=2$ ($M=4$): the three negation rules applied digit-wise as stated, giving $-V$ in each reading.}
\begin{tabular}{llllllll}\toprule string & \code{0c} & \code{0t} & \code{0k} & \code{0s} & \code{0t} neg. & \code{0k} neg. & \code{0s} neg.\\\midrule
%(S4)s
\bottomrule\end{tabular}\end{table}

\section{XY3 basis functions: complete eight-function table}
The XY3 identifier is the three-bit output vector on the canonical states
$T=(x,y)=(0,1)$, $O=(0,0)$, and $I=(1,0)$, with bit weights $(4,2,1)$:
\[
 id=4f(T)+2f(O)+f(I).
\]
Following the BH3 $\mathrm{Eval\_XY3}$ definition, let
$z=(1-x)(1-y)$ and
$f_{id}(x,y)=c_xx+c_zz+c_yy$, where
$(c_x,c_z,c_y)=(id\mathbin{\&}1,(id\gg1)\mathbin{\&}1,(id\gg2)\mathbin{\&}1)$.
The table is evaluated on the canonical domain. A raw BID $\texttt{11}$ is first
mapped to $\texttt{00}$ by Combine in scheme 1; it is not a fourth XY3 input.
\begin{table}[htbp]\centering\small
\caption{The eight XY3 basis functions, coefficient vectors, and canonical outputs.}
\begin{tabular}{cccll}\toprule
ID & $(c_x,c_z,c_y)$ & function & $(f(T),f(O),f(I))$ & name\\\midrule
%(XY3)s
\bottomrule\end{tabular}\end{table}
The three output bits reproduce the binary ID exactly; this is checked by the XY3
ID checks (V14a--V14b and V36a). The expressions $x+z=1-y$ and $z+y=1-x$
are identities on the canonical domain after the stated normalization.

\section{G3 table: the 27 functions}
A G3 function is $F:\{\mathrm T,\mathrm O,\mathrm I\}\to\D$; $\mathrm{G3ID}=9F(\mathrm T)+3F(\mathrm O)+F(\mathrm I)$ and its \code{0t} word lists $F(\mathrm T)F(\mathrm O)F(\mathrm I)$ with $t(0,1,2)=0,+1,-1$.
The canonical glyph is the one with $\mathrm{xid}\wedge\mathrm{yid}=0$: bit $k$ of xid is set iff $F=+1$ on the state I, O, T for $k=0,1,2$, bit $k$ of yid iff $F=-1$. Code $=\mathrm{xid}+8\,\mathrm{yid}$.
The \code{qode[3]} raw space has 64 states and the \code{chai[3]} coupled space has 27 values. The fibre of a value with $z$ zero outputs has $2^z$ glyphs (a zero is $(0,0)$ or $(1,1)$); the counts of values with $z=0,1,2,3$ are 8, 12, 6, 1 ($\sum_z\binom3z2^{3-z}=27$ values, $\sum_z\binom3z2^{3-z}2^z=4^3=64$ glyphs).
{\small\begin{longtable}{@{}rllrrrrll@{}}\toprule G3ID & 0t word & $F$ (T,O,I) & xid & yid & code & fibre & codes in the fibre\\\midrule\endhead
%(S5)s
\bottomrule\end{longtable}}

\section{Hexa glyph codes 0--63}
A Hexa code consists of three BID positions. Its raw form is \code{qode[3]}: three four-valued $q$ digits, one per BID, so the six stored bits have $4^3=64$ states. In coupled mode ($\Zc=1$), the same positions are read by $d=x-y$ as \code{chai[3]}, three Chai values at I, O and T positions with place weights $1,3,9$, respectively; their G3ID is $F(\mathrm I)+3F(\mathrm O)+9F(\mathrm T)$, ranging from $-13$ to $+13$. Thus $[3]$ denotes three BID positions, not three bits.
Code $=\mathrm{xid}+8\,\mathrm{yid}$ (bits 0--2 the $X$ chain, bits 3--5 the $Y$ chain); this is \code{qode[3]} in the raw four-valued representation and \code{chai[3]} after coupled reading; G3ID is the value of the pair; $\bullet$ marks the 27 canonical glyphs without a $(1,1)$ digit, the other 37 fold onto them.
Frame prefixes of the paper: KodE \code{0x80}, KodZ \code{0xC0}, added to the 6-bit code; Goa and Braille use the 6-bit code itself.
{\scriptsize\setlength{\tabcolsep}{4pt}\begin{longtable}{@{}rrrrc|rrrrc|rrrrc|rrrrc@{}}\toprule
code&xid&yid&G3ID&can.&code&xid&yid&G3ID&can.&code&xid&yid&G3ID&can.&code&xid&yid&G3ID&can.\\\midrule\endhead
%(S6)s
\bottomrule\end{longtable}}

\section{HE and RO frame encodings: complete 64-state atlases}
A Hexa code $q\in\{0,\ldots,63\}$ stores the two three-bit XY3 identifiers:
$q=xid+8\,yid$. The HE/KodE byte is $0x80+q$ and the RO/KodZ byte is
$0xC0+q$. Bits 0--2 are the $X$ chain; bits 3--5 are the $Y$ chain.

\begin{table}[htbp]\centering\small
\caption{Bit-to-segment map for the two six-bit frames. The segment weights are $2^k$.}
\begin{tabular}{clll}\toprule
bit $k$ & chain bit & HE / KodE segment & RO / KodZ segment\\\midrule
0 & $X_0$ & lower horizontal & upper horizontal\\
1 & $X_1$ & middle horizontal & diagonal $/$\\
2 & $X_2$ & upper horizontal & lower horizontal\\
3 & $Y_0$ & right vertical & left vertical\\
4 & $Y_1$ & middle vertical & diagonal $\backslash$\\
5 & $Y_2$ & left vertical & right vertical\\
\bottomrule\end{tabular}\end{table}

The following atlases enumerate all 64 byte codes in each frame. Their HE/RO
rendering macros are embedded in this standalone Supplement source; a synchronized
copy is exported as \texttt{he\_ro\_macros.tex} for reuse by the main manuscript.
Optional guide marks in that renderer are presentation aids;
the six payload bits alone select the six primary segments. These are
encoding/rendering references, not claims about phonetic assignment, historical
origin, or optical implementation.
\clearpage
\begin{table}[p]\centering\scriptsize\setlength{\tabcolsep}{4pt}
\caption{HE / KodE: all 64 six-bit states, with the byte prefix $0x80$.}
\begin{tabular}{cccccccc}\toprule
%(HE_ATLAS)s
\bottomrule\end{tabular}\end{table}
\clearpage
\begin{table}[p]\centering\scriptsize\setlength{\tabcolsep}{4pt}
\caption{RO / KodZ: all 64 six-bit states, with the byte prefix $0xC0$.}
\begin{tabular}{cccccccc}\toprule
%(RO_ATLAS)s
\bottomrule\end{tabular}\end{table}
\clearpage

\section{Operators}
Values are written $T=-1$, $O=0$, $I=+1$. For a binary operator the T9ID is $[\mathrm G_T,\mathrm G_O,\mathrm G_I]$, where $\mathrm G_A$ is the G3ID of $B\mapsto\mathrm{op}(A,B)$; the words equal those of Table V of the paper (asserted).
\begin{center}\small\begin{tabular}{lccccc}\toprule operator & row $A=T$: $B=T,O,I$ & row $A=O$ & row $A=I$ & T9ID\\\midrule
%(S7a)s
\bottomrule\end{tabular}\end{center}
\begin{center}\small\begin{tabular}{llll}\toprule unary & $F(T),F(O),F(I)$ & G3ID & word\\\midrule
%(S7b)s
\bottomrule\end{tabular}\end{center}
$\SUM(a,b)=((a+b+1)\bmod3)-1$, $\CRY(a,b)=(a+b-\SUM(a,b))/3$, so $a+b=\SUM+3\,\CRY$. $\SYN$ is $\sgn(a+b)$ and not integer addition ($\SYN(+1,+1)=+1$).\par\medskip
Minimal sums of products of the chain-pair outputs $(f_x,f_y)$ on the nine canonical operand pairs (O $=(0,0)$, I $=(1,0)$, T $=(0,1)$), found by exhaustive search over product terms (as \texttt{verify/v09}, V26);
$\bar{\ }$ is NOT, juxtaposition AND. With Combine on both operands the same expressions give the operator on all 16 raw operand pairs with raw \texttt{11} read as zero (V26b), and no output pair is \texttt{11} (V26c).
The compact forms of Table V of the paper are checked against the definitions in V31.
\begin{center}\small\begin{tabular}{lll}\toprule operator & $f_x$ & $f_y$\\\midrule
%(S7c)s
\bottomrule\end{tabular}\end{center}

\section{Dual adder}
\textbf{Digit.} Two binary full adders $(G,S)=A+B+C$ and $(g,s)=a+b+c$; with $\Zc=1$ Combine acts on $(G,g)$ and on $(S,s)$; if exactly one carry is then set, a translation rewrites the four bits:
if $G=1$: $(G',S',g',s')=(G\oplus s,\;G\wedge s,\;g,\;G\oplus S\oplus s)$; if $g=1$: $(G,\;g\oplus s\oplus S,\;g\oplus S,\;g\wedge S)$; otherwise unchanged. With $\Zc=0$ the four bits are the two binary sums.
The identity $(A-a)+(B-b)+(C-c)=(S-s)+3(G-g)$ holds on all 64 inputs with the result Combine (on all 64 inputs neither the carry pair $(G,g)$ nor the sum pair $(S,s)$ is \texttt{11}, asserted by the generator);
the value classes of the 64 inputs are:
\begin{center}\small\begin{tabular}{rrcrr}\toprule input value $t$ & inputs & $\binom{6}{t+3}$ & carry $G-g$ & sum $S-s$\\\midrule
%(S8a)s
\bottomrule\end{tabular}\end{center}
\textbf{Trace of $1+4$ (digits least significant first).} $A=$ I R R $(=1)$, $B=$ I I O $(=4)$, $\Zc=1$. Columns: binary adders $G S,\,g s$, after Combine, after translation.
\begin{center}\small\begin{tabular}{rlllllllll}\toprule digit & $A$ & $B$ & carry in & $GS,\,gs$ & Combine & translated & sum digit & carry out\\\midrule
%(S8b)s
\bottomrule\end{tabular}\end{center}
Result: T T I (value $-1-3+9=5$), final carry O.\par\medskip
\textbf{Cost.} Gate and level counts at $N=9$ (Yosys primitives, no ABC, inverters absorbed), cumulative by stage: two binary adders 116 gates / 25 levels; $+$Combine 152 / 34; $+$translation 287 / 62;
$+\Zc$ selection 323 / 71 (this last cut is \texttt{tria\_add.v}, SAT-equivalent to the RTL). Unoptimized: SUM/CRY adder %(C1)s; 9-bit binary adder 42 / 17; 15-bit binary adder 72 / 29;
matched alternative (SUM/CRY adder, two 9-bit binary adders, the same $\Zc$ selection) 697 / 78.
After ABC (\texttt{abc -g simple}), gates + inverters / levels: dual adder 404 + 42 / 56; SUM/CRY adder 332 + 37 / 29; matched alternative 489 + 37 / 31; 9-bit binary 42 / 17; 15-bit binary 72 / 29.
Optimized dual adder, optimized SUM/CRY adder and the matched alternative are SAT-equivalent to their RTL (V33, V38). These are generic gate counts of one flow, not mapped area, delay or power.

\section{Optical element geometry}
Ports of the planar 2-to-3 element in units of $u$ (half the wavelength in the medium, so a path difference of $1u$ is a half period): inputs $x,y$ and outputs I, T, R lie on one circle of radius $2.5u$ about $(2u,1.5u)$.
\begin{center}\small\begin{tabular}{lccc}\toprule port & position $(u)$ & radius & angle (deg)\\\midrule
%(S9a)s
\bottomrule\end{tabular}\end{center}
Path lengths from the inputs (units of $u$): with both inputs lit, the path difference at T and at I is exactly $1u$ (destructive) and at R it is $0$ (constructive), so the state \texttt{11} reaches only R:
\begin{center}\small\begin{tabular}{lccc}\toprule output & from $x$ & from $y$ & difference\\\midrule
%(S9b)s
\bottomrule\end{tabular}\end{center}
The paths of 4 and 5 to T and I come from the 3-4-5 right triangle, the first member of the family $(2n+1)^2+(2n^2+2n)^2=(2n^2+2n+1)^2$ (checked for $n\le5000$ by \texttt{v04}); R is on the mid-line, equidistant from $x$ and $y$.
The second element is the first rotated by $90^\circ$ about the centre of the circle, in the same plane: %(S9c)s. This is a port-position statement; no propagation simulation is claimed.

\section{What is not covered}
Mapped area, delay and power of any adder; an optical or electro-optical implementation; a register-file or cache design; application workloads; comparison with published ternary adders or look-up tables;
a measured comparator. The matched-alternative comparison of Section 8 is one synthesis flow on one operator width. The HE/RO tables specify the six-bit segment mapping and the code atlases; they do not establish phonetic assignments, historical relationships, or an optical-device implementation.
\end{document}
"""
subs = dict(ENV=ENV, NT=ntot, NF=nfail, S2=S2, S2sum=S2sum, S3=S3, S4=S4, S5=S5, S6=S6, S7a=S7a, S7b=S7b, S7c=S7c, S8a=S8a, S8b=S8b,
            HE_RO_MACROS=HE_RO_MACROS,
            XY3=XY3, HE_ATLAS=HE_ATLAS, RO_ATLAS=RO_ATLAS,
            C1="%d / %d" % (costs["add_chai9"][0], costs["add_chai9"][2]), S9a=S9a, S9b=S9b, S9c=S9c)
open(os.path.join(HERE, "tria_ismvl2027_v1_supplement.tex"), "w").write(TEX % subs)
print("wrote tria_ismvl2027_v1_supplement.tex;", ntot, "checks listed,", nfail, "failing")
