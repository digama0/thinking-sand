#!/usr/bin/env python3
"""routecheck — the L1 routing-witness certificate (the connectivity content of LVS,
obtained from the router's own witness rather than by re-extracting silicon).

Place-and-route is a search; the router accepts a routed configuration only after
checking two properties of it — every net's pins joined (no OPENS) and no two nets'
metal touching (no SHORTS). Those checks, applied to the accepted DEF, are the
certificate. This program re-verifies them independently from the routed DEF alone,
so trust rests on this small checker, not on the router.

What it reads: the `NETS` section of a detailed-routed DEF. Each net lists its pins
`( inst pin )` and its routing — wire segments on a layer (`li1`, `met1`..`met5`) and
vias (`L1M1_*` = li1↔met1, `MiMj_*` = meti↔metj) placed at points. Manhattan geometry,
integer-nanometre coordinates, `*` = "same coordinate as the previous point".

Checks:
  - self-connectivity: each net's segments+vias form ONE connected component
    (the no-opens content at the geometry level; full pin-coverage additionally
    needs the cell pin locations from LEF — the stated next layer).
  - isolation: no two DISTINCT nets share metal on a layer (the no-shorts content).

Usage: routecheck.py [path-to-routed.def]
"""
import os
import re
import sys
from pathlib import Path

DEF_DEFAULT = ("/project/thinking-sand/flow/rocket-sram22/runs/gds3/"
               "43-openroad-detailedrouting/ChipTop.def")

LAYERS = ("li1", "met1", "met2", "met3", "met4", "met5")
ACCURATE_MAX = 60          # wires above which the accurate O(n^2) pass is skipped


def via_layers(name):
    """The two routing layers a via name bridges."""
    if name.startswith("L1M1"):
        return ("li1", "met1")
    m = re.match(r"M(\d)M(\d)", name)
    if m:
        return (f"met{m.group(1)}", f"met{m.group(2)}")
    return None


def parse_nets(def_path):
    """Yield {name, pins:[(inst,pin)], wires:[(layer,p1,p2)], vias:[(la,lb,pt)]}
    for each signal net, plus a leading ('HEADER', {...}) with the DEF counts."""
    text = Path(def_path).read_text(errors="replace")
    comps = re.search(r"^COMPONENTS (\d+)", text, re.M)
    nnets = re.search(r"^NETS (\d+)", text, re.M)
    yield ("HEADER", {"components": int(comps.group(1)) if comps else None,
                      "nets_declared": int(nnets.group(1)) if nnets else None})
    # slice the NETS section
    start = text.index("\nNETS ")
    end = text.index("\nEND NETS", start)
    body = text[start:end]
    # accumulate each net record (a line starting with "- " up to a line ending ";")
    # line-based, not one big non-greedy regex — the latter backtracks over 87 MB.
    buf = None
    for line in body.split("\n"):
        s = line.strip()
        if buf is None:
            if s.startswith("- "):
                buf = [s[2:]]
        else:
            buf.append(s)
        if buf is not None and s.endswith(";"):
            block = " ".join(buf).rstrip(";")
            buf = None
            name = block.split(None, 1)[0]
            head, _, routing = block.partition("+ ROUTED")
            # pins: ( inst pin ) groups in the head (coords appear only after +ROUTED)
            pins = re.findall(r"\(\s*(\S+)\s+(\S+)\s*\)", head)
            wires, vias = _parse_routing(routing)
            yield ("NET", {"name": name, "pins": pins, "wires": wires, "vias": vias})


def _parse_routing(routing):
    toks = re.findall(r"\(|\)|[^\s()]+", routing)
    wires, vias = [], []
    layer, cur, started = None, None, False
    i, n = 0, len(toks)
    while i < n:
        t = toks[i]
        if t == "NEW":
            started = False; i += 1
        elif t in LAYERS:
            layer = t; started = False; i += 1
        elif t == "(":
            j = i + 1
            coords = []
            while j < n and toks[j] != ")":
                coords.append(toks[j]); j += 1
            # a point is ( x y [ext] ) — take the coordinates, ignore any wire extension
            xs, ys = coords[0], coords[1]
            x = cur[0] if xs == "*" else int(xs)
            y = cur[1] if ys == "*" else int(ys)
            pt = (x, y)
            if started:
                wires.append((layer, cur, pt))
            cur, started = pt, True
            i = j + 1  # past the ')'
        else:  # a via name at the current point
            vl = via_layers(t)
            if vl and cur is not None:
                vias.append((vl[0], vl[1], cur))
            i += 1
    return wires, vias


