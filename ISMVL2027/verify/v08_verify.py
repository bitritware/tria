"""TRIA v0.8 check V23: XY3 ids read as subsets of the canonical states {T,O,I} (paper, specification) versus as
port patterns [T,R,I] of the optical 2-to-3 element, and what each reading does to C9.
Pure Python.  Run:  python3 -I v08_verify.py | tee v08_verify.log"""
import itertools, json
RES = {}
def rep(k, ok, d=""):
    RES[k] = (bool(ok), d); print(("PASS " if ok else "FAIL ") + k + (("  -- " + d) if d else ""))

RAW = [(0, 0), (1, 0), (0, 1), (1, 1)]                          # (x,y); BID code 0b[yx]
Tst, Ost, Ist = (0, 1), (0, 0), (1, 0)                          # canonical states T=10, O=00, I=01 as (x,y)
D = (-1, 0, 1)
dval = lambda s: s[0] - s[1]

# --- semantics A (paper / specification): XY3 id -> Boolean function, ids 0..7 = 0,x,NOR,~y,y,x|y,~x,1
FA = [lambda x, y: 0, lambda x, y: x, lambda x, y: int(not (x or y)), lambda x, y: 1 - y,
      lambda x, y: y, lambda x, y: x | y, lambda x, y: 1 - x, lambda x, y: 1]
# --- semantics B (port pattern): id bits (b2,b1,b0) = ports (T,R,I); function = OR of the lit ports named by the id
portT = lambda x, y: int((not x) and y); portR = lambda x, y: x & y; portI = lambda x, y: int(x and not y)
FB = [(lambda i: (lambda x, y: int(((i >> 2) & 1 and portT(x, y)) or ((i >> 1) & 1 and portR(x, y)) or ((i & 1) and portI(x, y)))))(i) for i in range(8)]

okA = all(FA[i](*s) == (i >> b) & 1 for i in range(8) for s, b in ((Tst, 2), (Ost, 1), (Ist, 0)))
rep("V23a semantics A: id bits (T,O,I)=(b2,b1,b0) are the values on the three canonical states, for all 8 ids", okA)
okB = all(FB[i](*s) == (i >> b) & 1 for i in range(8) for s, b in ((Tst, 2), (Ist, 0))) and all(FB[i](*Ost) == 0 for i in range(8))
rep("V23b semantics B: the T and I bits agree with A on T and I; every id gives 0 on 00 (no port is lit); the middle bit acts on 11", okB)
mis = [(i, s) for i in range(8) for s in RAW if FA[i](*s) != FB[i](*s)]
rep("V23c the two readings of one id differ as functions", len(mis) > 0, "%d of 32 (id, raw state) entries differ; ids 2 and 5 on 00 and 11, and others" % len(mis))
rep("V23d id 2 is NOR (1 on 00) in A and x&y (1 on 11) in B; id 5 is x|y in A and 'T or I' in B",
    [FA[2](*s) for s in RAW] == [1, 0, 0, 0] and [FB[2](*s) for s in RAW] == [0, 0, 0, 1]
    and [FA[5](*s) for s in RAW] == [0, 1, 1, 1] and [FB[5](*s) for s in RAW] == [0, 1, 1, 0])

# --- G3 and C9 built from the ids
def gid_to_ids(F):                                              # F = (F_T, F_O, F_I)
    u = [int(f == 1) for f in F]; v = [int(f == -1) for f in F]
    return 4 * u[0] + 2 * u[1] + u[2], 4 * v[0] + 2 * v[1] + v[2]
def combine(s): h = s[0] & s[1]; return (s[0] ^ h, s[1] ^ h)
gids = list(itertools.product(D, repeat=3))
def G3(F_ids, fam, s): xid, yid = F_ids; return fam[xid](*s) - fam[yid](*s)
def c9_ref(t9, A, B):                                           # canonical function; raw 11 and 00 both read as d=0
    a, b = dval(A), dval(B); F = t9[a + 1] ; return F[b + 1]    # t9 = (F_T-branch, F_O-branch, F_I-branch); branch index by A
def c9_impl(t9, fam, A, B, norm):
    if norm: A, B = combine(A), combine(B)
    sel = [fam[4](*A), fam[2](*A), fam[1](*A)]                  # select detectors T,mid,I = ids 4,2,1
    out = 0
    for k in range(3):
        if sel[k]: out += G3(gid_to_ids(t9[k]), fam, B)
    return out
