"""Full form-finding pipeline:
  1. stage a  - cameras + glides + form from traced features (multi-start)
  2. stage b  - refine against whole outlines (sofa + chaise) in each photo
  3. leave-one-out - refit on two photos, freeze the form, solve only the
     third photo's camera, score the third photo (held-out test)
Writes out/final.pkl and out/loo.json."""
import json, pickle, sys
import numpy as np
from scipy.optimize import least_squares, minimize
import formmodel as FM
import fit as FT
import run_fit as R
import stageb as SB
from common import OUT

ALL = ['P1', 'P2', 'P3']


def start_from(prev):
    p0 = {k: v for k, v in prev['p'].items() if k in FM.P0}
    return p0, {k: v.copy() for k, v in prev['cams'].items()}, {k: v.copy() for k, v in prev['gl'].items()}


def stage_a(photos, p0, cams, gl, starts):
    best = None
    for kw in starts:
        q = dict(p0, **kw)
        s = R.solve(photos, q, cams={n: cams[n] for n in photos}, gl=gl)
        if best is None or s['cost'] < best['cost']:
            best = s
    return best


def stage_b(photos, s, maxfev=1500):
    pr = FT.Problem(photos, R.FREE, s['p'])
    x0 = pr.pack(s['cams'], s['gl'], s['p'])
    nshape = len(R.FREE)
    x = SB.refine(pr, x0, photos, maxfev=2000, vary=np.arange(len(x0) - nshape, len(x0)))   # form only
    x = SB.refine(pr, x, photos, maxfev=maxfev)                                              # then everything
    cams, gl, p = pr.unpack(x)
    r, rows = pr.residuals(x, detail=True)
    return dict(cams=cams, gl=gl, p=p, rows=rows, cost=0.5 * float(np.sum(r ** 2)))


def solve_camera_only(n, p, cam0, gl):
    """held-out photo: form frozen, only this photo's camera is solved"""
    pr = FT.Problem([n], [], p)
    x0 = pr.pack({n: cam0}, gl, p)
    k = 7
    def res(c):
        x = x0.copy(); x[:k] = c
        return pr.residuals(x)
    sol = least_squares(res, x0[:k], loss='soft_l1', f_scale=2.0, x_scale='jac', max_nfev=3000)
    c = sol.x
    # then the outline, still camera only
    sc = np.maximum(np.abs(c) * 0.02, 1e-3)
    def J(y):
        cc = c + y * sc
        s = SB.scores({n: cc}, p, [n], 0.35)[n]
        x = x0.copy(); x[:k] = cc
        r = pr.residuals(x)
        return 10 * (1 - s['iou_sofa']) + 10 * (1 - s['iou_chaise']) + 0.01 * np.sum(2 * (np.sqrt(1 + (r / 2) ** 2) - 1) * 4)
    m = minimize(J, np.zeros(k), method='Powell', options=dict(maxfev=800, xtol=1e-2, ftol=1e-4))
    return c + m.x * sc


def table(s, photos, scale=1.0):
    sc = SB.scores(s['cams'], s['p'], photos, scale)
    return {n: {k: round(float(v), 3) for k, v in d.items() if k != 'L'} for n, d in sc.items()}


if __name__ == '__main__':
    prev = pickle.load(open(OUT / sys.argv[1], 'rb')) if len(sys.argv) > 1 else pickle.load(open(OUT / 'fit_b0.pkl', 'rb'))
    p0, cams, gl = start_from(prev)
    starts = [dict(), dict(dCP=max(p0['dCP'] - 200, 0)), dict(dCP=p0['dCP'] + 200)]
    print('== full fit, stage a'); sa = stage_a(ALL, p0, cams, gl, starts); R.report(sa)
    print('== full fit, stage b'); sb = stage_b(ALL, sa); R.report(sb)
    full = dict(sb, scores=table(sb, ALL))
    print(json.dumps(full['scores'], indent=1))
    pickle.dump(full, open(OUT / 'final.pkl', 'wb'))
    loo = {}
    for h in ALL:
        tr = [n for n in ALL if n != h]
        print(f'== leave out {h}: fit on {tr}')
        a = stage_a(tr, p0, cams, gl, starts)
        b = stage_b(tr, a)
        camh = solve_camera_only(h, b['p'], sb['cams'][h], b['gl'])
        test = table(dict(b, cams=dict(b['cams'], **{h: camh})), [h])[h]
        fitted = table(b, tr)
        loo[h] = dict(train=tr, test=test, fitted=fitted, p={k: float(v) for k, v in b['p'].items()},
                      summary={k: float(v) for k, v in FM.Form(b['p']).summary().items()})
        print('  held-out', h, test, ' summary', {k: round(v) for k, v in loo[h]['summary'].items()})
        pickle.dump(dict(b, cams=dict(b['cams'], **{h: camh})), open(OUT / f'loo_{h}.pkl', 'wb'))
    json.dump(loo, open(OUT / 'loo.json', 'w'), indent=1)
