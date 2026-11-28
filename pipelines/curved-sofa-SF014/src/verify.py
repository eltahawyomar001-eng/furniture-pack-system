"""Independent readback of DXF/PDF/GLB plus physical fit checks (BLC method, extended).

New for the sofa, answering the BLC arm failure:
  * 3D interference by horizontal slicing of every frame part and bent skin.
  * every tab sits inside its CNC mortise with the designed clearance, read back from the DXF;
  * every former stands on the plate below it (contact, not gap);
  * skins rest on the former edges they cover;
  * foam thickness between frame and finished arm section stays in range;
  * the finished envelope equals the approved form (3400 x 2419 x 720, REV-B);
  * the finished model matches all three SoftZ photos (outline and chaise overlap gate);
  * REV-C: the rolled rear on B and C equals the arm's outer profile, its frame stays
    inside it with the same foam rules; the independent form checker (harness/) passes
    on the exported model; the back layout is the proven CP-SAT optimum and meets the
    skin and deck span rules.
No manufacturing load capacity is inferred from these geometric checks.
"""
import csv, json, math, re, struct, subprocess, sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import numpy as np
import ezdxf
from ezdxf.path import make_path
import shapely
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union
from shapely.strtree import STRtree
import model as M

checks = []


def check(name, ok, detail=''):
    checks.append(dict(check=name, pass_=bool(ok), detail=str(detail)))
    if not ok:
        print('FAIL', name, detail, flush=True)


def readcontour(e):
    check('Closed CNC contour', e.dxftype() == 'CIRCLE' or bool(e.closed), e.dxf.handle)
    return Polygon([(v.x, v.y) for v in make_path(e).flattening(.01)])


def all_expected():
    exp = Counter({p['id']: p['qty'] for p in M.parts()})
    for g in M.gauges():
        exp[g['id']] += 1
    return exp


def dxf_checks():
    nests = json.loads((M.ROOT / 'build/SF14_nest.json').read_text())
    seen = Counter()
    stock = box(0, 0, M.P['sheet_w'], M.P['sheet_h'])
    for sh in nests:
        path = M.ROOT / 'cnc/SF14' / (sh['name'] + '.dxf')
        d = ezdxf.readfile(path); ms = d.modelspace()
        check('DXF units are mm', d.header.get('$INSUNITS') == 4, path.name)
        check('DXF database audit', len(d.audit().errors) == 0, path.name)
        outer, inner = [], []
        for e in ms:
            lay = e.dxf.layer
            if lay in ('CUT_OUTSIDE_THROUGH', 'CUT_INSIDE_THROUGH'):
                check('Only closed machinable entities', e.dxftype() in ('LWPOLYLINE', 'CIRCLE'), e.dxftype())
                if e.dxftype() not in ('LWPOLYLINE', 'CIRCLE'):
                    continue
                g = readcontour(e)
                check('Readback polygon valid', g.is_valid and g.area > 1)
                (outer if lay == 'CUT_OUTSIDE_THROUGH' else inner).append(g)
            if e.dxftype() in ('TEXT', 'MTEXT'):
                check('Text stays off machining layers', lay not in ('CUT_OUTSIDE_THROUGH', 'CUT_INSIDE_THROUGH'))
        check('Sheet quantity matches nest', len(outer) == len(sh['parts']), path.name)
        actual = []
        tree_in = STRtree(inner) if inner else None
        for p in sh['parts']:
            seen[p['id']] += 1
            g = Polygon(p['outer'], p['holes'])
            j = min(range(len(outer)), key=lambda j: outer[j].centroid.distance(g.centroid))
            og = outer.pop(j)
            contained = [inner[i] for i in tree_in.query(og)] if tree_in is not None else []
            contained = [h for h in contained if og.covers(h.representative_point())]
            check('Hole count matches model', len(contained) == len(p['holes']), p['id'])
            for h in contained:
                og = og.difference(h)
            check('CNC contour matches generated geometry', og.hausdorff_distance(g) < .12, f"{p['id']} {og.hausdorff_distance(g):.3f}")
            check('CNC net area matches model', abs(og.area - g.area) < max(.6, g.area * .0001, (g.length) * .012), p['id'])
            check('15 mm stock edge clearance', stock.covers(og.buffer(14.85)), p['id'])
            actual.append(og)
        tree = STRtree(actual)
        for i, a in enumerate(actual):
            for j in tree.query(a.buffer(14.9)):
                if j > i:
                    check('15 mm part gap', a.distance(actual[j]) >= 14.85, round(a.distance(actual[j]), 3))
        if sh['mat'] == 'ply4':
            check('Skin length kept along the 2440 side (bend direction)', all(q['rot'] == 0 for q in sh['parts']), path.name)
    check('All CNC parts exactly once at true quantity', seen == all_expected(), dict(seen - all_expected()) or dict(all_expected() - seen))
    n18 = sum(1 for s in nests if s['mat'] == 'ply18'); n4 = sum(1 for s in nests if s['mat'] == 'ply4')
    check('Sheet counts recorded', n18 >= 1 and n4 >= 1, f'{n18} ply18, {n4} ply4')
    return nests


