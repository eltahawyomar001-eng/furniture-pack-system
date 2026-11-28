"""Triangle meshes for the frame (exact CNC geometry, bent skins) and the
proposed upholstered envelope (sections swept along the same plan paths)."""
import json, math
import numpy as np
from shapely.geometry import Polygon, Point, box, LineString
from shapely import affinity, constrained_delaunay_triangles
import model as M

ROOT = M.ROOT


def mesh(name, v, f, color, kind, module=''):
    return dict(name=name, v=np.asarray(v, float), f=np.asarray(f, int), color=color, kind=kind, module=module)


# ------------------------------------------------------------------ frame
def prism(name, g, origin, u, v, thick, color, kind, module, simplify=0.6):
    g = g.simplify(simplify, preserve_topology=True).buffer(0)
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda q: q.area)
    u, v, o = np.array(u, float), np.array(v, float), np.array(origin, float)
    n = np.cross(u, v)
    vv, ff, ids = [], [], {}
    def ix(a, b, z):
        k = (round(a, 4), round(b, 4), z)
        if k not in ids:
            ids[k] = len(vv)
            vv.append(o + a * u + b * v + z * thick * n)
        return ids[k]
    for tri in constrained_delaunay_triangles(g).geoms:
        c = list(tri.exterior.coords)[:3]
        ff.append([ix(*c[2], 0), ix(*c[1], 0), ix(*c[0], 0)])
        ff.append([ix(*c[0], 1), ix(*c[1], 1), ix(*c[2], 1)])
    for ring in [g.exterior] + list(g.interiors):
        cs = list(ring.coords)
        for (a, b), (c, d) in zip(cs, cs[1:]):
            w = [ix(a, b, 0), ix(c, d, 0), ix(c, d, 1), ix(a, b, 1)]
            ff += [w[:3], [w[0], w[2], w[3]]]
    return mesh(name, vv, ff, color, kind, module)


def skin_mesh(s, color=(.78, .6, .38), n=96):
    """Bent skin as a closed thin shell (both faces + edges)."""
    T = s['T']
    if s['kind'] == 'plane':
        o, du, dv, nn = map(np.array, (s['org'], s['du'], s['dv'], s['n']))
        def P(i, j, k):
            return o + i * s['L'] * du + j * s['H'] * dv + k * T * nn
        nu, nv = 2, 2
    elif s['kind'] == 'cyl':
        c = s['center']
        def P(i, j, k):
            a = math.radians(s['a0'] + (s['a1'] - s['a0']) * i)
            r = s['r'] + k * T
            return np.array([c[0] + r * math.cos(a), c[1] + r * math.sin(a), s['z0'] + (s['z1'] - s['z0']) * j])
        nu, nv = n, 2
    elif s['kind'] == 'curve':
        line = LineString(s['pts'])
        inner = line.offset_curve(s['side'] * T, quad_segs=16, join_style='round')
        A = [line.interpolate(i / (n - 1), normalized=True).coords[0] for i in range(n)]
        B = [inner.interpolate(i / (n - 1), normalized=True).coords[0] for i in range(n)]
        def P(i, j, k):
            q = (A if k == 0 else B)[int(round(i * (n - 1)))]
            return np.array([q[0], q[1], s['z0'] + (s['z1'] - s['z0']) * j])
        nu, nv = n, 2
    else:   # cone
        c = s['center']
        def P(i, j, k):
            a = math.radians(s['a0'] + (s['a1'] - s['a0']) * i)
            r = s['r_lo'] + (s['r_hi'] - s['r_lo']) * j + k * T * s['side']
            z = s['z_lo'] + (s['z_hi'] - s['z_lo']) * j
            return np.array([c[0] + r * math.cos(a), c[1] + r * math.sin(a), z])
        nu, nv = n, 2
    vv, ff = [], []
    grid = {}
    for k in (0, 1):
        for i in range(nu):
            for j in range(nv):
                grid[(i, j, k)] = len(vv)
                vv.append(P(i / (nu - 1), j / (nv - 1), k))
    for k in (0, 1):
        for i in range(nu - 1):
            for j in range(nv - 1):
                a, b, c_, d = grid[(i, j, k)], grid[(i + 1, j, k)], grid[(i + 1, j + 1, k)], grid[(i, j + 1, k)]
                ff += [[a, b, c_], [a, c_, d]] if k else [[a, c_, b], [a, d, c_]]
    for i in range(nu - 1):
        for j in (0, nv - 1):
            a, b, c_, d = grid[(i, j, 0)], grid[(i + 1, j, 0)], grid[(i + 1, j, 1)], grid[(i, j, 1)]
            ff += [[a, b, c_], [a, c_, d]]
    for i in (0, nu - 1):
        a, b, c_, d = grid[(i, 0, 0)], grid[(i, nv - 1, 0)], grid[(i, nv - 1, 1)], grid[(i, 0, 1)]
        ff += [[a, b, c_], [a, c_, d]]
    return mesh(s['id'], vv, ff, color, 'skin', s['id'].split('-')[1][0])


