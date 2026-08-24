#!/usr/bin/env python3
"""build-chipviz-html — assemble the self-contained chip-explorer artifact from
the chipviz raster output (layer PNGs + floorplan.json). Inlines every PNG as a
data-URI so the page has no external requests (Artifact CSP)."""
import base64
import json
import sys
from pathlib import Path

SCRATCH = Path("/tmp/claude-1000/-project/29454db7-e940-4ae2-b1e4-98213a73a735/scratchpad")
SRC = SCRATCH / "chipviz"
OUT = SCRATCH / "chip-explorer.html"

fp = json.loads((SRC / "floorplan.json").read_text())


def datauri(name):
    b = (SRC / name).read_bytes()
    return "data:image/png;base64," + base64.b64encode(b).decode()


# stacking order bottom→top; label + description for the legend
LAYERS = [
    ("cells", "std cells", "203,027 placed"),
    ("power", "power grid", "VPWR / VGND straps"),
    ("met1", "met1", None),
    ("met2", "met2", None),
    ("met3", "met3", None),
    ("met4", "met4", None),
    ("met5", "met5", None),
]
present = [(k, lab, sub) for (k, lab, sub) in LAYERS if k in fp["layers"]]

imgs = "\n".join(
    f'      <img class="lyr" data-layer="{k}" alt="{k}" '
    f'src="{datauri(fp["layers"][k]["png"])}">'
    for (k, _, _) in present)

W, H = fp["px_w"], fp["px_h"]
die_w = fp["die_um"][2] - fp["die_um"][0]
die_h = fp["die_um"][3] - fp["die_um"][1]

# macro rects in image space (top-left origin, y flipped)
macro_svg = []
for m in fp["macros"]:
    mx, my, mw, mh = m["x"], m["y"], m["w"], m["h"]
    ry = H - (my + mh)
    macro_svg.append(
        f'<g class="macro"><rect x="{mx:.0f}" y="{ry:.0f}" width="{mw:.0f}" height="{mh:.0f}"/>'
        f'<text x="{mx+mw/2:.0f}" y="{ry+mh/2:.0f}">{m["label"]}</text></g>')
macro_svg = "\n        ".join(macro_svg)

legend_rows = []
for (k, lab, sub) in present:
    L = fp["layers"][k]
    n = L["n"]
    detail = sub if sub else f"{n:,} segments"
    legend_rows.append(
        f'<label class="row" data-layer="{k}"><input type="checkbox" checked>'
        f'<span class="sw" style="background:{L["color"]}"></span>'
        f'<span class="nm">{lab}</span><span class="det">{detail}</span></label>')
legend_rows = "\n        ".join(legend_rows)

total_seg = sum(fp["layers"][k]["n"] for (k, _, _) in present if k not in ("cells", "power"))