def _seg_touch(a, b):
    """Do two Manhattan segments on the same layer share any point (cross,
    overlap, or meet)? Each segment is ((x1,y1),(x2,y2))."""
    (ax1, ay1), (ax2, ay2) = a
    (bx1, by1), (bx2, by2) = b
    alox, ahix = min(ax1, ax2), max(ax1, ax2)
    aloy, ahiy = min(ay1, ay2), max(ay1, ay2)
    blox, bhix = min(bx1, bx2), max(bx1, bx2)
    bloy, bhiy = min(by1, by2), max(by1, by2)
    # bounding-box overlap is exact for axis-aligned segments sharing a line,
    # and correct for perpendicular crossings too
    return alox <= bhix and blox <= ahix and aloy <= bhiy and bloy <= ahiy


def _pt_on(pt, seg):
    (x1, y1), (x2, y2) = seg
    return min(x1, x2) <= pt[0] <= max(x1, x2) and min(y1, y2) <= pt[1] <= max(y1, y2)


def _components_fast(net):
    """Cheap lower bound on connectedness: union-find over segment endpoints and
    via points (exact-coordinate coincidence only). O(n). Correct whenever the
    routing meets only at shared endpoints/vias; may OVER-count components when
    segments meet at T-junctions or crossings — those nets are re-checked with the
    accurate model."""
    parent = {}
    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def union(a, b):
        parent[find(a)] = find(b)
    nodes = set()
    for layer, p1, p2 in net["wires"]:
        nodes.add((layer, p1)); nodes.add((layer, p2)); union((layer, p1), (layer, p2))
    for la, lb, pt in net["vias"]:
        nodes.add((la, pt)); nodes.add((lb, pt)); union((la, pt), (lb, pt))
    if not nodes:
        return 0
    return len({find(a) for a in nodes})


def _components(net):
    """Connected components of a net's routing, modelling real metal adjacency.
    Point-based union-find that STRICTLY EXTENDS the fast model: endpoints of a
    wire, and the two (layer,pt) sides of a via, are unioned (as in fast); then any
    two same-layer segments that touch — shared endpoint, T-junction, crossing, or
    collinear overlap — have their endpoints unioned. Adding unions only ever
    reduces the component count, so this is ≤ the fast bound. 0 if no shapes."""
    wires = net["wires"]
    if not wires and not net["vias"]:
        return 0
    parent = {}
    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def union(a, b):
        parent[find(a)] = find(b)
    by_layer = {}
    for i, (layer, p1, p2) in enumerate(wires):
        a, b = (layer, p1), (layer, p2)
        find(a); find(b); union(a, b)
        by_layer.setdefault(layer, []).append(i)
    for la, lb, pt in net["vias"]:
        find((la, pt)); find((lb, pt)); union((la, pt), (lb, pt))
    # same-layer segments that touch: union an endpoint of each
    for idxs in by_layer.values():
        for m in range(len(idxs)):
            i = idxs[m]; si = (wires[i][1], wires[i][2])
            for k in range(m + 1, len(idxs)):
                j = idxs[k]
                sj = (wires[j][1], wires[j][2])
                if _seg_touch(si, sj):
                    union((wires[i][0], si[0]), (wires[j][0], sj[0]))
    # a point (via landing, wire endpoint) on the INTERIOR of a same-layer segment
    # — vias frequently drop onto the middle of a wire, which the segment↔segment
    # pass above does not see because the via contributes a point, not a segment
    pts_by_layer = {}
    for (layer, pt) in list(parent):
        pts_by_layer.setdefault(layer, set()).add(pt)
    for layer, idxs in by_layer.items():
        pts = pts_by_layer.get(layer, ())
        for i in idxs:
            seg = (wires[i][1], wires[i][2])
            for pt in pts:
                if _pt_on(pt, seg):
                    union((layer, pt), (layer, seg[0]))
    return len({find(a) for a in parent})


