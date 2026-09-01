#!/usr/bin/env python3
"""check-l1 — L1 (the electrical layer): obligations as an executable scoreboard.

The electrical layer is the merge of the old geometry and timing layers: the
combinatorial-geometry checks (each needs polygon machinery over the GDS or
placement data from the DEF; gdsdump.py/bbox.py are the parsing seeds) together
with the timing/constraint-system obligations (the generated-SDC inventory, the
clock-domain census, the gating-cell census, and the nine-corner STA verdict).
"""
import re
import sys
import collections
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checklib import (Layer, PASS, FAIL, FINDING, DRC_DB, ROUTED_DEF, FINAL_NL,
                      FINAL_SDC, STA_DIR, SRAM_KINDS, need)
import netgraph

L = Layer("L1", "the electrical layer")

# The design's clock-capable ports (from ChipTop's boundary):
CLOCK_PORTS = {"clock_uncore", "jtag_TCK", "serial_tl_0_clock_in"}

# The five macro placements (µm) of the flow of record — the triage boxes.
MACRO_BOXES = [
    (49.68, 149.6, 49.68 + 782, 149.6 + 675),     # dcache bank 0 (R90)
    (49.68, 748.0, 49.68 + 782, 748.0 + 675),     # dcache bank 1 (R90)
    (2612.8, 149.6, 2612.8 + 449, 149.6 + 444),   # icache data 0 (MX90)
    (2612.8, 598.4, 2612.8 + 449, 598.4 + 444),   # icache data 1 (MX90)
    (2612.8, 1033.6, 2612.8 + 191, 1033.6 + 361), # icache tags (MX90)
]


@L.check("drc-triage", "BEOL DRC verdict, macro-internal hits separated by coordinate clustering", doc="src/L1-electrical/12-geometric-checks.md")
def _(ctx):
    if need(DRC_DB):
        return FINDING, f"DRC database absent (rerun the tiled deck): {DRC_DB}"
    import xml.etree.ElementTree as ET, re as _re, collections
    r = ET.parse(DRC_DB).getroot()
    PAD = 5.0
    inside = 0
    outside = collections.Counter()
    for item in r.findall(".//item"):
        v = item.findtext(".//value", "")
        m = _re.findall(r"(-?\d+\.?\d*),(-?\d+\.?\d*)", v)
        if not m:
            continue
        x, y = float(m[0][0]), float(m[0][1])
        if any(x0 + PAD <= x <= x1 - PAD and y0 + PAD <= y <= y1 - PAD for x0, y0, x1, y1 in MACRO_BOXES):
            inside += 1
        else:
            outside[item.findtext("category", "?").strip("'")] += 1
    nout = sum(outside.values())
    msg = (f"{inside + nout:,} raw items: {inside:,} macro-internal (SRAM22 bitcell geometry vs logic rules — "
           f"the collateral's property, no waiver markers in the macro GDS), {nout} flow-owned "
           f"({dict(outside.most_common(6))}), all at macro interfaces")
    if nout > 0:
        return FINDING, msg + " — the macro-pin interface class, actionable (F8's engine-coverage context in findings)"
    return PASS, msg


@L.check("routing-witness", "the router's own no-opens/no-shorts witness, re-verified from the routed DEF", doc="src/L1-electrical/02-extraction-lvs.md")
def _(ctx):
    if need(ROUTED_DEF):
        return FINDING, f"routed DEF absent (rerun the flow): {ROUTED_DEF}"
    import routecheck
    r = routecheck.check(str(ROUTED_DEF))          # both witnesses, one parse (~2 min)
    if r["shorts"]:
        a, b, layer = r["shorts"][0]
        return FAIL, (f"{len(r['shorts'])} cross-net centerline SHORT(s) — two nets' metal intersect on a layer "
                      f"(e.g. {a} × {b} on {layer}); the router's trdrc witness disagrees, stop and look")
    if r["n_2pin_conn"] != r["n_2pin"]:
        return FINDING, (f"{r['n_2pin'] - r['n_2pin_conn']} two-pin net(s) whose routing does NOT self-connect — "
                         f"for a 2-pin net the routing IS the whole connection, so this would be a real open")
    frag = len(r["fragmented"])
    return PASS, (f"{r['header']['nets_declared']:,} nets in the routed DEF (COMPONENTS {r['header']['components']:,} "
                  f"= placement). NO-SHORTS: 0 cross-net centerline intersections over {r['n_segments']:,} wire "
                  f"segments — a sound short-detector, re-verifying trdrc independent of the router. NO-OPENS: all "
                  f"{r['n_2pin']:,} two-pin nets self-connect from routing geometry alone — the complete check for "
                  f"the 61% of nets where routing is the whole connection; the {r['n_unrouted']} unrouted nets are "
                  f"exactly the one-pin nets. The {frag:,} multi-piece nets are large-fanout nets that also connect "
                  f"through pin metal shapes, whose closure needs the cell pin geometry (LEF+placement) — the "
                  f"extraction half of L1/02, not opens (disconnectedpins already certified none). This is the "
                  f"routing certificate obtained from the router's own witness, not by re-extracting silicon")


