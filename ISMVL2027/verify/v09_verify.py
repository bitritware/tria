"""TRIA v0.9 checks V25-V28 (pure Python, no netlist).
 V25  XY3 in the two polarity schemes (zero stored as 00 with NOR/OR; zero stored as 11 with AND/NAND): id tables, one-hot
      C9 selectors, and C9 equal to the canonical function for every configuration
 V26  ZIB realisations (fx,fy) of SYN, DIF, OR, XOR, AND, SUM, CRY, NOT, ANT from minimal sums of products, with and without raw 11
 V27  T9ID words of the named operators, derived from their definitions, equal the words printed in the paper
 V28  order of combine and add in the dual-adder digit; sign of a difference as the leading non-zero digit
Naming: operand BIDs A=(Ax,Ay), B=(Bx,By), carry C=(Cx,Cy); binary sums (Gx,Sx)=Ax+Bx+Cx, (Gy,Sy)=Ay+By+Cy.
Run:  python3 -I v09_verify.py | tee v09_verify.log"""
import itertools, json
RES = {}
def rep(k, ok, d=""):
    RES[k] = (bool(ok), d); print(("PASS " if ok else "FAIL ") + k + (("  -- " + d) if d else ""))
sg = lambda v: (v > 0) - (v < 0)
bal = lambda v: ((v + 1) % 3) - 1
D = (-1, 0, 1)
dv = lambda s: s[0] - s[1]                                       # difference reading of a BID (x,y)
def combine(s): h = s[0] & s[1]; return (s[0] ^ h, s[1] ^ h)     # (1,1) -> (0,0)
ENC = {1: (1, 0), -1: (0, 1), 0: (0, 0)}                          # canonical BIDs, zero stored as 00
RAW = list(itertools.product((0, 1), repeat=2))

# ============ V25 ============
D1 = {"T": (0, 1), "O": (0, 0), "I": (1, 0)}                      # scheme 1, zero stored 00
D2 = {"T": (0, 1), "R": (1, 1), "I": (1, 0)}                      # scheme 2, zero stored 11
F1 = [lambda x, y: 0, lambda x, y: x, lambda x, y: int(not (x or y)), lambda x, y: 1 - y,
      lambda x, y: y, lambda x, y: x | y, lambda x, y: 1 - x, lambda x, y: 1]                 # ids 0..7, scheme 1
F2 = [lambda x, y: 0, lambda x, y: 1 - y, lambda x, y: x & y, lambda x, y: x,
      lambda x, y: 1 - x, lambda x, y: 1 - (x & y), lambda x, y: y, lambda x, y: 1]           # ids 0..7, scheme 2
pat = lambda f, dom, keys: sum(f(*dom[k]) << (2 - i) for i, k in enumerate(keys))
rep("V25a scheme 1: id i (bits 4,2,1) is the pattern of its function on (T,O,I) = (10,00,01), all 8 ids",
    all(pat(F1[i], D1, "TOI") == i for i in range(8)))
rep("V25b scheme 2: id i is the pattern of its function on (T,R,I) = (10,11,01), all 8 ids",
    all(pat(F2[i], D2, "TRI") == i for i in range(8)))
rep("V25c the two schemes differ in the functions of ids 1-6 on raw states and agree on ids 0 and 7 (names: 0,x,NOR,~y,y,OR,~x,1 versus 0,~y,AND,x,~x,NAND,y,1)",
    [i for i in range(8) if any(F1[i](*s) != F2[i](*s) for s in RAW)] == [1, 2, 3, 4, 5, 6])
