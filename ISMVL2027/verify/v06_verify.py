"""TRIA v0.6 checks V14-V20 (specification-aligned XY3/G3/C9, T9ID, the specification's dual-adder flow, SHIFT).
References are independent integer models; gate-level netlists are elaborated from ../rtl with Yosys (no ABC).
The v0.4 package (47 checks, V1-V13) is kept unchanged and run separately.
Run:  python3 v06_verify.py | tee v06_verify.log"""
import itertools, random, subprocess, os, sys, json
import numpy as np
YOSYS = json.loads(os.environ["TRIA_YOSYS"]) if "TRIA_YOSYS" in os.environ else ["yowasp-yosys"]   # set by run_all.py
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import netlist_eval as ne
rtl = os.path.join(here, "..", "rtl")
RES = {}
def rep(key, ok, detail=""):
    RES[key] = (bool(ok), detail)
    print(("PASS " if ok else "FAIL ") + key + (("  -- " + detail) if detail else ""))
sgn = lambda v: (v > 0) - (v < 0)
D = (-1, 0, 1)
rng = random.Random(20261126); nrng = np.random.default_rng(20261126)
T_, O_, I_ = 0, 1, 2            # canonical state index order [T,O,I]
STATES = {"T": (0, 1), "O": (0, 0), "I": (1, 0)}           # (x,y);  BID code 0b[yx]: T=10, O=00, I=01
D_OF = {"T": -1, "O": 0, "I": 1}

# ======================= V14  XY3 (specification Verilog) =======================
def xy3(idv, x, y):
    return [0, x, int(not (x | y)), int(not y), y, x | y, int(not x), 1][idv]
ok = all(xy3(i, *STATES[s]) == (i >> {"T": 2, "O": 1, "I": 0}[s]) & 1 for i in range(8) for s in "TOI")
rep("V14a XY3: 8 Boolean functions of the input BID; on the canonical states T,O,I the output equals bit 2,1,0 of id (id = subset mask with weights 4,2,1)", ok, "8 ids x 3 states")
rep("V14b XY3 ids are 3-bit binary numbers (2^3 = 8 configurations), 8 distinct functions of (x,y)",
    len({tuple(xy3(i, x, y) for x in (0, 1) for y in (0, 1)) for i in range(8)}) == 8)
# 2to3 element ports (T,R,I) and detectors
port = lambda x, y: (int((not x) and y), int(x and y), int(x and (not y)))
rep("V14c 2to3 ports T=~x&y, R=x&y, I=x&~y: 00->000, 01(x=1)->I, 10->T, 11->R; injective; O = NOR(T,R,I) = NOR(x,y) on all four inputs",
    [port(0, 0), port(1, 0), port(0, 1), port(1, 1)] == [(0, 0, 0), (0, 0, 1), (1, 0, 0), (0, 1, 0)]
    and all((int(not (port(x, y)[0] | port(x, y)[1] | port(x, y)[2]))) == int(not (x | y)) for x in (0, 1) for y in (0, 1)))
det = {"T": lambda x, y: port(x, y)[0], "I": lambda x, y: port(x, y)[2], "O": lambda x, y: int(not (x | y))}
ok = True
for i in range(8):
    sel = [s for s, b in (("T", 4), ("O", 2), ("I", 1)) if i & b]
    for s in "TOI":
        x, y = STATES[s]; ok &= (xy3(i, x, y) == int(any(det[t](x, y) for t in sel)))
rep("V14d on the canonical states every XY3 function is the OR of the detectors named by its id bits (T,I are 2to3 ports, O = NOR)", ok)
ones11 = [i for i in range(8) if xy3(i, 1, 1)]
print(f"   specification XY3 at raw (1,1) returns 1 for ids {ones11}: raw 11 is not a canonical state; it is normalized (combine) before XY3")

