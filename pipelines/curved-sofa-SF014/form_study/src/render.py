"""Fast label renderer for the outer form: every part is a stack of horizontal
slices (plan outline inset by its section profile at that height); each slice
is filled with OpenCV and z-tested with the exact depth of its plane, so
occlusion between parts (ring arm in front of the chaise, etc.) is right."""
import math
import numpy as np
import cv2
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import formmodel as FM

SOFA, CHAISE, SEAT, BACK, ARM, PLINTH = 1, 2, 3, 4, 5, 6
NAMES = {CHAISE: 'chaise', SEAT: 'seat', BACK: 'back', ARM: 'arm', PLINTH: 'plinth'}


def corner(t, r, depth=None):
    """inset of a rounded edge, t = distance from the edge plane, r = radius"""
    depth = r if depth is None else depth
    if t >= r:
        return 0.0
    return depth / r * (r - math.sqrt(max(r * r - (r - t) ** 2, 0.0)))


def prof_seat(z0, z1, rt=70, rb=30):
    return lambda z: max(corner(z1 - z, rt), corner(z - z0, rb))


def prof_back(z0, z1, rt=120):
    return lambda z: max(corner(z1 - z, rt), corner(z - z0, 25))


def prof_arm(z0, zc, z1, cdep=45):
    def f(z):
        if z < zc:
            r = min(80, (zc - z0) / 2)
            return max(corner(z - z0, r, cdep), corner(zc - z, r, cdep))
        r = min(130, (z1 - zc) / 2)
        return max(corner(z - zc, r, cdep), corner(z1 - z, r))
    return f


def levels(z0, z1, step):
    n = max(2, int(math.ceil((z1 - z0) / step)) + 1)
    return np.linspace(z0, z1, n)


def parts(F, step=22):
    p = F.p
    XR, YB, H = FM.XR, FM.YB, FM.H
    xj = F.xj
    ch = Polygon(F.chaise_outline()).buffer(0)
    ri = p['RO'] - p['TaR']
    cseat = box(xj + 6, YB - p['DC'], XR - p['Ta'], YB - p['bt'])
    bi = F.back_arc(p['RB'] - p['bt'])
    bpoly = [tuple(F.JF), (xj, YB - p['bt'])] + [tuple(q) for q in bi[bi[:, 0] >= F.CP[0] - 1]] + [tuple(F.CP), tuple(F.CF)]
    bseat = Polygon(bpoly).buffer(0).difference(ch.buffer(6)).buffer(0)
    cback = box(xj, YB - p['bt'], XR - p['Ta'] + 30, YB)
    bback = Polygon(np.vstack([F.back_arc(p['RB']), F.back_arc(p['RB'] - p['bt'])[::-1]])).buffer(0)
    carm = box(XR - p['Ta'], YB - p['DC'] - p['dA'], XR, YB)
    ring = Polygon(np.vstack([F.ring_arc(p['RO'], a1=F.aEo, n=120), F.ring_arc(ri, n=120)[::-1]])).buffer(0)
    if p.get('Lbr', 0) > 1:
        nb = FM.U(F.phAB)
        ring = ring.union(Polygon([F.Pb, F.Pt + 2 * F.tAB, F.Pt + 2 * F.tAB - p['TaR'] * nb, F.Pb - p['TaR'] * nb])).buffer(0)
    rnd = lambda g, r: g.buffer(-r, join_style=1).buffer(r, join_style=1)      # round convex plan corners
    ch, cseat, bseat = rnd(ch, 60), rnd(cseat, 50), rnd(bseat, 50)
    carm, ring = rnd(carm, 90), rnd(ring, min(90, 0.45 * p['TaR']))
    cd = p.get('cdep', 35)
    out = [(CHAISE, ch, prof_seat(p['hp'], p['hc'], 110, 70), p['hp'], p['hc']),
           (SEAT, cseat, prof_seat(p['hp'], p['hs']), p['hp'], p['hs']),
           (SEAT, bseat, prof_seat(p['hp'], p['hs']), p['hp'], p['hs']),
           (BACK, cback, prof_back(p['hp'], H), p['hp'], H),
           (BACK, bback, prof_back(p['hp'], H), p['hp'], H),
           (ARM, carm, prof_arm(p['hp'], p['zc'], p['Ha'], cd), p['hp'], p['Ha']),
           (ARM, ring, prof_arm(p['hp'], p['zc'], p['Ha'], cd), p['hp'], p['Ha'])]
    plinth = unary_union([g for _, g, _, _, _ in out]).buffer(-50)
    slices = []
    for oid, (pid, g, prof, z0, z1) in enumerate(out):
        g = g.simplify(1.5)
        for z in levels(z0, z1, step):
            d = prof(z)
            s = g.buffer(-d, join_style=1, quad_segs=4) if d > 0.5 else g
            for q in ([s] if s.geom_type == 'Polygon' else list(getattr(s, 'geoms', []))):
                if q.is_empty or q.area < 50:
                    continue
                slices.append((pid, z, np.asarray(q.exterior.coords), oid))
    for z in (0.0, p['hp'] * 0.5, p['hp']):
        for q in ([plinth] if plinth.geom_type == 'Polygon' else list(plinth.geoms)):
            slices.append((PLINTH, z, np.asarray(q.exterior.coords), len(out)))
    return slices


