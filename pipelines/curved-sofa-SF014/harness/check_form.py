"""Independent form checker (the harness oracle).

Reads only three things, never the code that builds the sofa:
  - the finished model as exported (models/SF14_sofa_finished_REV-*.glb),
  - the approved photo form (build/form_rev_b.json, from the form study),
  - the feature spec written from the photos (harness/spec.json).

It casts horizontal rays at the exported mesh to measure the outer profile at
stations along the approved outer line (A arm end -> ring -> straight run ->
B back -> C back -> C corner -> C arm -> C arm front), and the back's front face
across the module seams. Every check is a hard feature from SPEC.md.

  python harness/check_form.py [path/to/finished.glb]  ->  harness/out/results_<REV>.jsonl, findings_<REV>.md
"""
import json, math, re, struct, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'harness/out'


# ------------------------------------------------------------------ GLB reader (own code)
def read_glb(path):
    b = Path(path).read_bytes()
    magic, ver, total = struct.unpack_from('<III', b, 0)
    assert magic == 0x46546c67 and ver == 2
    jl, jt = struct.unpack_from('<II', b, 12)
    doc = json.loads(b[20:20 + jl])
    bl, bt = struct.unpack_from('<II', b, 20 + jl)
    binb = b[28 + jl:28 + jl + bl]
    def acc(i):
        a = doc['accessors'][i]; v = doc['bufferViews'][a['bufferView']]
        dt = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        n = {'VEC3': 3, 'SCALAR': 1}[a['type']]
        arr = np.frombuffer(binb, dt, a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0))
        return arr.reshape(-1, n) if n > 1 else arr
    objs = []
    for node in doc['nodes']:
        m = doc['meshes'][node['mesh']]
        for pr in m['primitives']:
            g = acc(pr['attributes']['POSITION']).astype(float)
            v = np.column_stack([g[:, 0] * 1000, -g[:, 2] * 1000, g[:, 1] * 1000])   # glTF y-up -> plan x, y, height z
            f = acc(pr['indices']).reshape(-1, 3).astype(int)
            objs.append(dict(name=node.get('name', ''), v=v, f=f))
    return doc, objs


# ------------------------------------------------------------------ ray casting (Moeller-Trumbore)
class Caster:
    def __init__(self, objs):
        T = np.concatenate([o['v'][o['f']] for o in objs])
        self.T = T
        self.lo = T.min(1); self.hi = T.max(1)

    def cast(self, o, d, zs, reach):
        """Rays from (o.x, o.y, z) along horizontal d for each z; first hit distance or nan."""
        p0 = np.array(o, float); d = np.array(d, float) / np.hypot(*d)
        p1 = p0 + d * reach
        lo = np.minimum(p0, p1) - 1; hi = np.maximum(p0, p1) + 1
        sel = (self.hi[:, 0] >= lo[0]) & (self.lo[:, 0] <= hi[0]) & (self.hi[:, 1] >= lo[1]) & (self.lo[:, 1] <= hi[1])
        T = self.T[sel]
        out = np.full(len(zs), np.nan)
        if not len(T):
            return out
        e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]
        D = np.array([d[0], d[1], 0.0])
        h = np.cross(D, e2); a = (e1 * h).sum(1)
        ok = np.abs(a) > 1e-9
        T, e1, e2, h, a = T[ok], e1[ok], e2[ok], h[ok], a[ok]
        f = 1.0 / a
        for k, z in enumerate(zs):
            s = np.array([p0[0], p0[1], z]) - T[:, 0]
            u = f * (s * h).sum(1)
            q = np.cross(s, e1)
            v = f * (q @ D)
            t = f * (q * e2).sum(1)
            hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t <= reach)
            if hit.any():
                out[k] = t[hit].min()
        return out


def U(a):
    a = math.radians(a)
    return np.array([math.cos(a), math.sin(a)])


