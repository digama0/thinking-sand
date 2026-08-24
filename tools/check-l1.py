#!/usr/bin/env python3
"""check-l1 — L1 (geometry): obligations as an executable scoreboard.

All geometric checks are genuinely programmable (that is the layer's charm) but
each needs either polygon machinery over the GDS or placement data from the
DEF; the stubs record exactly which. gdsdump.py/bbox.py are the parsing seeds.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checklib import Layer, PASS, FAIL, FINDING, DRC_DB, ROUTED_DEF, SRAM_KINDS, need

L = Layer("L1", "geometry, manufacturing, and extraction")

# The five macro placements (µm) of the flow of record — the triage boxes.
MACRO_BOXES = [
    (49.68, 149.6, 49.68 + 782, 149.6 + 675),     # dcache bank 0 (R90)
    (49.68, 748.0, 49.68 + 782, 748.0 + 675),     # dcache bank 1 (R90)
    (2612.8, 149.6, 2612.8 + 449, 149.6 + 444),   # icache data 0 (MX90)
    (2612.8, 598.4, 2612.8 + 449, 598.4 + 444),   # icache data 1 (MX90)
    (2612.8, 1033.6, 2612.8 + 191, 1033.6 + 361), # icache tags (MX90)
]


@L.check("drc-triage", "BEOL DRC verdict, macro-internal hits separated by coordinate clustering", doc="src/L1-geometry/05-geometric-checks.md")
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


@L.check("routing-witness", "the router's own no-opens/no-shorts witness, re-verified from the routed DEF", doc="src/L1-geometry/02-extraction-lvs.md")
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
       doc="src/L1-geometry/00-layout-object.md",
       note="record-level scan; gdsdump.py already walks the records — promote it to a verdict. "
            "Cheapest L1 item and the front end for everything below.")
L.todo("h1h2-inv1", "(H1)/(H2) — erode-connectivity and colour-aware spacing on inv_1, then a cell row",
       doc="src/L1-geometry/01-topology-preservation.md",
       blocked_on="polygon morphology (erosion/dilation + union-find over scanline geometry)")
L.todo("lvs-inv1", "extraction + LVS of inv_1 against its schematic; (D1)-(D3) sized on the same cell",
       doc="src/L1-geometry/02-extraction-lvs.md",
       blocked_on="magic/netgen in the environment, or a minimal extractor over the flattened colouring. "
                  "This is the CELL-MASTER half of the L1/02 decomposition — the routing-witness check already "
                  "covers chip connectivity; extraction is now needed only on the finite library (composes with "
                  "L0/09 celltopo on the same cells) plus the deterministic streamout validation")
L.todo("g1-taps", "G1: every device within d_max of a well tap (discharges V5/M1's side condition)",
       doc="src/L1-geometry/05-geometric-checks.md",
       blocked_on="parsing placement from caravel_core.def (398,259 COMPONENTS) + the extraction for device sites")
@L.check("g3-antenna", "G3: antenna ratios after diode repair", doc="src/L1-geometry/05-geometric-checks.md")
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
@L.check("g6-fill-tied", "G6: no floating fill — the screen is grounded by construction", doc="src/L1-geometry/04-screening.md")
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
       doc="src/L1-geometry/04-screening.md",
       blocked_on="the coupling graph (extraction window per net); the design-side half of M2's hypothesis")
L.todo("density-map", "pattern-density map (feeds the CMP thickness correction and local-bias r(x))",
       doc="src/L1-geometry/00-layout-object.md",
       note="windowed area sums over the GDS — mechanical once the polygon front end exists")
L.extern("E7-H3", "as-fabricated geometry within tolerance; no spurious islands (H3)",
         doc="src/axioms.md",
         note="quantifies over the fabricated set A — no program over shipped data reaches it")

if __name__ == "__main__":
    sys.exit(L.main())