def frame_meshes():
    data = json.loads((ROOT / 'build/frames3d.json').read_text())
    out = []
    for i, p in enumerate(data['flat']):
        g = Polygon(p['rings'][0], p['rings'][1:])
        col = (.66, .45, .25) if p['id'].endswith('K01') is False else (.55, .36, .2)
        out.append(prism(f"{p['id']}_{i + 1}", g, p['origin'], p['u'], p['v'], p['t'], col, 'frame', p['module']))
    for s in data['skins']:
        out.append(skin_mesh(s))
    for m, (x, y) in data['glides']:
        out.append(cylinder(f'glide_{m}', (x, y), 20, 0, M.P['glide'], (.75, .76, .78), 'metal', m))
    return out


def cylinder(name, c, r, z0, z1, color, kind, module='', n=24):
    vv, ff = [], []
    for z in (z0, z1):
        for i in range(n):
            a = 2 * math.pi * i / n
            vv.append([c[0] + r * math.cos(a), c[1] + r * math.sin(a), z])
    vv += [[c[0], c[1], z0], [c[0], c[1], z1]]
    for i in range(n):
        j = (i + 1) % n
        ff += [[i, j, n + j], [i, n + j, n + i], [2 * n, j, i], [2 * n + 1, n + i, n + j]]
    return mesh(name, vv, ff, color, kind, module)


# ------------------------------------------------------------------ upholstery
def resample_ring(poly, N, ref):
    """N points along a polygon exterior, ccw, starting nearest to ref."""
    ring = poly.exterior
    if not ring.is_ccw:
        ring = LineString(list(ring.coords)[::-1])
    L = ring.length
    d0 = ring.project(Point(ref))
    return [tuple(ring.interpolate((d0 + L * i / N) % L).coords[0]) for i in range(N)]


def section_inset(sec, e):
    """Uniform rounding of a section toward a rounded end."""
    if e <= 0.05:
        return sec
    g = sec.buffer(-e, quad_segs=8)
    if g.is_empty:
        return None
    return max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g