# ======================= V15  G3 (specification Verilog + LUT) =======================
LUT = [(0,7),(0,6),(1,6),(0,5),(0,4),(1,4),(2,5),(2,4),(3,4),(0,3),(0,2),(1,2),(0,1),(0,0),(1,0),(2,1),(2,0),(3,0),(4,3),(4,2),(5,2),(4,1),(4,0),(5,0),(6,1),(6,0),(7,0)]
bit = lambda v, k: (v >> k) & 1
def gid_of(xid, yid): return sum((bit(xid, k) - bit(yid, k)) * 3 ** k for k in range(3))     # weights 9,3,1 on bit 2,1,0
rep("V15a G3ID = sum_k (x_k - y_k) 3^k over the three id bits (weights 9,3,1), range -13..+13; the 27 LUT rows decode to gid = idx - 13, are distinct, and have xid&yid = 0",
    all(gid_of(x, y) == idx - 13 and (x & y) == 0 for idx, (x, y) in enumerate(LUT)) and len(set(LUT)) == 27 and len(LUT) == 27)
rep("V15b the id pair is not an integer difference: (111,000) -> +13 while 7-0 = 7; G3ID range is [-13,13] not [-7,7]", gid_of(7, 0) == 13 and gid_of(0, 7) == -13)
def g3(state_xy, xid, yid):
    bx = xy3(xid, *state_xy); by = xy3(yid, *state_xy)
    return {(1, 0): 1, (0, 1): -1}.get((bx, by), 0)       # 10 -> I(+1), 01 -> T(-1), 00/11 -> O(0)
fun = {}
for xid in range(8):
    for yid in range(8):
        F = tuple(g3(STATES[s], xid, yid) for s in "TOI"); fun.setdefault(F, []).append((xid, yid))
hist = {}
for v in fun.values(): hist[len(v)] = hist.get(len(v), 0) + 1
rep("V15c G3 on canonical states: 64 ordered XY3 pairs -> 27 vectors in D^3 (constructive surjection); fibres of size 1,2,4,8 for 8,12,6,1 vectors; fibre = 2^(#zero entries)",
    len(fun) == 27 and hist == {1: 8, 2: 12, 4: 6, 8: 1} and all(len(v) == 2 ** sum(t == 0 for t in F) for F, v in fun.items()), f"hist {hist}")
rep("V15d G3 output digit for state T,O,I equals digit 2,1,0 of G3ID: the 27 LUT rows give 27 distinct unary functions F with gid = 9F(T)+3F(O)+F(I)",
    len({tuple(g3(STATES[s], *LUT[i]) for s in "TOI") for i in range(27)}) == 27
    and all(9 * g3(STATES["T"], *LUT[i]) + 3 * g3(STATES["O"], *LUT[i]) + g3(STATES["I"], *LUT[i]) == i - 13 for i in range(27)))

# ======================= V16  C9, T9ID =======================
def digits_t(word): return [{"0": 0, "1": 1, "2": -1}[c] for c in word]
def gid_from_digits(d): return 9 * d[0] + 3 * d[1] + d[2]
def lut_pair(gid): return LUT[gid + 13]
def t9_decode(t9):               # 18-bit: [17:12]=gid_T, [11:6]=gid_O, [5:0]=gid_I ; trit code 00->0, 01->+1, 10->-1
    def tr(six):
        v = 0
        for k, w in ((0, 1), (2, 3), (4, 9)):
            c = (six >> k) & 3
            v += w if c == 1 else (-w if c == 2 else 0)
        return v
    return tr(t9 >> 12 & 63), tr(t9 >> 6 & 63), tr(t9 & 63)
def c9_spec(gids, A, B):          # A,B raw (x,y); specification C9 selects by A (10->T, 00->O, 01->I, else 0), G3 on val B
    ax, ay = A
    sel = {(0, 1): 0, (0, 0): 1, (1, 0): 2}.get((ax, ay))
    if sel is None: return 0
    xid, yid = lut_pair(gids[sel]); return g3(B, xid, yid)