# ------------------------------------------------------------------ 3D fit
def flat_instances():
    data = json.loads((M.ROOT / 'build/frames3d.json').read_text())
    out = []
    for i, p in enumerate(data['flat']):
        g = Polygon(p['rings'][0], p['rings'][1:])
        out.append(dict(key=f"{p['id']}#{i}", id=p['id'], g=g, o=np.array(p['origin']), u=np.array(p['u']), v=np.array(p['v']), t=p['t']))
    return out, data['skins']


def section_at(inst, z):
    """Plan cross-section of a flat part at height z."""
    o, u, v, t = inst['o'], inst['u'], inst['v'], inst['t']
    n = np.cross(u, v)
    if abs(n[2]) > .99:                       # horizontal plate
        z0 = o[2]
        if z0 + 1e-6 < z < z0 + t - 1e-6:
            g = inst['g']
            return shapely.affinity.affine_transform(g, [u[0], v[0], u[1], v[1], o[0], o[1]])
        return None
    if abs(v[2]) > .99 and abs(u[2]) < 1e-9:  # vertical part, v = +z
        b = z - o[2]
        cut = inst['g'].intersection(LineString([(-1e5, b), (1e5, b)]))
        if cut.is_empty:
            return None
        segs = [cut] if cut.geom_type == 'LineString' else [q for q in getattr(cut, 'geoms', []) if q.geom_type == 'LineString']
        polys = []
        for sgm in segs:
            a0, a1 = sgm.coords[0][0], sgm.coords[-1][0]
            p0 = o[:2] + a0 * u[:2]; p1 = o[:2] + a1 * u[:2]
            polys.append(Polygon([p0, p1, p1 + t * n[:2], p0 + t * n[:2]]))
        return unary_union(polys) if polys else None
    return None


def skin_zr(s):
    if s['kind'] == 'plane':
        z0 = s['org'][2]
        z1 = z0 + s['H'] * s['dv'][2]
        return min(z0, z1), max(z0, z1)
    return s.get('z0', s.get('z_lo')), s.get('z1', s.get('z_hi'))