def sweep(name, sec, frame_fn, n_st, ends=(20, 20), N=72, ref=(0, 0), color=(.5, .06, .08), kind='boucle', module='',
          sec_fn=None, dense=()):
    """Sweep section (w,z) along a path. frame_fn(t)->(origin xy, d xy). Rounded ends of radius ends[k].
    sec_fn(s, L) -> section at path length s (varying section, e.g. the arm end cuff);
    dense = [(s0, s1, step)] extra stations where the section changes."""
    ts = list(np.linspace(0, 1, n_st))
    # extra stations inside the rounded ends
    L = frame_fn('length')
    for s0, s1, step in dense:
        ts += [q / L for q in np.arange(max(0, s0), min(L, s1), step)]
    for k, r in enumerate(ends):
        if r > 0:
            for q in np.linspace(0, r, 7)[1:-1]:
                ts.append(q / L if k == 0 else 1 - q / L)
    ts = sorted(set(round(x, 6) for x in ts))
    rings = []
    for tt in ts:
        s = tt * L
        e0 = ends[0] - math.sqrt(max(0, ends[0] ** 2 - (ends[0] - s) ** 2)) if s < ends[0] else 0
        s1 = L - s
        e1 = ends[1] - math.sqrt(max(0, ends[1] ** 2 - (ends[1] - s1) ** 2)) if s1 < ends[1] else 0
        g = section_inset(sec_fn(s, L) if sec_fn else sec, max(e0, e1))
        if g is None:
            continue
        o, d = frame_fn(tt)
        pts = resample_ring(g, N, ref)
        rings.append([(o[0] + w * d[0], o[1] + w * d[1], z) for w, z in pts])
    vv = [p for r in rings for p in r]
    ff = []
    for a in range(len(rings) - 1):
        for i in range(N):
            j = (i + 1) % N
            p, q, r_, s_ = a * N + i, a * N + j, (a + 1) * N + j, (a + 1) * N + i
            ff += [[p, q, r_], [p, r_, s_]]
    for k, idx in ((0, 0), (1, len(rings) - 1)):
        c = np.mean(np.array(rings[idx]), axis=0)
        ci = len(vv)
        vv.append(tuple(c))
        for i in range(N):
            j = (i + 1) % N
            ff.append([ci, idx * N + j, idx * N + i] if k == 0 else [ci, idx * N + i, idx * N + j])
    return mesh(name, vv, ff, color, kind, module)


def path_line(p0, p1, d):
    L = math.dist(p0, p1)
    def f(tt):
        if tt == 'length':
            return L
        return ((p0[0] + (p1[0] - p0[0]) * tt, p0[1] + (p1[1] - p0[1]) * tt), d)
    return f


def path_arc(center, r0, a0, a1, inward=False):
    """Origin on the circle radius r0, w axis radial (outward, or inward)."""
    L = abs(math.radians(a1 - a0)) * r0
    def f(tt):
        if tt == 'length':
            return L
        a = math.radians(a0 + (a1 - a0) * tt)
        d = (math.cos(a), math.sin(a))
        o = (center[0] + r0 * d[0], center[1] + r0 * d[1])
        return (o, (-d[0], -d[1]) if inward else d)
    return f


def profile_of(sec, outer):
    """inset(z) for a slab from a section: outer - max w at z."""
    zs = np.linspace(sec.bounds[1] + 0.01, sec.bounds[3] - 0.01, 40)
    out = []
    for z in zs:
        seg = LineString([(-5000, z), (5000, z)]).intersection(sec)
        if seg.is_empty:
            continue
        xs = [c[0] for c in (seg.coords if seg.geom_type == 'LineString' else [q for g in seg.geoms for q in g.coords])]
        out.append((z, outer - max(xs)))
    return out


def slab(name, plan, prof, z_top, r_top, N=160, color=(.62, .07, .09), kind='plain', module='', crown=0):
    """Plan polygon extruded with an inset profile and a rounded top edge."""
    levels = [(z, e) for z, e in prof if z < z_top - r_top]
    for q in np.linspace(0, 1, 9):
        z = z_top - r_top + r_top * math.sin(q * math.pi / 2)
        e = r_top - r_top * math.cos(q * math.pi / 2)
        levels.append((z, e))
    rings = []
    c = plan.centroid
    for z, e in levels:
        g = plan.buffer(-e, quad_segs=8) if e > 0.05 else plan
        if g.is_empty:
            continue
        g = max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g
        pts = resample_ring(g, N, (plan.bounds[0], plan.bounds[1]))
        rings.append((g, [(x, y, z) for x, y in pts]))
    vv = [p for _, r in rings for p in r]
    ff = []
    for a in range(len(rings) - 1):
        for i in range(N):
            j = (i + 1) % N
            p, q, r_, s_ = a * N + i, a * N + j, (a + 1) * N + j, (a + 1) * N + i
            ff += [[p, q, r_], [p, r_, s_]]
    # caps
    gtop, rtop = rings[-1]
    top = Polygon([(x, y) for x, y, _ in rtop])
    base = len(vv)
    vv += rtop
    tri_pts = {}
    for tri in constrained_delaunay_triangles(top).geoms:
        cs = list(tri.exterior.coords)[:3]
        idx = []
        for x, y in cs:
            k = (round(x, 3), round(y, 3))
            if k not in tri_pts:
                d = top.exterior.distance(Point(x, y))
                tri_pts[k] = len(vv)
                vv.append((x, y, z_top + crown * min(1, d / 250)))
            idx.append(tri_pts[k])
        ff.append(idx)
    ci = len(vv)
    vv.append((c.x, c.y, rings[0][1][0][2]))
    for i in range(N):
        ff.append([ci, (i + 1) % N, i])
    return mesh(name, vv, ff, color, kind, module)