def canon(w): return {(0, 1): "T", (0, 0): "O", (1, 0): "I"}[w]
# T9ID <-> gids for all canonical words
canon_words = list(itertools.product((0, 1, 2), repeat=9))
def word_to_t9(wd):               # wd: 9 digits (0,1,2); 18-bit with 2 bits per trit: 0->00, 1->01, 2->10
    v = 0
    for d in wd: v = (v << 2) | {0: 0, 1: 1, 2: 2}[d]
    return v
okd = True; seen = set(); gidset = set()
for wd in canon_words:
    t9 = word_to_t9(wd); g = t9_decode(t9)
    exp = (gid_from_digits([{0: 0, 1: 1, 2: -1}[d] for d in wd[0:3]]), gid_from_digits([{0: 0, 1: 1, 2: -1}[d] for d in wd[3:6]]), gid_from_digits([{0: 0, 1: 1, 2: -1}[d] for d in wd[6:9]]))
    okd &= (g == exp); gidset.add(g)
rep("V16a T9ID = [GID_T,GID_O,GID_I]: the specification's 18-bit decoder (trit code 00,01,10 = 0,+1,-1) equals the digitwise 9,3,1 reading for all 3^9 = 19,683 canonical words; the words give 19,683 distinct gid triples", okd and len(gidset) == 19683)
# trit code = BID code
rep("V16b the trit code of the decoder is the BID code 0b[yx]: +1 = BID(1,0) = 01, -1 = BID(0,1) = 10, 0 = BID(0,0) = 00, so a T9ID is nine BIDs = one triad (18 bits), and d = x - y per BID",
    all(((c & 1) - (c >> 1 & 1)) == {0: 0, 1: 1, 2: -1}[c] for c in (0, 1, 2)))
fset = set(); canon_states = ["T", "O", "I"]
for g in gidset:
    f = tuple(c9_spec(g, STATES[a], STATES[b]) for a in canon_states for b in canon_states); fset.add(f)
rep("V16c C9 (three G3 branches selected by A) gives 3^9 = 19,683 distinct binary functions on D x D", len(fset) == 19683)
named = {"SUM": "0t120_201_012", "CRY": "0t200_000_001", "AND": "0t102_000_201", "SYN": "0t220_201_011", "DIF": "0t022_102_110", "OR": "0t110_101_011", "XOR": "0t011_101_110"}
summ = lambda a, b: ((a + b + 1) % 3) - 1
ref = {"SUM": summ, "CRY": lambda a, b: (a + b - summ(a, b)) // 3, "AND": lambda a, b: a * b, "SYN": lambda a, b: sgn(a + b), "DIF": lambda a, b: sgn(a - b),
       "OR": lambda a, b: sgn((a + b) ** 2), "XOR": lambda a, b: sgn((a - b) ** 2)}
ok = True
for nm, w in named.items():
    dg = digits_t(w.replace("0t", "").replace("_", "")); gids = (gid_from_digits(dg[0:3]), gid_from_digits(dg[3:6]), gid_from_digits(dg[6:9]))
    for a in "TOI":
        for b in "TOI":
            ok &= (c9_spec(gids, STATES[a], STATES[b]) == ref[nm](D_OF[a], D_OF[b]))
rep("V16d the seven T9ID words of the specification (SUM, CRY, AND, SYN, DIF, OR, XOR) execute through the specification C9/G3/XY3 model equal to the arithmetic definitions on all 9 pairs", ok, "7 words x 9 pairs")
# raw 11 handling: combine then C9
comb = lambda x, y: ((x & y) ^ x, (x & y) ^ y)
rep("V16e combine maps raw (0,0),(1,0),(0,1),(1,1) to (0,0),(1,0),(0,1),(0,0): the fourth raw state becomes the zero state before XY3/G3/C9; storage is not changed",
    [comb(*p) for p in ((0, 0), (1, 0), (0, 1), (1, 1))] == [(0, 0), (1, 0), (0, 1), (0, 0)])