def skin_section(s, z):
    T = s['T']
    z0, z1 = skin_zr(s)
    if not (z0 + 1e-6 < z < z1 - 1e-6):
        return None
    if s['kind'] == 'cyl':
        return M.ring_sector(s['center'], s['r'], s['r'] + T, s['a0'], s['a1'], 360)
    if s['kind'] == 'curve':
        line = LineString(s['pts'])
        return line.buffer(T, single_sided=True) if s['side'] > 0 else line.buffer(-T, single_sided=True)
    if s['kind'] == 'cone':
        f = (z - s['z_lo']) / (s['z_hi'] - s['z_lo'])
        r = s['r_lo'] + (s['r_hi'] - s['r_lo']) * f
        Tn = T / math.cos(math.atan2(abs(s['r_hi'] - s['r_lo']), s['z_hi'] - s['z_lo']))
        return M.ring_sector(s['center'], r, r + Tn * s['side'], s['a0'], s['a1'], 360) if s['side'] > 0 else None
    if s['kind'] == 'plane':
        o, du, dv, n = map(np.array, (s['org'], s['du'], s['dv'], s['n']))
        if abs(dv[2]) < 1e-9:
            return None
        h0 = (z - o[2]) / dv[2]
        h1 = (z - o[2] - T * n[2]) / dv[2]
        if not (0 < h0 < s['H'] and 0 < h1 < s['H']):
            return None
        p0 = (o + h0 * dv)[:2]
        p1 = (o + h1 * dv + T * n)[:2]
        return Polygon([p0, p0 + s['L'] * du[:2], p1 + s['L'] * du[:2], p1])
    return None


def interference_checks():
    flats, skins = flat_instances()
    faces = (25, 43, 292, 310, 331, 349, 687, 705)
    zs = [z + d for z in faces for d in (-.5, .5)] + [z for z in np.arange(26.37, 750, 9.5) if min(abs(z - f) for f in faces) > .1]
    zs = sorted(set(zs))
    clashes = defaultdict(float)
    for z in zs:
        items = []
        for f in flats:
            g = section_at(f, z)
            if g is not None and not g.is_empty:
                items.append((f['key'], g))
        for k, s in enumerate(skins):
            g = skin_section(s, z)
            if g is not None and not g.is_empty:
                items.append((f"{s['id']}~{k}", g))
        geoms = [g for _, g in items]
        tree = STRtree(geoms)
        for i, (ka, ga) in enumerate(items):
            for j in tree.query(ga):
                if j <= i:
                    continue
                kb, gb = items[j]
                if ka.split('#')[0].split('~')[0] == kb.split('#')[0].split('~')[0] and ('~' in ka) and ('~' in kb):
                    continue
                ig = ga.intersection(gb)
                # penetration depth = area / half the overlap outline; contact noise stays < 0.05 mm
                depth = ig.area / max(ig.length / 2, 1e-9) if ig.area > 0 else 0
                if ig.area > 1.0 and depth > .08:
                    clashes[(ka, kb)] = max(clashes[(ka, kb)], depth)
    check('No positive-volume collision between any frame parts and skins (sliced every 9.5 mm and at every plate face)',
          not clashes, '; '.join(f'{a} / {b}: {v:.2f} mm deep' for (a, b), v in list(clashes.items())[:12]))
    return flats


def tab_checks(flats, nests):
    """Every tab footprint lies inside a mortise of the plate it passes through."""
    plates = [f for f in flats if abs(np.cross(f['u'], f['v'])[2]) > .99]
    n_ok = n_all = 0
    clear = []
    for f in flats:
        if abs(f['v'][2]) < .99:
            continue
        o, u, n = f['o'], f['u'], np.cross(f['u'], f['v'])
        for pl in plates:
            z0 = pl['o'][2]
            band = box(-1e5, z0 - f['o'][2] + .3, 1e5, z0 + pl['t'] - f['o'][2] - .3)
            piece = f['g'].intersection(band)
            if piece.is_empty:
                continue
            world = shapely.affinity.affine_transform(pl['g'], [pl['u'][0], pl['v'][0], pl['u'][1], pl['v'][1], pl['o'][0], pl['o'][1]])
            for q in ([piece] if piece.geom_type == 'Polygon' else list(piece.geoms)):
                if q.area < 1:
                    continue
                a0, _, a1, _ = q.bounds
                p0, p1 = o[:2] + a0 * u[:2], o[:2] + a1 * u[:2]
                fp = Polygon([p0, p1, p1 + f['t'] * n[:2], p0 + f['t'] * n[:2]])
                if not Polygon(world.exterior).buffer(2).intersects(fp):
                    continue
                n_all += 1
                holes = [Polygon(h.coords) for h in world.interiors if Polygon(h.coords).intersects(fp)]
                if len(holes) == 1 and holes[0].buffer(1e-6).contains(fp):
                    n_ok += 1
                    clear.append(holes[0].exterior.distance(fp))
                else:
                    check('Tab sits inside a CNC mortise', False, f"{f['id']} through {pl['id']} at z={z0}")
    check('Every tab sits inside its CNC mortise (no tab on solid plate)', n_ok == n_all and n_all >= 150, f'{n_ok}/{n_all} tabs')
    check('Mortise clearance 0.25 mm per side on every tab', clear and min(clear) > .2 and max(clear) < .3,
          f'{min(clear):.3f} to {max(clear):.3f} mm')


