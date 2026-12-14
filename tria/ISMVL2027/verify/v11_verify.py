"""TRIA v1.1 check V30 (pure Python, logic level only: no netlist, no optics).
 V30  non-canonical pair states, scheme-specific normalization, and the word range
      a  normalizations N1 (11->00, scheme 1) and N2 (00->11, scheme 2): idempotent, keep d=x-y, 3 images each
      b  selectors of the two schemes are one-hot on their canonical domain; the non-canonical state (11 in scheme 1, 00 in scheme 2) fires T and I together
      c  C9 on ALL raw operand pairs, all 3^9 configurations (19 683 x 16 = 314 928 triples per scheme):
         with the scheme's normalization on both operands the output equals the canonical function (0 mismatches);
         without it, the mismatching triples are counted (every one has a non-canonical operand)
      d  normalization is scheme-specific: scheme 2 with N1 (or scheme 1 with N2) still mismatches; one-operand normalization is not enough
      e  9 canonical digits <-> the 19 683 integers -9841..+9841 (radix conversion both ways), 4^9 raw words map onto them, 15 bits cover the range
Definitions.  A triple is (configuration t9, raw A, raw B). C9_raw(t9,A,B) = sum_k S_k(A)*(F[xid_k](B)-F[yid_k](B)) on the raw bits of A and B
(S = the scheme's selectors, F = the scheme's 8 XY3 functions).  The reference value is the canonical function t9[v(A)][v(B)] with v=x-y.
Run:  python3 -I v11_verify.py | tee v11_verify.log"""
import itertools, json, math
RES = {}
def rep(k, ok, d=""):
    RES[k] = (bool(ok), d); print(("PASS " if ok else "FAIL ") + k + (("  -- " + d) if d else ""))
RAW = list(itertools.product((0, 1), repeat=2))                      # (x, y); code 0b[yx]
dv = lambda s: s[0] - s[1]
N1 = lambda s: (0, 0) if s == (1, 1) else s                          # scheme 1: zero stored as 00
N2 = lambda s: (1, 1) if s == (0, 0) else s                          # scheme 2: zero stored as 11
D1 = {-1: (0, 1), 0: (0, 0), 1: (1, 0)}; D2 = {-1: (0, 1), 0: (1, 1), 1: (1, 0)}

# ---- V30a
for nm, N, dom in (("N1 (11->00)", N1, D1), ("N2 (00->11)", N2, D2)):
    rep("V30a %s is idempotent, keeps d=x-y on all four raw states and has exactly the three canonical images" % nm,
        all(N(N(s)) == N(s) and dv(N(s)) == dv(s) for s in RAW) and sorted(set(map(N, RAW))) == sorted(dom.values()))

# ---- XY3 families and selectors as in V25
F1 = [lambda x, y: 0, lambda x, y: x, lambda x, y: int(not (x or y)), lambda x, y: 1 - y,
      lambda x, y: y, lambda x, y: x | y, lambda x, y: 1 - x, lambda x, y: 1]
F2 = [lambda x, y: 0, lambda x, y: 1 - y, lambda x, y: x & y, lambda x, y: x,
      lambda x, y: 1 - x, lambda x, y: 1 - (x & y), lambda x, y: y, lambda x, y: 1]
S1 = [lambda x, y: y, lambda x, y: int(not (x or y)), lambda x, y: x]
S2 = [lambda x, y: 1 - x, lambda x, y: x & y, lambda x, y: 1 - y]
SCH = {1: (F1, S1, D1, N1, N2), 2: (F2, S2, D2, N2, N1)}              # fam, selectors, domain, own normalization, other normalization

# ---- V30b
for k, (F, S, dom, N, _) in SCH.items():
    sel = lambda s: tuple(f(*s) for f in S)
    nc = [s for s in RAW if s not in dom.values()][0]
    rep("V30b scheme %d: selectors one-hot on the canonical states %s; on the non-canonical state %s they are %s (T and I fire together)" % (k, list(dom.values()), nc, sel(nc)),
        all(sum(sel(s)) == 1 for s in dom.values()) and sel(nc) == (1, 0, 1))

# ---- V30c, V30d
D = (-1, 0, 1)
gids = list(itertools.product(D, repeat=3))                            # (F(T), F(O), F(I))
cfgs = list(itertools.product(gids, repeat=3))                         # T9ID = branch for A=T, A=zero, A=I
assert len(cfgs) == 19683
def ids_of(F):
    u = [int(f == 1) for f in F]; v = [int(f == -1) for f in F]
    return 4 * u[0] + 2 * u[1] + u[2], 4 * v[0] + 2 * v[1] + v[2]
IDS = {g: ids_of(g) for g in gids}
def c9(t9, fam, sel, A, B):
    out = 0
    for k in range(3):
        if sel[k](*A):
            xi, yi = IDS[t9[k]]; out += fam[xi](*B) - fam[yi](*B)
    return out