bad = 0; tot = 0
raw = [(0, 0), (1, 0), (0, 1), (1, 1)]
for g in gidset:
    for A in raw:
        for B in raw:
            tot += 1
            An = comb(*A); Bn = comb(*B)
            a_ = canon(An); b_ = canon(Bn)
            if c9_spec(g, An, Bn) != c9_spec(g, STATES[a_], STATES[b_]): bad += 1
            a2 = (0, 0) if A == (1, 1) else A; b2 = (0, 0) if B == (1, 1) else B
            if c9_spec(g, An, Bn) != c9_spec(g, a2, b2): bad += 1
rep("V16f with the combine front end, C9 on raw operands equals the canonical function with raw (1,1) read as O, for every configuration and all 16 raw operand pairs", bad == 0, f"{tot:,} vectors")

# ======================= V17  the specification's dual-adder digit (Table 19) =======================
def bin_add(a, b, c): s = a + b + c; return s // 2, s % 2
def combine(h, l): return (h & l) ^ h, (h & l) ^ l
def tria2to3(ha, hb, la, lb):
    if ha == 1: return ha ^ lb, ha & lb, la, ha ^ hb ^ lb
    return ha, la ^ lb ^ hb, la ^ hb, la & hb
def digit(z, A, B, C, a, b, c):
    G, S = bin_add(A, B, C); g, s = bin_add(a, b, c)
    if z == 0: return G, S, g, s
    G, g = combine(G, g); S, s = combine(S, s)
    if G ^ g == 0: return G, S, g, s
    return tria2to3(G, S, g, s)
okid = okrng = True; cnt = {}; n11 = 0; okz0 = True
for A, B, C, a, b, c in itertools.product((0, 1), repeat=6):
    G, S, g, s = digit(1, A, B, C, a, b, c)
    lhs = (A - a) + (B - b) + (C - c); rhs = (S - s) + 3 * (G - g)
    okid &= (lhs == rhs); okrng &= (S - s in D and G - g in D); cnt[lhs] = cnt.get(lhs, 0) + 1; n11 += int(S == 1 and s == 1)
    G0, S0, g0, s0 = digit(0, A, B, C, a, b, c); okz0 &= ((G0, S0) == bin_add(A, B, C) and (g0, s0) == bin_add(a, b, c))
rep("V17a one digit, 64 inputs (A,B,C | a,b,c): (A-a)+(B-b)+(C-c) = (S-s) + 3(G-g), sum digit and carry digit in {-1,0,+1}", okid and okrng)
rep("V17b value distribution of the 64 inputs over -3..+3 is 1,6,15,20,15,6,1 (the specification's 7 result classes)", [cnt[k] for k in range(-3, 4)] == [1, 6, 15, 20, 15, 6, 1], str([cnt[k] for k in range(-3, 4)]))
rep("V17c with z = 0 the digit is exactly two independent binary full adders (G,S) and (g,s)", okz0)
print(f"   inputs for which the sum digit is stored as raw (1,1): {n11} of 64 (value 0; the result is a raw BID, normalization is not required)")
# combine invariant: after combine at most one carry set
rep("V17d after combine the two carries are never both set (they cancel), and equal the sign pair of G-g", all(not (combine(G, g)[0] & combine(G, g)[1]) for G in (0, 1) for g in (0, 1)))

# cascade reference
def V(xv, yv, n): return sum(((xv >> i & 1) - (yv >> i & 1)) * 3 ** i for i in range(n))
def cascade(z, axv, ayv, bxv, byv, n, sub=False):
    if sub: bxv, byv = byv, bxv
    G = g = 0; sx = sy = 0
    for i in range(n):
        G, S, g, s = digit(z, axv >> i & 1, bxv >> i & 1, G, ayv >> i & 1, byv >> i & 1, g)
        sx |= S << i; sy |= s << i
    return sx, sy, G, g