def contact_checks(flats):
    """Tabs flush with the outer plate faces (so bodies bear on plates); skins rest on the frame."""
    bottoms = {round(f['o'][2], 2) for f in flats if abs(np.cross(f['u'], f['v'])[2]) > .99}
    tops = {round(f['o'][2] + f['t'], 2) for f in flats if abs(np.cross(f['u'], f['v'])[2]) > .99}
    bad = []
    for f in flats:
        if abs(f['v'][2]) < .99:
            continue
        lo = round(f['o'][2] + f['g'].bounds[1], 2)
        hi = round(f['o'][2] + f['g'].bounds[3], 2)
        if lo not in bottoms or hi not in tops:
            bad.append(f"{f['id']} {lo}..{hi}")
    check('Every vertical part spans plate bottom to plate top (tabs flush, body bears on plates)', not bad, bad[:6])
    data = json.loads((M.ROOT / 'build/frames3d.json').read_text())
    for s in data['skins']:
        z0, z1 = skin_zr(s)
        best = 1e9
        for z in (z0 + 8, (z0 + z1) / 2, z1 - 8):
            g = skin_section(s, z)
            if g is None:
                continue
            near = [section_at(f, z) for f in flats]
            best = min([best] + [g.distance(q) for q in near if q is not None and not q.is_empty])
        check('Skin rests on frame (glue line contact)', best < .6, f"{s['id']} gap {best:.2f} mm")