onehot = lambda sel, dom: all(sum(f(*s) for f in sel) == 1 for s in dom.values())
sel1 = [lambda x, y: y, lambda x, y: int(not (x or y)), lambda x, y: x]
sel2 = [lambda x, y: 1 - x, lambda x, y: x & y, lambda x, y: 1 - y]
selbad = [lambda x, y: y, lambda x, y: x & y, lambda x, y: x]
rep("V25d selectors (S_T,S_O,S_I): scheme 1 (y, NOR(x,y), x) and scheme 2 (~x, x&y, ~y) are one-hot on their canonical domains; (y, x&y, x) is not (all three fire on 11)",
    onehot(sel1, D1) and onehot(sel2, D2) and not onehot(selbad, D2) and [f(1, 1) for f in selbad] == [1, 1, 1])
gids = list(itertools.product(D, repeat=3))
def ids_of(F):
    u = [int(f == 1) for f in F]; v = [int(f == -1) for f in F]
    return 4 * u[0] + 2 * u[1] + u[2], 4 * v[0] + 2 * v[1] + v[2]
def c9(t9, fam, sel, A, B):
    out = 0
    for k in range(3):
        if sel[k](*A):
            xid, yid = ids_of(t9[k]); out += fam[xid](*B) - fam[yid](*B)
    return out
cfgs = list(itertools.product(gids, repeat=3)); assert len(cfgs) == 19683
def run(fam, sel, dom):
    bad = tot = 0
    for t9 in cfgs:
        for A in dom.values():
            for B in dom.values():
                tot += 1; bad += c9(t9, fam, sel, A, B) != t9[dv(A) + 1][dv(B) + 1]
    return bad, tot
b1, tot = run(F1, sel1, D1); b2, _ = run(F2, sel2, D2)
rep("V25e C9 with scheme 1 (zero stored 00) equals the canonical function for all 19 683 configurations and 9 operand pairs", b1 == 0, "%d vectors" % tot)
rep("V25f C9 with scheme 2 (zero stored 11) equals the canonical function for all 19 683 configurations and 9 operand pairs", b2 == 0, "%d vectors" % tot)
rep("V25g the 64 id pairs give the same 27 branch functions in both schemes (an id is a pattern on the canonical domain, not a function of raw states)",
    len({ids_of(F) for F in gids}) == 27
    and all([F1[ids_of(F)[0]](*D1[k]) - F1[ids_of(F)[1]](*D1[k]) for k in "TOI"] ==
            [F2[ids_of(F)[0]](*D2[k]) - F2[ids_of(F)[1]](*D2[k]) for k in "TRI"] == list(F) for F in gids))

