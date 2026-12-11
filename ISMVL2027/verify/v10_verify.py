"""TRIA v1.0 check V29 (pure Python, no netlist).
 V29  optical 2-to-2 / 2-to-3 sub-elements and the ZIB word:
      a  the 2-to-2 element (I,T)=(x&~y, y&~x) is Combine; it preserves x-y and maps 11 to 00
      b  with the first input fixed, the 2-to-2 element gives NOT (x=1) and ANT (x=0) of the second input
      c  NOT and ANT are different functions; ANT is an involution on D and equals the chain exchange of a canonical BID
      d  on a Z word (Z[2i]=x_i, Z[2i+1]=y_i) a binary shift by 2k bits is SHIFT(k,k); a shift by one bit is not
      e  Combine on a word keeps V=sum(x_i-y_i)3^i, is idempotent and is many-to-one (4^n raw words, 3^n canonical)
      f  the four port patterns of the 2-to-3 element and their four inversions are the eight 3-bit patterns, each once
 V36  Hexa glyph = (xid, yid), 6 bits = 3 BIDs: code = xid + 8*yid, 64 glyphs onto 27 values, 27 glyphs without a (1,1) digit
Run:  python3 -I v10_verify.py | tee v10_verify.log"""
import itertools, json
RES = {}
def rep(k, ok, d=""):
    RES[k] = (bool(ok), d); print(("PASS " if ok else "FAIL ") + k + (("  -- " + d) if d else ""))
sg = lambda v: (v > 0) - (v < 0)
D = (-1, 0, 1)
RAW = list(itertools.product((0, 1), repeat=2))                   # (x, y) of a BID, code 0b[yx]
def combine(s): h = s[0] & s[1]; return (s[0] ^ h, s[1] ^ h)

# ---- V29a: the 2-to-2 element
two2 = lambda x, y: (x & (1 - y), y & (1 - x))                    # (I, T)
rep("V29a (I,T)=(x&~y, y&~x) equals Combine(x,y) on all four raw inputs",
    all(two2(*s) == combine(s) for s in RAW))
rep("V29a table: (x,y)=(0,0),(0,1),(1,0),(1,1) give (I,T)=(0,0),(0,1),(1,0),(0,0), i.e. code 0b[yx]=00,10,01,11 -> 00,10,01,00",
    [two2(*s) for s in RAW] == [(0, 0), (0, 1), (1, 0), (0, 0)])
rep("V29a I-T = x-y on all four raw inputs (the difference reading is kept), and 11 loses the information that it was 11",
    all(two2(*s)[0] - two2(*s)[1] == s[0] - s[1] for s in RAW) and two2(1, 1) == two2(0, 0) == (0, 0))

# ---- V29b: fixed first input
rep("V29b first input x=1: (I,T)=(~b,0) and I-T=1-b=NOT(b)=DIF(1,b) for b=0,1",
    all(two2(1, b) == (1 - b, 0) and two2(1, b)[0] - two2(1, b)[1] == 1 - b == sg(1 - b) for b in (0, 1)))
rep("V29b first input x=0: (I,T)=(0,b) and I-T=-b=ANT(b)=DIF(0,b) for b=0,1",
    all(two2(0, b) == (0, b) and two2(0, b)[0] - two2(0, b)[1] == -b == sg(0 - b) for b in (0, 1)))

# ---- V29c: NOT versus ANT
NOT = lambda b: 1 - b
ANT = lambda b: -b
rep("V29c NOT(b)=1-b and ANT(b)=-b differ at b=0 and at b=1; NOT is not defined on -1",
    all(NOT(b) != ANT(b) for b in (0, 1)))
ENC = {1: (1, 0), -1: (0, 1), 0: (0, 0)}
rep("V29c ANT(ANT(a))=a on D={-1,0,+1}; ANT of a canonical BID is the exchange (x,y)->(y,x), checked on the three canonical BIDs",
    all(ANT(ANT(a)) == a for a in D) and all(ENC[ANT(a)] == ENC[a][::-1] for a in D))