okA = okS = okZ0 = True; tot = 0
for n in range(1, 5):
    for axv, ayv, bxv, byv in itertools.product(range(2 ** n), repeat=4):
        tot += 1
        sx, sy, G, g = cascade(1, axv, ayv, bxv, byv, n)
        okA &= (V(sx, sy, n) + (G - g) * 3 ** n == V(axv, ayv, n) + V(bxv, byv, n))
        sx, sy, G, g = cascade(1, axv, ayv, bxv, byv, n, True)
        okS &= (V(sx, sy, n) + (G - g) * 3 ** n == V(axv, ayv, n) - V(bxv, byv, n))
        sx, sy, G, g = cascade(0, axv, ayv, bxv, byv, n)
        okZ0 &= (sx + (G << n) == axv + bxv and sy + (g << n) == ayv + byv)
rep("V17e n-digit ripple, z=1: V(A)+V(B) = sum_i (S_i - s_i)3^i + (G-g)3^n, n=1..4, all raw operands (all four BID states per digit)", okA, f"{tot:,} operand quadruples")
rep("V17f subtraction by exchanging the two chains of B: V(A)-V(B) = sum (S_i-s_i)3^i + (G-g)3^n, same space", okS)
rep("V17g z=0 ripple: X chains and Y chains add as two independent binary numbers (sum and carry-out each), same space", okZ0)
okr = True
for n in (5, 6, 8, 9, 16):
    for _ in range(3000 if n > 9 else 6000):
        axv, ayv, bxv, byv = (rng.getrandbits(n) for _ in range(4))
        sx, sy, G, g = cascade(1, axv, ayv, bxv, byv, n)
        okr &= (V(sx, sy, n) + (G - g) * 3 ** n == V(axv, ayv, n) + V(bxv, byv, n))
rep("V17h random raw operands n=5,6,8,9,16 (z=1)", okr, "about 27,000 additions, seed 20261126")

# ======================= V18  netlist of the dual adder =======================
def synth(files, top, params, name):
    j = os.path.join(here, name + ".json")
    pa = "; ".join(f"chparam -set {k} {v} {top}" for k, v in params.items())
    rd = "; ".join(f"read_verilog -sv {rtl}/{f}" for f in files)
    subprocess.run(YOSYS + ["-q", "-p", f"{rd}; {pa}; hierarchy -top {top}; proc; flatten; opt -full; techmap; simplemap; opt -full; opt_clean; write_json {j}"], check=True, capture_output=True)
    return ne.load(j, top), j
def count(mod):
    cells = {k: v for k, v in mod["cells"].items() if v["type"] != "$scopeinfo"}
    fan = {}; drv = {}
    for k, c in cells.items():
        for p in ("A", "B", "S"):
            for b in c["connections"].get(p, []): fan.setdefault(b, []).append(k)
        for b in c["connections"].get("Y", []): drv[b] = k
    absorbed = set(); gates = inv = 0
    for k, c in cells.items():
        if c["type"] == "$_NOT_":
            y = c["connections"]["Y"][0]; fo = fan.get(y, [])
            if len(fo) == 1 and cells[fo[0]]["type"] in ("$_AND_", "$_OR_"): absorbed.add(k); continue
            inv += 1
        else: gates += 1
    memo = {}
    sys.setrecursionlimit(100000)
    def depth(bit):
        if bit not in drv: return 0
        k = drv[bit]
        if k in memo: return memo[k]
        c = cells[k]; w = 0 if k in absorbed else 1
        d = w + max([depth(b) for p in ("A", "B", "S") for b in c["connections"].get(p, [])] + [0]); memo[k] = d; return d
    outs = [b for p, i in mod["ports"].items() if i["direction"] == "output" for b in i["bits"]]
    return gates, inv, max(depth(b) for b in outs)
