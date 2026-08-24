#!/usr/bin/env python3
"""celltopo — the L0 device→gate certificate: a standard cell's *transistor
network* provably computes the Boolean *function* the digital tools assume.

The precondition at the bottom of the tower is "silicon computes the logic": the
synthesis netlist (L3) and everything above it trust that a cell named
`sky130_fd_sc_hd__nand2_1` actually computes NAND. That trust is discharged, per
cell, by the cell's transistor netlist — the same CDL that LVS checks the layout
against. This module reads that netlist and *derives* the cell's function by
switch-level evaluation, then checks it against the Liberty `function` attribute
(what the tools were told). Agreement, over the finite library, is the L0
certificate; it is amortised once per cell, not per instance.

Model (static CMOS, the digital regime — the E1 envelope is a *separate* analog
obligation this does not touch): an nfet is a switch closed when its gate is 1, a
pfet when its gate is 0. A node is pulled to 0 iff a closed-nfet path reaches
VGND, to 1 iff a closed-pfet path reaches VPWR. A well-formed combinational cell
drives each output to exactly one rail for every input — never both (a short),
never neither (a float). Cells that float by design (tristates: ebuf*/einv*) or
hold state (flops/latches: cross-coupled feedback) are classified out as the two
documented exception classes, not miscertified.

Usage:
    celltopo.py <cell>              certify one cell, print its derived table
    celltopo.py --all               coverage over the whole library
    from celltopo import Library; ...
"""
import re
import sys
import itertools
from pathlib import Path

RAILS = {"VGND": 0, "VPWR": 1, "VPB": 1, "VNB": 0}  # VPB/VNB are body taps (inert to conduction)
PWR, GND = "VPWR", "VGND"


class Cell:
    def __init__(self, name, ports):
        self.name = name
        self.ports = ports
        self.pindir = {}          # pin -> 'I'/'O'
        self.fets = []            # (kind 'n'/'p', d, g, s)
        self.wl = {}              # (kind,d,g,s) -> (w, l)
        self.mult = {}            # (kind,d,g,s) -> device multiplier m (parallel fingers)
        self.model = {}           # (kind,d,g,s) -> model suffix (e.g. 'nfet_01v8', 'pfet_01v8_hvt')

    @property
    def inputs(self):
        return [p for p in self.ports if self.pindir.get(p) == "I" and p not in RAILS]

    @property
    def outputs(self):
        return [p for p in self.ports if self.pindir.get(p) == "O"]

    def gate_nets(self):
        return {g for _, _, g, _ in ((k, d, g, s) for k, d, g, s in self.fets)}


def parse_cdl(path):
    """CDL -> {cellname: Cell}. Tolerant of line continuations (+)."""
    cells = {}
    cur = None
    text = Path(path).read_text(errors="replace")
    # join continuation lines
    text = re.sub(r"\n\+\s*", " ", text)
    for line in text.splitlines():
        s = line.strip()
        if s.upper().startswith(".SUBCKT"):
            toks = s.split()
            cur = Cell(toks[1], toks[2:])
            cells[cur.name] = cur
        elif s.startswith("*.PININFO") and cur:
            for tok in s.split()[1:]:
                if ":" in tok:
                    pin, d = tok.split(":")
                    cur.pindir[pin] = d
        elif s.upper().startswith(".ENDS"):
            cur = None
        elif cur and s and s[0] in "Mm":
            toks = s.split()
            # M<name> d g s b model ...
            if len(toks) >= 6:
                _, d, g, snode, _b, model = toks[:6]
                kind = "n" if "nfet" in model else ("p" if "pfet" in model else None)
                if kind:
                    cur.fets.append((kind, d, g, snode))
                    wm = re.search(r"\bw=([\d.]+)", s); lm = re.search(r"\bl=([\d.]+)", s)
                    if wm and lm:
                        cur.wl[(kind, d, g, snode)] = (float(wm.group(1)), float(lm.group(1)))
                    cur.model[(kind, d, g, snode)] = model
                    mm = re.search(r"\bm=(\d+)", s)
                    cur.mult[(kind, d, g, snode)] = int(mm.group(1)) if mm else 1
    return cells


def _reach(cell, start, rail, kind, val):
    """Is `rail` reachable from `start` over closed `kind`-fets under assignment
    `val` (net->0/1/X)? Returns True (definite path), False (no path possible even
    optimistically), or None (indeterminate: a path exists but gated by an X)."""
    # edge closed? nfet closed iff gate==1, pfet iff gate==0.
    def state(g):
        v = val.get(g, "X")
        if v == "X":
            return "X"
        on = (v == 1) if kind == "n" else (v == 0)
        return "on" if on else "off"

    # BFS over definite-on edges first
    def bfs(allow_x):
        seen, stack = {start}, [start]
        while stack:
            n = stack.pop()
            if n == rail:
                return True
            for k, d, g, s in cell.fets:
                if k != kind:
                    continue
                st = state(g)
                if st == "off":
                    continue
                if st == "X" and not allow_x:
                    continue
                for a, b in ((d, s), (s, d)):
                    if a == n and b not in seen:
                        seen.add(b); stack.append(b)
        return False

    if bfs(allow_x=False):
        return True
    if not bfs(allow_x=True):
        return False
    return None


