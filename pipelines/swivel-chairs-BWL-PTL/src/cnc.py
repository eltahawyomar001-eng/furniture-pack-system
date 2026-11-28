#!/usr/bin/env python3
"""CNC files (DXF R2018, mm, net geometry) for both chairs + the steel laser parts.

- 18 mm plywood parts are nested on 2440 x 1220 sheets (bottom-left fill,
  4 rotations, fixed gap), one nest per chair.
- Every contour is a closed LWPOLYLINE with true arcs (fitted within
  geom.FIT_TOL) or a CIRCLE. Layer = operation.
"""
import json, math, os, sys
from shapely.geometry import Polygon, box, Point
from shapely.strtree import STRtree
from shapely.prepared import prep
from shapely import affinity
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import A, B, C, SW
from geom import fit_arcs, ring_coords
from cad import call, ex, run, ROOT, r, pt, bidi

OUT = os.path.join(ROOT, 'cnc')

LAYERS = [
    ('CUT_OUTSIDE_THROUGH', 1, 'قص الحتة من بره الخط لآخر التخانة'),
    ('CUT_INSIDE_THROUGH', 5, 'تفريغ/خرم من جوه الخط نافذ'),
    ('LASER_CUT', 1, 'قص ليزر/بلازما للحديد'),
    ('MARK_NO_CUT', 3, 'علامة بس (مكان لحام/تقويم): ماتتقصش'),
    ('LABELS', 8, 'كتابة: ماتتشغلش'),
    ('SHEET', 9, 'حدود اللوح: ماتتشغلش'),
]


# ------------------------------------------------------------------ parts
def marks():
    """Labels drawn on a part (LABELS layer, not machined), in part coordinates; they move with the part."""
    m = {'BWL-101': [(t, p, 22.0) for t, p in M.A_deck_slot_labels()]}
    fx, fy = M.A_deck_front_mark()
    m['BWL-101'] += [('قدام', (fx, fy - 30.0), 20.0)]
    return m


def parts_A():
    # the bottom ring is cut concentric inside the rim ring's hole (one nesting group)
    P = [('BWL-101', 'أرضية', M.A_deck(), 2),
         ([('BWL-102', 'طوق الحرف', M.A_rim_ring()), ('BWL-104', 'حلقة القاعدة', M.A_bottom_ring())], None, None, 1)]
    for name, ang, q in M.A_rib_types():
        P.append(('BWL-' + name, f'ضلع {ang:.0f}°', M.A_rib(ang), q))
    return P


def parts_B():
    P = [('PTL-101', 'أرضية', M.B_deck(), 2),
         ('PTL-102', 'الحلقة اللي فوق', M.B_top_ring(), 2),
         ('PTL-104', 'حلقة القاعدة', M.B_bottom_ring(), 1)]
    for name, ang, q in M.B_fin_types():
        P.append(('PTL-' + name, 'زعنفة', M.B_fin(ang), q))
    P += [('PTL-105', 'قضيب المفصلة', M.B_side_rail(), 4),
          ('PTL-106', 'قضيب الضهر', M.B_back_rail(), 4),
          ('PTL-107', 'قلب الجناح', M.B_wing_core(), 2),
          ('PTL-108', 'قلب بتلة الضهر', M.B_back_core(), 2)]
    return P


# ------------------------------------------------------------------ nesting
def nest(parts, sheet=C['sheet'], gap=C['gap'], step=5.0):
    """Greedy bottom-left fill. A part entry is (id, label, geom, qty) or
    ([(id, label, geom), ...], None, None, qty) for a group cut together.
    Returns [ [ (id, label, placed_geom), ... ] per sheet ]."""
    W, H = sheet
    inst = []
    for pid, label, g, q in parts:
        group = pid if isinstance(pid, list) else [(pid, label, g)]
        u = unary_union([x[2] for x in group])
        for k in range(q):
            inst.append((group, u))
    inst.sort(key=lambda t: -t[1].area if t[1].area > 50000 else -box(*t[1].bounds).area)
    sheets = []
    for group, u in inst:
        for sh in sheets:
            tf = _fit(u, sh, W, H, gap, step)
            if tf:
                break
        else:
            sh = []
            sheets.append(sh)
            tf = _fit(u, sh, W, H, gap, step)
            assert tf is not None, f'{group[0][0]} does not fit on an empty sheet'
        rot, dx, dy = tf
        for pid, label, g in group:
            sh.append((pid, label, affinity.translate(_orient(g, rot), dx, dy), tf))
    return sheets


