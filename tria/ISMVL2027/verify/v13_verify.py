"""V32-V38: stage-by-stage cost of the dual adder; the same adders after ABC optimization; two arithmetic facts; the SUM/CRY adder netlist; the sign of A-B; the matched SUM/CRY alternative.
Needs Yosys (yowasp-yosys, or the command in TRIA_YOSYS).  Run through run_all.py, or:  python3 -I v13_verify.py"""
import itertools, json, math, os, subprocess, sys
YOSYS = json.loads(os.environ["TRIA_YOSYS"]) if "TRIA_YOSYS" in os.environ else ["yowasp-yosys"]   # set by run_all.py
sys.setrecursionlimit(100000)
here = os.path.dirname(os.path.abspath(__file__)); rtl = os.path.join(here, "..", "rtl")
RES = {}
def rep(k, ok, d=""):
    RES[k] = (bool(ok), d); print(("PASS " if ok else "FAIL ") + k + (("  -- " + d) if d else ""))

PRE = "proc; flatten; opt -full; techmap; simplemap; opt -full; "
def ys(script):
    return subprocess.run(YOSYS + ["-q", "-p", script], capture_output=True, text=True)
def read(f, top, params):
    pa = "".join(f"chparam -set {k} {v} {top}; " for k, v in params.items())
    return f"read_verilog -sv {rtl}/{f}; {pa}hierarchy -top {top}; "
def synth(f, top, params, abc=False):
    j = os.path.join(here, "v13_netlist.json")
    extra = "abc -g simple; " if abc else ""
    p = ys(read(f, top, params) + PRE + extra + f"opt_clean; write_json {j}")
    assert p.returncode == 0, p.stderr
    m = json.load(open(j))["modules"]
    return m[top] if top in m else list(m.values())[0]
def count(mod):                                   # same rule as v06: an inverter feeding one AND/OR is absorbed
    cells = {k: v for k, v in mod["cells"].items() if v["type"] != "$scopeinfo"}
    fan, drv = {}, {}
    for k, c in cells.items():
        for p in ("A", "B", "S"):
            for b in c["connections"].get(p, []): fan.setdefault(b, []).append(k)
        for b in c["connections"].get("Y", []): drv[b] = k
    absorbed, gates, inv = set(), 0, 0
    for k, c in cells.items():
        if c["type"] == "$_NOT_":
            fo = fan.get(c["connections"]["Y"][0], [])
            if len(fo) == 1 and cells[fo[0]]["type"] in ("$_AND_", "$_OR_"): absorbed.add(k); continue
            inv += 1
        else: gates += 1
    memo = {}
    def depth(bit):
        if bit not in drv: return 0
        k = drv[bit]
        if k not in memo:
            c = cells[k]
            memo[k] = (0 if k in absorbed else 1) + max([depth(b) for p in ("A", "B", "S") for b in c["connections"].get(p, [])] + [0])
        return memo[k]
    outs = [b for p in mod["ports"].values() if p["direction"] == "output" for b in p["bits"]]
    return gates, inv, max(depth(b) for b in outs)
def equivalent(gold, gate, abc):                  # SAT proof on the 9-digit netlists
    extra = "abc -g simple; " if abc else ""
    s = (read(*gold) + "proc; flatten; opt -full; rename -top gold; design -stash gold; "
         + read(*gate) + PRE + extra + "opt_clean; rename -top gate; design -stash gate; "
         + "design -copy-from gold -as gold gold; design -copy-from gate -as gate gate; "
         + "miter -equiv -flatten gold gate miter; hierarchy -top miter; sat -verify -prove trigger 0 miter")
    return ys(s).returncode == 0

TRIA = ("tria_add.v", "tria_add", {"N": 9}); CHAI = ("adder.v", "add_chai", {"N": 9})

# ---- V32 stage breakdown
st = [count(synth("tria_stages.v", "tria_stages", {"M": M, "N": 9})) for M in range(4)]
rep("V32a cumulative gates / levels: two binary adders, +combine, +translate, +Zctrl selection",
    [(g, l) for g, i, l in st] == [(116, 25), (152, 34), (287, 62), (323, 71)], " ".join("%d/%d" % (g, l) for g, i, l in st))