def run(k, normA, normB):
    F, S, dom, own, other = SCH[k]
    tot = bad = bad_noncanon_free = outD = 0
    for t9 in cfgs:
        for A in RAW:
            for B in RAW:
                tot += 1
                a = normA(A); b = normB(B)
                o = c9(t9, F, S, a, b); ref = t9[dv(A) + 1][dv(B) + 1]
                if o != ref:
                    bad += 1; outD += abs(o) > 1
                    bad_noncanon_free += (A in dom.values() and B in dom.values())
    return tot, bad, outD, bad_noncanon_free
ident = lambda s: s
for k in (1, 2):
    F, S, dom, own, other = SCH[k]
    tot, b_norm, _, _ = run(k, own, own)
    rep("V30c scheme %d: with its normalization on both operands C9 equals the canonical function for all %d triples (19 683 configurations x 16 raw pairs)" % (k, tot), b_norm == 0, "%d mismatches" % b_norm)
    tot, b_raw, outD, free = run(k, ident, ident)
    rep("V30c scheme %d: without normalization %d of %d triples differ from the canonical function (%d of them outside D); none has two canonical operands" % (k, b_raw, tot, outD),
        b_raw > 0 and free == 0, "%d / %d" % (b_raw, tot))
    tot, b_wrong, _, free_w = run(k, other, other)
    rep("V30d scheme %d with the other scheme's normalization still mismatches in %d of %d triples, %d of them with two canonical operands (normalization is scheme-specific)" % (k, b_wrong, tot, free_w), b_wrong > 0, "%d / %d" % (b_wrong, tot))
    # the subset that the discussion quoted: A non-canonical, B on the canonical domain
    nc = [s for s in RAW if s not in dom.values()][0]
    n = bad = 0
    for t9 in cfgs:
        for B in dom.values():
            n += 1; bad += c9(t9, F, S, nc, B) != t9[dv(nc) + 1][dv(B) + 1]
    rep("V30c scheme %d: A = %s (non-canonical), B on the canonical domain: %d of %d (configuration, B) cases differ from the canonical function" % (k, nc, bad, n), n == 59049 and bad > 0, "%d / %d" % (bad, n))

# ---- V30c: the scheme's normalization on one operand only
part = {k: (run(k, SCH[k][3], ident)[1], run(k, ident, SCH[k][3])[1]) for k in (1, 2)}
rep("V30c normalizing only A leaves %d of 314928 triples wrong and only B %d, in each scheme (both operands must be normalized)" % part[1],
    part[1] == part[2] and min(part[1]) > 0, "A only %d, B only %d" % part[1])

# ---- V30e: word range, radix conversion
def to_bt(n, N=9):
    d = []
    for _ in range(N):
        r = n % 3
        if r == 2: r = -1
        d.append(r); n = (n - r) // 3
    assert n == 0
    return d
from_bt = lambda d: sum(v * 3 ** i for i, v in enumerate(d))
rt = all(from_bt(to_bt(n)) == n for n in range(-9841, 9842))
words = set(tuple(to_bt(n)) for n in range(-9841, 9842))
rep("V30e 9 balanced-ternary digits: max value (3^9-1)/2 = 9841; the integers -9841..+9841 (19 683 values) and the 19 683 digit words are in one-to-one correspondence by radix conversion",
    (3 ** 9 - 1) // 2 == 9841 and rt and len(words) == 19683 and 19683 == 3 ** 9)
# raw digit: +1 once (01), -1 once (10), 0 twice (00, 11); value = sum (x_i - y_i) 3^i, counted exactly
cnt = {0: 1}
for i in range(9):
    nxt = {}
    for v, c in cnt.items():
        for dd, m in ((1, 1), (-1, 1), (0, 2)):
            nxt[v + dd * 3 ** i] = nxt.get(v + dd * 3 ** i, 0) + c * m
    cnt = nxt
rep("V30e the 4^9 raw words (value sum (x_i-y_i)3^i) map onto exactly the 19 683 values -9841..9841; value 0 has 2^9 = 512 raw words, value +-9841 has one",
    sum(cnt.values()) == 4 ** 9 and sorted(cnt) == list(range(-9841, 9842)) and cnt[0] == 512 and cnt[9841] == 1 and cnt[-9841] == 1,
    "%d raw words, zero has %d" % (sum(cnt.values()), cnt[0]))
rep("V30e 9 digits need ceil(log2 19683) = 15 bits, and 2 bits per digit is %.1f%% more than log2 3 = %.3f bits per digit" % (100 * (2 / math.log2(3) - 1), math.log2(3)),
    math.ceil(math.log2(19683)) == 15 and abs(2 / math.log2(3) - 1 - 0.2619) < 1e-3)

n_ok = sum(v[0] for v in RES.values()); print("\n%d of %d checks pass" % (n_ok, len(RES)))
json.dump({k: list(v) for k, v in RES.items()}, open("v11_results.json", "w"), indent=1, ensure_ascii=False)
raise SystemExit(0 if n_ok == len(RES) else 1)