def pack_bits(vals, nbits, nw):
    out = []
    for b in range(nbits):
        bt = ((vals >> b) & 1).astype(np.uint8); pad = np.zeros(nw * 64, np.uint8); pad[:len(bt)] = bt
        out.append(np.packbits(pad, bitorder="little").view(np.uint64))
    return out
def unpack_val(arrs, nl):
    v = np.zeros(nl, np.int64)
    for b, a in enumerate(arrs): v |= ne.unpack(a, nl).astype(np.int64) << b
    return v
def run(mod, inputs, nl):
    nw = (nl + 63) // 64
    out = ne.evaluate(mod, {p: pack_bits(v, nb, nw) for p, (v, nb) in inputs.items()}, nw)
    return {p: unpack_val(a, nl) for p, a in out.items()}
def Vn(xv, yv, n):
    v = np.zeros(len(xv), np.int64)
    for i in range(n): v += (((xv >> i) & 1) - ((yv >> i) & 1)) * 3 ** i
    return v
for N, SUBF, kind in ((3, 0, "exh"), (4, 0, "exh"), (3, 1, "exh"), (4, 1, "exh"), (9, 0, "rnd"), (9, 1, "rnd")):
    mod, j = synth(["tria_add.v"], "tria_add", {"N": N, "SUBF": SUBF}, f"tria_add_{N}_{SUBF}")
    if kind == "exh":
        L = np.arange(2 ** (4 * N + 1)); z = L & 1; axv = (L >> 1) & (2 ** N - 1); ayv = (L >> (1 + N)) & (2 ** N - 1); bxv = (L >> (1 + 2 * N)) & (2 ** N - 1); byv = (L >> (1 + 3 * N)) & (2 ** N - 1)
    else:
        NL = 1_000_000; z = nrng.integers(0, 2, NL); axv, ayv, bxv, byv = (nrng.integers(0, 2 ** N, NL) for _ in range(4))
    o = run(mod, {"z": (z, 1), "ax": (axv, N), "ay": (ayv, N), "bx": (bxv, N), "by": (byv, N)}, len(z))
    bx_, by_ = (byv, bxv) if SUBF else (bxv, byv)
    m1 = z == 1
    exp = Vn(axv, ayv, N) + Vn(bx_, by_, N)
    got = Vn(o["sx"], o["sy"], N) + (o["cx"] - o["cy"]) * 3 ** N
    ok1 = np.array_equal(got[m1], exp[m1])
    m0 = ~m1
    ok0 = np.array_equal((o["sx"] + (o["cx"] << N))[m0], (axv + bx_)[m0]) and np.array_equal((o["sy"] + (o["cy"] << N))[m0], (ayv + by_)[m0])
    rep(f"V18 netlist tria_add N={N} {'SUB (chains of B exchanged)' if SUBF else 'ADD'}, both modes: z=1 ternary value identity, z=0 two binary additions ({'exhaustive' if kind=='exh' else 'random 1,000,000'})",
        ok1 and ok0, f"{len(z):,} vectors, raw operands incl. 11" + ("" if kind == 'exh' else ", seed 20261126"))
    os.remove(j)
# gate / depth counts, same flow
cnts = {}
for lbl, files, top, pr in (("tria_add9", ["tria_add.v"], "tria_add", {"N": 9, "SUBF": 0}), ("add_chai9", ["adder.v"], "add_chai", {"N": 9}),
                            ("add_bin9", ["adder.v"], "add_bin", {"N": 9}), ("add_bin15", ["adder.v"], "add_bin", {"N": 15})):
    mod, j = synth(files, top, pr, "cnt_" + lbl); cnts[lbl] = count(mod); os.remove(j)
    print(f"   {lbl}: gates {cnts[lbl][0]}, inverters {cnts[lbl][1]}, levels {cnts[lbl][2]}")