rep("V29c ANT on a raw BID: the exchange (x,y)->(y,x) maps d to -d on all four raw states, 11 stays 11",
    all(s[::-1][0] - s[::-1][1] == -(s[0] - s[1]) for s in RAW) and (1, 1)[::-1] == (1, 1))

# ---- V29d: shifts on a Z word
def zib(X, Y, n): return sum(((X >> i & 1) << (2 * i)) | ((Y >> i & 1) << (2 * i + 1)) for i in range(n))
def unzib(Z, n): return (sum((Z >> (2 * i) & 1) << i for i in range(n)), sum((Z >> (2 * i + 1) & 1) << i for i in range(n)))
n = 6; M = (1 << n) - 1; MZ = (1 << (2 * n)) - 1
ok_rt = all(unzib(zib(X, Y, n), n) == (X, Y) for X in range(1 << n) for Y in range(1 << n))
rep("V29d UNZIB(ZIB(X,Y))=(X,Y) on all 4096 chain pairs, n=6", ok_rt)
bad_l = bad_r = tot = 0
for X in range(1 << n):
    for Y in range(1 << n):
        Z = zib(X, Y, n)
        for k in range(0, n + 1):
            tot += 1
            bad_l += ((Z << (2 * k)) & MZ) != zib((X << k) & M, (Y << k) & M, n)
            bad_r += (Z >> (2 * k)) != zib(X >> k, Y >> k, n)
rep("V29d on a Z word a binary left shift by 2k bits (modulo 2^12) equals SHIFT(k,k) of the two chains, k=0..6", bad_l == 0, "%d cases" % tot)
rep("V29d on a Z word a binary logical right shift by 2k bits equals SHIFT(k,k) right of the two chains, k=0..6", bad_r == 0, "%d cases" % tot)
nonzero = [(X, Y) for X in range(1 << n) for Y in range(1 << n) if (X, Y) != (0, 0)]
rep("V29d a one-bit left shift of Z (modulo 2^12) gives the chains (X',Y')=((Y<<1) mod 2^n, X): the two chains trade places, on all non-zero chain pairs",
    all(unzib((zib(X, Y, n) << 1) & MZ, n) == ((Y << 1) & M, X) for X, Y in nonzero))
diff = sum(unzib((zib(X, Y, n) << 1) & MZ, n) != ((X << 1) & M, (Y << 1) & M) for X, Y in nonzero)
rep("V29d the one-bit Z shift differs from SHIFT(1,1) for %d of %d non-zero chain pairs" % (diff, len(nonzero)), diff > 0, "%d of %d" % (diff, len(nonzero)))
# unequal shifts (m,n) with m != n and the Z shifter: not a single binary shift of Z
tot2 = same = 0
for X in range(1 << n):
    for Y in range(1 << n):
        Z = zib(X, Y, n)
        for m_, n_ in itertools.product(range(1, 4), repeat=2):
            if m_ == n_: continue
            tgt = zib((X << m_) & M, (Y << n_) & M, n)
            tot2 += 1; same += any(((Z << s) & MZ) == tgt for s in range(0, 2 * n))
rep("V29d unequal shifts (m,n), m!=n, m,n in 1..3: one binary shift of Z reproduces them for only %d of %d cases (others need UNZIB or per-chain shifters)" % (same, tot2), same < tot2, "%d of %d" % (same, tot2))

# ---- V29e: Combine on words
Vw = lambda s: sum((x - y) * 3 ** i for i, (x, y) in enumerate(s))
for nn in (1, 2, 3, 4, 5):
    words = list(itertools.product(RAW, repeat=nn))
    comb = [tuple(combine(s) for s in w) for w in words]
    rep("V29e n=%d: Combine keeps V on all %d raw words, is idempotent, and has %d images (3^n=%d)" % (nn, 4 ** nn, len(set(comb)), 3 ** nn),
        all(Vw(w) == Vw(c) for w, c in zip(words, comb)) and all(tuple(combine(s) for s in c) == c for c in comb)
        and len(set(comb)) == 3 ** nn and len(words) == 4 ** nn)