# ============ V26 ============
OPS = {"SYN": lambda a, b: sg(a + b), "DIF": lambda a, b: sg(a - b), "OR": lambda a, b: sg((a + b) ** 2),
       "XOR": lambda a, b: sg((a - b) ** 2), "AND": lambda a, b: sg(4 * a * b), "SUM": lambda a, b: bal(a + b),
       "CRY": lambda a, b: (a + b - bal(a + b)) // 3, "NOT": lambda a, b: sg(1 - b), "ANT": lambda a, b: sg(-b)}
VARS = ["Ax", "Ay", "Bx", "By"]
def covers(c, m): return all(ci is None or ci == mi for ci, mi in zip(c, m))
def lit(c): return sum(ci is not None for ci in c)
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
    return "0" if not sop else " + ".join("".join((v if ci == 1 else "!" + v) for v, ci in zip(VARS, c) if ci is not None) for c in sop)
ev = lambda sop, m: int(any(covers(c, m) for c in sop))
canon = list(D1.values())
SOP = {}
for name, f in OPS.items():
    care = {(A[0], A[1], B[0], B[1]): ENC[f(dv(A), dv(B))] for A in canon for B in canon}
    SOP[name] = tuple(minimal_sop([m for m, o in care.items() if o[bit]], [m for m, o in care.items() if not o[bit]]) for bit in (0, 1))
ok_can = all(dv((ev(SOP[n][0], (*A, *B)), ev(SOP[n][1], (*A, *B)))) == f(dv(A), dv(B)) for n, f in OPS.items() for A in canon for B in canon)
rep("V26a the nine (fx,fy) sums of products reproduce SYN, DIF, OR, XOR, AND, SUM, CRY, NOT(B), ANT(B) on the 9 canonical operand pairs", ok_can,
    "; ".join("%s: fx=%s fy=%s" % (n, fmt(SOP[n][0]), fmt(SOP[n][1])) for n in OPS))
ok_raw = all(dv((ev(SOP[n][0], (*combine(A), *combine(B))), ev(SOP[n][1], (*combine(A), *combine(B))))) == f(dv(A), dv(B)) for n, f in OPS.items() for A in RAW for B in RAW)
rep("V26b with Combine on both inputs the same expressions equal the operators on all 16 raw operand pairs (raw 11 read as zero)", ok_raw, "9 operators x 16 pairs")
ok_out = all((lambda o: o in ((0, 0), (1, 0), (0, 1)))((ev(SOP[n][0], (*A, *B)), ev(SOP[n][1], (*A, *B)))) for n in OPS for A in canon for B in canon)
rep("V26c every output pair is canonical (never 11), so no output combine is needed", ok_out)

# ============ V27 ============
T9 = {"SUM": "120201012", "CRY": "200000001", "SYN": "220201011", "DIF": "022102110", "OR": "110101011", "XOR": "011101110", "AND": "102000201"}
glyph = {0: "0", 1: "1", -1: "2"}
def word(f): return "".join(glyph[f(a, b)] for a in D for b in D)          # rows a = -,0,+ ; columns b = -,0,+
ok = all(word(OPS[n]) == w for n, w in T9.items())
rep("V27a the T9ID word of each named operator, read row-major over (a,b) with 0,1,2 for 0,+1,-1, equals the word printed in the paper",
    ok, "; ".join("%s=0t%s_%s_%s" % (n, w[:3], w[3:6], w[6:]) for n, w in T9.items()))
rep("V27b the seven words are distinct and every word is one of the 3^9 configurations", len(set(T9.values())) == 7 and all(len(w) == 9 for w in T9.values()))
inv = {"0": 0, "1": 1, "2": -1}
rep("V27c C9 with each named word (scheme 1) equals the operator on all 16 raw operand pairs after Combine",
    all(c9([tuple(inv[ch] for ch in w[3 * k:3 * k + 3]) for k in range(3)], F1, sel1, combine(A), combine(B)) == OPS[n](dv(A), dv(B))
        for n, w in T9.items() for A in RAW for B in RAW), "7 words x 16 pairs")

# ============ V28 ============
def badd(a, b, c): s = a + b + c; return s // 2, s % 2
def translate(Gx, Sx, Gy, Sy):                                    # input: combined (carry+, sum+, carry-, sum-)
    if Gx ^ Gy == 0: return Gx, Sx, Gy, Sy
    if Gx == 1: return Gx ^ Sy, Gx & Sy, Gy, Gx ^ Sx ^ Sy
    return Gx, Gy ^ Sy ^ Sx, Gy ^ Sx, Gy & Sx
def digit_501(Ax, Ay, Bx, By, Cx, Cy):                           # add, combine, translate (Fig. of the paper)
    Gx, Sx = badd(Ax, Bx, Cx); Gy, Sy = badd(Ay, By, Cy)
    Gx, Gy = combine((Gx, Gy)); Sx, Sy = combine((Sx, Sy))
    return translate(Gx, Sx, Gy, Sy)
def digit_510a(Ax, Ay, Bx, By, Cx, Cy):                          # combine the three input pairs, add, combine, translate
    (Ax, Ay), (Bx, By), (Cx, Cy) = combine((Ax, Ay)), combine((Bx, By)), combine((Cx, Cy))
    return digit_501(Ax, Ay, Bx, By, Cx, Cy)
def digit_510b(Ax, Ay, Bx, By, Cx, Cy):                          # combine the three input pairs, add, translate with no combine after the adders
    (Ax, Ay), (Bx, By), (Cx, Cy) = combine((Ax, Ay)), combine((Bx, By)), combine((Cx, Cy))
    Gx, Sx = badd(Ax, Bx, Cx); Gy, Sy = badd(Ay, By, Cy)
    return translate(Gx, Sx, Gy, Sy)
ins = list(itertools.product((0, 1), repeat=6))
def ident(fn, readraw):
    ok = True
    for Ax, Ay, Bx, By, Cx, Cy in ins:
        Gx, Sx, Gy, Sy = fn(Ax, Ay, Bx, By, Cx, Cy)
        lhs = (Ax - Ay) + (Bx - By) + (Cx - Cy) if readraw else sum(dv(combine(p)) for p in ((Ax, Ay), (Bx, By), (Cx, Cy)))
        ok &= lhs == (Sx - Sy) + 3 * (Gx - Gy) and (Sx - Sy) in D and (Gx - Gy) in D
    return ok
rep("V28a add, combine, translate: (Ax-Ay)+(Bx-By)+(Cx-Cy) = (Sx-Sy)+3(Gx-Gy) on all 64 raw inputs", ident(digit_501, True))
rep("V28b combine the input pairs first, then add, combine, translate: the same identity for the combined inputs, on all 64 raw inputs", ident(digit_510a, False))
same = sum(digit_510a(*i) == digit_501(*i) for i in ins)
rep("V28c combining the input pairs first gives the same digit outputs as adding first, on all 64 raw inputs (combine-then-add equals add-then-combine)", same == 64, "%d of 64 equal" % same)
canon_out = lambda o: not (o[0] & o[2]) and not (o[1] & o[3])      # (carry+,carry-) and (sum+,sum-) never both set
rep("V28d outputs of the add-combine-translate digit never contain a raw 11 pair", all(canon_out(digit_501(*i)) for i in ins))
bad_b = [i for i in ins if not canon_out(digit_510b(*i))]
okv = ident(digit_510b, False)
rep("V28e combining only the inputs and not the adder results keeps the value identity (%s) but leaves a raw 11 in the output of %d of 64 raw inputs" % ("holds" if okv else "fails", len(bad_b)), okv and len(bad_b) > 0)

def ripple(xa, ya, xb, yb, n, sub):
    if sub: xb, yb = yb, xb
    cx = cy = 0; digs = []
    for i in range(n):
        Gx, Sx, Gy, Sy = digit_501(xa >> i & 1, ya >> i & 1, xb >> i & 1, yb >> i & 1, cx, cy)
        digs.append(Sx - Sy); cx, cy = Gx, Gy
    digs.append(cx - cy)                                          # carry digit = digit n
    return digs
Vv = lambda x, y, n: sum(((x >> i & 1) - (y >> i & 1)) * 3 ** i for i in range(n))
ok = tot = 0
for n in (1, 2, 3, 4):
    for xa, ya, xb, yb in itertools.product(range(1 << n), repeat=4):
        d = ripple(xa, ya, xb, yb, n, True); tot += 1
        lead = next((x for x in reversed(d) if x != 0), 0)
        ok += (lead == sg(Vv(xa, ya, n) - Vv(xb, yb, n))) and sum(x * 3 ** i for i, x in enumerate(d)) == Vv(xa, ya, n) - Vv(xb, yb, n)
rep("V28f three-way comparison of two words: the leading non-zero digit of the difference A-B (chains of B exchanged, one dual-adder pass) equals sgn(V(A)-V(B)), all raw operands n=1..4",
    ok == tot, "%d operand pairs" % tot)

n_ok = sum(v[0] for v in RES.values()); print("\n%d of %d checks pass" % (n_ok, len(RES)))
json.dump({k: list(v) for k, v in RES.items()}, open("v09_results.json", "w"), indent=1, ensure_ascii=False)
raise SystemExit(0 if n_ok == len(RES) else 1)
