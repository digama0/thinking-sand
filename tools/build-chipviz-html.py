#!/usr/bin/env python3
"""build-chipviz-html — assemble the self-contained chip explorer. Ships the
routing as a gzipped uint16 segment blob per layer (base64), decompressed in the
browser via DecompressionStream and drawn crisply on a canvas with viewport
culling — no rendered pixels served, resolution-independent at any zoom."""
import base64
import json
import os
from pathlib import Path

# data dir (chipviz output) and the html target — both overridable so build-book.sh
# can drive this from a temp dir into the book output.
SRC = Path(os.environ.get("CHIPVIZ_DIR", str(Path(__file__).resolve().parent.parent / "build-viz")))
OUT = Path(os.environ.get("CHIPVIZ_HTML", SRC / "chip-explorer.html"))

fp = json.loads((SRC / "floorplan.json").read_text())

# stacking / legend order, with default-on state and human label
ORDER = [
    ("cells", "logic cells", "gates & flops", True),
    ("taps", "taps & fill", "well ties, decap", False),
    ("power", "power grid", "VPWR / VGND", False),
    ("met1", "met1", None, True),
    ("met2", "met2", None, True),
    ("met3", "met3", None, True),
    ("met4", "met4", None, True),
    ("met5", "met5", None, True),
    ("vias", "vias", "layer connections", True),
]
present = [(k, lab, sub, on) for (k, lab, sub, on) in ORDER if k in fp["layers"]]

blobs = {}
for (k, *_ ) in present:
    b = (SRC / fp["layers"][k]["bin"]).read_bytes()
    blobs[k] = base64.b64encode(b).decode()
_geo = SRC / "cellgeo.json.gz"                               # per-master polygons (optional)
geoblob = base64.b64encode(_geo.read_bytes()).decode() if _geo.exists() else ""

legend_rows = "\n        ".join(
    f'<label class="row{" off" if not on else ""}" data-layer="{k}">'
    f'<input type="checkbox"{" checked" if on else ""}>'
    f'<span class="sw" style="background:{fp["layers"][k]["color"]}"></span>'
    f'<span class="nm">{lab}</span>'
    f'<span class="det">{sub if sub else f"{fp["layers"][k]["n"]:,} segs"}</span></label>'
    for (k, lab, sub, on) in present)

total_seg = sum(fp["layers"][k]["n"] for (k, *_ ) in present if k not in ("cells", "power"))
die_w, die_h = fp["die_um"][2], fp["die_um"][3]

# JS config
cfg = {
    "dieW": die_w, "dieH": die_h, "ufac": 1.0 / fp["u16per_um"],
    "layers": [{"k": k, "color": fp["layers"][k]["color"],
                "kind": fp["layers"][k]["kind"], "on": on,
                "groups": fp["layers"][k].get("groups"),
                "masters": fp["layers"][k].get("masters")} for (k, _, _, on) in present],
    "macros": fp["macros"],
}