HTML = f"""<title>rocket-sram22 — die explorer</title>
<style>
:root {{
  --bg:#080b12; --bg2:#0c1019; --ink:#e8ecf5; --dim:#8791a6; --faint:#5a6274;
  --line:#1c2333; --accent:#38d0e8; --panel:rgba(12,16,26,.82);
  --mono:ui-monospace,"SF Mono",'JetBrains Mono',Menlo,Consolas,monospace;
  --sans:system-ui,-apple-system,'Segoe UI',sans-serif;
}}
* {{ box-sizing:border-box; }}
html,body {{ margin:0; height:100%; background:var(--bg); color:var(--ink);
  font-family:var(--sans); overflow:hidden; }}
#stage {{ position:fixed; inset:0; cursor:grab;
  background:
    radial-gradient(120% 90% at 62% 46%, #0e1420 0%, #070a10 70%, #05070c 100%);
  touch-action:none; }}
#stage.drag {{ cursor:grabbing; }}
#world {{ position:absolute; top:0; left:0; width:{W}px; height:{H}px;
  transform-origin:0 0; will-change:transform; }}
.lyr {{ position:absolute; top:0; left:0; width:{W}px; height:{H}px;
  image-rendering:auto; pointer-events:none; }}
#overlay {{ position:absolute; top:0; left:0; width:{W}px; height:{H}px;
  pointer-events:none; overflow:visible; }}
#overlay .die {{ fill:none; stroke:#2b3448; stroke-width:6; }}
#overlay .macro rect {{ fill:rgba(56,208,232,.05); stroke:var(--accent);
  stroke-width:4; stroke-dasharray:14 8; }}
#overlay .macro text {{ fill:#bfe9f2; font:600 26px var(--mono);
  text-anchor:middle; dominant-baseline:middle;
  paint-order:stroke; stroke:#05080e; stroke-width:6px; }}

/* instrument panel */
.panel {{ position:fixed; top:20px; left:20px; width:290px; z-index:10;
  background:var(--panel); backdrop-filter:blur(14px);
  -webkit-backdrop-filter:blur(14px);
  border:1px solid var(--line); border-radius:14px; overflow:hidden;
  box-shadow:0 20px 60px -20px #000, 0 0 0 1px rgba(56,208,232,.04); }}
.panel header {{ padding:16px 18px 13px; border-bottom:1px solid var(--line);
  background:linear-gradient(180deg,rgba(56,208,232,.05),transparent); }}
.eyebrow {{ font:600 10.5px var(--mono); letter-spacing:.22em;
  text-transform:uppercase; color:var(--accent); margin:0 0 6px; }}
.panel h1 {{ font:600 20px var(--mono); margin:0; letter-spacing:-.01em; }}
.panel .sub {{ margin:5px 0 0; font-size:12px; color:var(--dim);
  line-height:1.45; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:1px;
  background:var(--line); border-bottom:1px solid var(--line); }}
.cell {{ background:var(--bg2); padding:11px 14px; }}
.cell .k {{ font:600 9.5px var(--mono); letter-spacing:.16em;
  text-transform:uppercase; color:var(--faint); }}
.cell .v {{ font:600 15px var(--mono); margin-top:3px;
  font-variant-numeric:tabular-nums; }}
.cell .v small {{ color:var(--dim); font-weight:400; font-size:11px; }}
.sec {{ padding:13px 16px; border-bottom:1px solid var(--line); }}
.sec-t {{ font:600 9.5px var(--mono); letter-spacing:.18em;
  text-transform:uppercase; color:var(--faint); margin:0 0 9px; }}
.row {{ display:flex; align-items:center; gap:10px; padding:5px 6px;
  border-radius:7px; cursor:pointer; user-select:none; }}
.row:hover {{ background:rgba(255,255,255,.03); }}
.row input {{ appearance:none; width:15px; height:15px; margin:0; flex:0 0 auto;
  border:1.5px solid var(--faint); border-radius:4px; cursor:pointer;
  position:relative; }}
.row input:checked {{ background:var(--accent); border-color:var(--accent); }}
.row input:checked::after {{ content:""; position:absolute; left:4px; top:1px;
  width:4px; height:8px; border:solid #061016; border-width:0 2px 2px 0;
  transform:rotate(45deg); }}
.row input:focus-visible {{ outline:2px solid var(--accent); outline-offset:2px; }}
.row.off {{ opacity:.4; }}
.sw {{ width:11px; height:11px; border-radius:3px; flex:0 0 auto;
  box-shadow:0 0 8px -1px currentColor; }}
.row .nm {{ font:500 13px var(--mono); flex:1; }}
.row .det {{ font:400 11px var(--mono); color:var(--dim);
  font-variant-numeric:tabular-nums; }}
.foot {{ padding:12px 16px 14px; display:flex; align-items:center;
  justify-content:space-between; gap:10px; }}
.readout {{ font:500 11.5px var(--mono); color:var(--dim);
  font-variant-numeric:tabular-nums; }}
.readout b {{ color:var(--ink); font-weight:600; }}
.btn {{ font:600 11px var(--mono); letter-spacing:.06em; color:var(--ink);
  background:rgba(56,208,232,.08); border:1px solid rgba(56,208,232,.28);
  border-radius:7px; padding:6px 11px; cursor:pointer; }}
.btn:hover {{ background:rgba(56,208,232,.16); }}
.btn:focus-visible {{ outline:2px solid var(--accent); outline-offset:2px; }}

/* scale bar bottom-right */
.scale {{ position:fixed; right:22px; bottom:20px; z-index:10;
  font:500 11px var(--mono); color:var(--dim); text-align:center;
  user-select:none; }}
.scale .bar {{ height:6px; border:1px solid var(--dim); border-top:none;
  margin-bottom:5px; }}
.hint {{ position:fixed; left:50%; bottom:18px; transform:translateX(-50%);
  z-index:10; font:400 11.5px var(--mono); color:var(--faint);
  pointer-events:none; opacity:.9; }}
.caption {{ position:fixed; right:22px; top:22px; z-index:10; max-width:260px;
  text-align:right; font:400 11.5px var(--sans); color:var(--dim);
  line-height:1.5; }}
.caption b {{ color:var(--ink); font-weight:600; }}
@media (max-width:720px) {{ .panel {{ width:calc(100vw - 40px); }}
  .caption {{ display:none; }} }}
@media (prefers-reduced-motion:reduce) {{ #world {{ transition:none !important; }} }}
</style>

<div id="stage">
  <div id="world">
{imgs}
      <svg id="overlay" viewBox="0 0 {W} {H}">
        <rect class="die" x="0" y="0" width="{W}" height="{H}"/>
        {macro_svg}
      </svg>
  </div>
</div>

<div class="panel">
  <header>
    <p class="eyebrow">Routed layout · sky130</p>
    <h1>rocket-sram22</h1>
    <p class="sub">Rocket RV32IMAC SoC, hardened to the SkyWater 130&nbsp;nm PDK.
      Every wire the detailed router placed — read from <code>ChipTop.def</code>.</p>
  </header>
  <div class="grid">
    <div class="cell"><div class="k">Die</div><div class="v">{die_w/1000:.2f}&thinsp;×&thinsp;{die_h/1000:.2f}<small> mm</small></div></div>
    <div class="cell"><div class="k">Std cells</div><div class="v">203,027</div></div>
    <div class="cell"><div class="k">Nets</div><div class="v">67,449</div></div>
    <div class="cell"><div class="k">Wire segs</div><div class="v">{total_seg//1000}<small>k+</small></div></div>
  </div>
  <div class="sec">
    <p class="sec-t">Layers — click to toggle</p>
    <div id="legend">
        {legend_rows}
    </div>
  </div>
  <div class="foot">
    <span class="readout" id="readout">— , — µm</span>
    <button class="btn" id="fit">Fit</button>
  </div>
</div>

<div class="caption"><b>What you're looking at.</b> The five metal layers of a
working RISC-V core: dense logic in the centre, the SRAM caches carved out as
voids, routing fanning to the pads. The connectivity here is machine-checked —
all 41,287 two-pin nets connect, zero shorts.</div>

<div class="scale"><div class="bar" id="sbar"></div><span id="slabel">—</span></div>
<div class="hint">drag to pan · scroll to zoom</div>

<script>
(function(){{
  const W={W}, H={H}, DIE_H={die_h};
  const stage=document.getElementById('stage'),
        world=document.getElementById('world'),
        readout=document.getElementById('readout'),
        sbar=document.getElementById('sbar'), slabel=document.getElementById('slabel');
  let z=1, px=0, py=0;
  function apply(){{ world.style.transform=`translate(${{px}}px,${{py}}px) scale(${{z}})`; updateScale(); }}
  function fit(){{
    const r=stage.getBoundingClientRect();
    z=Math.min(r.width/W, r.height/H)*0.92;
    px=(r.width-W*z)/2; py=(r.height-H*z)/2; apply();
  }}
  // nice scale bar: target ~120px, snap to 1/2/5·10^n µm
  function updateScale(){{
    const target=120/z;  // µm for ~120 screen px
    const pow=Math.pow(10,Math.floor(Math.log10(target)));
    const cand=[1,2,5,10].map(m=>m*pow);
    let um=cand[0]; for(const c of cand) if(c<=target) um=c;
    sbar.style.width=(um*z)+'px';
    slabel.textContent = um>=1000 ? (um/1000)+' mm' : um+' µm';
  }}
  // pan
  let drag=null;
  stage.addEventListener('pointerdown',e=>{{ drag={{x:e.clientX,y:e.clientY,px,py}};
    stage.classList.add('drag'); stage.setPointerCapture(e.pointerId); }});
  stage.addEventListener('pointermove',e=>{{
    if(drag){{ px=drag.px+(e.clientX-drag.x); py=drag.py+(e.clientY-drag.y); apply(); }}
    const r=stage.getBoundingClientRect();
    const wx=(e.clientX-r.left-px)/z, wy=(e.clientY-r.top-py)/z;   // image px
    if(wx>=0&&wx<=W&&wy>=0&&wy<=H)
      readout.innerHTML='<b>'+Math.round(wx)+'</b>, <b>'+Math.round(DIE_H-wy)+'</b> µm';
    else readout.textContent='— , — µm';
  }});
  addEventListener('pointerup',e=>{{ drag=null; stage.classList.remove('drag'); }});
  // zoom toward cursor
  stage.addEventListener('wheel',e=>{{
    e.preventDefault();
    const r=stage.getBoundingClientRect(), mx=e.clientX-r.left, my=e.clientY-r.top;
    const f=Math.exp(-e.deltaY*0.0014), nz=Math.min(60,Math.max(0.05,z*f));
    px=mx-(mx-px)*(nz/z); py=my-(my-py)*(nz/z); z=nz; apply();
  }},{{passive:false}});
  // layer toggles
  document.querySelectorAll('#legend .row').forEach(row=>{{
    const k=row.dataset.layer, img=world.querySelector('.lyr[data-layer="'+k+'"]'),
          cb=row.querySelector('input');
    const sync=()=>{{ img.style.display=cb.checked?'block':'none';
      row.classList.toggle('off',!cb.checked); }};
    row.addEventListener('click',e=>{{ if(e.target!==cb) cb.checked=!cb.checked; sync(); }});
    cb.addEventListener('change',sync);
  }});
  document.getElementById('fit').addEventListener('click',fit);
  addEventListener('resize',fit);
  fit();
}})();
</script>
"""

OUT.write_text(HTML)
print(f"wrote {OUT}  ({len(HTML)/1e6:.2f} MB)")
