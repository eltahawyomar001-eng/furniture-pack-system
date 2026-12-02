"""Leak mark built into the nesting (edge plan, edge 5).

Every recipient of the CNC files gets the same parts, cut the same way. Each part sits a few mm away from its
master position, in a pattern drawn at random for that recipient and recorded in the private registry
(trade_packs/registry.json). The 15 mm part gap and the 15 mm sheet edge still hold, so verify.py's rules
are kept. A part's label and its bend arrow move with it.

The mark lives in the part positions, not in metadata or labels. It therefore survives re-saving, stripped
label layers, renamed layers and conversion to G-code. It is lost only if the sheet is re-nested, which means
redoing the CAM work. It traces leaked files, never a copy redrawn from a finished piece. If two recipients
pool their files, the result points at both of them.

This file does not import model.py: the gap and edge are restated here, and verify_trade_packs.py checks
them on every marked file.
"""
import random
import ezdxf
from ezdxf import path as zpath
from shapely.affinity import translate
from shapely.geometry import Point, Polygon

GAP = 15.0                      # = model.P['gap'], the part gap and the sheet edge in the master nest
EDGE = 15.0
SHEET = (2440.0, 1220.0)
STEP = 4.0
SYMBOLS = [(0, 0), (STEP, 0), (-STEP, 0), (0, STEP), (0, -STEP),
           (STEP, STEP), (-STEP, STEP), (STEP, -STEP), (-STEP, -STEP)]
CUT = ('CUT_OUTSIDE_THROUGH', 'CUT_INSIDE_THROUGH')


def _poly(e):
    if e.dxftype() == 'CIRCLE':
        return Point(e.dxf.center[0], e.dxf.center[1]).buffer(e.dxf.radius, 64)
    return Polygon([(v.x, v.y) for v in zpath.make_path(e).flattening(0.05)]).buffer(0)


def _anchor(e):
    t = e.dxftype()
    if t in ('TEXT', 'MTEXT'):
        return Point(e.dxf.insert[0], e.dxf.insert[1])
    if t == 'LINE':
        return Point(e.dxf.start[0], e.dxf.start[1])
    if t == 'CIRCLE':
        return Point(e.dxf.center[0], e.dxf.center[1])
    if t in ('LWPOLYLINE', 'POLYLINE'):
        # ODN fix: a pocket that runs out to its part's edge has every vertex ON the part's boundary, so the first
        # vertex is not inside the part and the pocket was left behind when the part moved. An interior point is.
        try:
            return _poly(e).representative_point()
        except Exception:
            pass
    try:
        v = next(iter(zpath.make_path(e).flattening(1.0)))
        return Point(v.x, v.y)
    except Exception:
        return None


def parts(doc, cut_layers=None):
    """The outer contours in a fixed order (by master position), each with every entity that belongs to it.
    cut_layers=None means any layer that is not obviously a label/sheet/mark layer (for leaked files)."""
    msp = doc.modelspace()
    def is_cut(e):
        lay = e.dxf.layer.upper()
        if cut_layers is not None:
            return lay in cut_layers
        return not any(w in lay for w in ('LABEL', 'SHEET', 'MARK', 'TEXT', 'NOTE'))
    cut = [e for e in msp if e.dxftype() in ('LWPOLYLINE', 'POLYLINE', 'CIRCLE') and is_cut(e)]
    P = [_poly(e) for e in cut]
    # a sheet outline drawn on a cut layer is not a part
    keep = [i for i, p in enumerate(P) if not (abs(p.bounds[2] - p.bounds[0] - SHEET[0]) < 2 and abs(p.bounds[3] - p.bounds[1] - SHEET[1]) < 2)]
    outer = [i for i in keep if not any(j != i and P[j].area > P[i].area and P[j].contains(P[i].representative_point()) for j in keep)]
    groups = []
    for i in outer:
        groups.append(dict(poly=P[i], ents=[cut[i]] + [cut[j] for j in keep if j != i and P[j].area < P[i].area
                                                         and P[i].contains(P[j].representative_point())]))
    owned = {id(e) for g in groups for e in g['ents']}
    for e in msp:
        if id(e) in owned or e.dxftype() in ('LWPOLYLINE', 'POLYLINE', 'CIRCLE') and is_cut(e):
            continue
        if e.dxftype() in ('LWPOLYLINE', 'POLYLINE'):
            try:                                   # the sheet's own outline belongs to no part (ODN fix: with interior
                b = _poly(e).bounds                # anchors its centre point was claimed by whichever part covered it)
                if abs(b[2] - b[0] - SHEET[0]) < 2 and abs(b[3] - b[1] - SHEET[1]) < 2:
                    continue
            except Exception:
                pass
        a = _anchor(e)
        if a is None:
            continue
        for g in groups:
            if g['poly'].contains(a):
                g['ents'].append(e); break
    groups.sort(key=lambda g: (round(g['poly'].centroid.x, 1), round(g['poly'].centroid.y, 1)))
    return groups


def _fits(q, others):
    x0, y0, x1, y1 = q.bounds
    if x0 < EDGE - 1e-6 or y0 < EDGE - 1e-6 or x1 > SHEET[0] - EDGE + 1e-6 or y1 > SHEET[1] - EDGE + 1e-6:
        return False
    return all(q.distance(o) >= GAP - 1e-6 for o in others if o.distance(q) < GAP + 10)


def embed(master_path, out_path, seed):
    """Write a marked copy. Returns the symbol used for every part (in master order) and how many options each had."""
    rng = random.Random(seed)
    doc = ezdxf.readfile(master_path)
    G = parts(doc, CUT)
    placed = [g['poly'] for g in G]
    used, options = [], []
    for k, g in enumerate(G):
        others = placed[:k] + placed[k + 1:]
        feas = [s for s, (dx, dy) in enumerate(SYMBOLS) if _fits(translate(g['poly'], dx, dy), others)]
        s = feas[rng.randrange(len(feas))] if feas else 0
        dx, dy = SYMBOLS[s]
        if s:
            for e in g['ents']:
                e.translate(dx, dy, 0)
            placed[k] = translate(g['poly'], dx, dy)
        used.append(s); options.append(len(feas))
    doc.saveas(out_path)
    return used, options


def observe(master_path, leaked_path):
    """For every master part, which symbol the leaked file shows (None when the part can't be found)."""
    M = parts(ezdxf.readfile(master_path), CUT)
    L = parts(ezdxf.readfile(leaked_path), None)
    seen = []
    for g in M:
        c = g['poly'].centroid; a = g['poly'].area
        cand = [h for h in L if abs(h['poly'].area - a) < max(2.0, 1e-4 * a)]
        if not cand:
            seen.append(None); continue
        h = min(cand, key=lambda h: h['poly'].centroid.distance(c))
        off = (h['poly'].centroid.x - c.x, h['poly'].centroid.y - c.y)
        d = [((off[0] - sx) ** 2 + (off[1] - sy) ** 2) ** .5 for sx, sy in SYMBOLS]
        best = min(range(len(SYMBOLS)), key=lambda i: d[i])
        seen.append(best if d[best] < STEP / 2 else None)
    return seen


def score(seen, used, options):
    """Share of informative parts (more than one option) whose symbol matches."""
    pairs = [(a, b) for a, b, n in zip(seen, used, options) if a is not None and n > 1]
    return (sum(a == b for a, b in pairs) / len(pairs)) if pairs else 0.0, len(pairs)
