"""TRIA v0.7 checks V21-V22 (pure Python, no netlists).
V21: the readings c, d, e, f, q of a bit pair and the combine step (Sect. II, Table I).
V22: the numeral prefixes 0c, 0t, 0k, 0s (Sect. II, Units and numerals).
The v0.4 package (47 checks, V1-V13) and the v0.6 package (34 checks, V14-V20) are kept unchanged and run separately.
Run:  python3 v07_verify.py | tee v07_verify.log"""
import itertools, json

RES = {}
def rep(key, ok, detail=""):
    RES[key] = (bool(ok), detail)
    print(("PASS " if ok else "FAIL ") + key + (("  -- " + detail) if detail else ""))

STATES = {"O": (0, 0), "I": (1, 0), "T": (0, 1), "R": (1, 1)}      # (x,y); BID code 0b[yx]
code = lambda x, y: 2 * y + x
EZ = lambda n, x, y: x + y * (1j) ** n                              # exp(i n pi/2) = i^n

# ================================ V21 ================================
exp_tab = {  # state: (c, d, e, f, q)
    "O": (0, 0, 0, 0, 0), "I": (1, 1, 1, 1, 1), "T": (1, -1, 1j, -1j, -1), "R": (2, 0, 1 + 1j, 1 - 1j, 2)}
rows = {}
for s, (x, y) in STATES.items():
    c, e, d, f = EZ(0, x, y), EZ(1, x, y), EZ(2, x, y), EZ(3, x, y)    # n = 0,1,2,3
    q = d.real + 2 * x * y
    rows[s] = (c.real, d.real, e, f, q)
rep("V21a Table I: the readings c=EZ(0), e=EZ(1), d=EZ(2), f=EZ(3) and q=d+2xy of the four raw states match the printed table, codes 0b[yx] = 00,01,10,11",
    all(rows[s] == exp_tab[s] for s in STATES) and [code(*STATES[s]) for s in "OITR"] == [0, 1, 2, 3])
cs = {rows[s][0] for s in STATES}; ds = {rows[s][1] for s in STATES}
es = {rows[s][2] for s in STATES}; fs = {rows[s][3] for s in STATES}; qs = {rows[s][4] for s in STATES}
rep("V21b c takes 3 distinct values {0,1,2}, d takes 3 {-1,0,+1}; e, f, q take 4 distinct values (injective); (d,c) is injective",
    cs == {0, 1, 2} and ds == {-1, 0, 1} and len(es) == len(fs) == len(qs) == 4 and len({(rows[s][1], rows[s][0]) for s in STATES}) == 4)
rep("V21c c merges (1,0),(0,1); d merges (0,0),(1,1)",
    rows["I"][0] == rows["T"][0] and rows["O"][1] == rows["R"][1] and rows["I"][1] != rows["T"][1] and rows["O"][0] != rows["R"][0])
ok = True
for s, (x, y) in STATES.items():
    c, d, e, f, q = rows[s]
    ok &= (x == (c + d) / 2 and y == (c - d) / 2 and c * c - d * d == 4 * x * y and q == d + (c * c - d * d) / 2
           and f == e.conjugate() and c == e.real + e.imag and d == e.real - e.imag)
rep("V21d x=(c+d)/2, y=(c-d)/2, c^2-d^2=4xy, q=d+2xy=d+(c^2-d^2)/2, f=conj(e), c=Re e+Im e, d=Re e-Im e", ok)
def combine(x, y):
    h = x & y
    return (x ^ h, y ^ h)
rep("V21e Combine(x,y)=((x&y)^x,(x&y)^y)=(x&~y, y&~x): 11->00, the other three states unchanged; it is idempotent",
    all(combine(x, y) == (x & (1 - y), y & (1 - x)) for x, y in STATES.values())
    and combine(1, 1) == (0, 0) and all(combine(*STATES[s]) == STATES[s] for s in "OIT")
    and all(combine(*combine(x, y)) == combine(x, y) for x, y in STATES.values()))
rep("V21f Yin/zon/yang names of Chai: d=-1 for T (yin), d=+1 for I (yang), d=0 for O and R (zon)",
    rows["T"][1] == -1 and rows["I"][1] == 1 and rows["O"][1] == 0 and rows["R"][1] == 0)

# ================================ V22 ================================
def U_of(a):  return sum(ai * 3 ** i for i, ai in enumerate(reversed(a)))          # a = [a_{n-1},...,a_0]
def v0c(a):   return U_of(a)
TMAP = {0: 0, 1: 1, 2: -1}
def v0t(a):   return sum(TMAP[ai] * 3 ** i for i, ai in enumerate(reversed(a)))
def v0k(a):
    n = len(a); U = U_of(a)
    return U if U <= (3 ** n - 1) // 2 else U - 3 ** n