HTML = f"""<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no">
<title>rocket-sram22 — die explorer</title>
<style>
:root {{
  --bg:#05070c; --bg2:#0b0f18; --ink:#e9edf6; --dim:#828da3; --faint:#565f72;
  --line:#1a2130; --accent:#38d0e8; --panel:rgba(9,13,21,.84);
  --mono:ui-monospace,"SF Mono",'JetBrains Mono',Menlo,Consolas,monospace;
  --sans:system-ui,-apple-system,'Segoe UI',sans-serif;
}}
* {{ box-sizing:border-box; }}
html,body {{ margin:0; padding:0; width:100%; height:100%; min-height:100dvh;
  background:var(--bg); color:var(--ink); font-family:var(--sans); overflow:hidden; }}
#cv {{ position:fixed; inset:0; width:100%; height:100%; display:block; cursor:grab;
  background:radial-gradient(130% 100% at 60% 42%, #0a0f18 0%, #06090f 62%, #04060a 100%);
  touch-action:none; }}
#cv.drag {{ cursor:grabbing; }}
#load {{ position:fixed; inset:0; display:grid; place-items:center; z-index:30;
  background:var(--bg); color:var(--dim); font:500 12px var(--mono);
  letter-spacing:.06em; transition:opacity .4s; }}
#load.done {{ opacity:0; pointer-events:none; }}

.panel {{ position:fixed; top:20px; left:20px; width:288px; z-index:10;
  background:var(--panel); backdrop-filter:blur(14px);
  -webkit-backdrop-filter:blur(14px);
  border:1px solid var(--line); border-radius:14px; overflow:hidden;
  box-shadow:0 24px 70px -22px #000; }}
.panel header {{ padding:16px 18px 13px; border-bottom:1px solid var(--line);
  background:linear-gradient(180deg,rgba(56,208,232,.05),transparent); position:relative; }}
.collapse {{ position:absolute; top:13px; right:12px; width:24px; height:24px;
  display:grid; place-items:center; border:1px solid var(--line); border-radius:7px;
  background:rgba(255,255,255,.03); color:var(--dim); font:600 15px var(--mono);
  cursor:pointer; line-height:1; }}
.collapse:hover {{ color:var(--ink); border-color:var(--faint); }}
.collapse:focus-visible {{ outline:2px solid var(--accent); outline-offset:2px; }}
.panel.collapsed {{ width:auto; }}
.panel.collapsed .grid, .panel.collapsed .sec, .panel.collapsed .foot,
.panel.collapsed .sub {{ display:none; }}
.panel.collapsed header {{ border-bottom:none; padding-right:46px; }}
.eyebrow {{ font:600 10.5px var(--mono); letter-spacing:.22em;
  text-transform:uppercase; color:var(--accent); margin:0 0 6px; }}
.panel h1 {{ font:600 20px var(--mono); margin:0; letter-spacing:-.01em; }}
.panel .sub {{ margin:5px 0 0; font-size:12px; color:var(--dim); line-height:1.45; }}
.grid {{ display:grid; grid-template-columns:1fr 1fr; gap:1px;
  background:var(--line); border-bottom:1px solid var(--line); }}
.cell {{ background:var(--bg2); padding:11px 14px; }}
.cell .k {{ font:600 9.5px var(--mono); letter-spacing:.16em;
  text-transform:uppercase; color:var(--faint); }}
.cell .v {{ font:600 15px var(--mono); margin-top:3px; font-variant-numeric:tabular-nums; }}
.cell .v small {{ color:var(--dim); font-weight:400; font-size:11px; }}
.sec {{ padding:12px 16px; border-bottom:1px solid var(--line); }}
.sec-t {{ font:600 9.5px var(--mono); letter-spacing:.18em; text-transform:uppercase;
  color:var(--faint); margin:0 0 8px; }}
.row {{ display:flex; align-items:center; gap:10px; padding:5px 6px; border-radius:7px;
  cursor:pointer; user-select:none; }}
.row:hover {{ background:rgba(255,255,255,.03); }}
.row input {{ appearance:none; width:15px; height:15px; margin:0; flex:0 0 auto;
  border:1.5px solid var(--faint); border-radius:4px; cursor:pointer; position:relative; }}
.row input:checked {{ background:var(--accent); border-color:var(--accent); }}
.row input:checked::after {{ content:""; position:absolute; left:4px; top:1px;
  width:4px; height:8px; border:solid #061016; border-width:0 2px 2px 0; transform:rotate(45deg); }}
.row input:focus-visible {{ outline:2px solid var(--accent); outline-offset:2px; }}
.row.off {{ opacity:.42; }}
.sw {{ width:11px; height:11px; border-radius:3px; flex:0 0 auto;
  box-shadow:0 0 8px -1px currentColor; }}
.row .nm {{ font:500 13px var(--mono); flex:1; }}
.row .det {{ font:400 11px var(--mono); color:var(--dim); font-variant-numeric:tabular-nums; }}
.foot {{ padding:11px 16px 13px; display:flex; align-items:center; justify-content:space-between; gap:10px; }}
.readout {{ font:500 11.5px var(--mono); color:var(--dim); font-variant-numeric:tabular-nums; }}
.readout b {{ color:var(--ink); font-weight:600; }}
.btn {{ font:600 11px var(--mono); letter-spacing:.06em; color:var(--ink);
  background:rgba(56,208,232,.08); border:1px solid rgba(56,208,232,.28);
  border-radius:7px; padding:6px 11px; cursor:pointer; }}
.btn:hover {{ background:rgba(56,208,232,.16); }}
.btn:focus-visible {{ outline:2px solid var(--accent); outline-offset:2px; }}
.scale {{ position:fixed; right:22px; bottom:20px; z-index:10; font:500 11px var(--mono);
  color:var(--dim); text-align:center; user-select:none; }}
.scale .bar {{ height:6px; border:1px solid var(--dim); border-top:none; margin-bottom:5px; }}
.hint {{ position:fixed; left:50%; bottom:18px; transform:translateX(-50%); z-index:10;
  font:400 11.5px var(--mono); color:var(--faint); pointer-events:none; opacity:.85; }}
.caption {{ position:fixed; right:20px; top:20px; z-index:10; max-width:250px; text-align:left;
  font:400 11.5px var(--sans); color:var(--dim); line-height:1.5;
  background:var(--panel); backdrop-filter:blur(14px); -webkit-backdrop-filter:blur(14px);
  border:1px solid var(--line); border-radius:12px; padding:13px 30px 13px 15px;
  box-shadow:0 20px 60px -22px #000; }}
.caption b {{ color:var(--ink); font-weight:600; }}
#capx {{ position:absolute; top:8px; right:9px; width:19px; height:19px; padding:0;
  display:grid; place-items:center; border:none; border-radius:6px; cursor:pointer;
  background:transparent; color:var(--faint); font:400 16px var(--sans); line-height:1; }}
#capx:hover {{ background:rgba(255,255,255,.06); color:var(--ink); }}
#capx:focus-visible {{ outline:2px solid var(--accent); outline-offset:1px; }}
#tip {{ position:fixed; z-index:20; display:none; pointer-events:none;
  background:var(--panel); backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px);
  border:1px solid var(--line); border-radius:8px; padding:7px 10px;
  box-shadow:0 10px 30px -10px #000; max-width:220px; }}
#tip b {{ display:block; font:600 12px var(--mono); color:var(--ink); }}
#tip span {{ display:block; margin-top:2px; font:400 10.5px var(--mono); color:var(--dim); }}
@media (max-width:720px) {{ .panel {{ width:calc(100vw - 40px); }} .caption {{ display:none; }} }}
</style>

<canvas id="cv"></canvas>
<div id="load">decompressing {total_seg//1000}k segments…</div>

<div class="panel">
  <header>
    <button class="collapse" id="collapse" aria-label="Collapse panel" title="Collapse">–</button>
    <p class="eyebrow">Routed layout · sky130</p>
    <h1>rocket-sram22</h1>
    <p class="sub">Rocket RV32IMAC SoC, hardened to the SkyWater 130&nbsp;nm PDK —
      every wire the detailed router placed, drawn as vectors from
      <code>ChipTop.def</code>.</p>
  </header>
  <div class="grid">
    <div class="cell"><div class="k">Die</div><div class="v">{die_w/1000:.2f}&thinsp;×&thinsp;{die_h/1000:.2f}<small> mm</small></div></div>
    <div class="cell"><div class="k">Std cells</div><div class="v">203,027</div></div>
    <div class="cell"><div class="k">Nets</div><div class="v">67,449</div></div>
    <div class="cell"><div class="k">Wire segs</div><div class="v">{total_seg//1000}<small>k</small></div></div>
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

<div class="caption"><button id="capx" aria-label="Dismiss">×</button><b>What you're looking at.</b> A working RISC-V core, from
its wiring down to its transistors. Layers that <em>cross</em> don't touch — they
connect only at a <b style="color:#d1556a">via</b>. Zoom in and the standard cells
resolve into real geometry: <b style="color:#3fa666">green</b> diffusion,
<b style="color:#d1556a">red</b> poly gates (a gate over diffusion <em>is</em> a
transistor), <b style="color:#3882f6">blue</b> met1. Hover any cell to name it.
41,287 two-pin nets connect, zero shorts — machine-checked.</div>

<div class="scale"><div class="bar" id="sbar"></div><span id="slabel">—</span></div>
<div class="hint">drag to pan · scroll to zoom · hover a cell to identify it</div>
<div id="tip"></div>

<script>
const CFG = {json.dumps(cfg)};
const BLOBS = {json.dumps(blobs)};
const GEOBLOB = {json.dumps(geoblob)};

async function inflateAB(b64){{
  const bin = Uint8Array.from(atob(b64), c=>c.charCodeAt(0));
  const ds = new DecompressionStream('gzip');
  return await new Response(new Blob([bin]).stream().pipeThrough(ds)).arrayBuffer();
}}
async function inflate(b64){{ return new Uint16Array(await inflateAB(b64)); }}
// per-master cell polygons {{master:{{layer:[[x,y,… nm]…]}}}}, and the transistor-view palette
let GEO = null;
const CELL_LAYERS = [['nwell','rgba(70,92,132,.32)'],['diff','#3fa666'],['tap','#8a6d5a'],
  ['poly','#d1556a'],['licon','#e6dfcb'],['li1','#8892a6'],['mcon','#ccd4e2'],['met1','#3882f6']];
function orientPt(x,y,o,W,H){{ switch(o){{
  case 0:return [x,y]; case 1:return [W-x,H-y]; case 4:return [W-x,y]; case 5:return [x,H-y];
  case 2:return [H-y,x]; case 3:return [y,W-x]; case 6:return [y,x]; case 7:return [H-y,W-x];
  default:return [x,y]; }} }}

(async function(){{
  const cv=document.getElementById('cv'), ctx=cv.getContext('2d',{{alpha:true}});
  const readout=document.getElementById('readout'),
        sbar=document.getElementById('sbar'), slabel=document.getElementById('slabel');
  const {{dieW,dieH,ufac}}=CFG;
  const dpr=Math.min(2, window.devicePixelRatio||1);

  // decompress every layer -> Uint16Array (resilient: one bad layer can't blank all)
  const LY={{}};
  for(const L of CFG.layers){{
    try {{ LY[L.k]={{...L, data: await inflate(BLOBS[L.k])}}; }}
    catch(e) {{ LY[L.k]={{...L, data:new Uint16Array(0)}};
      document.getElementById('load').textContent='This browser lacks DecompressionStream — try a current Chrome/Safari/Firefox.'; }}
  }}
  try {{ GEO = JSON.parse(new TextDecoder().decode(await inflateAB(GEOBLOB))); }} catch(e) {{}}
  document.getElementById('load').classList.add('done');

  // spatial index of cell footprints for hover hit-testing (built once)
  const tip=document.getElementById('tip'); const CGS=40; let CG=null;
  if(LY.cells){{ CG=new Map(); const d=LY.cells.data, M=LY.cells.masters;
    for(let i=0;i<d.length;i+=4){{ const m=M[d[i]]; let w=m.w,h=m.h; const o=d[i+3];
      if(o===2||o===3||o===6||o===7){{const t=w;w=h;h=t;}}
      const x=d[i+1]*ufac, y=d[i+2]*ufac;
      for(let gx=Math.floor(x/CGS);gx<=Math.floor((x+w)/CGS);gx++)
        for(let gy=Math.floor(y/CGS);gy<=Math.floor((y+h)/CGS);gy++){{
          const k=gx*100003+gy; let a=CG.get(k); if(!a){{a=[];CG.set(k,a);}} a.push(i); }}
    }}
  }}
  function hitCell(xu,yu){{ if(!CG) return null; const d=LY.cells.data, M=LY.cells.masters;
    const a=CG.get(Math.floor(xu/CGS)*100003+Math.floor(yu/CGS)); if(!a) return null;
    for(const i of a){{ const m=M[d[i]]; let w=m.w,h=m.h; const o=d[i+3];
      if(o===2||o===3||o===6||o===7){{const t=w;w=h;h=t;}}
      const x=d[i+1]*ufac, y=d[i+2]*ufac;
      if(xu>=x&&xu<=x+w&&yu>=y&&yu<=y+h) return m; }}
    return null; }}

  // offscreen buffer: the heavy render lands here; the visible canvas just blits
  // it (translated during a drag), so panning stays at 60fps.
  const off=document.createElement('canvas'), octx=off.getContext('2d');
  let scale=1, ox=0, oy=0, cw=0, ch=0;  // scale: CSS px per µm; ox/oy device-px pan
  function resize(){{ cw=Math.max(1, cv.clientWidth||innerWidth);
    ch=Math.max(1, cv.clientHeight||innerHeight);
    cv.width=off.width=Math.round(cw*dpr); cv.height=off.height=Math.round(ch*dpr); }}
  function fit(){{ resize(); scale=Math.min(cw/dieW, ch/dieH)*0.92;
    ox=(cw-dieW*scale)/2*dpr; oy=(ch-dieH*scale)/2*dpr; draw(); }}
  // keep the buffer matched to the real box; the artifact frame settles its size
  // after our script first runs, so observe rather than trust the initial read.
  let last=0;
  const refit=()=>{{ const w=cv.clientWidth, h=cv.clientHeight, k=w*1e5+h;
    if(k!==last){{ last=k; fit(); }} }};
  if(window.ResizeObserver) new ResizeObserver(refit).observe(cv);
  addEventListener('resize',refit);
  [60,200,600].forEach(t=>setTimeout(refit,t));
  function show(dx=0,dy=0){{ ctx.setTransform(1,0,0,1,0,0);
    ctx.clearRect(0,0,cv.width,cv.height); ctx.drawImage(off,dx,dy); }}
  // world µm -> device px
  const sx = x => x*scale*dpr + ox;
  const sy = y => (dieH - y)*scale*dpr + oy;

  function draw(){{
    const ctx=octx;
    ctx.setTransform(1,0,0,1,0,0);
    ctx.clearRect(0,0,off.width,off.height);
    const W=off.width, H=off.height;
    // viewport in µm (with margin), for culling
    const vx0=-ox/(scale*dpr), vx1=(W-ox)/(scale*dpr);
    const vy1=dieH-(-oy)/(scale*dpr), vy0=dieH-(H-oy)/(scale*dpr);
    const lw=Math.max(1, 0.16*scale*dpr);            // wire width, min 1 device px
    for(const L of CFG.layers){{
      const S=LY[L.k]; if(!S.on) continue;
      const d=S.data;
      if(S.kind==='cell'){{                           // cells: footprints, or real geometry when zoomed in
        const M=S.masters, geom = GEO && scale>=24;
        if(!geom){{
          ctx.fillStyle=S.color; ctx.globalAlpha=0.62;
          for(let i=0;i<d.length;i+=4){{
            const m=M[d[i]], x=d[i+1]*ufac, y=d[i+2]*ufac, o=d[i+3];
            let w=m.w, h=m.h; if(o===2||o===3||o===6||o===7){{const t=w;w=h;h=t;}}
            if(x+w<vx0||x>vx1||y+h<vy0||y>vy1) continue;
            ctx.fillRect(sx(x), sy(y+h), Math.max(.5,w*scale*dpr), Math.max(.5,h*scale*dpr));
          }}
          ctx.globalAlpha=1; continue;
        }}
        // transistor view: draw each visible instance's master polygons, transformed
        for(let i=0;i<d.length;i+=4){{
          const m=M[d[i]], x=d[i+1]*ufac, y=d[i+2]*ufac, o=d[i+3], g=GEO[m.master];
          let w=m.w, h=m.h; if(o===2||o===3||o===6||o===7){{const t=w;w=h;h=t;}}
          if(!g || x+w<vx0||x>vx1||y+h<vy0||y>vy1) continue;
          for(const [ln,col] of CELL_LAYERS){{
            const polys=g[ln]; if(!polys) continue;
            ctx.fillStyle=col;
            for(const p of polys){{
              ctx.beginPath();
              for(let k=0;k<p.length;k+=2){{
                const pt=orientPt(p[k]/1000, p[k+1]/1000, o, m.w, m.h);
                const X=sx(x+pt[0]), Y=sy(y+pt[1]);
                if(k===0) ctx.moveTo(X,Y); else ctx.lineTo(X,Y);
              }}
              ctx.closePath(); ctx.fill();
            }}
          }}
        }}
        continue;
      }}
      if(S.kind==='via'){{                            // vias: markers, midpoint colour per layer-pair
        if(scale<1.6) continue;                       // only resolve when zoomed in (else a haze, and slow)
        const r=Math.max(1.5, 0.11*scale*dpr);
        ctx.globalAlpha=0.95;
        const gs=S.groups||[{{start:0,count:d.length/2,color:S.color}}];
        for(const G of gs){{
          ctx.fillStyle=G.color; const end=(G.start+G.count)*2;
          for(let i=G.start*2;i<end;i+=2){{
            const x=d[i]*ufac, y=d[i+1]*ufac;
            if(x<vx0||x>vx1||y<vy0||y>vy1) continue;
            ctx.fillRect(sx(x)-r/2, sy(y)-r/2, r, r);
          }}
        }}
        ctx.globalAlpha=1; continue;
      }}
      ctx.strokeStyle=S.color; ctx.lineWidth=lw; ctx.lineCap='butt';
      ctx.beginPath();
      for(let i=0;i<d.length;i+=4){{
        const x1=d[i]*ufac, y1=d[i+1]*ufac, x2=d[i+2]*ufac, y2=d[i+3]*ufac;
        if(Math.max(x1,x2)<vx0||Math.min(x1,x2)>vx1||
           Math.max(y1,y2)<vy0||Math.min(y1,y2)>vy1) continue;
        ctx.moveTo(sx(x1),sy(y1)); ctx.lineTo(sx(x2),sy(y2));
      }}
      ctx.stroke();
    }}
    // macros + die outline (always on top)
    ctx.lineWidth=Math.max(1.5, dpr);
    ctx.strokeStyle='#2b3448';
    ctx.strokeRect(sx(0),sy(dieH),dieW*scale*dpr,dieH*scale*dpr);
    for(const m of CFG.macros){{
      const X=sx(m.x), Y=sy(m.y+m.h), Wm=m.w*scale*dpr, Hm=m.h*scale*dpr;
      ctx.fillStyle='rgba(56,208,232,.045)'; ctx.fillRect(X,Y,Wm,Hm);
      ctx.strokeStyle='rgba(56,208,232,.55)'; ctx.setLineDash([9,6]);
      ctx.lineWidth=Math.max(1.2,dpr); ctx.strokeRect(X,Y,Wm,Hm); ctx.setLineDash([]);
      if(Wm>90){{ ctx.fillStyle='#bfe9f2';
        ctx.font=`600 ${{Math.max(11,12*dpr)}}px ui-monospace,monospace`;
        ctx.textAlign='center'; ctx.textBaseline='middle';
        ctx.lineWidth=4; ctx.strokeStyle='#05080e'; ctx.lineJoin='round';
        ctx.strokeText(m.label,X+Wm/2,Y+Hm/2); ctx.fillText(m.label,X+Wm/2,Y+Hm/2); }}
    }}
    show(); updateScale();
  }}

  function updateScale(){{
    const target=120/scale;
    const p=Math.pow(10,Math.floor(Math.log10(target)));
    let um=p; for(const c of [1,2,5,10].map(m=>m*p)) if(c<=target) um=c;
    sbar.style.width=(um*scale)+'px';
    slabel.textContent = um>=1000 ? (um/1000)+' mm' : um+' µm';
  }}

  // interaction — pan blits the buffer (cheap); zoom re-renders on rAF
  let raf=0; const sched=()=>{{ if(!raf) raf=requestAnimationFrame(()=>{{raf=0;draw();}}); }};
  let drag=null;
  const ptrs=new Map();            // active pointers by id -> {{x,y}} (client px)
  let pinch=null;                  // gesture start: {{d, mx, my, scale, ox, oy}}
  const pdist=(a,b)=>Math.hypot(a.x-b.x, a.y-b.y);
  cv.addEventListener('pointerdown',e=>{{
    ptrs.set(e.pointerId,{{x:e.clientX,y:e.clientY}}); cv.setPointerCapture(e.pointerId);
    if(ptrs.size===2){{
      const [a,b]=[...ptrs.values()];
      pinch={{d:Math.max(1,pdist(a,b)), mx:(a.x+b.x)/2*dpr, my:(a.y+b.y)/2*dpr, scale, ox, oy}};
      drag=null; cv.classList.remove('drag'); tip.style.display='none';
    }} else if(ptrs.size===1){{ drag={{x:e.clientX,y:e.clientY,ox,oy}}; cv.classList.add('drag'); }}
  }});
  cv.addEventListener('pointermove',e=>{{
    if(ptrs.has(e.pointerId)) ptrs.set(e.pointerId,{{x:e.clientX,y:e.clientY}});
    if(pinch && ptrs.size>=2){{      // two-finger pinch-zoom + pan (anchor the midpoint)
      const [a,b]=[...ptrs.values()];
      const nd=Math.max(1,pdist(a,b)), nmx=(a.x+b.x)/2*dpr, nmy=(a.y+b.y)/2*dpr;
      const ns=Math.min(160,Math.max(0.05, pinch.scale*(nd/pinch.d)));
      ox=nmx-(pinch.mx-pinch.ox)*(ns/pinch.scale);
      oy=nmy-(pinch.my-pinch.oy)*(ns/pinch.scale);
      scale=ns; sched(); return;
    }}
    if(drag){{ const dx=(e.clientX-drag.x)*dpr, dy=(e.clientY-drag.y)*dpr;
      ox=drag.ox+dx; oy=drag.oy+dy; show(dx,dy); }}   // blit translated buffer
    const mx=e.clientX*dpr, my=e.clientY*dpr;
    const x=(mx-ox)/(scale*dpr), y=dieH-(my-oy)/(scale*dpr);
    const inside = x>=0&&x<=dieW&&y>=0&&y<=dieH;
    readout.innerHTML = inside ? '<b>'+Math.round(x)+'</b>, <b>'+Math.round(y)+'</b> µm' : '— , — µm';
    const c = (!drag && inside && scale>2) ? hitCell(x,y) : null;
    if(c){{ tip.style.display='block';
      tip.style.left=Math.min(innerWidth-232, e.clientX+15)+'px';
      tip.style.top=Math.min(innerHeight-60, e.clientY+15)+'px';
      tip.innerHTML='<b>'+c.friendly+'</b><span>'+c.master.replace('sky130_fd_sc_hd__','')+
        ' · '+c.w+' × '+c.h+' µm</span>'; }}
    else tip.style.display='none';
  }});
  cv.addEventListener('pointerleave',()=>{{ tip.style.display='none'; }});
  function endPointer(e){{
    ptrs.delete(e.pointerId);
    if(ptrs.size<2) pinch=null;
    if(ptrs.size===1){{ const [p]=[...ptrs.values()]; drag={{x:p.x,y:p.y,ox,oy}}; }}   // resume 1-finger pan
    else if(ptrs.size===0 && drag){{ drag=null; cv.classList.remove('drag'); draw(); }}
  }}
  addEventListener('pointerup',endPointer);
  addEventListener('pointercancel',endPointer);
  cv.addEventListener('wheel',e=>{{ e.preventDefault();
    const mx=e.clientX*dpr, my=e.clientY*dpr;
    const f=Math.exp(-e.deltaY*0.0014), ns=Math.min(160,Math.max(0.05,scale*f));
    ox=mx-(mx-ox)*(ns/scale); oy=my-(my-oy)*(ns/scale); scale=ns; sched();
  }},{{passive:false}});

  document.querySelectorAll('#legend .row').forEach(row=>{{
    const k=row.dataset.layer, cb=row.querySelector('input');
    const sync=()=>{{ LY[k].on=cb.checked; row.classList.toggle('off',!cb.checked); draw(); }};
    row.addEventListener('click',e=>{{ if(e.target!==cb){{cb.checked=!cb.checked; sync();}} }});
    cb.addEventListener('change',sync);
  }});
  document.getElementById('fit').addEventListener('click',fit);
  document.getElementById('capx').addEventListener('click',()=>{{
    const c=document.querySelector('.caption'); if(c) c.remove(); }});
  const panel=document.querySelector('.panel'), col=document.getElementById('collapse');
  col.addEventListener('click',()=>{{ const c=panel.classList.toggle('collapsed');
    col.textContent=c?'+':'–'; col.title=c?'Expand':'Collapse'; }});
  if(innerWidth<640){{ panel.classList.add('collapsed'); col.textContent='+'; }}
  fit();
}})();
</script>
"""

OUT.write_text(HTML)
print(f"wrote {OUT}  ({len(HTML)/1e6:.2f} MB)")