def cushion(name, center, size, rot_x=0, rot_z=0, r=.42, color=(.6, .07, .09), kind='plain', module=''):
    verts, faces = [], []
    ny, nx = 24, 48
    sp = lambda a: math.copysign(abs(a) ** r, a)
    for j in range(ny + 1):
        lat = -math.pi / 2 + math.pi * j / ny
        for i in range(nx):
            lon = 2 * math.pi * i / nx
            verts.append([size[0] / 2 * sp(math.cos(lat)) * sp(math.cos(lon)),
                          size[1] / 2 * sp(math.cos(lat)) * sp(math.sin(lon)),
                          size[2] / 2 * sp(math.sin(lat))])
    for j in range(ny):
        for i in range(nx):
            a = j * nx + i; b = j * nx + (i + 1) % nx; c = (j + 1) * nx + i; d = (j + 1) * nx + (i + 1) % nx
            faces += [(a, b, d), (a, d, c)]
    v = np.array(verts)
    cx, sx = math.cos(math.radians(rot_x)), math.sin(math.radians(rot_x))
    v = v @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]).T
    cz, sz = math.cos(math.radians(rot_z)), math.sin(math.radians(rot_z))
    v = v @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]).T
    return mesh(name, v + np.array(center), faces, color, kind, module)


def _outer_w(sec, zs):
    """Largest w of a section at each height (nan where the section has no material)."""
    out = []
    for z in zs:
        seg = LineString([(-5000, z), (5000, z)]).intersection(sec)
        xs = [] if seg.is_empty else [c[0] for c in (seg.coords if seg.geom_type == 'LineString' else [q for g in seg.geoms for q in g.coords])]
        out.append(max(xs) if xs else np.nan)
    return np.array(out)


_ZS = np.linspace(M.P['base_z'] + 0.05, M.P['H'] - 0.05, 160)
_WN, _WC = _outer_w(M.ARM_FINISHED, _ZS), _outer_w(M.ARM_CUFF, _ZS)


def cuff_lam(d):
    """1 within CUFF of the end face (full panel), 0 beyond CUFF + CUFF_FADE (rolled section, crease)."""
    if d <= M.CUFF:
        return 1.0
    if d >= M.CUFF + M.CUFF_FADE:
        return 0.0
    q = 1 - (d - M.CUFF) / M.CUFF_FADE
    return q * q * (3 - 2 * q)


def arm_section(lam):
    """Arm section with the outer side blended from the rolled profile (0) to the full end cuff (1):
    the crease and the lower band fill out together, so the crease ends in a short rounded tip."""
    if lam <= 1e-3:
        return M.ARM_FINISHED
    if lam >= 1 - 1e-3:
        return M.ARM_CUFF
    w = np.where(np.isnan(_WN), _WC, (1 - lam) * np.nan_to_num(_WN, nan=0) + lam * _WC)
    clip = Polygon([(-50, _ZS[0] - 2)] + [(float(a), float(z)) for a, z in zip(w, _ZS)] + [(-50, _ZS[-1] + 2)]).buffer(0)
    g = M.ARM_CUFF.intersection(clip.union(M.ARM_FINISHED.buffer(0.01))).buffer(0)
    return max(g.geoms, key=lambda q: q.area) if g.geom_type == 'MultiPolygon' else g


