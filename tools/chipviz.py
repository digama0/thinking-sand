#!/usr/bin/env python3
"""chipviz — rasterise the routed DEF into per-layer PNGs + a floorplan JSON for
an explorable chip view. Full vector is hopeless (~1.1M segments); a raster per
metal layer plus a crisp vector floorplan (die, SRAM macros, I/O pins) is compact
and pans/zooms well.

Emits to OUTDIR: layer_<name>.png (paletted, transparent bg — for browser toggle),
and floorplan.json (die box, macro boxes with labels, pins).
"""
import json
import os
import re
import sys
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from PIL import Image
import routecheck
from checklib import ROUTED_DEF

OUTDIR = Path(os.environ.get("CHIPVIZ_OUT",
    "/tmp/claude-1000/-project/29454db7-e940-4ae2-b1e4-98213a73a735/scratchpad/chipviz"))
PXPERUM = float(os.environ.get("CHIPVIZ_PXPERUM", "1.0"))   # image px per micron
DBPERUM = 1000                                              # DEF database units per micron

LAYER_COLOR = {                       # a clean metal-stack palette (dark bg)
    "li1":  (120, 130, 145),
    "met1": (56, 130, 246),
    "met2": (239, 68, 68),
    "met3": (34, 197, 94),
    "met4": (245, 158, 11),
    "met5": (168, 85, 247),
}
LAYER_ORDER = ["li1", "met1", "met2", "met3", "met4", "met5"]
MACRO_SIZE = {                        # µm, from the SRAM22 LEF SIZE
    "sram22_2048x32m8w8": (674.480, 781.920),
    "sram22_512x32m4w8": (443.280, 448.720),
    "sram22_64x32m4w8": (360.320, 191.000),
}
MACRO_KIND = {                        # human label for the die map
    "sram22_2048x32m8w8": "D-cache data · 2048×32",
    "sram22_512x32m4w8": "I-cache data · 512×32",
    "sram22_64x32m4w8": "I-cache tag · 64×32",
}
_PDK = "/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/8afc8346a57fe1ab7934ba5a6056ea8b43078e71/sky130A"
LEF_DIRS = [f"{_PDK}/libs.ref/sky130_fd_sc_hd/lef", "/project/thinking-sand-tools/sram22_sky130_macros"]

# friendly names for the common sky130_fd_sc_hd cell families (hover labels)
FAMILY = {
    "inv": "inverter", "buf": "buffer", "clkinv": "clock inverter", "clkbuf": "clock buffer",
    "nand": "NAND", "nor": "NOR", "and": "AND", "or": "OR", "xor": "XOR", "xnor": "XNOR",
    "mux": "mux", "a2": "AND-OR", "o2": "OR-AND", "a3": "AND-OR", "o3": "OR-AND",
    "aoi": "AND-OR-invert", "oai": "OR-AND-invert", "maj": "majority", "fa": "full adder",
    "ha": "half adder", "dfxtp": "D flip-flop", "dfrtp": "D flip-flop (reset)",
    "dfstp": "D flip-flop (set)", "sdfxtp": "scan D flip-flop", "sdfrtp": "scan D flip-flop (reset)",
    "dlxtp": "D latch", "dlrtp": "D latch (reset)", "dlclkp": "gated-clock latch",
    "einv": "tri-state inverter", "ebuf": "tri-state buffer", "conb": "tie hi/lo",
    "decap": "decap fill", "fill": "fill", "tap": "well tap", "diode": "antenna diode",
    "fa_1": "full adder",
}


def friendly(master):
    """Human label for a cell master, e.g. sky130_fd_sc_hd__nand2_1 -> 'NAND2 ×1'."""
    if master.startswith("sram22"):
        return MACRO_KIND.get(master, "SRAM macro")
    base = master.split("__")[-1]              # nand2_1
    import re as _re
    m = _re.match(r"([a-z]+?)(\d*b?\d*)_(\d+)$", base)
    stem = _re.sub(r"\d.*$", "", base)
    fam = None
    for key in sorted(FAMILY, key=len, reverse=True):
        if base.startswith(key):
            fam = FAMILY[key]; break
    drive = base.rsplit("_", 1)[-1] if "_" in base else ""
    label = base.replace("_", " ")
    if fam:
        return f"{fam} · {base}"
    return base


