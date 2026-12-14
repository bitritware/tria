"""Bit-parallel evaluator for Yosys write_json primitive netlists ($_AND_ etc.)."""
import json, numpy as np
M64 = np.uint64(0xFFFFFFFFFFFFFFFF)

def load(path, top):
    j = json.load(open(path))
    return j["modules"][top]

def lane_words(nlanes_log2, lane_bit):
    """Packed 64-lane words for the input bit that equals bit `lane_bit` of the lane index L."""
    nw = max(1, (1 << nlanes_log2) // 64)
    if lane_bit < 6:
        pat = 0
        for j in range(64):
            if (j >> lane_bit) & 1: pat |= (1 << j)
        return np.full(nw, np.uint64(pat), dtype=np.uint64)
    w = np.arange(nw, dtype=np.uint64)
    return np.where(((w >> np.uint64(lane_bit - 6)) & np.uint64(1)) == 1, M64, np.uint64(0)).astype(np.uint64)

def evaluate(mod, inputs, nw):
    """inputs: dict port -> list(per bit) of uint64 arrays.  Returns dict port -> list of arrays (outputs)."""
    val = {"0": np.zeros(nw, np.uint64), "1": np.full(nw, M64, np.uint64), "x": np.zeros(nw, np.uint64)}
    for p, info in mod["ports"].items():
        if info["direction"] == "input":
            for b, arr in zip(info["bits"], inputs[p]): val[b] = arr
    cells = mod["cells"]
    drv = {}
    for name, c in cells.items():
        for bit in c["connections"].get("Y", []): drv[bit] = name
    order, seen, state = [], set(), {}
    # iterative DFS topological order
    for name in cells:
        if name in state: continue
        stack = [(name, 0)]
        while stack:
            n, i = stack.pop()
            if i == 0:
                if state.get(n) == 2: continue
                state[n] = 1
            c = cells[n]
            deps = [b for k in ("A", "B", "S") for b in c["connections"].get(k, []) if b in drv]
            if i < len(deps):
                stack.append((n, i + 1))
                d = drv[deps[i]]
                if state.get(d) != 2: stack.append((d, 0))
            else:
                state[n] = 2; order.append(n)
    for n in order:
        c = cells[n]; t = c["type"]; cn = c["connections"]
        if t == "$scopeinfo": continue
        g = lambda k: val[cn[k][0]]
        if t == "$_NOT_": y = ~g("A")
        elif t == "$_AND_": y = g("A") & g("B")
        elif t == "$_OR_": y = g("A") | g("B")
        elif t == "$_XOR_": y = g("A") ^ g("B")
        elif t == "$_XNOR_": y = ~(g("A") ^ g("B"))
        elif t == "$_NAND_": y = ~(g("A") & g("B"))
        elif t == "$_NOR_": y = ~(g("A") | g("B"))
        elif t == "$_ANDNOT_": y = g("A") & ~g("B")
        elif t == "$_ORNOT_": y = g("A") | ~g("B")
        elif t == "$_MUX_": y = (g("A") & ~g("S")) | (g("B") & g("S"))
        elif t == "$_BUF_": y = g("A")
        else: raise RuntimeError("unsupported cell " + t)
        val[cn["Y"][0]] = y
    out = {}
    for p, info in mod["ports"].items():
        if info["direction"] == "output": out[p] = [val[b] for b in info["bits"]]
    return out

def cell_histogram(mod):
    h = {}
    for c in mod["cells"].values():
        if c["type"] != "$scopeinfo": h[c["type"]] = h.get(c["type"], 0) + 1
    return h

def unpack(arr, nlanes):
    return np.unpackbits(arr.view(np.uint8), bitorder="little")[:nlanes]