def _orient(g, rot):
    """Rotation in degrees; 'mNN' = turned over (mirrored) first. Plywood parts
    may be cut either face up: the slots are through and symmetric."""
    if isinstance(rot, str):
        g = affinity.scale(g, -1, 1, origin=(0, 0))
        rot = int(rot[1:])
    return affinity.rotate(g, rot, origin=(0, 0))


def _fit(g, placed, W, H, gap, step):
    half = gap / 2 + 0.25           # + margin so the fitted arcs never eat into the gap
    others = [p[2].buffer(half, 32) for p in placed]
    tree = STRtree(others) if others else None
    best = None
    for rot in (0, 90, 180, 270, 'm0', 'm90', 'm180', 'm270'):
        gr = _orient(g, rot)
        x0, y0, x1, y1 = gr.bounds
        gr = affinity.translate(gr, -x0, -y0)
        w, h = x1 - x0, y1 - y0
        if w > W - 2 * gap or h > H - 2 * gap:
            continue
        gb = gr.buffer(half, 32)
        found = None
        y = gap
        while y <= H - gap - h + 1e-6 and found is None:
            x = gap
            while x <= W - gap - w + 1e-6:
                if best is not None and (y, x, w) >= best[0]:
                    break
                cand = affinity.translate(gb, x, y)
                ok = True
                if tree is not None:
                    for i in tree.query(cand):
                        if others[i].intersects(cand):
                            ok = False
                            break
                if ok:
                    found = (y, x, w)
                    break
                x += step
            y += step
        if found and (best is None or found < best[0]):
            best = (found, (rot, found[1] - x0, found[0] - y0))   # lowest, then leftmost, then narrowest
    return best[1] if best else None


# ------------------------------------------------------------------ DXF output
def start():
    calls = [call('new_drawing', metric=True), ex('units', insunits=4)]
    for name, color, desc in LAYERS:
        calls.append(ex('layer.new', name=name, color=color))
        calls.append(ex('layer.set', name=name, description=bidi(desc)))
    calls.append(ex('style', name='CNC', font='Arial', height=0, current=True))
    return calls


def on(layer):
    return ex('layer.current', name=layer)


def _as_circle(ring):
    pts = ring[:-1]
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    rr = [math.hypot(p[0] - cx, p[1] - cy) for p in pts]
    R = sum(rr) / len(rr)
    if len(pts) >= 32 and max(abs(v - R) for v in rr) < 0.02 * max(1.0, R / 50):
        return (cx, cy), round(R * 2, 2)
    return None


def geom_calls(g, outside_layer='CUT_OUTSIDE_THROUGH', inside_layer='CUT_INSIDE_THROUGH'):
    out = []
    polys = [g] if isinstance(g, Polygon) else list(g.geoms)
    for p in polys:
        out.append(on(outside_layer))
        ce = _as_circle(list(p.exterior.coords))
        out.append(ex('circle', center=pt(ce[0]), diameter=ce[1]) if ce else _pline(list(p.exterior.coords)))
        if p.interiors:
            out.append(on(inside_layer))
            for h in p.interiors:
                c = _as_circle(list(h.coords))
                if c:
                    out.append(ex('circle', center=pt(c[0]), diameter=c[1]))
                else:
                    out.append(_pline(list(h.coords)))
    return out


def _pline(coords):
    verts = fit_arcs(coords)
    return ex('pline', vertices=[{'p': [r(x), r(y)], 'bulge': round(b, 8)} if abs(b) > 1e-10 else [r(x), r(y)] for x, y, b in verts], closed=True)


def label(at, text, h=18.0, justify='MC', rot=0):
    p = dict(at=pt(at), text=bidi(text), height=h, justify=justify)
    if rot:
        p['rotation'] = rot
    return ex('text', **p)


