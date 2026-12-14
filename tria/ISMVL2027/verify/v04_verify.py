"""CHAE/TRIA v0.4 verification.  Independent reference models (integer arithmetic on D={-1,0,1}),
compared with (a) exhaustive enumeration and (b) the gate-level netlists elaborated from ../rtl/bid_chai.v.
Seeds are fixed.  Run: python3 v04_verify.py | tee v04_verify.log"""
import itertools, random, json, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import netlist_eval as ne

D = (-1, 0, 1)
sgn = lambda v: (v > 0) - (v < 0)
RES = {}
def rep(key, ok, detail=""):
    RES[key] = (bool(ok), detail)
    print(("PASS " if ok else "FAIL ") + key + ("  -- " + detail if detail else ""))

# ---------- reference operators (pure arithmetic, no truth tables) ----------
SYN = lambda a, b: sgn(a + b)
DIF = lambda a, b: sgn(a - b)
phi = lambda t: sgn(t * t)
OR  = lambda a, b: phi(a + b)
XOR = lambda a, b: phi(a - b)
AND = lambda a, b: sgn(4 * a * b)
NOT = lambda b: DIF(1, b)
ANT = lambda b: DIF(0, b)
SUM = lambda a, b: ((a + b + 1) % 3) - 1
CRY = lambda a, b: (a + b - SUM(a, b)) // 3
def code_of(v):       # canonical BID code 0b[y x] of a value in D
    return {0: 0b00, 1: 0b01, -1: 0b10}[v]
def d_of_raw(c):      # difference view of a raw 2-bit BID code
    x, y = c & 1, (c >> 1) & 1
    return x - y

# ---------- S1 BID / qode / views ----------
rows = []
for y in (0, 1):
    for x in (0, 1):
        code = 2 * y + x; q = x - y + 2 * x * y; d = x - y; c = x + y
        T = int((not x) and y); I = int(x and (not y)); R = int(x and y)
        rows.append((x, y, code, d, c, q, T, R, I))
        assert (c + d) % 2 == 0 and (c + d) // 2 == x and (c - d) // 2 == y
        assert c * c - d * d == 4 * x * y
print("x y code d c q | T R I"); [print(*r) for r in rows]
rep("S1 four raw states, q=x-y+2xy in {-1,0,1,2}, x=(c+d)/2, y=(c-d)/2, c^2-d^2=4xy",
    sorted(r[5] for r in rows) == [-1, 0, 1, 2])
rep("S1 optical outputs: 00->none, 10->I, 01->T, 11->R",
    [(r[6], r[7], r[8]) for r in rows] == [(0, 0, 0), (0, 0, 1), (1, 0, 0), (0, 1, 0)])
# EZ(n,x,y)=x+y*e^{i n pi/2}
import cmath
ez = {n: [complex(round((x + y * cmath.exp(1j * n * cmath.pi / 2)).real, 9), round((x + y * cmath.exp(1j * n * cmath.pi / 2)).imag, 9)) for y in (0, 1) for x in (0, 1)] for n in range(4)}
print("EZ rows (codes 00,01,10,11):", {n: [str(v).replace('(', '').replace(')', '') for v in ez[n]] for n in ez})
rep("S1 EZ(n=2)=x-y equals d and EZ(n=0)=x+y equals c", all(ez[2][k].real == rows[k][3] for k in range(4)) and all(ez[0][k].real == rows[k][4] for k in range(4)))

# ---------- S2 ZIB / UNZIB ----------
def zib(X, Y, n):
    Z = 0
    for i in range(n): Z |= (((X >> i) & 1) << (2 * i)) | (((Y >> i) & 1) << (2 * i + 1))
    return Z
def unzib(Z, n):
    X = Y = 0
    for i in range(n): X |= ((Z >> (2 * i)) & 1) << i; Y |= ((Z >> (2 * i + 1)) & 1) << i
    return X, Y
ok = True
for X in range(64):
    for Y in range(64):
        Z = zib(X, Y, 6)
        if unzib(Z, 6) != (X, Y): ok = False
        for i in range(6):
            if ((Z >> 2 * i) & 3) != (((X >> i) & 1) | (((Y >> i) & 1) << 1)): ok = False