# configurations: three branch functions F, each in D^3  -> 27^3 = 19683
cfgs = list(itertools.product(gids, repeat=3))
assert len(cfgs) == 19683
def count(fam, norm, ins):
    bad = 0; tot = 0
    for t9 in cfgs:
        for A in ins:
            for B in ins:
                tot += 1; bad += c9_impl(t9, fam, A, B, norm) != c9_ref(t9, A, B)
    return bad, tot
badA, tot = count(FA, True, RAW)
rep("V23e reading A with Combine on the inputs equals the canonical C9 on all 16 raw operand pairs for all 19 683 configurations", badA == 0, "%d vectors" % tot)
badA2, _ = count(FA, False, RAW)
rep("V23f reading A without Combine differs on raw 11 (no branch is selected for 11)", badA2 > 0, "%d of %d vectors differ" % (badA2, tot))
badB, _ = count(FB, False, RAW)
rep("V23g reading B (port patterns) is not the same C9: the middle branch is selected by 11 and 00 selects none", badB > 0, "%d of %d vectors differ" % (badB, tot))
Z = [Tst, Ist, (1, 1)]                                          # zero stored as 11 (state R)
def c9_ref_z(t9, A, B): return c9_ref(t9, A, B)
badBz = 0; totz = 0
for t9 in cfgs:
    for A in Z:
        for B in Z:
            totz += 1; badBz += c9_impl(t9, FB, A, B, False) != c9_ref(t9, A, B)
rep("V23h reading B equals the canonical C9 when zero is stored as 11 (operands in {10, 01, 11}), all 19 683 configurations", badBz == 0, "%d vectors" % totz)
badAz = 0
for t9 in cfgs:
    for A in [Tst, Ist, Ost]:
        for B in [Tst, Ist, Ost]:
            badAz += c9_impl(t9, FA, A, B, True) != c9_ref(t9, A, B)
rep("V23i reading A equals the canonical C9 with zero stored as 00 (operands in {10, 01, 00}), all 19 683 configurations", badAz == 0, "%d vectors" % (19683 * 9))

# ------------------------------------------------------------------ V24: port coordinates of the spatial arrangement (geometry only)
import math
u = 1.0
P = {"Bx": (0, 0), "By": (0, 3), "T": (4, 3), "I": (4, 0), "R": (4.5, 1.5)}       # in units of u, as in the optics subsection
cx, cy = 2.0, 1.5
rad = {k: math.hypot(x - cx, y - cy) for k, (x, y) in P.items()}
ang = {k: math.degrees(math.atan2(y - cy, x - cx)) % 360 for k, (x, y) in P.items()}
def rot(a): return sorted(round((v + a) % 360, 6) for v in ang.values())
A0, A1 = rot(0), rot(90)
rep("V24a all five ports lie on one circle (radius 2.5u); the element rotated by 90 deg about the centre has 5 more port angles, "
    "all 10 distinct", all(abs(r - 2.5) < 1e-12 for r in rad.values()) and len(set(A0 + A1)) == 10,
    "angles %s | %s" % (A0, A1))
# three mutually orthogonal great circles of a sphere (planes xy, yz, zx), two elements each (0 and 90 deg), common offset 10 deg
import itertools
def pt(plane, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return {"xy": (c, s, 0), "yz": (0, c, s), "zx": (s, 0, c)}[plane]
pts = []
for plane in ("xy", "yz", "zx"):
    for a in A0 + A1:
        pts.append(tuple(round(v, 9) for v in pt(plane, (a + 10) % 360)))
dmin = min(math.dist(p, q) for p, q in itertools.combinations(pts, 2))
rep("V24b three orthogonal great circles, two elements each, common offset 10 deg: 30 port positions on the unit sphere, all distinct",
    len(pts) == 30 and len(set(pts)) == 30 and dmin > 1e-3, "min distance %.4f (unit sphere)" % dmin)
rep("V24c without the offset, the port R (angle 0) of the first element lies on a coordinate axis shared by two circles (coincides)",
    len({tuple(round(v, 9) for v in pt(pl, a)) for pl in ("xy", "yz", "zx") for a in A0 + A1}) < 30)

n_ok = sum(v[0] for v in RES.values()); print("\n%d of %d checks pass" % (n_ok, len(RES)))
json.dump({k: list(v) for k, v in RES.items()}, open("v08_results.json", "w"), indent=1)
raise SystemExit(0 if n_ok == len(RES) else 1)