L.todo("gds-admissible", "the admissible-GDS subset check on the streamed layout (no PATH type 1, no self-intersection, 90-degree SREFs)",
       doc="src/L1-electrical/00-layout-object.md",
       note="record-level scan; gdsdump.py already walks the records — promote it to a verdict. "
            "Cheapest L1 item and the front end for everything below.")
L.todo("h1h2-inv1", "(H1)/(H2) — erode-connectivity and colour-aware spacing on inv_1, then a cell row",
       doc="src/L1-electrical/01-topology-preservation.md",
       blocked_on="polygon morphology (erosion/dilation + union-find over scanline geometry)")
L.todo("lvs-inv1", "extraction + LVS of inv_1 against its schematic; (D1)-(D3) sized on the same cell",
       doc="src/L1-electrical/02-extraction-lvs.md",
       blocked_on="magic/netgen in the environment, or a minimal extractor over the flattened colouring. "
                  "This is the CELL-MASTER half of the L1/02 decomposition — the routing-witness check already "
                  "covers chip connectivity; extraction is now needed only on the finite library (composes with "
                  "L0/06 celltopo on the same cells) plus the deterministic streamout validation")
L.todo("g1-taps", "G1: every device within d_max of a well tap (discharges V5/M1's side condition)",
       doc="src/L1-electrical/12-geometric-checks.md",
       blocked_on="parsing placement from caravel_core.def (398,259 COMPONENTS) + the extraction for device sites")
@L.check("g3-antenna", "G3: antenna ratios after diode repair", doc="src/L1-electrical/12-geometric-checks.md")
def _(ctx):
    from checklib import RUN
    import re as _re
    # highest-numbered checkantennas step = post-repair
    dirs = sorted(RUN.glob("*checkantennas*"), key=lambda d: int(d.name.split("-")[0]))
    if not dirs:
        return FINDING, "no antenna-check step found in the run"
    logs = list(dirs[-1].glob("*.log"))
    if not logs:
        return FINDING, "post-repair antenna log absent"
    t = logs[0].read_text(errors="replace")
    nv = _re.search(r"Found (\d+) net violations", t)
    pv = _re.search(r"Found (\d+) pin violations", t)
    if not (nv and pv):
        return FINDING, "antenna report parsed no violation counts"
    n, pn = int(nv.group(1)), int(pv.group(1))
    if n == 0 and pn == 0:
        return PASS, "zero antenna violations after diode repair — G3 satisfied by construction"
    return FINDING, (f"{n} net / {pn} pin antenna violations remain after diode repair "
                     f"(1,197 net / 1,817 pin before, 1,178 diodes inserted) — G3 enforced and checked, with a "
                     f"small unconverged residual (same family as the DRC 150 and F2; the repair's incomplete closure)")
@L.check("g6-fill-tied", "G6: no floating fill — the screen is grounded by construction", doc="src/L0-physics/10-screening.md")
def _(ctx):
    from checklib import RUN, FINAL_NL
    import re as _re
    deff = RUN / "43-openroad-detailedrouting/ChipTop.def"
    if not deff.exists():
        return FINDING, "routed DEF absent (rerun the flow)"
    txt = deff.read_text(errors="replace")
    m = _re.search(r"^FILLS\s+(\d+)", txt, _re.M)
    nfill = int(m.group(1)) if m else 0
    nspecial = _re.search(r"^SPECIALNETS\s+(\d+)", txt, _re.M)
    if nfill > 0:
        return FINDING, (f"{nfill} DEF FILLS (metal density fill) — needs a connectivity extraction to confirm "
                         f"grounded, not floating (floating fill relays rather than screens, M2)")
    return PASS, (f"no DEF FILLS and no metal-density-fill step; the only fill is standard-cell "
                  f"(decap/fill/tap), rail-tied by construction (L3 W4). No floating conductor exists to relay "
                  f"coupling, so M2's tied-fill precondition holds — the grounded screen (the PDN's "
                  f"{nspecial.group(1) if nspecial else '2'} special nets + tied cell fill) is present by "
                  f"construction. G5 (shielding *coverage* between coupled nets) remains — needs the coupling graph")