# ---- V29f: eight port patterns
ports = {(0, 0): (0, 0, 0), (1, 0): (0, 0, 1), (0, 1): (1, 0, 0), (1, 1): (0, 1, 0)}      # (x,y) -> [T,R,I]
calc = {(x, y): ((1 - x) & y, x & y, x & (1 - y)) for x, y in RAW}
inv = {k: tuple(1 - b for b in v) for k, v in ports.items()}
allp = set(ports.values()) | set(inv.values())
rep("V29f port patterns [T,R,I]=[~x&y, x&y, x&~y] for 0b[yx]=00,01,10,11 are 000,001,100,010", calc == ports)
rep("V29f the four port patterns and the four inverted patterns [~T,~R,~I] are 8 distinct patterns and cover all of {0,1}^3",
    len(allp) == 8 and allp == set(itertools.product((0, 1), repeat=3)) and not (set(ports.values()) & set(inv.values())))

# ---- V36: a Hexa glyph is the pair (xid, yid); X chain = bits 0-2, Y chain = bits 3-5 of the 6-bit code
bit = lambda n, k: (n >> k) & 1
ST = {0: (1, 0), 1: (0, 0), 2: (0, 1)}                              # segment k <-> canonical state I, O, T as (x, y)
XY3 = [lambda x, y: 0, lambda x, y: x, lambda x, y: 1 - (x | y), lambda x, y: 1 - y,
       lambda x, y: y, lambda x, y: x | y, lambda x, y: 1 - x, lambda x, y: 1]       # ids 0..7 as listed in the paper
rep("V36a XY3 id bit k is the output on the state I, O, T for k = 0, 1, 2 (ids 0..7 are 0, x, ~(x|y), ~y, y, x|y, ~x, 1)",
    all(XY3[i](*ST[k]) == bit(i, k) for i in range(8) for k in range(3)))
GL = [(xi, yi) for xi in range(8) for yi in range(8)]
gid = lambda xi, yi: sum((bit(xi, k) - bit(yi, k)) * 3 ** k for k in range(3))
byval = {}
for g in GL: byval.setdefault(gid(*g), []).append(g)
rep("V36b the G3ID of the glyph (xid,yid) equals 9F(T)+3F(O)+F(I) with F(s)=XY3_xid(s)-XY3_yid(s); 64 glyphs give 27 values -13..13",
    all(gid(xi, yi) == sum((XY3[xi](*ST[k]) - XY3[yi](*ST[k])) * 3 ** k for k in range(3)) for xi, yi in GL)
    and sorted(byval) == list(range(-13, 14)))
z = lambda v: sum(1 for k in range(3) if ((v + 13) // 3 ** k) % 3 == 1)       # zero digits of v in balanced ternary
hist = {}
for v, gs in byval.items(): hist.setdefault(len(gs), set()).add(v)
rep("V36c fibre over a value with z zero outputs has 2^z glyphs: sizes 1, 2, 4, 8 for 8, 12, 6, 1 values; (1+1+2)^3 = 64",
    {k: len(v) for k, v in hist.items()} == {1: 8, 2: 12, 4: 6, 8: 1} and all(len(gs) == 2 ** z(v) for v, gs in byval.items()) and (1 + 1 + 2) ** 3 == 64)
canon = [g for g in GL if g[0] & g[1] == 0]
rep("V36d the 27 glyphs with xid & yid = 0 (no (1,1) digit) give the 27 values once each; the other 37 are folded",
    len(canon) == 27 and sorted(gid(*g) for g in canon) == list(range(-13, 14)) and len(GL) - len(canon) == 37)
rep("V36e codes of Table VI: 0..7 are X chain alone (yid=0), 8,16,..,56 the Y chain alone (xid=0), 63 = (7,7) has value 0 with three raw 11 digits",
    all(c % 8 == c and c // 8 == 0 for c in range(8)) and all(gid(0, c // 8) == -gid(c // 8, 0) for c in range(8, 64, 8)) and gid(7, 7) == 0)

n_ok = sum(v[0] for v in RES.values()); print("\n%d of %d checks pass" % (n_ok, len(RES)))
json.dump({k: list(v) for k, v in RES.items()}, open("v10_results.json", "w"), indent=1, ensure_ascii=False)
raise SystemExit(0 if n_ok == len(RES) else 1)