def eval_cell(cell, assign):
    """Switch-level fixpoint. assign: input pin -> 0/1. Returns net->0/1/X/'exp'
    ('exp' = both rails drive it: a contention/short)."""
    val = dict(RAILS)
    val.update(assign)
    nodes = {d for _, d, _, s in cell.fets} | {s for _, d, _, s in cell.fets}
    nodes -= set(val)
    for _ in range(len(nodes) + 4):  # converges in #stages
        changed = False
        for n in nodes:
            if val.get(n, "X") != "X":
                continue
            lo = _reach(cell, n, GND, "n", val)
            hi = _reach(cell, n, PWR, "p", val)
            nv = "X"
            if lo is True and hi is False:
                nv = 0
            elif hi is True and lo is False:
                nv = 1
            elif lo is True and hi is True:
                nv = "exp"      # both rails -> short (or a fought node)
            if nv != "X":
                val[n] = nv; changed = True
        if not changed:
            break
    return val


def channel_components(cell):
    """Partition fets into channel-connected components: nodes joined by a
    source-drain edge, with the power rails excluded as connectors (they are
    global, not part of any one gate's switching island). Returns a list of
    dicts: {nodes, gates, fets}."""
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b):
        parent[find(a)] = find(b)
    for k, d, g, s in cell.fets:
        for n in (d, s):
            parent.setdefault(n, n)
        if d not in RAILS and s not in RAILS:
            union(d, s)          # rails do not merge islands
    comps = {}
    for k, d, g, s in cell.fets:
        # attach a fet to the component of its non-rail terminal(s)
        anchor = d if d not in RAILS else (s if s not in RAILS else d)
        root = find(anchor)
        c = comps.setdefault(root, {"nodes": set(), "gates": set(), "fets": []})
        c["fets"].append((k, d, g, s))
        c["gates"].add(g)
        for n in (d, s):
            if n not in RAILS:
                c["nodes"].add(n)
    return list(comps.values())


def classify(cell):
    """combinational | sequential | odd — from CCC topology, not the cell name.
    A CCC's internal nodes are driven; its gates are what drive it. If the
    CCC-dependency graph has a cycle (one island's driven node gates another that
    gates it back), the cell holds state (a bistable) => sequential. A DAG of CCCs
    is feed-forward combinational (possibly multistage: and2 = nand-island →
    inverter-island)."""
    outs = cell.outputs
    if not outs:
        return "odd"
    if len(cell.inputs) > 12:
        return "wide"
    comps = channel_components(cell)
    ins = set(cell.inputs)
    # node -> component index it is *driven by* (a non-input node it owns)
    driver_of = {}
    for i, c in enumerate(comps):
        for n in c["nodes"]:
            if n not in ins:
                driver_of[n] = i
    # edge i->j if a node driven by comp i is a gate of comp j
    adj = {i: set() for i in range(len(comps))}
    for j, c in enumerate(comps):
        for g in c["gates"]:
            i = driver_of.get(g)
            if i is not None and i != j:
                adj[i].add(j)
    # cycle detection
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {i: WHITE for i in adj}
    def has_cycle(u):
        color[u] = GRAY
        for v in adj[u]:
            if color[v] == GRAY or (color[v] == WHITE and has_cycle(v)):
                return True
        color[u] = BLACK
        return False
    if any(color[i] == WHITE and has_cycle(i) for i in adj):
        return "sequential"
    return "combinational"


def truth_table(cell):
    """{input_tuple: output_tuple} for a combinational cell, plus anomalies."""
    ins, outs = cell.inputs, cell.outputs
    tt, floats, shorts = {}, [], []
    for bits in itertools.product((0, 1), repeat=len(ins)):
        val = eval_cell(cell, dict(zip(ins, bits)))
        ov = tuple(val.get(o, "X") for o in outs)
        tt[bits] = ov
        for o, v in zip(outs, ov):
            if v == "X":
                floats.append((bits, o))
            elif v == "exp":
                shorts.append((bits, o))
    return ins, outs, tt, floats, shorts


# ---- Liberty function reference ----
def liberty_functions(lib_path, cellname):
    """{output_pin: expr} from the Liberty for one cell."""
    text = Path(lib_path).read_text(errors="replace")
    m = re.search(r'\n\s*cell \("?%s"?\)\s*\{' % re.escape(cellname), text)
    if not m:
        return {}
    # slice to matching brace depth
    i = m.end(); depth = 1; end = i
    while i < len(text) and depth:
        if text[i] == "{": depth += 1
        elif text[i] == "}": depth -= 1
        i += 1
    body = text[m.end():i]
    funcs = {}
    for pm in re.finditer(r'pin \("?(\w+)"?\)\s*\{(.*?)\n        \}', body, re.S):
        pin, pbody = pm.group(1), pm.group(2)
        fm = re.search(r'function\s*:\s*"([^"]*)"', pbody)
        if fm:
            funcs[pin] = fm.group(1)
    return funcs