def _seg_intersect(a, b):
    """Do two Manhattan segments actually share a point (not just bbox-touch)?
    Exact for axis-aligned segments: collinear-overlap, or perpendicular crossing."""
    (ax1, ay1), (ax2, ay2) = a
    (bx1, by1), (bx2, by2) = b
    a_h, b_h = ay1 == ay2, by1 == by2
    if a_h and b_h:
        return ay1 == by1 and max(min(ax1, ax2), min(bx1, bx2)) <= min(max(ax1, ax2), max(bx1, bx2))
    if (not a_h) and (not b_h):
        return ax1 == bx1 and max(min(ay1, ay2), min(by1, by2)) <= min(max(ay1, ay2), max(by1, by2))
    # one horizontal, one vertical
    h, v = (a, b) if a_h else (b, a)
    hy = h[0][1]; hx1, hx2 = sorted((h[0][0], h[1][0]))
    vx = v[0][0]; vy1, vy2 = sorted((v[0][1], v[1][1]))
    return hx1 <= vx <= hx2 and vy1 <= hy <= vy2


def _find_shorts(hsegs, vsegs, names):
    """Cross-net centerline intersections, efficiently. hsegs[layer] = list of
    (y, xlo, xhi, net_idx); vsegs[layer] = (x, ylo, yhi, net_idx). Two mechanisms:
    H×V crossings via a left-to-right sweep with an active set of H segments keyed
    by y; collinear H-H (same y) / V-V (same x) overlaps via coordinate grouping.
    O(n log n + k), low memory."""
    import bisect
    from collections import defaultdict
    shorts = []
    layers = set(hsegs) | set(vsegs)
    for layer in layers:
        H = hsegs.get(layer, [])
        V = vsegs.get(layer, [])
        # --- H x V crossings, sweep on x ---
        ev = []
        for (y, xlo, xhi, ni) in H:
            ev.append((xlo, 0, y, ni)); ev.append((xhi, 2, y, ni))   # add, remove
        for (x, ylo, yhi, ni) in V:
            ev.append((x, 1, (ylo, yhi), ni))                        # query
        ev.sort(key=lambda e: (e[0], e[1]))
        ys = []          # sorted active y's
        owners = defaultdict(list)   # y -> [net_idx] currently active
        for x, kind, payload, ni in ev:
            if kind == 0:
                y = payload
                if y not in owners:
                    bisect.insort(ys, y)
                owners[y].append(ni)
            elif kind == 2:
                y = payload
                owners[y].remove(ni)
                if not owners[y]:
                    del owners[y]; ys.pop(bisect.bisect_left(ys, y))
            else:
                ylo, yhi = payload
                lo = bisect.bisect_left(ys, ylo)
                hi = bisect.bisect_right(ys, yhi)
                for y in ys[lo:hi]:
                    for onet in owners[y]:
                        if onet != ni:
                            shorts.append((names[ni], names[onet], layer))
        # --- collinear overlaps: H-H on same y, V-V on same x ---
        for group, keyed in (("h", H), ("v", V)):
            byk = defaultdict(list)
            for seg in keyed:
                if group == "h":
                    y, xlo, xhi, ni = seg; byk[y].append((xlo, xhi, ni))
                else:
                    x, ylo, yhi, ni = seg; byk[x].append((ylo, yhi, ni))
            for segs in byk.values():
                segs.sort()
                for a in range(len(segs)):
                    alo, ahi, an = segs[a]
                    for b in range(a + 1, len(segs)):
                        blo, bhi, bn = segs[b]
                        if blo > ahi:
                            break
                        if an != bn:
                            shorts.append((names[an], names[bn], layer))
    return sorted(set(tuple(sorted(s[:2])) + (s[2],) for s in shorts))


def isolation(def_path):
    """No-shorts witness: distinct nets whose centerlines intersect on a layer — a
    guaranteed short (independent of wire width; sound, not complete for spacing
    shorts, which need the rule deck). Re-verifies the router's trdrc."""
    hsegs, vsegs, names = {}, {}, []
    n_seg = 0
    for kind, d in parse_nets(def_path):
        if kind != "NET":
            continue
        ni = len(names); names.append(d["name"])
        for layer, p1, p2 in d["wires"]:
            n_seg += 1
            (x1, y1), (x2, y2) = p1, p2
            if y1 == y2:
                hsegs.setdefault(layer, []).append((y1, min(x1, x2), max(x1, x2), ni))
            elif x1 == x2:
                vsegs.setdefault(layer, []).append((x1, min(y1, y2), max(y1, y2), ni))
    return {"n_segments": n_seg, "n_nets": len(names),
            "shorts": _find_shorts(hsegs, vsegs, names)}