def parse_die_and_macros(def_path):
    die = None
    macros = []                       # (label, x, y, master, orient)
    cells = []                        # (master, x, y, orient) for every COMPONENT
    with open(def_path, errors="replace") as f:
        insec = None
        for line in f:
            s = line.strip()
            if s.startswith("DIEAREA"):
                nums = [int(t) for t in s.replace("(", " ").replace(")", " ").split() if t.lstrip("-").isdigit()]
                die = (nums[0], nums[1], nums[2], nums[3])
            elif s.startswith("COMPONENTS"):
                insec = "comp"
            elif s == "END COMPONENTS":
                insec = None
            elif insec == "comp" and s.startswith("- ") and "(" in s:
                t = s.split()
                inst, master = t[1], t[2]
                xy = s[s.index("(") + 1:s.index(")")].split()
                x, y = int(xy[0]), int(xy[1])
                orient = s.split(")")[1].split()[0]
                cells.append((master, x, y, orient))
                if "sram22_" in master:
                    short = ".".join(inst.split(".")[-3:-1]) or inst
                    macros.append((short, x, y, master, orient))
            elif s.startswith("PINS"):
                break
    return die, macros, cells


def parse_lef_sizes():
    """{master: (w_um, h_um)} from the standard-cell + SRAM LEFs."""
    import glob
    sizes = {}
    for d in LEF_DIRS:
        for p in glob.glob(f"{d}/**/*.lef", recursive=True) + glob.glob(f"{d}/*.lef"):
            cur = None
            try:
                for line in open(p, errors="replace"):
                    s = line.strip()
                    if s.startswith("MACRO "):
                        cur = s.split()[1]
                    elif s.startswith("SIZE ") and cur:
                        t = s.split()
                        sizes[cur] = (float(t[1]), float(t[3]))
                        cur = None
            except OSError:
                pass
    sizes.update(MACRO_SIZE)
    return sizes


def parse_power(def_path):
    """SPECIALNETS wire segments (the power rails + straps)."""
    segs = []
    with open(def_path, errors="replace") as f:
        insec = False
        for line in f:
            s = line.strip()
            if s.startswith("SPECIALNETS"):
                insec = True
            elif s.startswith("END SPECIALNETS"):
                break
            elif insec and ("ROUTED" in s or s.startswith("NEW")):
                # tokens: LAYER [width] ( x y ) ( x2 y2 ) ...
                toks = re.findall(r"\(|\)|[^\s()]+", s)
                layer, cur = None, None
                i = 0
                while i < len(toks):
                    t = toks[i]
                    if t in ("ROUTED", "NEW", "+"):
                        i += 1
                    elif t in LAYER_ORDER or t.startswith("met") or t == "li1":
                        layer = t; cur = None; i += 1
                        if i < len(toks) and toks[i].isdigit():
                            i += 1              # width
                    elif t == "(":
                        xs, ys = toks[i + 1], toks[i + 2]
                        x = cur[0] if xs == "*" else int(xs)
                        y = cur[1] if ys == "*" else int(ys)
                        if cur is not None:
                            segs.append((cur[0], cur[1], x, y))
                        cur = (x, y); i += 4
                    else:
                        i += 1
    return segs


def collect_segments(def_path):
    segs = defaultdict(list)          # layer -> list of (x1,y1,x2,y2)
    vias = []                         # (x,y) points where the route changes layer
    for kind, d in routecheck.parse_nets(def_path):
        if kind != "NET":
            continue
        for layer, p1, p2 in d["wires"]:
            segs[layer].append((p1[0], p1[1], p2[0], p2[1]))
        for la, lb, pt in d["vias"]:
            vias.append((la, lb, pt[0], pt[1]))
    return segs, vias


def _draw_segments(a, segs, die, scale, thick=0):
    """Rasterise Manhattan wire segments into boolean array `a` (H×W). A segment
    that is neither horizontal nor vertical is a parse artifact — skip it rather
    than fill its bounding box. Returns the count skipped."""
    x0, y0, _, _ = die
    H, W = a.shape
    skipped = 0
    for (sx1, sy1, sx2, sy2) in segs:
        if sy1 == sy2:                       # horizontal
            ix1 = int((min(sx1, sx2) - x0) * scale); ix2 = int((max(sx1, sx2) - x0) * scale)
            jy = H - 1 - int((sy1 - y0) * scale)
            a[max(0, jy - thick):jy + thick + 1, ix1:ix2 + 1] = True
        elif sx1 == sx2:                     # vertical
            iy1 = int((min(sy1, sy2) - y0) * scale); iy2 = int((max(sy1, sy2) - y0) * scale)
            ix = int((sx1 - x0) * scale)
            a[H - 1 - iy2:H - iy1, max(0, ix - thick):ix + thick + 1] = True
        else:
            skipped += 1
    return skipped