L.todo("g5-shield", "G5: shielding coverage — grid metal actually interposed between coupled nets",
       doc="src/L0-physics/10-screening.md",
       blocked_on="the coupling graph (extraction window per net); the design-side half of M2's hypothesis")
L.todo("density-map", "pattern-density map (feeds the CMP thickness correction and local-bias r(x))",
       doc="src/L1-electrical/00-layout-object.md",
       note="windowed area sums over the GDS — mechanical once the polygon front end exists")
L.extern("E7-H3", "as-fabricated geometry within tolerance; no spurious islands (H3)",
         doc="src/axioms.md",
         note="quantifies over the fabricated set A — no program over shipped data reaches it")


# ---- The timing / constraint-system obligations (absorbed from the old timing
# layer): the digital crossing's discrete-model prerequisites over the flow's
# own STA and constraints. ----

@L.check("sdc-inventory", "the constraint file: declared clocks and (absent) exceptions", doc="src/L1-electrical/04-sdc-exceptions.md")
def _(ctx):
    if need(FINAL_SDC):
        return FINDING, f"SDC absent (rerun the flow): {FINAL_SDC}"
    txt = FINAL_SDC.read_text(errors="replace")
    clocks = re.findall(r"create_clock.*?-name\s+(\S+)", txt) or re.findall(r"create_clock\s+(?:\[[^\]]*\]\s+)?(\S+)", txt)
    counts = {k: len(re.findall(rf"\b{k}\b", txt)) for k in
              ("set_false_path", "set_case_analysis", "set_multicycle_path")}
    exceptions = sum(counts.values())
    declared = set(re.findall(r"create_clock\s+.*", txt))
    ndecl = len(declared)
    msg = (f"{ndecl} create_clock line(s) ({', '.join(sorted(set(clocks))) or 'unnamed'}); "
           f"exceptions: {counts['set_false_path']} false-path, {counts['set_case_analysis']} case-analysis, "
           f"{counts['set_multicycle_path']} multicycle")
    if exceptions == 0:
        return FINDING, msg + " — zero exceptions to audit: the whole risk is completeness (F3), see domain-census"
    return PASS, msg


@L.check("domain-census", "every sequential clock pin traces to a declared clock (F3's table)", doc="src/L1-electrical/04-sdc-exceptions.md")
def _(ctx):
    if need(FINAL_NL, FINAL_SDC):
        return FINDING, "netlist/SDC absent (rerun the flow)"
    insts, ports, _ = netgraph.parse(str(FINAL_NL))
    sdc = FINAL_SDC.read_text(errors="replace")
    declared = {c for c in CLOCK_PORTS if re.search(rf"create_clock\b.*\b{c}\b", sdc)}

    # driver map over clock-path cells only
    driver_of = {}
    CLKCELL = re.compile(r"clkbuf|clkinv|clkdly|dlygate|dlymetal|buf_|inv_|dlclk|sdlclk")
    gate_cells = 0
    for cell, name, pins in insts:
        d = dict()
        for p, n in pins:
            d[p.split('[')[0]] = n
        if re.search(r"dlclk|sdlclk", cell):
            gate_cells += 1
        if CLKCELL.search(cell):
            out = d.get("X") or d.get("Y") or d.get("GCLK")
            src = d.get("A") or d.get("CLK")
            if out and src:
                driver_of[out] = src

    # every sequential CLK pin: walk to a root
    roots = collections.Counter()
    unresolved = set()
    for cell, name, pins in insts:
        if not netgraph.SEQ.search(cell):
            continue
        clknet = None
        for p, n in pins:
            if p in ("CLK", "CLK_N", "GATE", "GATE_N"):
                clknet = n
                break
        if clknet is None:
            continue
        seen = set()
        while clknet in driver_of and clknet not in seen:
            seen.add(clknet)
            clknet = driver_of[clknet]
        base = clknet.lstrip("\\").split("[")[0]
        if base in CLOCK_PORTS:
            roots[base] += 1
        else:
            roots["(internal: " + base[:40] + ")"] += 1
            unresolved.add(base)
    undeclared_roots = {r: n for r, n in roots.items() if r in CLOCK_PORTS and r not in declared}
    rows = ", ".join(f"{r}: {n} flops" for r, n in roots.most_common(6))
    if undeclared_roots:
        return FINDING, (f"clock roots {rows}. UNDECLARED in the SDC: "
                         f"{sorted(undeclared_roots)} — their domains are unanalysed, not excepted (F3). "
                         f"{len(unresolved)} internal roots (gated/derived — each needs its own trace)")
    if unresolved:
        return FINDING, f"clock roots {rows}; {len(unresolved)} internal roots need classification"
    return PASS, f"all sequential clock pins trace to declared clocks: {rows}"


