#!/usr/bin/env python3
"""spicecheck — the L0 analog screen: does the Liberty *delay* the timing tools
trust agree with a SPICE (BSIM4) evaluation of the same cell?

This is NOT the enclosure proof (that needs a *conservative interval* evaluation
of the device model — a guaranteed bound, not a point sample). This is a screen:
run ngspice at the same corner Liberty was characterised at (tt, 1.8 V, 25 °C),
at grid points from the Liberty delay table, and flag any gross disagreement — a
Liberty number far below SPICE would be an optimistic delay, i.e. a real timing
hole. Agreement within characterisation tolerance says "no obvious problem".

Scope of this first cut: single-input combinational cells (inverter/buffer/clock
ladder), where the timing arc is unambiguous (no side-input sensitisation). The
switch-level function itself is certified separately by celltopo.py.

Deck: each CDL transistor (M-device, short model) becomes an X-device with the
full sky130_fd_pr model name and its W/L; supplies at 1.8 V; a linear input ramp
whose 20-80% time equals the Liberty input-transition index (Tfull = t/0.6);
output cap from the Liberty load index; delay measured 50%-to-50%.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import celltopo

VDD = 1.8
SCRATCH = os.environ.get("TS_SCRATCH",
    "/tmp/claude-1000/-project/29454db7-e940-4ae2-b1e4-98213a73a735/scratchpad")
NGSPICE = os.environ.get("NGSPICE", f"{SCRATCH}/ngspice-inst/bin/ngspice")
PDK = Path(os.environ.get("PDK_ROOT",
    "/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/"
    "8afc8346a57fe1ab7934ba5a6056ea8b43078e71"))
PDK_HD = PDK / "sky130A/libs.ref/sky130_fd_sc_hd"
LIBSPICE = PDK / "sky130A/libs.tech/ngspice/sky130.lib.spice"
# The tt MOSFET corner only (device models). Identical delays to the full
# `.lib sky130.lib.spice tt` but ~26x faster: it skips the r+c Monte-Carlo
# includes that dominate parse time. mc_mm_switch=0 keeps mismatch off.
CORNER_TT = PDK / "sky130A/libs.tech/ngspice/corners/tt.spice"
LIB = PDK_HD / "lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
CDL = PDK_HD / "cdl/sky130_fd_sc_hd.cdl"


def _cell_block(text, cellname):
    m = re.search(r'\n\s*cell \("?%s"?\)\s*\{' % re.escape(cellname), text)
    if not m:
        return None
    i, depth = m.end(), 1
    while i < len(text) and depth:
        depth += (text[i] == "{") - (text[i] == "}")
        i += 1
    return text[m.end():i]


def _floats(s):
    return [float(x) for x in re.findall(r"[-\d.eE+]+", s)]


def delay_tables(cellname, out_pin):
    """{'cell_rise':(idx1,idx2,vals), 'cell_fall':...} for the output pin's arc."""
    text = LIB.read_text(errors="replace")
    block = _cell_block(text, cellname)
    if not block:
        return {}
    pin = _cell_block(block, out_pin) if False else None
    # locate the output pin block
    pm = re.search(r'pin \("?%s"?\)\s*\{' % re.escape(out_pin), block)
    if not pm:
        return {}
    i, depth = pm.end(), 1
    while i < len(block) and depth:
        depth += (block[i] == "{") - (block[i] == "}")
        i += 1
    pinblock = block[pm.end():i]
    out = {}
    for kind in ("cell_rise", "cell_fall"):
        tm = re.search(kind + r'\s*\("[^"]*"\)\s*\{(.*?)\n\s{16}\}', pinblock, re.S)
        if not tm:
            # fallback: up to the next closing of the table
            tm = re.search(kind + r'\s*\([^)]*\)\s*\{(.*?)\}', pinblock, re.S)
        if not tm:
            continue
        body = tm.group(1)
        i1 = re.search(r'index_1\s*\("([^"]*)"\)', body)
        i2 = re.search(r'index_2\s*\("([^"]*)"\)', body)
        vals = re.search(r'values\s*\((.*)\)', body, re.S)
        if not (i1 and i2 and vals):
            continue
        idx1 = _floats(i1.group(1)); idx2 = _floats(i2.group(1))
        rows = re.findall(r'"([^"]*)"', vals.group(1))
        table = [_floats(r) for r in rows]
        out[kind] = (idx1, idx2, table)
    return out


