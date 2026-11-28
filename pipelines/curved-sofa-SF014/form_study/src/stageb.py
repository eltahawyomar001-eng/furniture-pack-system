"""Stage b: refine cameras + form against whole outlines (sofa silhouette and
houndstooth chaise region in every photo), keeping the traced features as a
penalty so seams/welts stay where they are."""
import numpy as np
from scipy.optimize import minimize
import formmodel as FM
import render as RD
import fit as FT
from common import OUT

_LAB = {}


def photo_labels(n, scale):
    key = (n, scale)
    if key not in _LAB:
        import cv2
        z = np.load(OUT / f'labels_{n}.npz')
        w, h = int(round(FT.SIZES[n][0] * scale)), int(round(FT.SIZES[n][1] * scale))
        rs = lambda a: cv2.resize(a.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST).astype(bool)
        _LAB[key] = dict(sofa=rs(z['sofa']), chaise=rs(z['chaise']), valid=~rs(z['dc']))
    return _LAB[key]


def scores(cams, p, photos, scale=0.5):
    F = FM.Form(p)
    sl = RD.parts(F)
    out = {}
    for n in photos:
        V = RD.View(cams[n], FT.SIZES[n], scale)
        L = V.labels(sl)
        ph = photo_labels(n, scale)
        ms, mc = L > 0, L == RD.CHAISE
        out[n] = dict(iou_sofa=RD.iou(ms, ph['sofa'], ph['valid']), iou_chaise=RD.iou(mc, ph['chaise'], ph['valid']),
                      edge_sofa=RD.edge_dist(ms, ph['sofa'], ph['valid']) / scale,
                      edge_chaise=RD.edge_dist(mc, ph['chaise'], ph['valid']) / scale, L=L)
    return out


def refine(pr, x0, photos, maxfev=3000, scale=0.35, w_feat=0.01, verbose=True, vary=None):
    lo, hi = pr.bounds()
    best = [np.inf, None]

    def J(x):
        x = np.clip(x, lo, hi)
        try:
            cams, gl, p = pr.unpack(x)
            sc = scores(cams, p, photos, scale)
        except Exception:
            return 1e3
        r = pr.residuals(x)
        feat = np.sum(2 * (np.sqrt(1 + (r / 2) ** 2) - 1) * 4)          # soft_l1, f_scale 2
        j = sum(10 * (1 - s['iou_sofa']) + 10 * (1 - s['iou_chaise']) for s in sc.values()) + w_feat * feat
        if j < best[0]:
            best[0], best[1] = j, x.copy()
        return j

    j0 = J(x0)
    # scale variables so Powell's unit steps are meaningful
    sc = np.maximum(np.abs(x0) * 0.02, 1e-3)
    idx = np.arange(len(x0)) if vary is None else np.asarray(vary)
    def lift(y):
        x = x0.copy(); x[idx] += y * sc[idx]; return x
    res = minimize(lambda y: J(lift(y)), np.zeros(len(idx)), method='Powell',
                   options=dict(maxfev=maxfev, xtol=1e-2, ftol=1e-4))
    if verbose:
        print(f'  stage b: J {j0:.3f} -> {best[0]:.3f} ({res.nfev} evals)')
    return best[1]