def _save_layer(a, color, name, alpha=255):
    r, g, b = color
    rgba = np.zeros((*a.shape, 4), dtype=np.uint8)
    rgba[a] = (r, g, b, alpha)
    p = OUTDIR / name
    Image.fromarray(rgba, "RGBA").save(p, optimize=True)
    return p


def rasterize(segs, power_segs, cell_xy, die):
    x0, y0, x1, y1 = die
    scale = PXPERUM / DBPERUM
    W = int((x1 - x0) * scale) + 1
    H = int((y1 - y0) * scale) + 1
    out = {}
    for layer in LAYER_ORDER:
        if not segs.get(layer):
            continue
        a = np.zeros((H, W), dtype=bool)
        skipped = _draw_segments(a, segs[layer], die, scale)
        r, g, b = LAYER_COLOR[layer]
        p = _save_layer(a, LAYER_COLOR[layer], f"layer_{layer}.png")
        out[layer] = {"png": p.name, "n": len(segs[layer]), "skipped": skipped,
                      "color": f"#{r:02x}{g:02x}{b:02x}", "bytes": p.stat().st_size}
    # power grid (rails + straps) — draw thicker so it reads as structure
    if power_segs:
        a = np.zeros((H, W), dtype=bool)
        _draw_segments(a, power_segs, die, scale, thick=1)
        p = _save_layer(a, (225, 225, 235), "layer_power.png", alpha=150)
        out["power"] = {"png": p.name, "n": len(power_segs), "color": "#e1e1eb",
                        "bytes": p.stat().st_size}
    # standard-cell placement density (a faint fabric backdrop)
    if cell_xy:
        binpx = 3
        gh, gw = H // binpx + 1, W // binpx + 1
        hist = np.zeros((gh, gw), dtype=np.uint32)
        for (cx, cy) in cell_xy:
            gx = int((cx - x0) * scale) // binpx
            gy = (H - 1 - int((cy - y0) * scale)) // binpx
            if 0 <= gy < gh and 0 <= gx < gw:
                hist[gy, gx] += 1
        dens = np.clip(hist.astype(np.float32) / max(1, np.percentile(hist[hist > 0], 95)), 0, 1)
        big = np.array(Image.fromarray((dens * 255).astype(np.uint8)).resize((W, H), Image.NEAREST))
        rgba = np.zeros((H, W, 4), dtype=np.uint8)
        rgba[..., 0] = 90; rgba[..., 1] = 100; rgba[..., 2] = 120
        rgba[..., 3] = (big.astype(np.float32) * 0.55).astype(np.uint8)
        Image.fromarray(rgba, "RGBA").save(OUTDIR / "layer_cells.png", optimize=True)
        out["cells"] = {"png": "layer_cells.png", "n": len(cell_xy), "color": "#5a6478",
                        "bytes": (OUTDIR / "layer_cells.png").stat().st_size}
    return W, H, out


ORIENT_IDX = {"N": 0, "S": 1, "W": 2, "E": 3, "FN": 4, "FS": 5, "FW": 6, "FE": 7}


