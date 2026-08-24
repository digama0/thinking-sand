#!/usr/bin/env python3
"""extract-cells — pull each used cell master's polygons from the sky130_fd_sc_hd
GDS, for the extreme-zoom transistor LOD. Only the ~125 distinct masters the design
places are extracted (every instance is the same layout). Output: cellgeo.json.gz —
{master: {layer: [[x,y,x,y,...] per polygon, integer nm]}}."""
import gzip
import json
import os
from pathlib import Path

import gdstk

DIR = Path(os.environ.get("CHIPVIZ_DIR", str(Path(__file__).resolve().parent.parent / "build-viz")))
OUT = DIR / "cellgeo.json.gz"
GDS = ("/project/thinking-sand-tools/pdks/pdk2/ciel/sky130/versions/"
       "8afc8346a57fe1ab7934ba5a6056ea8b43078e71/sky130A/libs.ref/sky130_fd_sc_hd/"
       "gds/sky130_fd_sc_hd.gds")

# GDS (layer,datatype) -> visual layer name; drawing order is bottom→top
LMAP = {
    (64, 20): "nwell", (65, 20): "diff", (65, 44): "tap", (66, 20): "poly",
    (66, 44): "licon", (67, 20): "li1", (67, 44): "mcon", (68, 20): "met1",
}

fp = json.loads((DIR / "floorplan.json").read_text())["layers"]
masters = sorted({m["master"] for k in ("cells", "taps") if k in fp for m in fp[k]["masters"]})

lib = gdstk.read_gds(GDS)
cells = {c.name: c for c in lib.cells}

geo = {}
missing = []
for name in masters:
    c = cells.get(name)
    if c is None:
        missing.append(name); continue
    layers = {}
    for p in c.get_polygons():
        nm = LMAP.get((p.layer, p.datatype))
        if not nm:
            continue
        pts = [int(round(v * 1000)) for xy in p.points for v in xy]   # µm -> nm ints
        layers.setdefault(nm, []).append(pts)
    geo[name] = layers

blob = gzip.compress(json.dumps(geo, separators=(",", ":")).encode(), 9)
OUT.write_bytes(blob)
npoly = sum(len(v) for m in geo.values() for v in m.values())
print(f"{len(geo)} masters, {npoly:,} polygons -> {len(blob)/1024:.0f} KB gz")
if missing:
    print(f"missing from gds ({len(missing)}): {missing[:8]}")