# ------------------------------------------------------------------ reference outer line from the approved form
def outer_line(F, step=25.0):
    """Stations (point, outward normal, segment, seam distance) along the approved outer face."""
    W, D = F['W'], F['D']
    XRM, CM, RM, AJ = F['XRM'], np.array(F['CM']), F['RM'], F['AJ']
    PB, PT, OC, RO = np.array(F['Pb']), np.array(F['Pt']), np.array(F['OC']), F['RO']
    YF = D - F['C_depth']
    st = []
    # A ring: from past the end (detected later) back to the straight run
    for a in np.arange(250.0, AJ, -math.degrees(step / RO)):
        st.append((OC + RO * U(a), U(a), 'A ring'))
    T = PB - PT; L = np.hypot(*T); T /= L
    for s in np.arange(0, L, step):
        st.append((PT + T * s, U(AJ), 'A straight'))
    for a in np.arange(AJ, 90, -math.degrees(step / RM)):
        st.append((CM + RM * U(a), U(a), 'B back'))
    for x in np.arange(XRM, W - 150, step):
        st.append((np.array([x, D]), np.array([0.0, 1.0]), 'C back'))
    for a in np.arange(90, 0, -12.0):                                     # corner: rays aimed at the corner
        st.append((np.array([W - 150, D - 150]) + 150 * U(a), U(a), 'C corner'))
    for y in np.arange(D - 150, YF - 250, -step):
        st.append((np.array([W, y]), np.array([1.0, 0.0]), 'C arm'))
    seams = [PB, np.array([XRM, D])]
    out = []
    for p, n, seg in st:
        out.append(dict(p=p, n=n, seg=seg, seam=min(np.hypot(*(p - q)) for q in seams)))
    return out


def profiles(caster, stations, zs, stand=200.0):
    for s in stations:
        o = s['p'] + s['n'] * stand
        t = caster.cast(o, -s['n'], zs, stand + 700)
        s['e'] = t - stand                       # inset from the approved outer face (+ = inside)
    return stations


def features(s, zs, cr, H, Z0):
    e = s['e']
    up = (zs >= cr + 120) & (zs <= H - 120)          # above the chaise top
    gr = (zs >= cr - 25) & (zs <= cr + 25)
    lb = (zs >= cr - 150) & (zs <= cr - 60)
    if np.isnan(e[up]).all():
        return None
    roll = np.nanmin(e[up])
    depth = np.nanmax(e[gr]) - roll if not np.isnan(e[gr]).all() else np.inf
    zc = zs[gr][np.nanargmax(e[gr])] if not np.isnan(e[gr]).all() else np.nan
    lower = np.nanmedian(e[lb]) - roll if not np.isnan(e[lb]).all() else np.inf
    body = (zs >= Z0 + 80) & (zs <= H - 100)
    flat = np.nanmax(e[body]) - np.nanmin(e[body]) if not np.isnan(e[body]).all() else np.inf
    return dict(roll=roll, depth=depth, zc=zc, lower=lower, flat=flat)


def arm_end(stations, key, zs, spec, F):
    """Distance from the arm's end face along the outer line, crease depth vs distance."""
    seq = [s for s in stations if s['seg'] in key]
    # walk from the free end inwards; the end face is the first station that has material at roll height
    first = next(i for i, s in enumerate(seq) if s['f'] is not None and s['f']['roll'] < 40)
    pts = [s['p'] for s in seq[first:]]
    dist = np.concatenate([[0], np.cumsum([np.hypot(*(b - a)) for a, b in zip(pts, pts[1:])])])
    dep = np.array([s['f']['depth'] for s in seq[first:]])
    flat = np.array([s['f']['flat'] for s in seq[first:]])
    full = np.nanmedian(dep[(dist > 300) & (dist < 700)])
    tip = next((d for d, x in zip(dist, dep) if x >= full * spec['cuff']['tip_frac']), np.nan)   # where the groove becomes visible
    return dict(dist=dist, depth=dep, flat=flat, full=full, tip=tip)


def seam_channel(caster, F, seam, zs_front):
    """Back front face across a module seam: groove depth and opening (measured on the face)."""
    D = F['D']
    CM, RM, AJ, XRM = np.array(F['CM']), F['RM'], F['AJ'], F['XRM']
    r = RM - 700
    us = np.arange(-200, 200.1, 2.0)
    def ray(u):
        if seam == 'B/C':
            if u >= 0:
                return np.array([XRM + u, D - 700]), np.array([0.0, 1.0])
            a = 90 - math.degrees(u / r)
        else:
            a = AJ - math.degrees(u / r)
        return CM + r * U(a), U(a)
    hits, t = [], []
    for u in us:
        o, n = ray(u)
        d = caster.cast(o, n, zs_front, 900)[0]
        t.append(d); hits.append(o + n * (d if not np.isnan(d) else 0))
    t = np.array(t); hits = np.array(hits)
    lv, rv = np.nanmedian(t[us < -110]), np.nanmedian(t[us > 110])
    side = max(lv, rv)                                       # depth against the deeper of the two back faces
    level = np.where(us < 0, lv, rv)                         # opening against each side's own face (they may differ)
    mid = np.abs(us) <= 60
    k0 = int(np.nanargmax(np.where(mid, np.nan_to_num(t, nan=-np.inf), -np.inf)))
    depth = t[k0] - side
    inside = (t > level + 5) | np.isnan(t)                 # a ray through the seam gap sees deep
    k0 = int(np.argmin(np.where(inside & mid, np.abs(us), np.inf))) if (inside & mid).any() else k0
    a = k0
    while a > 0 and inside[a - 1]:
        a -= 1
    b = k0
    while b < len(t) - 1 and inside[b + 1]:
        b += 1
    # opening on the face: from the last face point before the groove to the first one after it
    a0, b1 = max(a - 1, 0), min(b + 1, len(t) - 1)
    while a0 > 0 and np.isnan(t[a0]):
        a0 -= 1
    while b1 < len(t) - 1 and np.isnan(t[b1]):
        b1 += 1
    opening = float(np.hypot(*(hits[b1] - hits[a0]))) if inside[k0] else 0.0
    return dict(depth=float(depth), opening=opening)