rep("V32b the last cut is the adder of tria_add.v (SAT equivalence)",
    equivalent(TRIA, ("tria_stages.v", "tria_stages", {"M": 3, "N": 9}), False))

# ---- V33 the same two ternary adders and the binary baselines after ABC
opt = {n: count(synth(f, t, p, True)) for n, (f, t, p) in
       {"dual": TRIA, "sumcry": CHAI, "bin9": ("adder.v", "add_bin", {"N": 9}), "bin15": ("adder.v", "add_bin", {"N": 15})}.items()}
rep("V33a ABC (-g simple): gates, inverters, levels", opt == {"dual": (404, 42, 56), "sumcry": (332, 37, 29), "bin9": (42, 0, 17), "bin15": (72, 0, 29)},
    " ".join("%s=%d+%d/%d" % ((n,) + v) for n, v in opt.items()))
rep("V33b optimized dual adder equals its RTL (SAT)", equivalent(TRIA, TRIA, True))
rep("V33c optimized SUM/CRY adder equals its RTL (SAT)", equivalent(CHAI, CHAI, True))

# ---- V38 matched alternative: SUM/CRY adder + two binary adders + the same Z_ctrl selection, with the ports of tria_add
ALT = ("adder.v", "add_chai_dual", {"N": 9})
alt_raw, alt_opt = count(synth(*ALT)), count(synth(*ALT, True))
rep("V38a the matched alternative equals tria_add on all inputs of both modes, N=9 (SAT), as written and after ABC",
    equivalent(TRIA, ALT, False) and equivalent(TRIA, ALT, True))
rep("V38b matched alternative: gates, inverters, levels as written and after ABC (dual adder: 323/0/71 and 404/42/56)",
    alt_raw == (697, 0, 78) and alt_opt == (489, 37, 31), "raw %d/%d/%d  abc %d/%d/%d" % (alt_raw + alt_opt))

# ---- V34 right shift is rounding to the nearest integer; the result combine is required
n = 6
val = lambda w: sum(((w >> i) & 1) * 3 ** i for i in range(n))
bad = 0
for x in range(1 << n):
    for y in range(1 << n):
        V = val(x) - val(y)
        for k in range(n + 1):
            bad += (val(x >> k) - val(y >> k)) != math.floor(V / 3 ** k + 0.5)
rep("V34a D-mode SHIFTX right by k gives V/3^k rounded to the nearest integer, all raw words n=6, k=0..6", bad == 0, "%d cases" % (64 * 64 * 7))
def digit(v, post):
    Ax, Ay, Bx, By, Cx, Cy = v
    tx, ty = Ax + Bx + Cx, Ay + By + Cy
    Gx, Sx, Gy, Sy = tx >> 1, tx & 1, ty >> 1, ty & 1
    if post: Gx, Gy, Sx, Sy = Gx & ~Gy, Gy & ~Gx, Sx & ~Sy, Sy & ~Sx
    if Gx ^ Gy:
        if Gx: Gx, Sx, Gy, Sy = Gx ^ Sy, Gx & Sy, Gy, Gx ^ Sx ^ Sy
        else:  Gx, Sx, Gy, Sy = Gx, Gy ^ Sy ^ Sx, Gy ^ Sx, Gy & Sx
    return Gx, Sx, Gy, Sy
def fails(post):
    c = 0
    for v in itertools.product((0, 1), repeat=6):
        Gx, Sx, Gy, Sy = digit(v, post)
        c += (v[0] - v[1] + v[2] - v[3] + v[4] - v[5]) != (Sx - Sy) + 3 * (Gx - Gy)
    return c
rep("V34b the digit identity holds on all 64 inputs with the result combine and fails on 6 without it", fails(True) == 0 and fails(False) == 6,
    "with %d, without %d" % (fails(True), fails(False)))

PAIR = {"O": (0, 0), "I": (1, 0), "T": (0, 1), "R": (1, 1)}      # digits least significant first
V3 = lambda w: sum((PAIR[c][0] - PAIR[c][1]) * 3 ** i for i, c in enumerate(w))
carry, out = (0, 0), ""
for a, b in zip("IRR", "IIO"):
    Gx, Sx, Gy, Sy = digit(PAIR[a] + PAIR[b] + carry, True)
    carry = (Gx, Gy); out += next(k for k, v in PAIR.items() if v == (Sx, Sy))
