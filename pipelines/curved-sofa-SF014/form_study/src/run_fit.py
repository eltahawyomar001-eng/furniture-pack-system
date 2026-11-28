"""Driver: initialise cameras, then solve cameras + glides + form jointly."""
import json, sys
import numpy as np
from scipy.optimize import least_squares
import formmodel as FM
import fit as FT
from common import ROOT, OUT

FREE = ['WC', 'DC', 'Ta', 'dA', 'bt', 'RB', 'thB', 'RO', 'aE', 'TaR', 'ex', 'ey', 'ca', 'cb',
        'Ha', 'hs', 'hw', 'hc', 'hcw', 'zc', 'hp', 'wi', 'dCP', 'Lbr', 'dEo', 'cdep']


def initial(p, verbose=True):
    old = json.loads((ROOT / 'build/photo_fit.json').read_text())['final_model']['camera']
    cams = {'P1': FT.cam_from_old(old)}
    gl = {}
    for g, uv in (('G1', (197, 813)), ('G2', (484, 826)), ('G5', (1226, 750))):
        gl[g] = np.r_[FT.floor_point(cams['P1'], uv, FT.SIZES['P1']), 0.0]
    F = FM.Form(p); f = F.features()
    def along(name, t):
        a = f[name]; return a[min(int(t * (len(a) - 1)), len(a) - 1)]
    pairs2 = [(gl['G1'], (523, 907)), (gl['G2'], (1020, 866)), (f['bc_back_top'][0], (895, 256)),
              (f['bc_welt'][0], (1110, 494)), (along('ring_welt', 1), (465, 437)),
              (along('ring_crease', 1), (380, 685)), (along('chaise_side', .9), (900, 510)),
              (along('c_welt', .4), (1270, 483))]
    pairs3 = [(f['bc_welt'][0], (800, 182)), (f['bc_seatback'][0], (482, 96)),
              (along('chaise_side', 0), (480, 330)), (along('chaise_side', 1), (830, 322)),
              (along('ring_welt', 1), (770, 602)), (along('ring_crease', 1), (695, 890)),
              (along('c_welt', .7), (1050, 73)), (along('c_bottom', .5), (1000, 222))]
    cams['P2'] = FT.init_cam_pnp('P2', pairs2, FT.SIZES['P2'])
    cams['P3'] = FT.init_cam_pnp('P3', pairs3, FT.SIZES['P3'])
    return cams, gl


def solve(photos, p0=None, free=FREE, verbose=True, cams=None, gl=None):
    p0 = dict(FM.P0, **(p0 or {}))
    if cams is None:
        cams, gl = initial(p0, verbose)
    pr = FT.Problem(photos, free, p0)
    x0 = pr.pack(cams, gl, p0)
    lo, hi = pr.bounds()
    x0 = np.clip(x0, lo + 1e-6, hi - 1e-6)
    sol = least_squares(pr.residuals, x0, bounds=(lo, hi), loss='soft_l1', f_scale=2.0, x_scale='jac', max_nfev=6000)
    cams, gl, p = pr.unpack(sol.x)
    r, rows = pr.residuals(sol.x, detail=True)
    return dict(cams=cams, gl=gl, p=p, rows=rows, cost=sol.cost)


def report(s):
    import collections
    per = collections.defaultdict(list)
    for n, name, e in s['rows']:
        per[(n, name)].append(e)
    for k, v in sorted(per.items()):
        print(f'   {k[0]} {k[1]:18s} mean {np.mean(v):6.1f}px  max {np.max(v):6.1f}')
    allv = [e for _, _, e in s['rows']]
    print('  overall rms %.1f px over %d obs' % (np.sqrt(np.mean(np.square(allv))), len(allv)))
    p = s['p']
    print('  params:', {k: round(float(v), 1) for k, v in p.items()})
    print('  summary:', {k: round(float(v), 0) for k, v in FM.Form(p).summary().items()})
    for n, c in s['cams'].items():
        import cv2
        R, _ = cv2.Rodrigues(c[1:4]); C = -R.T @ c[4:7]
        print(f'  cam {n}: f={c[0]:.0f}  pos=({C[0]:.0f},{C[1]:.0f},{C[2]:.0f})  fwd={np.round(R[2],2)}')


if __name__ == '__main__':
    for dcp in (0, 350, 700):
        print('=== start dCP =', dcp)
        s = solve(['P1', 'P2', 'P3'], dict(dCP=dcp))
        report(s)


def run_and_show(tag, **kw):
    import show
    s = solve(['P1', 'P2', 'P3'], kw)
    report(s); show.overlay(s, tag)
    return s