def main(glb=None):
    spec = json.loads((ROOT / 'harness/spec.json').read_text())
    F = json.loads((ROOT / 'build/form_rev_b.json').read_text())
    if glb is None:
        glb = sorted((ROOT / 'models').glob('SF14_sofa_finished_REV-*.glb'))[-1]
    rev = re.search(r'REV-(\w+)', Path(glb).name).group(1)
    doc, objs = read_glb(glb)
    body = [o for o in objs if not o['name'].lower().startswith(('cushion', 'glide'))]
    caster = Caster(body)
    cr, H, Z0 = spec['crease_z'], F['H'], spec['plinth_z']
    zs = np.arange(Z0 + 10, H - 5, 5.0)
    st = profiles(caster, outer_line(F), zs)
    for s in st:
        s['f'] = features(s, zs, cr, H, Z0)
    R = []
    def rec(cid, name, ok, value, rule, evidence):
        R.append(dict(rev=rev, id=cid, check=name, passed=bool(ok), value=value, rule=rule, evidence=evidence))

    # K1 + K5: crease and rolled section along the whole outer back, per segment
    A = arm_end(st, ('A ring',), zs, spec, F)
    C = arm_end([s for s in st if s['seg'] == 'C arm'][::-1], ('C arm',), zs, spec, F)
    end_zone = spec['cuff']['full_from']
    a_seq = [s for s in st if s['seg'] == 'A ring']
    a_first = next(i for i, s in enumerate(a_seq) if s['f'] is not None and s['f']['roll'] < 40)
    excl = set()
    excl |= {id(s) for s in a_seq[:a_first]}                  # past the end face: not on the arm
    for k, s in enumerate(a_seq[a_first:]):
        if A['dist'][k] < end_zone:
            excl.add(id(s))
    c_seq = [s for s in st if s['seg'] == 'C arm'][::-1]
    c_first = next(i for i, s in enumerate(c_seq) if s['f'] is not None and s['f']['roll'] < 40)
    excl |= {id(s) for s in c_seq[:c_first]}
    for k, s in enumerate(c_seq[c_first:]):
        if C['dist'][k] < end_zone:
            excl.add(id(s))
    sec = spec['section']
    for seg in ('A ring', 'A straight', 'B back', 'C back', 'C corner', 'C arm'):
        ss = [s for s in st if s['seg'] == seg and s['f'] is not None and id(s) not in excl and s['seam'] > spec['seam_skip']]
        dep = np.array([s['f']['depth'] for s in ss]); low = np.array([s['f']['lower'] for s in ss])
        zc = np.array([s['f']['zc'] for s in ss])
        okd = (dep >= sec['crease_depth'][0]) & (dep <= sec['crease_depth'][1])
        okl = (low >= sec['lower_inset'][0]) & (low <= sec['lower_inset'][1])
        okz = np.abs(zc - cr) <= sec['crease_z_tol']
        rec(f'K1.{seg}', f'Crease runs along the {seg} outer face', okd.all(),
            dict(stations=len(ss), with_crease=int(okd.sum()), depth_mm=[round(float(np.nanmin(dep)), 1), round(float(np.nanmax(dep)), 1)]),
            f"crease {sec['crease_depth'][0]}-{sec['crease_depth'][1]} mm deep vs the upper roll at every station "
            f"(except {end_zone:.0f} mm at the arm ends and {spec['seam_skip']} mm at seams)", spec['evidence']['F2'])
        rec(f'K5.{seg}', f'Rolled section (lower band set in) on the {seg}', okl.all() and okz.all(),
            dict(lower_inset_mm=[round(float(np.nanmin(low)), 1), round(float(np.nanmax(low)), 1)],
                 crease_z=[round(float(np.nanmin(zc)), 0), round(float(np.nanmax(zc)), 0)]),
            f"lower band {sec['lower_inset'][0]}-{sec['lower_inset'][1]} mm in from the upper roll; crease at {cr} +/- {sec['crease_z_tol']}",
            spec['evidence']['F2'])
    # K3 + K4: crease stops behind both arm end faces; end faces full
    cu = spec['cuff']
    for nm, E in (('A', A), ('C', C)):
        near = E['depth'][E['dist'] <= cu['full_to']]
        far = E['depth'][(E['dist'] >= cu['full_from']) & (E['dist'] <= cu['full_from'] + 200)]
        rec(f'K3.{nm}', f'Arm {nm}: crease stops behind the end face', bool((near < cu['near_max']).all() and (far >= sec['crease_depth'][0]).all()
            and cu['tip'][0] <= E['tip'] <= cu['tip'][1]),
            dict(tip_mm=None if np.isnan(E['tip']) else round(float(E['tip']), 0), depth_at_end_mm=round(float(np.nanmax(near)), 1),
                 full_depth_mm=round(float(E['full']), 1)),
            f"no crease (< {cu['near_max']} mm) within {cu['full_to']} mm of the end face; crease tip {cu['tip'][0]}-{cu['tip'][1]} mm behind it",
            spec['evidence']['F1'] if nm == 'A' else spec['evidence']['F1C'])
        endflat = E['flat'][E['dist'] <= 30]
        rec(f'K4.{nm}', f'Arm {nm}: end face is one full panel (no notch)', bool((endflat < cu['flat_max']).all()),
            dict(profile_spread_mm=round(float(np.nanmax(endflat)), 1)), f"outer profile within {cu['flat_max']} mm over the height at the end",
            spec['evidence']['F1'])
    # K6: module seams read as channels on the back front
    for seam in ('A/B', 'B/C'):
        g = seam_channel(caster, F, seam, np.array([spec['channel']['z']]))
        ch = spec['channel']
        rec(f'K6.{seam}', f'{seam} seam reads as a channel on the back', g['depth'] >= ch['depth_min'] and g['opening'] >= ch['opening_min'],
            dict(depth_mm=round(g['depth'], 1), opening_mm=g['opening']),
            f"groove >= {ch['depth_min']} mm deep, >= {ch['opening_min']} mm wide at z {ch['z']}", spec['evidence']['F3'])
    # K7: GLB metadata states the real size
    allv = np.concatenate([o['v'] for o in objs if not o['name'].lower().startswith('cushion')])     # floor to top, throw cushions loose
    ext = (allv.max(0) - allv.min(0)).round(0).tolist()
    meta = doc.get('extras', {}).get('dimensions_mm')
    ok = meta is not None and all(abs(a - b) <= 10 for a, b in zip(meta, ext))
    rec('K7', 'GLB metadata states the real size', ok, dict(metadata=meta, measured=ext), 'extras.dimensions_mm = mesh extents (+/- 10 mm)',
        'build files go to engineers as-is')

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'results_{rev}.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in R))
    prof = dict(A=dict(dist=A['dist'].round(1).tolist(), depth=np.nan_to_num(A['depth'], nan=-1).round(1).tolist()),
                C=dict(dist=C['dist'].round(1).tolist(), depth=np.nan_to_num(C['depth'], nan=-1).round(1).tolist()),
                stations=[dict(seg=s['seg'], x=round(float(s['p'][0]), 1), y=round(float(s['p'][1]), 1),
                               depth=None if s['f'] is None else round(float(s['f']['depth']), 1)) for s in st])
    (OUT / f'profiles_{rev}.json').write_text(json.dumps(prof))
    fails = [r for r in R if not r['passed']]
    md = [f'# Form checker, REV-{rev}', '', f'{len(R) - len(fails)} of {len(R)} checks pass. Model: `{Path(glb).name}`.', '',
          '| id | check | result | measured | rule |', '|---|---|---|---|---|']
    for r in R:
        md.append(f"| {r['id']} | {r['check']} | {'PASS' if r['passed'] else '**FAIL**'} | `{json.dumps(r['value'])}` | {r['rule']} |")
    (OUT / f'findings_{rev}.md').write_text('\n'.join(md) + '\n')
    for r in R:
        print(f"{'PASS' if r['passed'] else 'FAIL'}  {r['id']:14s} {r['check']}  {json.dumps(r['value'])}")
    print(f'REV-{rev}: {len(R) - len(fails)} / {len(R)} pass')
    return R


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