BOUCLE = (.52, .05, .07)
PLAIN = (.66, .08, .10)
HOUND = (.62, .10, .12)


def path_arm(gap):
    """A arm-back: inner finished face from the seam (gap) along the straight run, then round the ring
    to just past the inner end corner; w axis outward."""
    ui = M.U(M.AJ)
    p0 = M.add2(M.add2(M.PB, ui, -M.P['Ta']), M.T_AJ, gap)
    Ls = M.L_STRAIGHT - gap
    La = math.radians(M.AE_IN - M.AJ) * M.RI
    L = Ls + La
    def f(tt):
        if tt == 'length':
            return L
        s_ = tt * L
        if s_ <= Ls:
            return (M.add2(p0, M.T_AJ, s_), ui)
        a = M.AJ + math.degrees((s_ - Ls) / M.RI)
        return (M.add2(M.OC, M.U(a), M.RI), M.U(a))
    return f


def cut_end(mesh_, p, n):
    """Flatten every vertex beyond the plane (p, outward normal n) onto it: a flat cut end face."""
    v = mesh_['v']
    d = (v[:, 0] - p[0]) * n[0] + (v[:, 1] - p[1]) * n[1]
    over = d > 0
    v[over, 0] -= d[over] * n[0]
    v[over, 1] -= d[over] * n[1]
    return mesh_


