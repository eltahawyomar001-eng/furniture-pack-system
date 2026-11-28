"""Orthographic geometry from the fitted outer form, scaled to real mm:
plan outlines, a front elevation and vertical sections, all derived from the
same slice model the photo fit was scored on."""
import numpy as np
from shapely.geometry import Polygon, LineString, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
import formmodel as FM
import render as RD

PART_NAMES = {RD.CHAISE: 'chaise', RD.SEAT: 'seat', RD.BACK: 'back', RD.ARM: 'arm', RD.PLINTH: 'plinth'}


class Geo:
    def __init__(self, p, scale):
        """scale: multiply fitted mm (H = 750 basis) by this to get real mm"""
        self.F = FM.Form(p)
        self.p, self.k = p, scale
        self.F.chaise_outline()
        self.sl = RD.parts(self.F, step=8)
        # move to a datum: back line y = 0 (positive forwards), right arm outer face x = 0 (positive leftwards)
        self.T = lambda xy: np.column_stack([(FM.XR - xy[:, 0]) * scale, (FM.YB - xy[:, 1]) * scale])

    def by_part(self):
        """slices grouped per physical object (two seats, two backs, two arms, chaise, plinth);
        keys are (part type, object id)"""
        groups = {}
        for pid, z, xy, oid in self.sl:
            groups.setdefault((pid, oid), []).append((z * self.k, xy))
        return groups

    def plan(self):
        """widest outline of each part (union of its slices), in datum coordinates"""
        out = []
        for (pid, oid), ss in self.by_part().items():
            g = unary_union([Polygon(self.T(xy)).buffer(0) for _, xy in ss])
            out.append((pid, g))
        return out

    def footprint(self):
        """outer outline of the upholstery seen from above (small gaps between
        parts closed, largest piece kept)"""
        g = unary_union([g for pid, g in self.plan() if pid != RD.PLINTH]).buffer(40, join_style=1).buffer(-40, join_style=1)
        if g.geom_type != 'Polygon':
            g = max(g.geoms, key=lambda q: q.area)
        return Polygon(g.exterior)

    def elevation(self):
        """front view (looking from the front, towards the back): x (datum) vs z"""
        res = []
        for (pid, oid), ss in self.by_part().items():
            L, R = [], []
            for z, xy in sorted(ss, key=lambda t: t[0]):
                X = self.T(xy)[:, 0]
                L.append((X.max(), z)); R.append((X.min(), z))
            res.append((pid, Polygon(L + R[::-1]).buffer(0), min(self.T(xy)[:, 1].min() for _, xy in ss)))
        return res

    def section(self, x_cut):
        """vertical cut at datum x = x_cut: y (from the back line) vs z"""
        res = []
        for (pid, oid), ss in self.by_part().items():
            rows = []
            for z, xy in sorted(ss, key=lambda t: t[0]):
                g = Polygon(self.T(xy)).buffer(0)
                ln = LineString([(x_cut, -5000), (x_cut, 5000)])
                it = g.intersection(ln)
                if it.is_empty:
                    continue
                segs = [it] if it.geom_type == 'LineString' else [q for q in getattr(it, 'geoms', []) if q.geom_type == 'LineString']
                for sgm in segs:
                    ys = [c[1] for c in sgm.coords]
                    rows.append((z, min(ys), max(ys)))
            if not rows:
                continue
            # split into connected runs by y overlap (a cut can cross the ring twice)
            polys = []
            rows.sort()
            zs = sorted(set(r[0] for r in rows))
            bands = []
            for z in zs:
                for r in [r for r in rows if r[0] == z]:
                    for b in bands:
                        if b[-1][0] < z and not (r[2] < b[-1][1] - 30 or r[1] > b[-1][2] + 30):
                            b.append(r); break
                    else:
                        bands.append([r])
            for b in bands:
                if len(b) < 2:
                    continue
                pts = [(r[1], r[0]) for r in b] + [(r[2], r[0]) for r in b[::-1]]
                polys.append(Polygon(pts).buffer(0))
            res.append((pid, polys))
        return res

    def dims(self):
        F, p, k = self.F, self.p, self.k
        fp = self.footprint()
        bridge = p.get('Lbr', 0) * k
        x0, y0, x1, y1 = fp.bounds
        ch = Polygon(self.T(F.chaise_outline())).buffer(0)
        cx0, cy0, cx1, cy1 = ch.bounds
        return dict(
            W=x1 - x0, D=y1 - y0, H=FM.H * k, arm_h=p['Ha'] * k, seat_h=p['hs'] * k, chaise_h=p['hc'] * k,
            crease_h=p['zc'] * k, plinth_h=p['hp'] * k, welt_h=p['hw'] * k,
            C_width=p['WC'] * k, C_depth=p['DC'] * k, arm_w=p['Ta'] * k, ring_w=p['TaR'] * k, back_t=p['bt'] * k,
            C_seat_w=(p['WC'] - p['Ta']) * k, C_seat_d=(p['DC'] - p['bt']) * k,
            B_back_arc=np.radians(p['thB']) * p['RB'] * k, B_back_R=p['RB'] * k, B_angle=p['thB'],
            B_front=float(np.linalg.norm(F.CF - F.JF)) * k,
            B_seat_back=np.radians(min(F.phCP, F.phAB) - 90) * (p['RB'] - p['bt']) * k,
            chaise_line_past_seam=max(-p['dCP'], 0) * k,
            ring_R_out=p['RO'] * k, ring_R_in=(p['RO'] - p['TaR']) * k,
            chaise_w=cx1 - cx0, chaise_d=cy1 - cy0, chaise_side=float(np.linalg.norm(F.CF - F.CP)) * k,
            chaise_area_m2=ch.area / 1e6, chaise_front_from_C_front=cy1 - p['DC'] * k, armback_straight=bridge,
        )