json.dump(cnts, open(os.path.join(here, "v06_costs.json"), "w"), indent=1)
rep("V19 gate and level counts of the dual adder (9 digits, z input, both modes), the plane-based SUM/CRY ripple adder and binary ripple adders, one flow (Yosys primitives, no ABC, inverter absorption)", True,
    "; ".join(f"{k} {v[0]}+{v[1]}inv/{v[2]}lv" for k, v in cnts.items()))

# ======================= V20  SHIFT in both modes =======================
N = 6; mask = 2 ** N - 1
def X3(v, n=N): return sum(((v >> i) & 1) * 3 ** i for i in range(n))
okL = okLexact = okR = okB = okEq = True; unequal_scaling = 0; unequal_total = 0; lost_cases = 0; tot = 0
for xv in range(2 ** N):
    for yv in range(2 ** N):
        for m in range(N + 1):
            for n in range(N + 1):
                tot += 1
                xl = (xv << m) & mask; yl = (yv << n) & mask
                xr = xv >> m; yr = yv >> n
                okB &= (xl == (xv * 2 ** m) % 2 ** N) and (yl == (yv * 2 ** n) % 2 ** N) and (xr == xv // 2 ** m) and (yr == yv // 2 ** n)
                Vl = X3(xl) - X3(yl)
                kept = sum(((xv >> i) & 1) * 3 ** (i + m) for i in range(N - m)) - sum(((yv >> i) & 1) * 3 ** (i + n) for i in range(N - n))
                okL &= (Vl == kept)
                lost = (xv >> (N - m) != 0 if m > 0 else False) or (yv >> (N - n) != 0 if n > 0 else False)
                if not lost:
                    okLexact &= (Vl == 3 ** m * X3(xv) - 3 ** n * X3(yv))
                    if m == n: okEq &= (Vl == 3 ** m * (X3(xv) - X3(yv)))
                else: lost_cases += 1
                if m != n and not lost:
                    unequal_total += 1; unequal_scaling += int(Vl == 3 ** m * (X3(xv) - X3(yv)))
                Rx = sum(((xv >> i) & 1) * 3 ** i for i in range(m)); Ry = sum(((yv >> i) & 1) * 3 ** i for i in range(n))
                okR &= (X3(xr) - X3(yr) == (X3(xv) - Rx) // 3 ** m - (X3(yv) - Ry) // 3 ** n) and (X3(xv) - Rx) % 3 ** m == 0 and (X3(yv) - Ry) % 3 ** n == 0
rep("V20a B mode: one bit move scales the chains by 2^m and 2^n independently (left mod 2^6, right floor division)", okB, f"{tot:,} cases (all 4,096 words, m,n = 0..6)")
rep("V20b D mode, left: V' = kept-bit formula; V' = 3^m X3 - 3^n Y3 exactly when no set bit is shifted out", okL and okLexact, f"{tot - lost_cases:,} lossless cases, {lost_cases:,} with loss")
rep("V20c D mode, m=n=k, lossless: V' = 3^k V", okEq)
rep("V20d D mode, right: V' = (X3 - R_x)/3^m - (Y3 - R_y)/3^n, exact division by 3^m, 3^n", okR)
print(f"   unequal lossless shifts equal to 3^m V: {unequal_scaling:,} of {unequal_total:,}")
rep("V20e unequal shifts in D mode are a different valid result 3^m X3 - 3^n Y3, not a scaling of V (it differs from 3^m V in most lossless cases)", unequal_total > unequal_scaling > 0)

nfail = sum(1 for k, (o, _) in RES.items() if not o)
print(f"\nV14-V20: {len(RES)} checks, {len(RES) - nfail} pass, {nfail} fail")
json.dump({k: [o, d] for k, (o, d) in RES.items()}, open(os.path.join(here, "v06_results.json"), "w"), indent=1, ensure_ascii=False)
sys.exit(1 if nfail else 0)