def upholstery():
    M.parts()
    P = M.P
    out = []
    gapj = 1.5   # visual seam at module joints
    z0 = P['base_z']
    # ---- C straight: arm (cuff at the front end), rolled back, and the rear corner that carries
    # the rolled profile round from the back into the arm (finished radius CORNER_R)
    xa = P['W'] - P['Ta']
    yf = M.YF
    Rc = M.CORNER_R
    span_c = (P['D'] - Rc) - yf
    out.append(sweep('C arm', M.ARM_FINISHED, path_line((xa, yf), (xa, P['D'] - Rc), (1, 0)), 40, ends=(70, 0),
                     ref=(0, z0), color=BOUCLE, kind='boucle', module='C',
                     sec_fn=lambda s_, L: arm_section(cuff_lam(s_)), dense=[(0, M.CUFF + M.CUFF_FADE + 30, 8)]))
    out.append(sweep('C back', M.BACK_FINISHED, path_line((M.XRM + gapj, P['D']), (P['W'] - Rc, P['D']), (0, -1)), 30,
                     ends=(M.SEAM_R, 0), ref=(0, z0), color=BOUCLE, kind='boucle', module='C'))
    corner = M.BACK_FINISHED.intersection(box(0, 0, Rc, P['H'] + 1))
    out.append(sweep('C corner', corner, path_arc((P['W'] - Rc, P['D'] - Rc), Rc, 90, 0, inward=True), 24,
                     ends=(0, 0), ref=(0, z0), color=BOUCLE, kind='boucle', module='C'))
    seatC = box(M.XRM + gapj, yf, xa - 2, P['D'] - 220)
    out.append(slab('C seat', seatC, _seat_prof(), P['seat_h'], 55, color=PLAIN, kind='plain', module='C', crown=6))
    # ---- B curved
    aR = 90 + math.degrees(gapj / M.RM)
    out.append(sweep('B back', M.BACK_FINISHED, path_arc(M.CM, M.RM, aR, M.AJ - 0.01, inward=True), 60,
                     ends=(M.SEAM_R, M.SEAM_R), ref=(0, z0), color=BOUCLE, kind='boucle', module='B'))
    tuck = M.ring_sector(M.CM, M.RM - P['back_seat'] - 2, M.RM - 200, 89, M.AJ + 1, 720)
    clip = M.halfplane((M.XRM - gapj, 0), (0, 1), +1).intersection(M.side_of_L(gapj, 'B')).intersection(M.away_from_A(gapj))
    seatB = M.SEAT_B.union(tuck.intersection(M.halfplane(M.add2(M.CM, M.U(M.AJ - 90), gapj), M.U(M.AJ), -1))).intersection(clip)
    seatB = max(seatB.geoms, key=lambda q: q.area) if seatB.geom_type == 'MultiPolygon' else seatB
    out.append(slab('B seat', seatB, _seat_prof(), P['seat_h'], 55, N=220, color=PLAIN, kind='plain', module='B', crown=6))
    # ---- A arm-back (straight run + ring, cut end face) + half-moon chaise seat
    Ls = M.L_STRAIGHT - gapj
    def a_sec(s_, L):
        if s_ <= Ls:
            return M.ARM_FINISHED
        a = M.AJ + math.degrees((s_ - Ls) / M.RI)
        return arm_section(cuff_lam(math.radians(M.AE_OUT - a) * M.RO))      # distance to the end, on the outer face
    La = path_arm(gapj)('length')
    d_end = Ls + math.radians(M.AE_OUT - M.AJ) * M.RI                      # path length where the outer face ends
    k = M.RI / M.RO
    arm = sweep('A ring', M.ARM_FINISHED, path_arm(gapj), 110, ends=(M.SEAM_R, 70), ref=(0, z0), color=BOUCLE, kind='boucle', module='A',
                sec_fn=a_sec, dense=[(d_end - (M.CUFF + M.CUFF_FADE + 40) * k, La, 6)])
    out.append(cut_end(arm, M.END_IN, M.END_N))
    seatA = M.CHAISE.intersection(M.side_of_L(-gapj, 'A'))
    out.append(slab('A seat', seatA, profile_of(M.DRUM_FINISHED, M.DRUM_W), P['chaise_h'] - 8, 95, N=260,
                    color=HOUND, kind='hound', module='A', crown=14))
    # ---- throw cushions (decorative, as photographed): plain one in the chaise's back corner,
    # houndstooth one at the left end of the middle back, plain one on the right back
    zc = P['seat_h'] + 200
    ui = M.U(M.AJ)
    pc = M.add2(M.add2(M.PT, ui, -(P['Ta'] + 85)), M.T_AJ, -60)
    out.append(cushion('Cushion plain on chaise', (pc[0], pc[1], P['chaise_h'] + 200), (560, 150, 430), rot_x=14, rot_z=M.AJ - 90,
                       color=PLAIN, kind='plain', module='A'))
    ab = M.AJ - math.degrees(380 / M.RM)
    pb = M.add2(M.CM, M.U(ab), M.RM - P['back_seat'] - 85)
    out.append(cushion('Cushion houndstooth on middle', (pb[0], pb[1], zc), (520, 150, 420), rot_x=14, rot_z=ab - 90,
                       color=HOUND, kind='hound', module='B'))
    xcm = (M.XRM + xa) / 2 + 60
    out.append(cushion('Cushion plain on right', (xcm, P['D'] - P['back_seat'] - 85, zc), (600, 150, 440), rot_x=14, rot_z=0,
                       color=PLAIN, kind='plain', module='C'))
    for m, (x, y) in M.GLIDES:
        out.append(cylinder(f'glide_{m}', (x, y), 20, 0, P['glide'], (.75, .76, .78), 'metal', m))
    return out


def _seat_prof():
    sec = M.SEAT_FINISHED
    out = []
    for z in np.linspace(M.P['base_z'] + 0.01, M.P['seat_h'] - 30.01, 40):
        seg = LineString([(-5000, z), (5000, z)]).intersection(sec)
        xs = [c[0] for c in seg.coords] if seg.geom_type == 'LineString' else [c[0] for g in seg.geoms for c in g.coords]
        out.append((z, min(xs)))
    return out