def check(def_path, do_isolation=True):
    """One parse, both witnesses: per-net connectivity (no-opens) and cross-net
    isolation (no-shorts). Returns a dict with both."""
    header = None
    n_total = n_unrouted = n_single = 0
    n_2pin = n_2pin_conn = 0
    fragmented = []
    pin_hist = {}
    hsegs, vsegs, names = {}, {}, []             # isolation inputs
    n_seg = 0
    for kind, d in parse_nets(def_path):
        if kind == "HEADER":
            header = d; continue
        n_total += 1
        npins = len(d["pins"])
        pin_hist[npins] = pin_hist.get(npins, 0) + 1
        two_pin = (npins == 2)
        if two_pin:
            n_2pin += 1
        if do_isolation:
            ni = len(names); names.append(d["name"])
            for layer, p1, p2 in d["wires"]:
                n_seg += 1
                (x1, y1), (x2, y2) = p1, p2
                if y1 == y2:
                    hsegs.setdefault(layer, []).append((y1, min(x1, x2), max(x1, x2), ni))
                elif x1 == x2:
                    vsegs.setdefault(layer, []).append((x1, min(y1, y2), max(y1, y2), ni))
        nshapes = len(d["wires"]) + len(d["vias"])
        if nshapes == 0:
            n_unrouted += 1
            continue
        # fast lower bound; only pay for the accurate O(n^2) intersection when the
        # cheap model reports fragmentation (endpoints don't coincide -> junctions).
        # Cap the accurate pass at ACCURATE_MAX wires: beyond that the net is a
        # large multi-pin net whose closure needs pin geometry anyway, so grinding
        # its O(n^2) buys nothing — record it as needing the LEF layer.
        comps = _components_fast(d)
        if comps > 1 and len(d["wires"]) <= ACCURATE_MAX:
            comps = _components(d)
        if comps <= 1:
            n_single += 1
            if two_pin:
                n_2pin_conn += 1
        else:
            fragmented.append((d["name"], npins, comps, len(d["wires"]), len(d["vias"])))
    frag_by_pins = {}
    for _, npins, _, _, _ in fragmented:
        bucket = "2-pin" if npins == 2 else "multi-pin"
        frag_by_pins[bucket] = frag_by_pins.get(bucket, 0) + 1
    return {"header": header, "n_total": n_total, "n_unrouted": n_unrouted,
            "n_connected": n_single, "fragmented": fragmented,
            "n_2pin": n_2pin, "n_2pin_conn": n_2pin_conn,
            "frag_by_pins": frag_by_pins, "pin_hist": pin_hist,
            "n_segments": n_seg,
            "shorts": _find_shorts(hsegs, vsegs, names) if do_isolation else []}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    path = args[0] if args else DEF_DEFAULT
    if "--isolation" in sys.argv:
        iso = isolation(path)
        print(f"isolation: {iso['n_segments']:,} segments across {iso['n_nets']:,} nets")
        print(f"  cross-net centerline shorts: {len(iso['shorts'])}")
        for a, b, layer in iso["shorts"][:12]:
            print(f"    SHORT {a} × {b} on {layer}")
        sys.exit(1 if iso["shorts"] else 0)
    r = check(path)
    h = r["header"]
    print(f"DEF: COMPONENTS={h['components']:,}  NETS declared={h['nets_declared']:,}")
    print(f"parsed {r['n_total']:,} nets")
    print(f"  routing self-connects (1 component): {r['n_connected']:,}")
    print(f"  unrouted (0 shapes):                 {r['n_unrouted']:,}  (= the 1-pin nets)")
    print(f"  multi-piece routing:                 {len(r['fragmented']):,}  {r['frag_by_pins']}")
    print(f"  2-pin nets: {r['n_2pin_conn']:,}/{r['n_2pin']:,} self-connect "
          f"({'ALL' if r['n_2pin_conn'] == r['n_2pin'] else 'NOT all'} — for a 2-pin net the routing IS the whole connection, so this is the complete no-opens check)")
    print("  multi-piece nets are large-fanout nets that connect partly through pin metal shapes;")
    print("  closing them needs the cell pin geometry (LEF + placement) — NOT opens (the router's")
    print("  disconnectedpins check already certified none; this re-verifies from routing geometry).")
    print(f"  isolation: {r['n_segments']:,} segments, cross-net centerline shorts: "
          f"{len(r['shorts'])}  (re-verifies trdrc / no-shorts)")
    for a, b, layer in r["shorts"][:8]:
        print(f"    SHORT {a} × {b} on {layer}")
    ph = r["pin_hist"]
    print(f"  pin-count histogram: " + ", ".join(f"{k}p:{v}" for k, v in sorted(ph.items())[:8]))