def sheet_calls(placed, title, sheet=C['sheet']):
    calls = start()
    calls += [on('SHEET'), ex('rectang', p1=[0, 0], p2=[r(sheet[0]), r(sheet[1])])]
    MK = marks()
    for pid, lab, g, tf in placed:
        calls += geom_calls(g)
        rp = g.representative_point()
        calls += [on('LABELS'), label((rp.x, rp.y + 10), pid, 16), label((rp.x, rp.y - 14), lab, 12)]
        for text, (x, y), h in MK.get(pid, []):
            q = affinity.translate(_orient(Point(x, y), tf[0]), tf[1], tf[2])
            calls.append(label((q.x, q.y), text, h))
    calls += [on('LABELS'), label((sheet[0] / 2, -30), title, 22)]
    calls += [label((sheet[0] / 2, -60), 'الترتيب: الخروم الأول، وبعدين الحتت اللي جوه حتت تانية، وفي الآخر الحتت الكبيرة. اكتب الكود على كل حتة قبل ما تشيلها', 16)]
    return calls


def export(name, calls, sub=''):
    out = os.path.join(OUT, sub) if sub else OUT
    os.makedirs(os.path.join(out, 'preview'), exist_ok=True)
    calls = calls + [call('save', path=os.path.join(out, name + '.dxf')),
                     call('save', path=os.path.join(out, 'preview', name + '.png'))]
    return run(name, calls)


# ------------------------------------------------------------------ steel (laser / plasma)
def steel_parts():
    """Flat steel parts of the swivel unit, net geometry, for the laser/plasma shop."""
    t = SW
    P = {}
    # SW-01 base discs (A and B): centre hole, 4 countersunk holes for the lower UCF, 6 glide taps
    for key, D, pcd in (('A', t['base_d_A'], t['glide_pcd_A']), ('B', t['base_d_B'], t['glide_pcd_B'])):
        g = Point(0, 0).buffer(D / 2, 256).difference(Point(0, 0).buffer(t['base_hole_d'] / 2, 64))
        holes = [Point(sx * t['ucf_J'] / 2, sy * t['ucf_J'] / 2).buffer(t['ucf_bolt_d'] / 2, 64) for sx in (-1, 1) for sy in (-1, 1)]
        holes += [Point(pcd / 2 * math.sin(math.radians(60 * i)), pcd / 2 * math.cos(math.radians(60 * i))).buffer(t['glide_tap'] / 2, 64) for i in range(t['glide_n'])]
        for h in holes:
            g = g.difference(h)
        P['SW-01' + key] = g
    P['SW-02'] = box(0, 0, t['side_len'], t['side_h'])
    g = box(-t['top_w'] / 2, -t['top_w'] / 2, t['top_w'] / 2, t['top_w'] / 2).difference(Point(0, 0).buffer(26.0, 64))
    for sx in (-1, 1):
        for sy in (-1, 1):
            g = g.difference(Point(sx * t['ucf_J'] / 2, sy * t['ucf_J'] / 2).buffer(t['ucf_bolt_d'] / 2, 64))
    P['SW-03'] = g
    P['SW-05'] = Point(0, 0).buffer(t['collar_od'] / 2, 64).difference(Point(0, 0).buffer(t['shaft_d'] / 2 + 0.25, 64))
    g = Point(0, 0).buffer(t['spider_d'] / 2, 128).difference(Point(0, 0).buffer(t['shaft_d'] / 2 + 0.25, 64))
    for p in M.tnut_holes():
        g = g.difference(Point(p).buffer(t['spider_hole'] / 2, 64))
    P['SW-06'] = g
    return P


def build_steel():
    P = steel_parts()
    calls = start()
    x = 0.0
    names = {'SW-01A': ('SW-01A قاعدة الكرسي الطاسة', '10 مم، العدد 1'), 'SW-01B': ('SW-01B قاعدة كرسي البتلات', '10 مم، العدد 1'),
             'SW-02': ('SW-02 جنب الحامل', '10 مم، العدد 2'), 'SW-03': ('SW-03 سقف الحامل', '12 مم، العدد 1'),
             'SW-05': ('SW-05 الطوق', '10 مم، العدد 1'), 'SW-06': ('SW-06 العنكبوت', '8 مم، العدد 1')}
    for key in ('SW-01A', 'SW-01B', 'SW-06', 'SW-03', 'SW-02', 'SW-05'):
        g = P[key]
        x0, y0, x1, y1 = g.bounds
        gg = affinity.translate(g, x - x0, -y0)
        calls += geom_calls(gg, 'LASER_CUT', 'LASER_CUT')
        cx = x + (x1 - x0) / 2
        calls += [on('LABELS'), label((cx, y1 - y0 + 40), names[key][0], 16), label((cx, y1 - y0 + 15), names[key][1], 12)]
        if key in ('SW-01A', 'SW-01B'):
            # weld marks: where the two side plates stand (not cut)
            cxp, cyp = x - x0, -y0
            calls.append(on('MARK_NO_CUT'))
            for sx in (-1, 1):
                xa = cxp + sx * SW['side_gap'] / 2
                xb = xa + sx * SW['side_t']
                calls.append(ex('rectang', p1=pt((min(xa, xb), cyp - SW['side_len'] / 2)), p2=pt((max(xa, xb), cyp + SW['side_len'] / 2))))
        x += (x1 - x0) + 60
    calls += [on('LABELS'), label((x / 2, -60), 'حديد S235: قص ليزر أو بلازما CNC. الخروم: Ø16 للمسامير M14، Ø6.8 قلاووظ M8 للرجول، Ø9 للمسامير M8', 16)]
    calls += [label((x / 2, -90), 'المقاسات صافي الحتة. خط أخضر = مكان لحام الجنب بس (ماتقصوش)', 14)]
    return export('SW_steel-parts_laser', calls, 'steel')