rep("V34c worked example of the paper: IRR (=1) + IIO (=4) gives digits TTI (=5), final carry O",
    V3("IRR") == 1 and V3("IIO") == 4 and out == "TTI" and carry == (0, 0) and V3(out) == 5, out)
# ---- V35 function of the SUM/CRY ripple adder netlist (V19 and V33 report its cost)
sys.path.insert(0, here); import numpy as np, netlist_eval as ne
def add_chai_wrong(N):                            # exhaustive over all raw operands (all four BID states per digit)
    mod = synth("adder.v", "add_chai", {"N": N})
    L = np.arange(2 ** (4 * N)); nw = (len(L) + 63) // 64
    v = [(L >> (k * N)) & (2 ** N - 1) for k in range(4)]
    def pack(x):
        pad = np.zeros(nw * 64, np.uint8); pad[:len(x)] = x
        return np.packbits(pad, bitorder="little").view(np.uint64)
    o = ne.evaluate(mod, {p: [pack((v[k] >> i) & 1) for i in range(N)] for k, p in enumerate(("ax", "ay", "bx", "by"))}, nw)
    bit = lambda p, i: ne.unpack(o[p][i], len(L)).astype(np.int64)
    got = (bit("cp", 0) - bit("cn", 0)) * 3 ** N
    both = bit("cp", 0) & bit("cn", 0)
    for i in range(N):
        got += (bit("sp", i) - bit("sn", i)) * 3 ** i; both |= bit("sp", i) & bit("sn", i)
    Vp = lambda x, y: sum((((x >> i) & 1) - ((y >> i) & 1)) * 3 ** i for i in range(N))
    return int(((got != Vp(v[0], v[1]) + Vp(v[2], v[3])) | (both != 0)).sum()), len(L)
res = [add_chai_wrong(N) for N in (3, 5)]
rep("V35 SUM/CRY ripple adder netlist: result equals V(A)+V(B) on all raw operands, N=3 and N=5",
    all(w == 0 for w, n in res), ", ".join("%d wrong of %d" % r for r in res))
# ---- V37 multi-digit comparison: sign of A-B is the sign of its leading non-zero digit, final carry digit included
RAW = {0: (0, 0), 1: (1, 0), 2: (0, 1), 3: (1, 1)}
def lead_mismatch(N, with_carry):
    bad = 0
    for sa in itertools.product(range(4), repeat=N):
        va = sum((RAW[s][0] - RAW[s][1]) * 3 ** i for i, s in enumerate(sa))
        for sb in itertools.product(range(4), repeat=N):
            vb = sum((RAW[s][0] - RAW[s][1]) * 3 ** i for i, s in enumerate(sb))
            c, digs = (0, 0), []
            for i in range(N):                                    # A - B: the chains of B are exchanged
                Gx, Sx, Gy, Sy = digit(RAW[sa[i]] + (RAW[sb[i]][1], RAW[sb[i]][0]) + c, True)
                digs.append(Sx - Sy); c = (Gx, Gy)
            seq = ([c[0] - c[1]] if with_carry else []) + digs[::-1]
            lead = next((d for d in seq if d), 0)
            bad += lead != ((va - vb > 0) - (va - vb < 0))
    return bad
b1, b0 = lead_mismatch(4, True), lead_mismatch(4, False)
rep("V37 sign of A-B equals the sign of its leading non-zero digit, final carry digit included: all 65536 raw operand pairs, N=4; omitting the carry digit fails",
    b1 == 0 and b0 > 0, "with carry %d wrong, without %d wrong" % (b1, b0))
os.remove(os.path.join(here, "v13_netlist.json"))
n_ok = sum(v[0] for v in RES.values()); print("\n%d of %d checks pass" % (n_ok, len(RES)))
json.dump({k: list(v) for k, v in RES.items()}, open("v13_results.json", "w"), indent=1)
raise SystemExit(0 if n_ok == len(RES) else 1)