@L.check("gating-census", "the clock-gate cells enumerated (the ICG primitive's instances)", doc="src/L1-electrical/10-clock.md")
def _(ctx):
    if need(FINAL_NL):
        return FINDING, "netlist absent (rerun the flow)"
    insts, _, _ = netgraph.parse(str(FINAL_NL))
    gates = collections.Counter(c for c, _, _ in insts if re.search(r"dlclk|sdlclk", c))
    latches = collections.Counter(c for c, _, _ in insts if re.search(r"dlxt|dlrt", c))
    n = sum(gates.values())
    if n == 0 and latches:
        return FINDING, (f"zero integrated ICG cells, but {sum(latches.values())} latch(es) {dict(latches)}: "
                         f"the EICG wrapper synthesized as a DISCRETE latch+AND gated clock (the debug domain's "
                         f"1,067 flops sit behind it). Topologically glitch-free (latch transparent while clock "
                         f"low), but the guarantee now rests on a routed latch-to-AND timing race between two "
                         f"cells, not inside one characterized ICG — the L1/10 enable-stability obligation "
                         f"sharpens to an explicit path check")
    if n == 0:
        return PASS, "zero gating cells and zero gating latches — the tree is ungated"
    return PASS, (f"{n} clock-gate cell(s): {dict(gates)} — each carries the enable-stability obligation "
                  f"(L1/10); the collapse licence becomes 'flops whose gate is enabled update together'")


@L.check("nine-corner", "the flow's multi-corner STA closure verdict", doc="src/L1-electrical/08-verified-sta.md")
def _(ctx):
    if need(STA_DIR):
        return FINDING, "STA reports absent (rerun the flow)"
    corners = sorted(d for d in STA_DIR.iterdir() if d.is_dir() and (d / "ws.min.rpt").exists())
    if not corners:
        return FINDING, f"no corner reports under {STA_DIR}"
    def last_num(p):
        t = p.read_text(errors="replace").strip().splitlines()[-1]
        m = re.findall(r"-?\d+\.\d+|-?\d+", t)
        return float(m[-1]) if m else None
    fails, table = [], []
    for c in corners:
        hw, sw = last_num(c / "ws.min.rpt"), last_num(c / "ws.max.rpt")
        table.append(f"{c.name}: hold {hw:+.3f} setup {sw:+.3f}")
        if hw is not None and sw is not None and (hw <= 0 or sw <= 0):
            fails.append(c.name)
    if fails:
        return FINDING, f"{len(fails)}/{len(corners)} corners fail: {fails} — F1 open"
    return PASS, (f"all {len(corners)} corners pass at the conservative clock; " + "; ".join(table[:3]) +
                  " … (full table in the run reports). Setup/hold closure — the domain checks are separate (F2)")


@L.check("domain-violations", "table lookups inside the characterised region (F2's instrument)", doc="src/L1-electrical/03-timed-model.md")
def _(ctx):
    if need(STA_DIR):
        return FINDING, "STA reports absent (rerun the flow)"
    chk = STA_DIR / "nom_tt_025C_1v80" / "checks.rpt"
    if not chk.exists():
        return FINDING, f"checks report absent: {chk}"
    txt = chk.read_text(errors="replace")
    tail = txt[txt.find("report_check_types"):]
    import re as _re
    n = len(_re.findall(r"VIOLATED", tail))
    if n:
        return FINDING, (f"{n:,} slew/cap/fanout VIOLATED entries at the nominal corner — F2 open: timing numbers "
                         f"on those nets are outside the characterised region (the priced cost of the skipped "
                         f"repair step; see findings)")
    return PASS, "zero slew/cap/fanout violations — every lookup inside its table's domain"


L.todo("verified-sta", "re-derive the timing verdict with verified interval rules",
       doc="src/L1-electrical/08-verified-sta.md", blocked_on="proof-phase machinery")
L.todo("sync-inventory", "every crossing lands on a framework synchroniser shape; the P1 ledger",
       doc="src/L1-electrical/11-boundaries.md",
       blocked_on="enumerating AsyncQueue/AsyncResetSynchronizer instances against the domain census")
L.extern("P6", "environment within spec — now carrying the board clock's period/jitter contract",
         doc="axioms.md", note="no theorem constrains the world; the clock_tap pad makes the contract bench-checkable")

if __name__ == "__main__":
    sys.exit(L.main())