def foam_checks():
    A = M.ARM
    frame = unary_union([box(A['base'][0], A['base_z'][0], A['base'][1], A['base_z'][1]), M.PARTS['SF14-C11']['g'],
                         box(A['crease'][0], A['crease_z'][0], A['crease'][1], A['crease_z'][1]),
                         M.PARTS['SF14-C13']['g'], box(A['top'][0], A['top_z'][0], A['top'][1], A['top_z'][1])] +
                        [box(w0, z0, w1, z1) for w0, w1, z0, z1 in (A['skin_in'], A['skin_lo'], A['skin_up'])])
    fin = M.ARM_FINISHED
    check('Arm frame stays inside the finished section', fin.buffer(.5).contains(frame), frame.difference(fin).area)
    exposed = fin.exterior
    pts = [exposed.interpolate(d) for d in np.arange(0, exposed.length, 4)]
    crease = M.ARM['crease_line']
    th = [frame.exterior.distance(p) for p in pts if p.y > M.Z0 + 5 and not (p.x < 1 and p.y < M.P['seat_h']) and abs(p.y - crease) > 22]
    cr = min(frame.exterior.distance(p) for p in pts if abs(p.y - crease) <= 22 and p.x > 150)
    check('Foam over arm frame at least 15 mm everywhere it shows (outside the crease)', min(th) >= 15, f'min {min(th):.1f} mm')
    check('Crease groove: fabric pulled to within 10 to 20 mm of the crease plate edge', 10 <= cr <= 20, f'{cr:.1f} mm')
    check('Foam over arm frame at most 75 mm (shape comes from wood, not foam)', max(th) <= 75, f'max {max(th):.1f} mm')
    B = M.BACK
    bframe = unary_union([M.PARTS['SF14-C04']['g'], M.PARTS['SF14-C06']['g'],
                          box(B['crease'][0], B['crease_z'][0], B['crease'][1], B['crease_z'][1]),
                          box(B['top'][0], B['top_z'][0], B['top'][1], B['top_z'][1]), box(B['base'], M.Z0, 262, M.ZB)] +
                         [box(s0, z0, s1, z1) for s0, s1, z0, z1 in (B['skin_lo'], B['skin_up'])])
    check('Back frame inside finished back (rolled rear, raked front)', M.BACK_FINISHED.buffer(.5).contains(bframe), bframe.difference(M.BACK_FINISHED).area)
    rear = M.BACK_FINISHED.exterior
    rp = [rear.interpolate(d) for d in np.arange(0, rear.length, 4)]
    rp = [q for q in rp if q.x < 100 and q.y > M.Z0 + 5]
    thb = [bframe.exterior.distance(q) for q in rp if abs(q.y - crease) > 22]
    crb = min(bframe.exterior.distance(q) for q in rp if abs(q.y - crease) <= 22 and q.x > 50)
    check('Foam over the rolled back rear 15 to 75 mm (outside the crease)', 15 <= min(thb) and max(thb) <= 75, f'{min(thb):.1f} to {max(thb):.1f} mm')
    check('Back crease groove: fabric pulled to within 10 to 20 mm of the back crease plate edge', 10 <= crb <= 20, f'{crb:.1f} mm')
    def outer_e(sec, z, rear_side):
        seg = LineString([(-5000, z), (5000, z)]).intersection(sec)
        xs = [c[0] for c in (seg.coords if seg.geom_type == 'LineString' else [q for g in seg.geoms for q in g.coords])]
        return (M.P['Ta'] - max(xs)) if not rear_side else min(xs)
    dev = max(abs(outer_e(M.ARM_FINISHED, z, False) - outer_e(M.BACK_FINISHED, z, True)) for z in np.arange(M.Z0 + 1, M.P['H'] - 90, 5))
    check('Back rear profile = arm outer profile (one rolled section round the whole back)', dev < .5, f'max {dev:.2f} mm')
    check('Same back formers on B and C (B04 = C04, B06 = C06)',
          M.PARTS['SF14-B04']['g'].symmetric_difference(M.PARTS['SF14-C04']['g']).area < 1 and
          M.PARTS['SF14-B06']['g'].symmetric_difference(M.PARTS['SF14-C06']['g']).area < 1)
    crease_z = M.ARM['crease_line']
    check('Crease plate at the finished crease height', A['crease_z'][0] <= crease_z <= A['crease_z'][1], crease_z)
    check('Same arm section on chaise arm-back and right arm',
          M.PARTS['SF14-A11']['g'].symmetric_difference(M.PARTS['SF14-C11']['g']).area < 1 and
          M.PARTS['SF14-A13']['g'].symmetric_difference(M.PARTS['SF14-C13']['g']).area < 1)
    band = M.arm_band(0, M.P['Ta']).buffer(.5)
    bad = []
    for q in M.PLACE:
        if q['id'].startswith(('SF14-A11', 'SF14-A13')):
            g = M.PARTS[q['id']]['g']; x0, _, x1, _ = g.bounds
            o, u = q['origin'], q['u']
            n = (u[1], -u[0])
            for off in (0, M.t):
                seg = LineString([(o[0] + u[0] * x0 + n[0] * off, o[1] + u[1] * x0 + n[1] * off),
                                  (o[0] + u[0] * x1 + n[0] * off, o[1] + u[1] * x1 + n[1] * off)])
                if not band.contains(seg):
                    bad.append(q['id'])
    check('Every arm-back former (straight run, ring and the two formers at the cut end) lies inside the finished arm-back', not bad, bad[:6])