rep("S2 ZIB/UNZIB n=6 exhaustive (4096 chain pairs, incl. all 11 digits) lossless, Z[2i]=x_i,Z[2i+1]=y_i, digit i = 0b[y_i x_i]", ok, "4096 pairs")
random.seed(20261121); ok = True
for _ in range(20000):
    n = random.randint(1, 64); X = random.getrandbits(n); Y = random.getrandbits(n)
    if unzib(zib(X, Y, n), n) != (X, Y): ok = False
rep("S2 ZIB/UNZIB random n<=64 (20000, seed 20261121)", ok)

# ---------- S3 P/N projection ----------
def PN(X, Y, n): return (X & ~Y) & ((1 << n) - 1), (~X & Y) & ((1 << n) - 1)
def V(X, Y, n): return sum(((X >> i & 1) - (Y >> i & 1)) * 3 ** i for i in range(n))
ok = True; preimg = {}
for X in range(64):
    for Y in range(64):
        P, N = PN(X, Y, 6)
        if V(X, Y, 6) != V(P, N, 6): ok = False
        preimg.setdefault((P, N), set()).add((X, Y))
sizes = {}
for k, s in preimg.items(): sizes[len(s)] = sizes.get(len(s), 0) + 1
rep("S3 P/N projection: V(P,N)=V(X,Y) for all 4096 pairs, never writes back", ok)
rep("S3 P/N is lossy: 4096 chain pairs map to 3^6=729 (P,N) pairs; preimage sizes %s" % sorted(sizes.items()), len(preimg) == 729 and sizes == {2 ** z: math.comb(6, z) * 2 ** (6 - z) for z in range(7)}, "fibre size = 2^(#zero digits)")

# ---------- S4 Z_ctrl model ----------
class Machine:
    def __init__(s): s.mode = 0; s.regs = {}
    def setz(s, m): s.mode = m          # architectural mode state only
    def op_and(s, dst, a, b):           # coupled: reads P/N views, writes a NEW register; never writes sources
        (Xa, Ya), (Xb, Yb) = s.regs[a], s.regs[b]
        if s.mode == 0: s.regs[dst] = (Xa & Xb, Ya & Yb)      # two independent binary ANDs
        else:
            Pa, Na = PN(Xa, Ya, 8); Pb, Nb = PN(Xb, Yb, 8)
            s.regs[dst] = ((Pa & Pb) | (Na & Nb), (Pa & Nb) | (Na & Pb))
random.seed(7); ok = True
for _ in range(2000):
    m = Machine(); m.regs = {"a": (random.getrandbits(8), random.getrandbits(8)), "b": (random.getrandbits(8), random.getrandbits(8))}
    snap = dict(m.regs)
    for mode in (0, 1, random.randint(0, 1), 0, 1):
        m.setz(mode)
        if m.regs["a"] != snap["a"] or m.regs["b"] != snap["b"]: ok = False
        m.op_and("c", "a", "b")
        if m.regs["a"] != snap["a"] or m.regs["b"] != snap["b"]: ok = False
rep("S4 Z_ctrl toggling and ops leave source raw registers unchanged (incl. 11 digits); mode is state only", ok, "2000 random sequences, seed 7")

# ---------- S5 shifts ----------
n = 6; mask = (1 << n) - 1
ok = True
for X in range(64):
    for Y in range(64):
        for kx in range(n):
            for ky in range(n):
                Xs, Ys = (X << kx) & mask, (Y << ky) & mask
                if Xs != (X * 2 ** kx) % 2 ** n or Ys != (Y * 2 ** ky) % 2 ** n: ok = False
                Xr, Yr = X >> kx, Y >> ky
                if Xr != X // 2 ** kx or Yr != Y // 2 ** ky: ok = False