def build_steel_order():
    """Every steel part in the real quantity for BOTH chairs (what to hand the laser shop)."""
    P = steel_parts()
    order = [('SW-01A', 1, 10, 'قاعدة الطاسة'), ('SW-01B', 1, 10, 'قاعدة البتلات'), ('SW-06', 2, 8, 'عنكبوت'),
             ('SW-03', 2, 12, 'سقف الحامل'), ('SW-02', 4, 10, 'جنب الحامل'), ('SW-05', 2, 10, 'طوق')]
    calls = start()
    x, y, row_h = 0.0, 0.0, 0.0
    for key, qty, t, name in order:
        g = P[key]
        x0, y0, x1, y1 = g.bounds
        w, h = x1 - x0, y1 - y0
        for i in range(qty):
            if x + w > 2000:
                x, y = 0.0, y - row_h - 90
                row_h = 0.0
            gg = affinity.translate(g, x - x0, y - y0 - h)
            calls += geom_calls(gg, 'LASER_CUT', 'LASER_CUT')
            calls += [on('LABELS'), label((x + w / 2, y + 25), f'{key} {name} ({t} مم)', 14)]
            x += max(w, 200) + 40
            row_h = max(row_h, h)
    calls += [on('LABELS'), label((1000, y - row_h - 100), f'نسخة {M.REVISION}', 16)]
    calls += [on('LABELS'), label((1000, y - row_h - 60), 'طلبية الحديد للكرسيين: 12 حتة. التخانات: 10 مم (القاعدتين + 4 جناب + 2 طوق)، 12 مم (2 سقف)، 8 مم (2 عنكبوت). حديد ST37 / S235', 16)]
    return export('SW_steel_order_2-chairs', calls, 'steel')


def build():
    errs = []
    summary = {}
    for key, parts, title in (('BWL', parts_A(), 'الكرسي الطاسة BWL'), ('PTL', parts_B(), 'كرسي البتلات PTL')):
        sheets = nest(parts)
        summary[key] = []
        for i, sh in enumerate(sheets, 1):
            name = f'{key}_ply18_sheet-{i}-of-{len(sheets)}'
            t = f'{title} | كونتر 18 مم لوح 2440x1220 | لوح {i} من {len(sheets)} | مللي | نسخة {M.REVISION}'
            errs += export(name, sheet_calls(sh, t), key)
            summary[key].append([(pid, round(g.area)) for pid, lab, g, tf in sh])
        # placement record for verify.py and the guide
        with open(os.path.join(ROOT, 'build', f'{key}_nest.json'), 'w') as fh:
            json.dump([[(pid, list(g.bounds)) for pid, lab, g, tf in sh] for sh in sheets], fh)
    errs += build_steel()
    errs += build_steel_order()
    # PTL decks only: recut file for a shop that already cut sheet 1 from revision A
    sh = nest([('PTL-101', 'أرضية', M.B_deck(), 2)])[0]
    errs += export('PTL-101_decks-only_RECUT', sheet_calls(sh, f'كرسي البتلات PTL | الأرضيتين بس (لو اتقصوا من النسخة القديمة) | نسخة {M.REVISION}'), 'PTL')
    print(json.dumps({k: [len(s) for s in v] for k, v in summary.items()}))
    return errs


if __name__ == '__main__':
    sys.exit(1 if build() else 0)
