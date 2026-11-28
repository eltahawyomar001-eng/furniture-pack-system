"""Joint fit: three cameras + glide positions + outer-form parameters, by
robust least squares on the hand-traced features (observations.py).

Camera: pinhole, principal point at the image centre (assumed: the product
images look uncropped), focal f in px, OpenCV rotation vector + translation.
"""
import json, math, sys
import numpy as np
import cv2
from scipy.optimize import least_squares
import formmodel as FM
from observations import OBS
from common import OUT, load

SIZES = {'P1': (1350, 1080), 'P2': (1280, 1024), 'P3': (1290, 1032)}
GLIDES = ['G1', 'G2', 'G5']


def project(cam, X, size):
    f, rv, t = cam[0], cam[1:4], cam[4:7]
    R, _ = cv2.Rodrigues(np.asarray(rv, float))
    c = np.asarray(X, float) @ R.T + t
    w, h = size
    z = np.maximum(c[:, 2], 1.0)
    return np.column_stack([f * c[:, 0] / z + w / 2, f * c[:, 1] / z + h / 2]), c[:, 2]


def cam_from_old(c):
    """REV-A photo_fit camera (yaw/pitch/roll, rows right/up/fwd) -> OpenCV."""
    yaw, pitch, roll = (math.radians(c[k]) for k in ('yaw_deg', 'pitch_deg', 'roll_deg'))
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    fwd = np.array([cp * sy, cp * cy, -sp]); right = np.array([cy, -sy, 0.0]); up = np.cross(right, fwd)
    cr, sr = math.cos(roll), math.sin(roll)
    r2, u2 = cr * right + sr * up, -sr * right + cr * up
    R = np.stack([r2, -u2, fwd])
    rv, _ = cv2.Rodrigues(R)
    return np.r_[c['f'], rv.ravel(), -R @ np.array(c['pos'])]


def floor_point(cam, uv, size):
    f, rv, t = cam[0], cam[1:4], cam[4:7]
    R, _ = cv2.Rodrigues(np.asarray(rv, float))
    C = -R.T @ t
    d = R.T @ np.array([(uv[0] - size[0] / 2) / f, (uv[1] - size[1] / 2) / f, 1.0])
    s = -C[2] / d[2]
    return (C + s * d)[:2]


class Problem:
    def __init__(self, photos, free, fixed=None):
        self.photos = photos
        self.free = free
        self.fixed = dict(FM.P0, **(fixed or {}))

    def unpack(self, x):
        cams = {n: x[7 * i:7 * i + 7] for i, n in enumerate(self.photos)}
        k = 7 * len(self.photos)
        gl = {g: np.r_[x[k + 2 * i:k + 2 * i + 2], 0.0] for i, g in enumerate(GLIDES)}
        k += 2 * len(GLIDES)
        p = dict(self.fixed)
        p.update({n: x[k + i] for i, n in enumerate(self.free)})
        return cams, gl, p

    def bounds(self):
        n = 7 * len(self.photos) + 2 * len(GLIDES)
        lo = [-np.inf] * n + [FM.BOUNDS[k][0] for k in self.free]
        hi = [np.inf] * n + [FM.BOUNDS[k][1] for k in self.free]
        return np.array(lo), np.array(hi)

    def pack(self, cams, gl, p):
        return np.r_[np.concatenate([cams[n] for n in self.photos]),
                     np.concatenate([gl[g][:2] for g in GLIDES]), [p[n] for n in self.free]]

    def residuals(self, x, detail=False):
        cams, gl, p = self.unpack(x)
        feats = FM.Form(p).features()
        res, rows = [], []
        for n in self.photos:
            for name, (kind, pts, sig) in OBS[n].items():
                X = gl[name][None] if name in GLIDES else feats[name]
                uv, z = project(cams[n], X, SIZES[n])
                obs = np.asarray(pts, float)
                if kind == 'pt':
                    r = (uv[0] - obs[0]) / sig
                    res += list(r); rows.append((n, name, float(np.hypot(*(uv[0] - obs[0])))))
                else:
                    # point-to-polyline distance (exact projection onto each segment)
                    a, b = uv[:-1], uv[1:]
                    ab = b - a
                    L2 = np.maximum((ab ** 2).sum(1), 1e-9)
                    t = np.clip(((obs[:, None, :] - a[None]) * ab[None]).sum(2) / L2[None], 0, 1)
                    q = a[None] + t[..., None] * ab[None]
                    d = q - obs[:, None, :]
                    j = np.argmin((d ** 2).sum(2), 1)
                    dd = d[np.arange(len(obs)), j]
                    res += list((dd / sig).ravel())
                    rows += [(n, name, float(np.hypot(*v))) for v in dd]
        # weak priors keep unobservable params near sensible values
        pri = [(p['dA'] - 0) / 80, (p['TaR'] - p['Ta']) / 60, (p['wi'] - 60) / 40, (p['hs'] - p['hc']) / 80,
               ]
        # glides sit under the upholstery: G1/G2 about 100 mm inside the chaise outline,
        # G5 under the right arm's front-inner corner
        F = FM.Form(p)
        from shapely.geometry import Polygon, Point
        ch = Polygon(F.chaise_outline()).buffer(0)
        for g in ('G1', 'G2'):
            d = ch.exterior.distance(Point(gl[g][:2])) * (1 if ch.contains(Point(gl[g][:2])) else -1)
            pri.append((d - 100) / 40)
        g5 = np.array([FM.XR - p['Ta'] + 60, FM.YB - p['DC'] - p['dA'] + 60])
        pri += list((gl['G5'][:2] - g5) / 50)
        res += list(pri)
        return (np.array(res), rows) if detail else np.array(res)


def init_cam_pnp(name, pairs, size):
    obj = np.array([a for a, _ in pairs], float); img = np.array([b for _, b in pairs], float)
    best = None
    for f in np.linspace(600, 4000, 69):
        K = np.array([[f, 0, size[0] / 2], [0, f, size[1] / 2], [0, 0, 1]])
        ok, rv, t = cv2.solvePnP(obj, img, K, None, flags=cv2.SOLVEPNP_SQPNP)
        if not ok:
            continue
        rv, t = cv2.solvePnPRefineLM(obj, img, K, None, rv, t)
        e = np.linalg.norm(cv2.projectPoints(obj, rv, t, K, None)[0].reshape(-1, 2) - img, axis=1).mean()
        if t.ravel()[2] > 0 and (best is None or e < best[0]):
            best = (e, np.r_[f, rv.ravel(), t.ravel()])
    print(f'  PnP init {name}: f={best[1][0]:.0f} mean err {best[0]:.1f}px')
    return best[1]