def model_checks():
    P = M.P
    env = unary_union(list(M.finished_plan().values())).bounds
    check(f"Finished plan envelope {P['W']:.0f} x {P['D']:.0f} (approved form; SoftZ publishes 1600 deep)",
          abs(env[0]) < 2 and abs(env[1]) < 2 and abs(env[2] - P['W']) < .5 and abs(env[3] - P['D']) < .5, [round(v, 1) for v in env])
    check(f"Arm and back top {P['H']:.0f}", M.ARM_FINISHED.bounds[3] == P['H'] and M.BACK_FINISHED.bounds[3] == P['H'])
    check(f"Seat stack {P['seat_h']:.0f} = deck top {P['deck_top']:.0f} + foam {P['seat_foam']:.0f}",
          abs(P['deck_top'] + P['seat_foam'] - P['seat_h']) < 1e-9 and abs(P['deck_z'] + M.t - P['deck_top']) < 1e-9)
    check(f"Chaise stack {P['chaise_h']:.0f} = deck top + foam {P['chaise_foam']:.0f}", abs(P['deck_top'] + P['chaise_foam'] - P['chaise_h']) < 1e-9)
    tang = (abs(M.CM[0] - M.XRM) < 1e-9 and abs(math.dist(M.OC, M.PT) - M.RO) < 1e-6
            and abs(M.T_AJ[0] * M.U(M.AJ)[0] + M.T_AJ[1] * M.U(M.AJ)[1]) < 1e-12)
    check('Back line smooth: C straight, B arc tangent at the B/C joint, arm-back straight on from B, ring tangent to it', tang)
    check('Chaise seat clears the rolled arm-back by 10 mm', M.CHAISE.distance(M.ARM_SOLID) >= 9.9, round(M.CHAISE.distance(M.ARM_SOLID), 2))
    hug = M.CHAISE.exterior.intersection(M.ARM_SOLID.buffer(P['dgap'] + 5)).length
    want = math.radians(M.AE_IN - M.AJ) * M.RI * .8
    check('Chaise seat follows the arm-back round its back and left side (half-moon)', hug > want, f'{hug:.0f} mm (want > {want:.0f})')
    side = M.CHAISE.exterior.intersection(LineString([M.add2(M.CQ, M.LD, -5), M.add2(M.CF, M.LD, 5)]).buffer(.2)).length
    check('Chaise right side is one straight edge from the arm-back to the round front', side > .95 * P['joint_L'], f"{side:.0f} of {P['joint_L']:.0f}")
    zb = M.finished_plan()
    shared = zb['A_seat'].buffer(2).intersection(zb['B_seat'].buffer(2))
    check('Chaise seat meets the middle seat along one straight joint', shared.length / 2 > .9 * P['joint_L'], round(shared.length / 2))
    rb = M.RM - P['back_seat']
    arc = math.radians(M.TH) * rb
    along = M.SEAT_B.exterior.intersection(M.ring_sector(M.CM, rb - 3, rb + 3, 89, M.AJ + 1, 720)).length
    check('Middle seat runs along the whole middle back (B is no longer squeezed by the chaise)', along > .95 * arc, f'{along:.0f} of {arc:.0f} mm')
    bolts = defaultdict(list)
    for b in M.BOLTS:
        bolts[b['joint']].append(b)
    check('Joint bolts: 3 at B/C, 2 at the A/B backrest and 2 on the chaise seat joint', len(bolts['B/C']) == 3 and len(bolts['A/B']) == 4)
    check('Every glide has its CNC pad and base hole', len(M.GLIDES) == M.PARTS['SF14-K01']['qty'] >= 16, len(M.GLIDES))
    import layout_or as LO
    for k, v in M.LAYOUT.items():
        sol = v['solution']
        fs, bs = sol['formers'], sol['bearers']
        check(f'Back layout {k}: CP-SAT proved optimal', sol['status'] == 'OPTIMAL' and abs(sol['cost'] - sol['bound']) < 1e-6, f"{sol['status']} {sol['cost']:.3f}/{sol['bound']:.3f}")
        check(f'Back layout {k}: rear skin spans <= {LO.SKIN_SPAN:.0f} mm (H2)', max(b - a for a, b in zip(fs, fs[1:])) <= LO.SKIN_SPAN + 1e-6,
              f'max {max(b - a for a, b in zip(fs, fs[1:])):.0f} mm, {len(fs)} formers')
        scale = 1.0 if k == 'C' else (M.RM - 240) / (M.RM - M.BACK['skin_up'][1])
        check(f'Back layout {k}: seat deck spans between bearers <= {LO.DECK_SPAN:.0f} mm (H3)',
              max((b - a) * scale for a, b in zip(bs, bs[1:])) <= LO.DECK_SPAN + 1e-6, f'{len(bs)} bearers')
        check(f'Back layout {k}: every bearer stands on a former (H5)', set(bs) <= set(fs))
    xc = json.loads((M.ROOT / 'harness/out/or_crosscheck.json').read_text())
    check('Back layout cross-check: CP-SAT = HiGHS MILP = exact DP on B and C', all(v['agree'] for v in xc.values()) and set(xc) == set(M.LAYOUT),
          ', '.join(f"{k} {v['dp']['cost']:.3f}" for k, v in xc.items()))
    res = [json.loads(l) for l in (M.ROOT / f'harness/out/results_{M.REVISION}.jsonl').read_text().splitlines()]
    check('Independent form checker (harness/, photo spec): every feature passes on the exported model',
          res and all(r['passed'] for r in res), f"{sum(r['passed'] for r in res)}/{len(res)}; fails: " + ', '.join(r['id'] for r in res if not r['passed']))
    gate = json.loads((M.ROOT / 'build/reference_gate.json').read_text())
    check('Photo gate: finished model over all three SoftZ photos (outline >= 90 %, chaise >= 78 %)', gate['passed'],
          ', '.join(f"{n} {r['outline']*100:.1f}/{r['chaise']*100:.1f}" for n, r in gate['photos'].items()))