def export_segments(segs, power, cells, vias, sizes, die, u16per_um):
    """Write a gzipped uint16 blob per layer — the vector data the browser draws
    crisply on a canvas. Coordinates in µm scaled to uint16 (≈55 nm/unit over this
    die). Manhattan only; a segment stored as (x1,y1,x2,y2). cells as (x,y) points."""
    import gzip
    x0, y0 = die[0], die[1]
    def q(v_nm):                          # nm -> uint16
        return max(0, min(65535, round((v_nm) / 1000 * u16per_um)))
    meta = {}
    def dump(name, arr_u16, color, kind, count):
        b = np.asarray(arr_u16, dtype="<u2").tobytes()
        gz = gzip.compress(b, 9)
        (OUTDIR / f"{name}.bin.gz").write_bytes(gz)
        meta[name] = {"bin": f"{name}.bin.gz", "color": color, "n": count,
                      "kind": kind, "bytes": len(gz)}
    for layer in LAYER_ORDER:
        if not segs.get(layer):
            continue
        quads = []
        for (sx1, sy1, sx2, sy2) in segs[layer]:
            if sy1 == sy2 or sx1 == sx2:
                quads += [q(sx1 - x0), q(sy1 - y0), q(sx2 - x0), q(sy2 - y0)]
        r, g, b = LAYER_COLOR[layer]
        dump(layer, quads, f"#{r:02x}{g:02x}{b:02x}", "seg", len(quads) // 4)
    if power:
        quads = []
        for (sx1, sy1, sx2, sy2) in power:
            if sy1 == sy2 or sx1 == sx2:
                quads += [q(sx1 - x0), q(sy1 - y0), q(sx2 - x0), q(sy2 - y0)]
        dump("power", quads, "#4a5163", "seg", len(quads) // 4)
    # split into logic vs physical cells. taps/fill/decap/diode carry no logic — the
    # well taps alone are ~64% of instances and belong with the power/substrate net.
    import gzip as _gz
    def is_physical(master):
        b = master.split("__")[-1]
        return b.startswith(("tap", "fill", "decap", "diode", "fakediode", "antenna"))
    def export_cellset(subset, name, color):
        if not subset:
            return
        mi, table, rec = {}, [], []
        for (master, cx, cy, orient) in subset:
            if master not in mi:
                mi[master] = len(table)
                w, h = sizes.get(master, (0.46, 2.72))
                table.append({"master": master, "friendly": friendly(master),
                              "w": round(w, 3), "h": round(h, 3)})
            rec += [mi[master], q(cx - x0), q(cy - y0), ORIENT_IDX.get(orient, 0)]
        (OUTDIR / f"{name}.bin.gz").write_bytes(_gz.compress(np.asarray(rec, dtype="<u2").tobytes(), 9))
        meta[name] = {"bin": f"{name}.bin.gz", "color": color, "n": len(subset),
                      "kind": "cell", "masters": table,
                      "bytes": (OUTDIR / f"{name}.bin.gz").stat().st_size}
    export_cellset([c for c in cells if not is_physical(c[0])], "cells", "#5b7ea8")
    export_cellset([c for c in cells if is_physical(c[0])], "taps", "#4f6a57")
    if vias:
        # group by layer pair; colour each via the midpoint of its two layers, so a
        # via shows WHICH layers it bridges (L1M1 grey-blue, M1M2 blue+red, …)
        from collections import defaultdict as _dd
        groups = _dd(list)
        for (la, lb, vx, vy) in vias:
            groups[(la, lb)].append((vx, vy))
        pts, gmeta, off = [], [], 0
        for (la, lb) in sorted(groups):
            g = groups[(la, lb)]
            for (vx, vy) in g:
                pts += [q(vx - x0), q(vy - y0)]
            ca, cb = LAYER_COLOR.get(la, (200, 200, 200)), LAYER_COLOR.get(lb, (200, 200, 200))
            mid = tuple((ca[i] + cb[i]) // 2 for i in range(3))
            gmeta.append({"pair": f"{la}-{lb}", "start": off, "count": len(g),
                          "color": f"#{mid[0]:02x}{mid[1]:02x}{mid[2]:02x}"})
            off += len(g)
        b = np.asarray(pts, dtype="<u2").tobytes()
        import gzip as _gz
        (OUTDIR / "vias.bin.gz").write_bytes(_gz.compress(b, 9))
        meta["vias"] = {"bin": "vias.bin.gz", "color": "#c9a24a", "n": len(vias),
                        "kind": "via", "groups": gmeta,
                        "bytes": (OUTDIR / "vias.bin.gz").stat().st_size}
    return meta


if __name__ == "__main__":
    OUTDIR.mkdir(parents=True, exist_ok=True)
    die, macros, cells = parse_die_and_macros(str(ROUTED_DEF))
    dw, dh = (die[2] - die[0]) / 1000, (die[3] - die[1]) / 1000
    sizes = parse_lef_sizes()
    print(f"die {dw:.0f} x {dh:.0f} um, {len(cells):,} cells, {len(macros)} macros, {len(sizes)} LEF sizes")
    power = parse_power(str(ROUTED_DEF))
    segs, vias = collect_segments(str(ROUTED_DEF))
    print("signal segs/layer:", {k: len(v) for k, v in segs.items()}, "power:", len(power), "vias:", len(vias))
    u16per_um = 65535.0 / max(dw, dh)     # uniform scale, both axes fit uint16
    layers = export_segments(segs, power, cells, vias, sizes, die, u16per_um)
    fp = {"die_um": [0, 0, dw, dh], "u16per_um": u16per_um,
          "macros": [{"label": MACRO_KIND.get(m[3], m[3]), "x": (m[1]-die[0])/1000,
                      "y": (m[2]-die[1])/1000, "w": MACRO_SIZE.get(m[3], (100, 100))[0],
                      "h": MACRO_SIZE.get(m[3], (100, 100))[1], "master": m[3]} for m in macros],
          "layers": layers}
    (OUTDIR / "floorplan.json").write_text(json.dumps(fp, indent=1))
    for k, v in layers.items():
        print(f"  {k}: {v['n']:,} {v['kind']} -> {v['bytes']/1024:.0f} KB gz")
    print(f"total blob: {sum(v['bytes'] for v in layers.values())/1e6:.2f} MB gz")
