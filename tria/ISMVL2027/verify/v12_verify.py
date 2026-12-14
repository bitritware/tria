"""TRIA v1.3 check V31 (pure Python, logic level only).
 V31  the seven Chai operators as chain-pair forms (f_x, f_y) in the compact form of the paper's Table 2
      a  the five binary operators SYN, DIF, OR, XOR, AND: (f_x, f_y) equals the canonical BID of the arithmetic definition on all nine canonical operand pairs
      b  NOT(B) = (not B_x, 0) and ANT(B) = (B_y, B_x) equal their definitions on the three canonical values
      c  the compact OR and XOR forms (xor inside, or outside) equal the minimized sums of products of the supplement table (V26) on the nine canonical pairs;
         the remaining forms are the same expressions; the number of raw pairs (of 16) on which compact and SOP forms differ is reported
      d  every result is canonical (never raw 11): f_x AND f_y = 0 for all seven operators on the canonical pairs; f_y = 0 identically for OR, XOR, NOT
Definitions.  Canonical BID of d: +1 = (1,0), 0 = (0,0), -1 = (0,1) (scheme 1; x is the plus chain).  sgn(v) = (v>0)-(v<0), fold(v) = (v != 0).
Run:  python3 -I v12_verify.py | tee v12_verify.log"""
import itertools, json
RES = {}
def rep(k, ok, d=""):
    RES[k] = (bool(ok), d); print(("PASS " if ok else "FAIL ") + k + (("  -- " + d) if d else ""))
sg = lambda v: (v > 0) - (v < 0); fo = lambda v: int(v != 0); n = lambda v: 1 - v
CAN = {0: (0, 0), 1: (1, 0), -1: (0, 1)}
DEF = {"SYN": lambda a, b: sg(a + b), "DIF": lambda a, b: sg(a - b), "OR": lambda a, b: fo(a + b),
       "XOR": lambda a, b: fo(a - b), "AND": lambda a, b: sg(4 * a * b)}
# compact forms of the paper (Table 2)
COMP = {"SYN": lambda Ax, Ay, Bx, By: ((Ax & n(By)) | (n(Ay) & Bx), (n(Ax) & By) | (Ay & n(Bx))),
        "DIF": lambda Ax, Ay, Bx, By: ((Ax & n(Bx)) | (n(Ay) & By), (n(Ax) & Bx) | (Ay & n(By))),
        "OR":  lambda Ax, Ay, Bx, By: ((Ax ^ By) | (Ay ^ Bx), 0),
        "XOR": lambda Ax, Ay, Bx, By: ((Ax ^ Bx) | (Ay ^ By), 0),
        "AND": lambda Ax, Ay, Bx, By: ((Ax & Bx) | (Ay & By), (Ax & By) | (Ay & Bx))}
# minimized sums of products of the supplement table (V26), as printed there
SOP = {"OR": lambda Ax, Ay, Bx, By: ((n(Ax) & By) | (Ax & n(By)) | (n(Ay) & Bx) | (Ay & n(Bx)), 0),
       "XOR": lambda Ax, Ay, Bx, By: ((n(Ax) & Bx) | (Ax & n(Bx)) | (n(Ay) & By) | (Ay & n(By)), 0)}
V3 = (-1, 0, 1)
bad = {k: [(a, b) for a, b in itertools.product(V3, V3)
           if COMP[k](*CAN[a], *CAN[b]) != CAN[DEF[k](a, b)]] for k in COMP}
rep("V31a SYN, DIF, OR, XOR, AND: compact (f_x, f_y) equals the canonical BID of the definition on all 9 canonical pairs (0 mismatches each)",
    all(not v for v in bad.values()), "mismatches " + str({k: len(v) for k, v in bad.items()}))
NOTf = lambda Bx, By: (n(Bx), 0); ANTf = lambda Bx, By: (By, Bx)
rep("V31b NOT(B) = (not B_x, 0) = BID of sgn(1-B) and ANT(B) = (B_y, B_x) = BID of -B on the 3 canonical values",
    all(NOTf(*CAN[b]) == CAN[sg(1 - b)] and ANTf(*CAN[b]) == CAN[-b] for b in V3))
dif = {k: [(a, b) for a, b in itertools.product(V3, V3) if COMP[k](*CAN[a], *CAN[b]) != SOP[k](*CAN[a], *CAN[b])] for k in SOP}
raw = {k: sum(COMP[k](*A, *B) != SOP[k](*A, *B) for A in itertools.product((0, 1), repeat=2) for B in itertools.product((0, 1), repeat=2)) for k in SOP}
rep("V31c compact OR and XOR equal the supplement sums of products on all 9 canonical pairs", all(not v for v in dif.values()),
    "raw pairs (of 16) on which they differ: " + str(raw))
ok_can = all(not (COMP[k](*CAN[a], *CAN[b])[0] & COMP[k](*CAN[a], *CAN[b])[1]) for k in COMP for a, b in itertools.product(V3, V3)) \
    and all(not (NOTf(*CAN[b])[0] & NOTf(*CAN[b])[1]) and not (ANTf(*CAN[b])[0] & ANTf(*CAN[b])[1]) for b in V3)
rep("V31d no result of the seven chain-pair forms is the raw state 11 on canonical operands", ok_can)
rep("V31d f_y = 0 identically for OR, XOR and NOT (their range is {0,+1})",
    all(COMP[k](*A, *B)[1] == 0 for k in ("OR", "XOR") for A in itertools.product((0, 1), repeat=2) for B in itertools.product((0, 1), repeat=2))
    and all(NOTf(*B)[1] == 0 for B in itertools.product((0, 1), repeat=2)))
n_ok = sum(v[0] for v in RES.values()); print("\n%d of %d checks pass" % (n_ok, len(RES)))
json.dump({k: list(v) for k, v in RES.items()}, open("v12_results.json", "w"), indent=1, ensure_ascii=False)
raise SystemExit(0 if n_ok == len(RES) else 1)