class View:
    def __init__(self, cam, size, scale=0.5):
        self.cam, self.size, self.s = np.asarray(cam, float), size, scale
        f, rv, t = cam[0], cam[1:4], cam[4:7]
        self.R, _ = cv2.Rodrigues(np.asarray(rv, float))
        self.t = np.asarray(t, float)
        self.C = -self.R.T @ self.t
        w, h = int(round(size[0] * scale)), int(round(size[1] * scale))
        self.w, self.h = w, h
        u = (np.arange(w) + 0.5) / scale
        v = (np.arange(h) + 0.5) / scale
        xn = (u[None, :] - size[0] / 2) / f
        yn = (v[:, None] - size[1] / 2) / f
        self.dz = self.R[0, 2] * xn + self.R[1, 2] * yn + self.R[2, 2]

    def project(self, X):
        c = X @ self.R.T + self.t
        f = self.cam[0]
        return np.column_stack([(f * c[:, 0] / c[:, 2] + self.size[0] / 2) * self.s,
                                (f * c[:, 1] / c[:, 2] + self.size[1] / 2) * self.s])

    def labels(self, slices):
        Z = np.full((self.h, self.w), np.inf)
        L = np.zeros((self.h, self.w), np.uint8)
        scratch = np.zeros((self.h, self.w), np.uint8)
        for pid, z, xy, *_ in slices:
            uv = self.project(np.column_stack([xy, np.full(len(xy), z)]))
            x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, self.w - 1), min(y1, self.h - 1)
            if x1 < x0 or y1 < y0:
                continue
            sub = scratch[y0:y1 + 1, x0:x1 + 1]
            sub[:] = 0
            cv2.fillPoly(sub, [np.round((uv - [x0, y0]) * 4).astype(np.int32)], 1, shift=2)
            m = sub.astype(bool)
            if not m.any():
                continue
            dz = self.dz[y0:y1 + 1, x0:x1 + 1]
            depth = np.where(m, (z - self.C[2]) / np.where(np.abs(dz) < 1e-9, -1e-9, dz), np.inf)
            zz = Z[y0:y1 + 1, x0:x1 + 1]
            win = m & (depth < zz) & (depth > 0)
            zz[win] = depth[win]
            L[y0:y1 + 1, x0:x1 + 1][win] = pid
        return L


def iou(a, b, valid):
    a, b = a & valid, b & valid
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def edge_dist(a, b, valid):
    """mean symmetric distance (px at this scale) between the two outlines"""
    def bnd(m):
        m8 = m.astype(np.uint8)
        return (m8 - cv2.erode(m8, np.ones((3, 3), np.uint8))).astype(bool) & valid
    ea, eb = bnd(a), bnd(b)
    if not ea.any() or not eb.any():
        return 99.0
    da = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 3)
    db = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, 3)
    return float((da[ea].mean() + db[eb].mean()) / 2)