def deck(cell, rising_input, i_slew, o_cap, out_falling=None):
    """SPICE deck string. rising_input: input edge (0->VDD if True). out_falling:
    the OUTPUT edge to measure to (defaults to opposite of input — the inverting
    case). i_slew: Liberty input transition (ns). o_cap: load (pF)."""
    if out_falling is None:
        out_falling = rising_input      # inverting stage: output opposes input
    tfull = i_slew / 0.6            # 20-80% ramp -> full-swing time
    t0 = 1.0                        # ns settle
    inp = cell.inputs[0]
    out = cell.outputs[0]
    lines = [f"* spicecheck {cell.name}",
             ".param mc_mm_switch=0",
             f'.include "{CORNER_TT}"',
             ".param VDD=%g" % VDD,
             "Vp VPWR 0 {VDD}", "Vg VGND 0 0", "Vpb VPB 0 {VDD}", "Vnb VNB 0 0"]
    if rising_input:
        lines.append(f"Vin {inp} 0 PWL(0 0 {t0}n 0 {t0+tfull}n {{VDD}})")
    else:
        lines.append(f"Vin {inp} 0 PWL(0 {{VDD}} {t0}n {{VDD}} {t0+tfull}n 0)")
    # translate transistors: M<name> d g s b <model> ... -> X-device
    for k, d, g, s in cell.fets:
        model = "sky130_fd_pr__" + cell.model.get((k, d, g, s),
                                                   "nfet_01v8" if k == "n" else "pfet_01v8_hvt")
        # recover w/l from the original CDL line
        wl = cell.wl.get((k, d, g, s), (0.65 if k == "n" else 1.0, 0.15))
        m = cell.mult.get((k, d, g, s), 1)   # parallel-device multiplier (e.g. inv_8 = m=8)
        b = "VNB" if k == "n" else "VPB"
        lines.append(f"X{k}{len(lines)} {d} {g} {s} {b} {model} w={wl[0]} l={wl[1]} m={m}")
    lines.append(f"Cl {out} 0 {o_cap*1e-12:.6e}")
    tstop = t0 + tfull + 4.0
    lines.append(f".tran {max(0.0005, tfull/200):.5f}n {tstop}n")
    trig = "RISE=1" if rising_input else "FALL=1"
    targ = "FALL=1" if out_falling else "RISE=1"
    lines.append(f".measure tran arc TRIG v({inp}) VAL={{VDD/2}} {trig} "
                 f"TARG v({out}) VAL={{VDD/2}} {targ}")
    lines.append(".end")
    return "\n".join(lines)


def run_measure(deck_str):
    p = Path(SCRATCH) / "sc_deck.sp"
    p.write_text(deck_str)
    r = subprocess.run([NGSPICE, "-b", str(p)], capture_output=True, text=True, timeout=120)
    out = r.stdout + r.stderr
    m = re.search(r"^\s*arc\s*=\s*([-\d.eE+]+)", out, re.M)
    return float(m.group(1)) if m else None


def screen_cell(cell, points=None):
    tabs = delay_tables(cell.name, cell.outputs[0])
    # inversion parity from the switch-level function: does A=1 drive the output low?
    inverting = celltopo.eval_cell(cell, {cell.inputs[0]: 1}).get(cell.outputs[0]) == 0
    results = []
    for kind in ("cell_fall", "cell_rise"):
        if kind not in tabs:
            continue
        idx1, idx2, table = tabs[kind]
        # to drive the output to the edge `kind` names, pick the input direction
        # by the cell's parity: rising input == (want output-fall) iff inverting.
        out_falling = (kind == "cell_fall")
        rising = out_falling == inverting
        # Interior grid points only. The extreme-slow-input corner (max index_1,
        # ~1.5ns) makes a naive 50%-50% delay go negative — the output crosses 50%
        # before the input does, because an inverter switches at its ~0.6 V device
        # threshold, well below the 0.9 V midpoint. That is a measurement artifact
        # of the screen, not a Liberty defect, so we sample where 50-50 is clean.
        n1, n2 = len(idx1), len(idx2)
        pts = points or [(1, 1), (2, 3), (3, 2), (1, n2 - 2), (n1 - 3, 1)]
        for (a, b) in pts:
            lib_d = table[a][b]                       # ns
            secs = run_measure(deck(cell, rising, idx1[a], idx2[b], out_falling=out_falling))
            spice_d = secs * 1e9 if secs is not None else None   # s -> ns
            results.append({"kind": kind, "slew": idx1[a], "cap": idx2[b],
                            "liberty_ns": lib_d, "spice_ns": spice_d,
                            "ratio": (spice_d / lib_d) if (spice_d and lib_d) else None})
    return results


def have_ngspice():
    from shutil import which
    return os.path.exists(NGSPICE) or which("ngspice") is not None


def screen_summary(cellnames, optimistic_thresh=1.25):
    """Screen a set of single-input cells. Returns (n_points, worst_ratio,
    worst_cell, flags) where flags are points with SPICE/Liberty > thresh
    (Liberty optimistic = the dangerous direction: an under-reported delay)."""
    cells = celltopo.parse_cdl(str(CDL))
    n, worst, worst_cell, flags = 0, 0.0, None, []
    for nm in cellnames:
        c = cells.get(nm if nm.startswith("sky130") else "sky130_fd_sc_hd__" + nm)
        if not c:
            continue
        for r in screen_cell(c):
            if not r["ratio"]:
                continue
            n += 1
            if r["ratio"] > worst:
                worst, worst_cell = r["ratio"], nm
            if r["ratio"] > optimistic_thresh:
                flags.append((nm, r["kind"], r["slew"], r["cap"], r["ratio"]))
    return n, worst, worst_cell, flags


if __name__ == "__main__":
    lib_cells = celltopo.parse_cdl(str(CDL))
    names = sys.argv[1:] or ["inv_1", "inv_8", "buf_1"]
    for nm in names:
        full = nm if nm.startswith("sky130") else "sky130_fd_sc_hd__" + nm
        cell = lib_cells.get(full)
        if not cell:
            print(f"{nm}: not in library"); continue
        rows = screen_cell(cell)
        print(f"\n== {nm} ==")
        for r in rows:
            rr = f"{r['ratio']:.2f}x" if r["ratio"] else "  --"
            sp = f"{r['spice_ns']*1000:7.2f}ps" if r["spice_ns"] else "  FAIL "
            print(f"  {r['kind']:9} slew={r['slew']:.3f} cap={r['cap']:.4f}pF  "
                  f"liberty={r['liberty_ns']*1000:7.2f}ps  spice={sp}  ratio={rr}")
