#!/usr/bin/env python3
"""check-l0 — L0 (device physics): obligations as an executable scoreboard.

The layer is analysis-dominated; its checker-shaped fragments are the
combinatorial cut-discipline checks (blocked on transistor netlists) and the
per-cell enclosure experiment (blocked on validated-numerics tooling). The
EXTERN entries are the axiom-register material a program cannot reach.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checklib import Layer, PASS, FAIL, FINDING, PDK_HD, need
import os

L = Layer("L0", "device physics and the digital abstraction")

# The non-static-CMOS families: cells that by design do NOT drive a single rail
# for every input — tristates (high-Z when disabled), always-on power-gated clock
# cells (a second kapwr rail), tie/probe/spare specials. celltopo flags these
# FLOAT under the single-rail static-CMOS model; this is the closed exception list.
NONSTATIC = ("einvn", "einvp", "ebufn", "conb", "probe", "probec",
             "macro_sparecell", "kapwr", "isobufsrc")


def _library():
    import celltopo
    cdl = PDK_HD / "cdl/sky130_fd_sc_hd.cdl"
    lib = PDK_HD / "lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
    if need(cdl) or need(lib):
        return None
    return celltopo.Library(str(cdl), str(lib))


@L.check("ccc", "every combinational cell's transistors compute its Liberty function (C1–C3)",
         doc="src/L0-device-physics/09-cut-discipline.md")
def _(ctx):
    L_ = _library()
    if L_ is None:
        return FINDING, "PDK cell CDL/Liberty absent (persistent PDK root); the check is tools/celltopo.py"
    from collections import Counter
    tally = Counter()
    mism = []
    for name in L_.cells:
        r = L_.certify(name)
        tally[r["status"]] += 1
        if r["status"] == "MISMATCH":
            mism.append(f"{name}: {r['mismatches'][:1]}")
    if mism:
        return FAIL, (f"{len(mism)} cell(s) whose transistor topology does NOT compute the Liberty function — "
                      f"a soundness break at the bottom of the tower:\n" + "\n".join(mism[:5]))
    cert, seq, flt = tally["CERTIFIED"], tally["deferred"], tally["FLOAT"]
    return PASS, (f"{cert}/{len(L_.cells)} combinational cells CERTIFIED — the switch-level function derived "
                  f"from the CDL transistor netlist (nfet=closed@1, pfet=closed@0; pulled to exactly one rail) "
                  f"equals the Liberty `function` synthesis trusts, over the full truth table. Zero mismatches. "
                  f"The rest partition cleanly into the two documented exception classes: {seq} sequential "
                  f"(bistable, a CCC-dependency cycle — flops/latches + physical fillers) and {flt} non-static "
                  f"(tristate/power-gated, FLOAT under the single-rail model). This is the L0 device→gate "
                  f"certificate, amortised once per cell over the finite library")


@L.check("v1a-tristate", "the FLOAT set is exactly the closed non-static-CMOS exception list",
         doc="src/L0-device-physics/09-cut-discipline.md")
def _(ctx):
    L_ = _library()
    if L_ is None:
        return FINDING, "PDK cell CDL/Liberty absent; the check is tools/celltopo.py"
    unexpected = []
    floats = []
    for name in L_.cells:
        if L_.certify(name)["status"] == "FLOAT":
            short = name.replace("sky130_fd_sc_hd__", "")
            floats.append(short)
            if not any(fam in short for fam in NONSTATIC):
                unexpected.append(short)
    if unexpected:
        return FINDING, (f"{len(unexpected)} cell(s) float but are not in the known non-static families "
                         f"{NONSTATIC} — each needs a stated high-Z/second-rail contract: {unexpected[:8]}")
    return PASS, (f"all {len(floats)} FLOAT cells are the expected non-static-CMOS families (tristate enables, "
                  f"kapwr always-on clock cells, tie/probe/spare) — the exception list is closed, so the "
                  f"static-CMOS certificate covers every logic cell and the exceptions are named, not silent")
L.todo("inv1-enclosure", "the inv_1 end-to-end enclosure experiment against the shipped Liberty oracle",
       doc="src/L0-device-physics/03-cell-enclosures.md",
       blocked_on="an interval DAE integrator wired to an interval BSIM4 evaluation (the layer's central build)")
L.todo("envelope-num", "numeric envelope margins: operating voltage vs avalanche rating, F2 slew sites vs crowbar",
       doc="src/L0-device-physics/07-operating-envelope.md",
       blocked_on="the PDK device ratings at pinned SHAs")
L.todo("noise-exponent", "the thermal-discharge arithmetic as a checked computation (barrier / kT per node class)",
       doc="src/L0-device-physics/06-error-model.md",
       note="pure arithmetic over C, V, T once node capacitances are extracted; cheap after L1 extraction exists")
L.todo("quantum-budget", "gate leakage + RTN + dopant scatter vs the noise-margin budget (L0/08 open problem 2)",
       doc="src/L0-device-physics/08-quantum-floor.md",
       blocked_on="the SKY130 BSIM4 model cards at pinned SHAs")
L.extern("E1", "the compact-model enclosure contains the true device",
         doc="src/axioms.md",
         note="the tower's one physical axiom; validated by measurement, not checkable from shipped data")
L.extern("M1-M8", "the open mathematics (uniqueness, screening, lumping, monotonicity, bridge, constants, regimes, eigenvalue)",
         doc="src/axioms.md",
         note="proof-phase material by definition; listed so the scoreboard is the complete census")

if __name__ == "__main__":
    sys.exit(L.main())