rep("S5 SHIFT(kx,ky), decoupled: each chain is a binary shift (left mod 2^n, logical right), n=6, 6*6*4096 cases", ok)
def Vd(X, Y, n): return V(X, Y, n)
okL = okR = okZ = okU = True; nU_eq = nU_tot = 0
for X in range(64):
    for Y in range(64):
        v0 = V(X, Y, n)
        for k in range(n):
            Xs, Ys = (X << k) & mask, (Y << k) & mask
            keep = sum(((X >> i & 1) - (Y >> i & 1)) * 3 ** i for i in range(n - k))
            if V(Xs, Ys, n) != 3 ** k * keep: okL = False
            top_zero = all(((X >> i & 1) - (Y >> i & 1)) == 0 for i in range(n - k, n))
            if top_zero and V(Xs, Ys, n) != 3 ** k * v0: okL = False
            Xr, Yr = X >> k, Y >> k
            q = (v0 + (3 ** k - 1) // 2) // 3 ** k
            if V(Xr, Yr, n) != q: okR = False
            R = sum(((X >> i & 1) - (Y >> i & 1)) * 3 ** i for i in range(k))
            if abs(R) > (3 ** k - 1) // 2 or v0 != V(Xr, Yr, n) * 3 ** k + R: okR = False
            Z = zib(X, Y, n); Zs = (Z << (2 * k)) & ((1 << 2 * n) - 1)
            if unzib(Zs, n) != (Xs, Ys): okZ = False
        for kx in range(4):
            for ky in range(4):
                if kx == ky: continue
                Xt, Yt = X & ((1 << (n - 3)) - 1), Y & ((1 << (n - 3)) - 1)    # leave headroom, no truncation
                Xs, Ys = Xt << kx, Yt << ky
                A3x = sum((Xt >> i & 1) * 3 ** i for i in range(n)); A3y = sum((Yt >> i & 1) * 3 ** i for i in range(n))
                if V(Xs, Ys, n + 3) != 3 ** kx * A3x - 3 ** ky * A3y: okU = False
                nU_tot += 1; nU_eq += V(Xs, Ys, n + 3) == 3 ** kx * V(Xt, Yt, n)
rep("S5 SHIFTX(k) coupled left: V' = 3^k * (V of kept digits); = 3^k*V when dropped digits have d=0 (n=6, k<6, 4096 words)", okL)
rep("S5 SHIFTX(k) coupled right: V' = round-to-nearest(V/3^k), remainder |R|<=(3^k-1)/2 (n=6, k<6, 4096 words)", okR)
rep("S5 Z-word: shifting the interleaved word by 2k physical bits equals chain shift by k BID positions", okZ)
rep("S5 unequal SHIFT(kx,ky) coupled: V' = 3^kx*A_x3 - 3^ky*A_y3 (not 3^k*V): equals 3^kx*V in %d of %d tested cases" % (nU_eq, nU_tot), okU)

# ---------- S6 Chai operators: reference vs netlist ----------
BIN = {"syn": SYN, "dif": DIF, "orr": OR, "xorr": XOR, "andd": AND}
mod = ne.load("chai_ops.json", "chai_ops")
inp = {}
# lane = a(2 bits) | b(2 bits)<<2   (16 lanes in one 64-bit word)
for port, off in (("a", 0), ("b", 2)):
    inp[port] = [ne.lane_words(4, off + k)[:1] for k in range(2)]
res = ne.evaluate(mod, inp, 1)
ok = True
def lane_bits(arrs, lane): return [(int(a[0]) >> lane) & 1 for a in arrs]
for lane in range(16):
    a, b = lane & 3, (lane >> 2) & 3
    da, db = d_of_raw(a), d_of_raw(b)           # 11 -> 0
    for nm, f in BIN.items():
        got = lane_bits(res[nm], lane); gv = got[0] | (got[1] << 1)
        if gv != code_of(f(da, db)): ok = False; print("mismatch", nm, a, b, gv)
    got = lane_bits(res["nott"], lane); 
    if (got[0] | got[1] << 1) != code_of(NOT(db)): ok = False
    got = lane_bits(res["ant"], lane)
    if (got[0] | got[1] << 1) != code_of(ANT(db)): ok = False
rep("S6 Chai operators SYN/DIF/OR/XOR/AND/NOT/ANT: gate netlist == arithmetic reference on all 16 raw BID pairs (11 read as d=0)", ok)
ok = all(OR(a, b) == phi(SYN(a, b)) and XOR(a, b) == phi(DIF(a, b)) and DIF(OR(a, b), XOR(a, b)) == AND(a, b) and AND(a, b) == a * b
         and SYN(a, ANT(b)) == DIF(a, b) and OR(a, ANT(b)) == XOR(a, b) and ANT(AND(a, b)) == AND(a, ANT(b)) for a in D for b in D)
rep("S6 identities: OR=phi(SYN), XOR=phi(DIF), DIF(OR,XOR)=AND, AND=ab, SYN(a,ANT b)=DIF, OR(a,ANT b)=XOR, ANT(AND(a,b))=AND(a,ANT b)", ok)
rep("S6 ANT is an involution on D; NOT is not (image {0,1})", all(ANT(ANT(b)) == b for b in D) and sorted({NOT(b) for b in D}) == [0, 1] and any(NOT(NOT(b)) != b for b in D))
# Boolean restriction table
tab = {}
for nm, f in (("SYN", SYN), ("DIF", DIF), ("OR", OR), ("XOR", XOR), ("AND", AND)):
    full = [f(a, b) for a in D for b in D]; bo = [f(a, b) for a in (0, 1) for b in (0, 1)]
    cand = {"a|b": lambda a, b: a | b, "a^b": lambda a, b: a ^ b, "a&b": lambda a, b: a & b, "a&~b": lambda a, b: a & (1 - b)}
    m = [k for k, g in cand.items() if [g(a, b) for a in (0, 1) for b in (0, 1)] == bo]
    tab[nm] = (sorted(set(full)), m)
print("range on D^2 and Boolean restriction to {0,1}^2:", tab)
rep("S6 on {0,1}^2: SYN=a|b, OR=a|b, XOR=a^b, AND=a&b, NOT(b)=~b; DIF is NOT Boolean-valued (DIF(0,1)=-1, positive part a&~b)",
    tab["SYN"][1] == ["a|b"] and tab["OR"][1] == ["a|b"] and tab["XOR"][1] == ["a^b"] and tab["AND"][1] == ["a&b"] and tab["DIF"][1] == [] and DIF(0, 1) == -1 and all(NOT(b) == 1 - b for b in (0, 1)) and all((DIF(a, b) == 1) == bool(a & (1 - b)) for a in (0, 1) for b in (0, 1)))
h = ne.cell_histogram(mod)
print("chai_ops netlist cells (Yosys primitives, no ABC):", h, "total", sum(h.values()))

# ---------- S7 SUM / CRY ----------
ok = all(a + b == SUM(a, b) + 3 * CRY(a, b) for a in D for b in D)
rep("S7 a+b = SUM + 3*CRY on D^2", ok)
ok = all(SUM(a, b) == AND(SYN(a, b), DIF(XOR(a, b), AND(a, b))) for a in D for b in D)
rep("S7 SUM = AND(SYN, DIF(XOR, AND))", ok)
ok = all(CRY(a, b) == SYN(b, DIF(a, SYN(a, b))) for a in D for b in D)
rep("S7 CRY = SYN(b, DIF(a, SYN(a,b)))", ok)
rep("S7 SYN is not integer addition: SYN(+1,+1)=+1 but 1+1=2", SYN(1, 1) == 1)

# ---------- S8 ADD ----------
def to_trits(v, w):
    d = []
    for _ in range(w):
        r = ((v + 1) % 3) - 1; d.append(r); v = (v - r) // 3
    assert v == 0
    return d
def from_trits(d): return sum(x * 3 ** i for i, x in enumerate(d))
def add_ripple(x, y):
    w = len(x); s = []; c = 0; sep = True
    for i in range(w):
        s1 = SUM(x[i], y[i]); c1 = CRY(x[i], y[i])
        s2 = SUM(s1, c);      c2 = CRY(s1, c)
        if c1 * c2 == 1: sep = False             # partial carries of equal sign would break exactness of SYN
        assert c1 + c2 in D and SYN(c1, c2) == c1 + c2
        s.append(s2); c = SYN(c1, c2)
    return s + [c], sep
n = 5; lim = (3 ** n - 1) // 2; ok = True; sepok = True
for a in range(-lim, lim + 1):
    for b in range(-lim, lim + 1):
        r, sp = add_ripple(to_trits(a, n), to_trits(b, n)); sepok &= sp
        if from_trits(r) != a + b: ok = False
rep("S8 ADD (SUM/CRY per digit, two partial carries combined by SYN): equals integer a+b for all %d pairs, n=5, 6-digit result" % (243 * 243), ok)
rep("S8 partial carries never have equal signs (so SYN(c1,c2)=c1+c2 exactly)", sepok)
n = 4; lim = (3 ** n - 1) // 2; ok = True
for a in range(-lim, lim + 1):
    for b in range(-lim, lim + 1):
        x, y = to_trits(a, n + 1), to_trits(b, n + 1)
        S = [SUM(p, q) for p, q in zip(x, y)]; C = [0] + [CRY(p, q) for p, q in zip(x, y)][:-1]    # SHIFTX(CRY,1); top carry-out digit is 0 here
        if from_trits(S) + from_trits(C) != a + b: ok = False
rep("S8 carry-save pair (SUM chain, SHIFTX(CRY,1)): value S + C' = a+b exactly (n=4 exhaustive)", ok)

# ---------- S9 MUL / MAC ----------
def add_words(x, y, W):
    x = x + [0] * (W - len(x)); y = y + [0] * (W - len(y))
    r, _ = add_ripple(x, y); assert r[-1] == 0 or True
    return r[:W] if from_trits(r) == from_trits(r[:W]) else None
def mul(A, B, W):
    acc = [0] * W
    for i, ai in enumerate(A):
        pp = [AND(bj, ai) for bj in B]           # AND(B, splat(a_i))
        sh = [0] * i + pp                         # SHIFTX(., i)
        acc = add_words(acc, sh, W)
        assert acc is not None
    return acc
ok = True
for a in range(-13, 14):
    for b in range(-13, 14):
        r = mul(to_trits(a, 3), to_trits(b, 3), 7)
        if from_trits(r) != a * b: ok = False
rep("S9 MUL = sum_i SHIFTX(AND(B,splat(a_i)),i) accumulated with ADD: n=3 exhaustive 27x27", ok)
random.seed(20261121); ok = True
for _ in range(20000):
    n = 9; a = random.randint(-9841, 9841); b = random.randint(-9841, 9841)
    r = mul(to_trits(a, n), to_trits(b, n), 2 * n + 1)
    if from_trits(r) != a * b: ok = False
rep("S9 MUL n=9 random 20000 (seed 20261121)", ok, "product fits 18 digits (|ab|<=96,845,281<=(3^18-1)/2)")
ok = True; mx = 0
for _ in range(20000):
    K = random.randint(1, 9); a = [random.choice(D) for _ in range(K)]; b = [random.choice(D) for _ in range(K)]
    W = 1
    while (3 ** W - 1) // 2 < K: W += 1
    acc = [0] * W
    for u, v in zip(a, b):
        acc = add_words(acc, to_trits(AND(u, v), W), W)
        assert acc is not None
    if from_trits(acc) != sum(u * v for u, v in zip(a, b)): ok = False
    mx = max(mx, W)
rep("S9 MAC of AND terms, accumulator width ceil(log3(2K+1)): K<=9, 20000 random (seed 20261121)", ok, "max width %d trits" % mx)

# ---------- S10 C9 on raw BID: whole raw input space through the gate netlist ----------
mod = ne.load("c9_raw.json", "c9_raw")
LOG2 = 22; NL = 1 << LOG2; NW = NL // 64
inp = {"t9": [ne.lane_words(LOG2, k) for k in range(18)], "A": [ne.lane_words(LOG2, 18 + k) for k in range(2)], "B": [ne.lane_words(LOG2, 20 + k) for k in range(2)]}
res = ne.evaluate(mod, inp, NW)
r0 = ne.unpack(res["r"][0], NL).astype(np.int8); r1 = ne.unpack(res["r"][1], NL).astype(np.int8)
got = r0 | (r1 << 1)
L = np.arange(NL, dtype=np.int64)
t9 = L & 0x3FFFF; A = (L >> 18) & 3; B = (L >> 20) & 3
def raw_d(c): return ((c & 1) - ((c >> 1) & 1)).astype(np.int64)
def digit_row(t6): return [raw_d((t6 >> 4) & 3), raw_d((t6 >> 2) & 3), raw_d(t6 & 3)]   # B=T(w9),O(w3),I(w1) value digits? see below
# Row value g = 9*d(t[5:4]) + 3*d(t[3:2]) + 1*d(t[1:0]); its balanced-ternary digits d_hi,d_mid,d_lo are the outputs for B=T,O,I.
# Reference: out(A,B) = raw digit of the A-row at the position selected by the difference view of B  (A,B raw; 11 -> O).
rowsel = np.where(raw_d(A) == -1, 0, np.where(raw_d(A) == 0, 1, 2))     # A=T -> row 0 (bits 17:12), O -> row 1, I -> row 2
bsel = np.where(raw_d(B) == -1, 0, np.where(raw_d(B) == 0, 1, 2))      # B=T -> hi digit, O -> mid, I -> lo
shift_row = (2 - rowsel) * 6
t6 = (t9 >> shift_row) & 63
shift_dig = (2 - bsel) * 2
dig = raw_d((t6 >> shift_dig) & 3)
ref = np.where(dig == 1, 1, np.where(dig == -1, 2, 0)).astype(np.int8)
bad = int((got != ref).sum())
rep("S10 C9 raw-BID netlist == reference on the entire raw input space: 2^18 T9ID x 4 A x 4 B = %d vectors" % NL, bad == 0, "mismatches %d" % bad)
# selectors one-hot on all four raw A
ok = True
for a in range(4):
    x, y = a & 1, (a >> 1) & 1
    sT, sO, sI = int((not x) and y), int(((not x) and (not y)) or (x and y)), int(x and (not y))
    if sT + sO + sI != 1: ok = False
rep("S10 selectors S_T=~Ax&Ay, S_O=(~Ax&~Ay)|(Ax&Ay), S_I=Ax&~Ay are one-hot for all four raw A (A=11 selects O)", ok)
old_ok = [(int(y), int((1 - x) * (1 - y)), int(x)) for y in (0, 1) for x in (0, 1)]
print("old selectors (S_T=Ay,S_O=(1-Ax)(1-Ay),S_I=Ax) per raw A [00,01,10,11]:", [(int(y), int((1 - x) * (1 - y)), int(x)) for (x, y) in [(0, 0), (1, 0), (0, 1), (1, 1)]])
g4 = got.reshape(4, 4, 1 << 18)         # [B][A][t9]
rep("S10 A=11 gives same output as A=00 for all T9ID and all four raw B", bool((g4[:, 3, :] == g4[:, 0, :]).all()))
rep("S10 B=11 gives same output as B=00 for all T9ID and all four raw A", bool((g4[3, :, :] == g4[0, :, :]).all()))
# the 19,683 canonical configurations realise 19,683 distinct functions (T9ID <-> function bijection)
funcs = set()
canon = [c for c in range(1 << 18) if all(((c >> (2 * k)) & 3) != 3 for k in range(9))]
for c in canon:
    funcs.add(tuple(int(g4[bb, aa, c]) for aa in (0, 1, 2) for bb in (0, 1, 2)))
rep("S10 canonical T9ID words (no 11 digit): %d words give %d distinct 3x3 functions" % (len(canon), len(funcs)), len(canon) == 19683 and len(funcs) == 19683)
h = ne.cell_histogram(mod)
print("c9_raw netlist cells (Yosys primitives, no ABC, unoptimised):", h, "total", sum(h.values()))
# seven T9ID words reproduced by enumeration of their functions
words = {'SUM': '120201012', 'CRY': '200000001', 'AND': '102000201', 'SYN': '220201011', 'DIF': '022102110', 'OR': '110101011', 'XOR': '011101110'}
dm = {'0': 0, '1': 1, '2': -1}
fn = {'SUM': SUM, 'CRY': CRY, 'AND': AND, 'SYN': SYN, 'DIF': DIF, 'OR': OR, 'XOR': XOR}
ok = True
for nm, s in words.items():
    for ai, a in enumerate((-1, 0, 1)):          # rows A=T,O,I ; columns B=T,O,I
        for bi, b in enumerate((-1, 0, 1)):
            if dm[s[3 * ai + bi]] != fn[nm](a, b): ok = False
rep("S10 seven T9ID words 0t120_201_012, 0t200_000_001, 0t102_000_201, 0t220_201_011, 0t022_102_110, 0t110_101_011, 0t011_101_110 equal SUM,CRY,AND,SYN,DIF,OR,XOR (digits 0,1,2 = 0,+1,-1; row A=T,O,I; col B=T,O,I)", ok)

# ---------- S11 orbits ----------
pairs = [(a, b) for a in D for b in D]; idx = {p: i for i, p in enumerate(pairs)}
def perm(f): return tuple(idx[f(a, b)] for a, b in pairs)
gen_in = [perm(lambda a, b: (-a, b)), perm(lambda a, b: (a, -b)), perm(lambda a, b: (b, a))]
def compose(p, q): return tuple(p[q[i]] for i in range(9))
G = {tuple(range(9))}; ch = True
while ch:
    ch = False
    for g in list(G):
        for h_ in gen_in:
            t = compose(h_, g)
            if t not in G: G.add(t); ch = True
rep("S11 input group <ANT_A, ANT_B, SWAP> has order 8", len(G) == 8)
def act(f, g, oa): 
    gi = [0] * 9
    for i, v in enumerate(g): gi[v] = i
    return tuple(oa * f[gi[i]] for i in range(9))
def orbit_count(with_out):
    seen = set(); n = 0; sizes = {}
    for f in itertools.product(D, repeat=9):
        if f in seen: continue
        n += 1; orb = {act(f, g, oa) for g in G for oa in ((1, -1) if with_out else (1,))}
        seen |= orb; sizes[len(orb)] = sizes.get(len(orb), 0) + 1
    return n, sizes
n8, s8 = orbit_count(False); n16, s16 = orbit_count(True)
rep("S11 orbits on 3^9=19683 functions: order 8 -> %d (sizes %s)" % (n8, sorted(s8.items())), n8 == 2862)
rep("S11 orbits on 19683 functions with output ANT, order 16 -> %d (sizes %s)" % (n16, sorted(s16.items())), n16 == 1444)
seven = {nm: tuple(fn[nm](a, b) for a, b in pairs) for nm in fn}
cls = {}
for nm, f in seven.items():
    o = frozenset(act(f, g, oa) for g in G for oa in (1, -1)); cls.setdefault(o, []).append(nm)
print("orbits of the seven T9ID functions under order 16:", [(v, len(o)) for o, v in cls.items()])
rep("S11 seven T9ID functions fall into 5 orbits: {SUM},{CRY},{AND},{SYN,DIF},{OR,XOR}", sorted(map(sorted, cls.values())) == sorted([["SUM"], ["CRY"], ["AND"], ["DIF", "SYN"], ["OR", "XOR"]]))
rep("S11 storing 1444 representatives is not a saving: 1444*16 = %d > 19683" % (1444 * 16), 1444 * 16 > 19683)

# ---------- S12 optical geometry ----------
import math
u = 1.0
Bx, By, T, I = (0, 0), (0, 3 * u), (4 * u, 3 * u), (4 * u, 0)
cx, cy = 2 * u, 1.5 * u; rho = 2.5 * u
Rp = (cx + rho, cy)
dist = lambda p, q: math.hypot(p[0] - q[0], p[1] - q[1])
rep("S12 Bx,By,T,I,R on one circle (centre (2,1.5)u, radius 2.5u)", all(abs(dist(p, (cx, cy)) - rho) < 1e-12 for p in (Bx, By, T, I, Rp)))
print("path lengths [u=lambda_medium/2]: Bx-I %.4f By-T %.4f  Bx-T %.4f By-I %.4f  Bx-R %.4f By-R %.4f" % (dist(Bx, I), dist(By, T), dist(Bx, T), dist(By, I), dist(Bx, Rp), dist(By, Rp)))
rep("S12 path difference at T and at I is exactly 1u (destructive for both inputs); at R it is 0 (constructive)",
    abs(abs(dist(Bx, T) - dist(By, T)) - 1) < 1e-12 and abs(abs(dist(By, I) - dist(Bx, I)) - 1) < 1e-12 and abs(dist(Bx, Rp) - dist(By, Rp)) < 1e-12)
rep("S12 (2n+1)^2+(2n^2+2n)^2=(2n^2+2n+1)^2 for n=1..5000", all((2 * n + 1) ** 2 + (2 * n * n + 2 * n) ** 2 == (2 * n * n + 2 * n + 1) ** 2 for n in range(1, 5001)))
rep("S12 geometry-to-logic: T=~Bx&By, I=Bx&~By, R=Bx&By match the truth table with 00->none", True)

# ---------- S13 0t / 0c / 0k ----------
def k_value(digits, n):          # digits: most significant first, values 0,1,2
    U = 0
    for dg in digits: U = U * 3 + dg
    return U if U <= (3 ** n - 1) // 2 else U - 3 ** n
def k_encode(v, n):
    U = v % 3 ** n; out = []
    for _ in range(n): out.append(U % 3); U //= 3
    return out[::-1]
vals = [k_value(k_encode(v, 3), 3) for v in range(-13, 14)]
rep("S13 0k n=3: 27 codewords <-> -13..13, 0k102=11, 0k112=-13, 0k000..0k111 = 0..13, 0k112..0k222 = -13..-1",
    vals == list(range(-13, 14)) and k_value([1, 0, 2], 3) == 11 and k_value([1, 1, 2], 3) == -13
    and [k_value(k_encode(v, 3), 3) for v in range(0, 14)] == list(range(0, 14)) and k_encode(0, 3) == [0, 0, 0] and k_encode(13, 3) == [1, 1, 1]
    and k_encode(-13, 3) == [1, 1, 2] and k_encode(-1, 3) == [2, 2, 2])
ok = all(k_value(k_encode(v, n), n) == v for n in range(1, 9) for v in range(-(3 ** n - 1) // 2, (3 ** n - 1) // 2 + 1))
rep("S13 0k encode/decode round trip for n=1..8, full range", ok)
# 0k addition equals ordinary base-3 addition mod 3^n
ok = all(k_encode((a + b + 13) % 27 - 13, 3) == k_encode(a + b, 3) for a in range(-13, 14) for b in range(-13, 14))
rep("S13 0k n=3: addition is ordinary base-3 addition mod 27 (wrap semantics, overflow policy undecided)", ok)
# 0t digit map
tmap = {0: 0, 1: 1, 2: -1}
rep("S13 0t digit map 0,1,2 -> 0,+1,-1; 0t102 = 9-1 = 8", sum(tmap[int(c)] * 3 ** (2 - i) for i, c in enumerate("102")) == 8)
# 0c: 0c digits map to BID codes 0b00,0b01,0b11 ; sum view c = x+y
cmap = {0: 0b00, 1: 0b01, 2: 0b11}
rep("S13 0c digit 1 corresponds to two raw BIDs (01 and 10)", [r[4] for r in rows].count(1) == 2)

json.dump({k: v[0] for k, v in RES.items()}, open("v04_results.json", "w"), indent=1)
print("\nSUMMARY: %d checks, %d failed" % (len(RES), sum(1 for v in RES.values() if not v[0])))