def v0s(a):   return sum((ai - 1) * 3 ** i for i, ai in enumerate(reversed(a)))
words = lambda n: itertools.product(range(3), repeat=n)

rep("V22a 0t: digits 0,1,2 = 0,+1,-1; 0t102 = 1*9+0*3+(-1) = 8; n=3 gives 27 distinct values -13..13",
    v0t([1, 0, 2]) == 8 and sorted(v0t(a) for a in words(3)) == list(range(-13, 14)))
rep("V22b 0c: value = sum c_i 3^i, n=3 gives 0..26", sorted(v0c(a) for a in words(3)) == list(range(27)))
ok = all(sorted(v0k(a) for a in words(n)) == list(range(-(3 ** n - 1) // 2, (3 ** n - 1) // 2 + 1)) for n in range(1, 7))
rep("V22c 0k: value U if U<=(3^n-1)/2 else U-3^n is a bijection onto -(3^n-1)/2..(3^n-1)/2 for n=1..6; 0k102=11, 0k112=-13",
    ok and v0k([1, 0, 2]) == 11 and v0k([1, 1, 2]) == -13)
def add1(a):
    n = len(a); u = (U_of(a) + 1) % 3 ** n
    return [(u // 3 ** (n - 1 - i)) % 3 for i in range(n)]
ok = all(v0k(add1([2 - ai for ai in a])) == -v0k(a) for n in range(1, 6) for a in words(n))
rep("V22d 0k negation = digitwise complement a_i -> 2-a_i, then +1 mod 3^n; holds for every word (including +-(3^n-1)/2), n=1..5", ok,
    "n=1..5: %d words" % sum(3 ** n for n in range(1, 6)))
rep("V22e 0k: digit-string (lexicographic) order is NOT the numerical order (negative codes are the high strings)",
    any((a < b) != (v0k(a) < v0k(b)) for a in words(3) for b in words(3)))
ok = all(v0s(a) == U_of(a) - (3 ** len(a) - 1) // 2 for n in range(1, 6) for a in words(n))
rep("V22f 0s: value = sum (a_i-1) 3^i = U-(3^n-1)/2, n=1..5", ok)
rep("V22g 0s: n=3 range -13..13 bijective; 0s012=-8, 0s111=0, 0s210=+8; the all-ones word is zero",
    sorted(v0s(a) for a in words(3)) == list(range(-13, 14)) and v0s([0, 1, 2]) == -8 and v0s([1, 1, 1]) == 0 and v0s([2, 1, 0]) == 8)
rep("V22h 0s negation = digitwise complement a_i -> 2-a_i, n=1..5",
    all(v0s([2 - ai for ai in a]) == -v0s(a) for n in range(1, 6) for a in words(n)))
rep("V22i 0s: for equal width, lexicographic digit order equals numerical order (n=1..4); 0t digit order does not (n=3)",
    all((a < b) == (v0s(a) < v0s(b)) for n in range(1, 5) for a in words(n) for b in words(n))
    and any((a < b) != (v0t(a) < v0t(b)) for a in words(3) for b in words(3)))
M = {0: 1, 1: 2, 2: 0}      # 0t glyph -> 0s digit  (0 -> a=1, +1 -> a=2, -1 -> a=0)
rep("V22j digit map 0t->0s (0,1,2 -> 1,2,0, i.e. a_i = d_i+1) preserves the value for every word, n=1..4",
    all(v0t(a) == v0s([M[x] for x in a]) for n in range(1, 5) for a in words(n)))
# the digit of a BID position, read as 0t glyph: O->0, I->1, T->2, raw R=11 -> d=0 -> glyph 0 (after combine)
glyph_of_state = {(0, 0): 0, (1, 0): 1, (0, 1): 2, (1, 1): 0}
ok = True
for trip in itertools.product(list(STATES.values()), repeat=3):                    # all 64 raw triples, n=3
    g = [glyph_of_state[b] for b in trip]
    ok &= (v0t(g) == sum((x - y) * 3 ** (2 - i) for i, (x, y) in enumerate(trip)))
rep("V22k the 0t value of three raw BIDs (R read as glyph 0) equals sum (x_i-y_i) 3^i on all 64 raw triples; this is one trid (one bitrid, six stored bits)", ok)

n_ok = sum(1 for v in RES.values() if v[0])
print(f"\n{n_ok} of {len(RES)} checks pass")
json.dump({k: [v[0], v[1]] for k, v in RES.items()}, open("v07_results.json", "w"), indent=1)
raise SystemExit(0 if n_ok == len(RES) else 1)