def eval_expr(expr, env):
    """Evaluate a Liberty function expr. Ops: ! ' (not), & * space (and),
    | + (or), ^ (xor). env: name->0/1."""
    # tokenizer: names, 0/1 constants, operators; adjacency = AND
    toks = re.findall(r"[A-Za-z_]\w*|[01]|!|'|\(|\)|&|\||\^|\+|\*", expr)
    pos = 0
    def peek(): return toks[pos] if pos < len(toks) else None
    def eat():
        nonlocal pos
        t = toks[pos] if pos < len(toks) else None
        pos += 1
        return t
    def atom():
        nonlocal pos
        t = peek()
        if t == "!":
            eat(); return 1 - atom()
        if t == "(":
            eat(); v = expr_or()
            if peek() == ")": eat()
            return postfix(v)
        t = eat()  # a name or constant
        if t in ("0", "1"):
            return postfix(int(t))
        if t is None:
            raise ValueError("truncated function expr")
        return postfix(env[t])
    def postfix(v):
        while peek() == "'":
            eat(); v = 1 - v
        return v
    def expr_and():
        v = atom()
        while peek() in ("&", "*") or (peek() not in (None, ")", "|", "+", "^")):
            if peek() in ("&", "*"):
                eat()
            v = v & atom()
        return v
    def expr_xor():
        v = expr_and()
        while peek() == "^":
            eat(); v = v ^ expr_and()
        return v
    def expr_or():
        v = expr_xor()
        while peek() in ("|", "+"):
            eat(); v = v | expr_xor()
        return v
    return expr_or()


class Library:
    def __init__(self, cdl, lib):
        self.cells = parse_cdl(cdl)
        self.lib = lib

    def certify(self, cellname):
        cell = self.cells[cellname]
        cls = classify(cell)
        if cls != "combinational":
            return {"cell": cellname, "class": cls, "status": "deferred"}
        ins, outs, tt, floats, shorts = truth_table(cell)
        funcs = liberty_functions(self.lib, cellname)
        mismatches = []
        checked = []
        for o in outs:
            if o not in funcs:
                mismatches.append(f"{o}: no Liberty function"); continue
            ok = True
            try:
                for bits in itertools.product((0, 1), repeat=len(ins)):
                    env = dict(zip(ins, bits))
                    want = eval_expr(funcs[o], env)
                    got = tt[bits][outs.index(o)]
                    if got != want:
                        ok = False
                        mismatches.append(f"{o}={funcs[o]}: at {dict(zip(ins,bits))} transistors→{got} liberty→{want}")
                        break
            except (KeyError, ValueError) as e:
                ok = False
                mismatches.append(f"{o}={funcs[o]}: unparsed ({e})")
            if ok:
                checked.append(f"{o}={funcs[o]}")
        status = "CERTIFIED" if checked and not mismatches and not floats and not shorts else "MISMATCH"
        if floats: status = "FLOAT"          # tristate-like: should be classified out
        if shorts: status = "SHORT"
        return {"cell": cellname, "class": cls, "status": status, "inputs": ins,
                "outputs": outs, "checked": checked, "mismatches": mismatches,
                "floats": floats[:3], "shorts": shorts[:3]}


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    import os
    PDK = os.environ.get("PDK_ROOT",
        "/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71")
    base = f"{PDK}/sky130A/libs.ref/sky130_fd_sc_hd"
    cdl = f"{base}/cdl/sky130_fd_sc_hd.cdl"
    lib = f"{base}/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
    L = Library(cdl, lib)
    if len(sys.argv) > 1 and sys.argv[1] == "--all":
        from collections import Counter
        tally = Counter()
        cert, mism = [], []
        for name in sorted(L.cells):
            r = L.certify(name)
            tally[r["status"]] += 1
            if r["status"] == "CERTIFIED": cert.append(name)
            elif r["status"] == "MISMATCH": mism.append((name, r["mismatches"][:1]))
        print(f"library: {len(L.cells)} cells")
        for k, v in tally.most_common():
            print(f"  {k:12} {v}")
        if mism:
            print("\nMISMATCHES (investigate):")
            for n, m in mism[:20]:
                print(f"  {n}: {m}")
    elif len(sys.argv) > 1:
        name = sys.argv[1]
        if not name.startswith("sky130"):
            name = "sky130_fd_sc_hd__" + name
        r = L.certify(name)
        print(r["cell"], "->", r["status"], f"({r['class']})")
        for c in r.get("checked", []):
            print("  ✓", c)
        for m in r.get("mismatches", []):
            print("  ✗", m)
    else:
        print(__doc__)