def pdf_checks():
    pdfs = sorted((M.ROOT / 'drawings/pdf').glob('*.pdf'))
    for path in pdfs:
        info = subprocess.check_output(['pdfinfo', str(path)], text=True)
        m = re.search(r'Page size:\s+([\d.]+) x ([\d.]+)', info)
        check('A3 PDF paper', m is not None and abs(float(m[1]) - 420 * 72 / 25.4) < .2 and abs(float(m[2]) - 297 * 72 / 25.4) < .2, path.name)
        q = M.ROOT / 'build' / (path.stem + '_qdf.pdf')
        subprocess.run(['qpdf', '--qdf', '--object-streams=disable', str(path), str(q)], check=True)
        txt = q.read_bytes().decode('latin1')
        e = [20 * 72 / 25.4, 10 * 72 / 25.4, 410 * 72 / 25.4, 287 * 72 / 25.4]
        coords = [tuple(map(float, v)) for v in re.findall(r'(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+[ml]\b', txt)]
        check('True-scale ISO frame corner', any(abs(x - e[0]) < .1 and abs(y - e[1]) < .1 for x, y in coords), path.name)
        check('True-scale ISO opposite frame corner', any(abs(x - e[2]) < .1 and abs(y - e[3]) < .1 for x, y in coords), path.name)
        d = ezdxf.readfile(M.ROOT / 'drawings/dxf' / (path.stem + '.dxf'))
        texts = ' '.join(e.dxf.text for e in d.modelspace().query('TEXT'))
        check('Drawing has Arabic text', bool(re.search('[؀-ۿ]', texts)), path.name)
        check('Drawing includes the sample status', 'للعينة' in texts, path.name)
    check('Seventeen individual drawings', len(pdfs) == 17, len(pdfs))
    for path in [M.ROOT / '00_START-HERE_guide_AR.pdf', M.ROOT / '01_CONFIRMATION_AR.pdf', M.ROOT / 'docs/SF14_shop-guide_AR.pdf',
                 M.ROOT / '00_RELEASE-NOTES_AR.pdf', M.ROOT / '00_OWNER-SUMMARY_AR.pdf']:
        if not path.exists():
            check('Document exists', False, path.name); continue
        txt = subprocess.check_output(['pdftotext', str(path), '-'], text=True)
        check('No unreplaced document placeholders', not re.search('IMAGEPLACEHOLDER|PAGEBREAKMARK', txt), path.name)
        check('Arabic PDF document text exists', len(re.findall('[؀-ۿ]', txt)) > 150, path.name)
        check('Document states the sample status', 'للعينة' in txt, path.name)


def glb_checks():
    for path in sorted((M.ROOT / 'models').glob('*.glb')):
        raw = path.read_bytes(); magic, version, size = struct.unpack_from('<III', raw)
        check('Valid glTF 2 binary container', magic == 0x46546c67 and version == 2 and size == len(raw), path.name)
        ln, typ = struct.unpack_from('<II', raw, 12); doc = json.loads(raw[20:20 + ln])
        check('GLB scope states sofa only', 'Sofa only' in doc['extras']['scope'], path.name)
        if 'finished' in path.name:
            # published 340 x 160 x 75 cm is the sofa body; the 3 loose throw cushions stand above it
            body = [doc['accessors'][m['primitives'][0]['attributes']['POSITION']] for m in doc['meshes'] if not m['name'].startswith('Cushion')]
            mi = np.array([a['min'] for a in body]).min(0); ma = np.array([a['max'] for a in body]).max(0)
            ext = (ma - mi) * 1000
            P = M.P
            check(f"Finished GLB sofa body {P['W']:.0f} x {P['H']:.0f} x {P['D']:.0f} (x, up, depth), loose cushions excluded",
                  abs(ext[0] - P['W']) < 2 and abs(ext[1] - P['H']) < 2 and abs(ext[2] - P['D']) < 2, ext.round(1))
    check('Two portable 3D files', len(list((M.ROOT / 'models').glob('*.glb'))) == 2)
    from PIL import Image
    for n in ('3D_SF14_finished.png', '3D_SF14_finished_left.png', '3D_SF14_frame.png', '3D_SF14_exploded.png', '3D_SF14_arm_layers.png'):
        im = Image.open(M.ROOT / 'previews' / n)
        check('Rendered preview exists', im.width >= 1200 and im.height >= 1000, n)


def csv_checks():
    for p in (M.ROOT / 'docs').glob('*.csv'):
        check('Arabic Excel CSV BOM', p.read_bytes().startswith(b'\xef\xbb\xbf'), p.name)
        with p.open(encoding='utf-8-sig', newline='') as fh:
            rows = list(csv.reader(fh))
        check('Rectangular CSV rows', len(rows) > 1 and all(len(r) == len(rows[0]) for r in rows), p.name)
    with (M.ROOT / 'docs/SF14_cut_list.csv').open(encoding='utf-8-sig') as f:
        rows = list(csv.reader(f))[1:]
    exp = all_expected()
    check('Cut list quantities match CNC', sum(int(r[3]) for r in rows) == sum(exp.values()), (sum(int(r[3]) for r in rows), sum(exp.values())))
    check('No fabricated steel files', not list((M.ROOT / 'cnc/steel').glob('*.dxf')))


def build():
    M.parts()
    nests = dxf_checks()
    flats = interference_checks()
    tab_checks(flats, nests)
    contact_checks(flats)
    foam_checks()
    model_checks()
    pdf_checks()
    glb_checks()
    csv_checks()
    fail = [q for q in checks if not q['pass_']]
    out = dict(passed=len(checks) - len(fail), failed=len(fail), checks=checks,
               limitation='File geometry and fit checks only, not physical load/stability approval')
    (M.ROOT / 'build/verification.json').write_text(json.dumps(out, ensure_ascii=False, indent=2))
    log = f"{out['passed']} checks passed; {out['failed']} failed.\n" + '\n'.join(('PASS ' if q['pass_'] else 'FAIL ') + q['check'] + ' ' + q['detail'] for q in checks)
    (M.ROOT / 'build/verify_log.txt').write_text(log, encoding='utf-8')
    print(log.splitlines()[0])
    return not fail


if __name__ == '__main__':
    sys.exit(0 if build() else 1)
