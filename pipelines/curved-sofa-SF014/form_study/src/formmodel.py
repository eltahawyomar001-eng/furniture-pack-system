"""Parametric outer form of the SF-014 (finished upholstery, not the frame).

Frame: x to the right, y to the back, z up, mm. The C module's back-right
corner is pinned at (XR, YB) = (3400, 1600) and the floor is z = 0; the
overall width and depth are OUTPUTS, so the published 3400 x 1600 can be
tested instead of imposed. Back height H = 750 sets the scale during the fit
(swapped for the trusted dimension at the end).

Plan construction
  C   rectangle: right arm outer face x = XR, back y = YB, front y = YB - DC,
      B/C joint plane x = XR - WC (square to the back).
  B   back = arc of radius RB tangent to C's back at the joint, spanning thB
      degrees; B front = straight line from the joint front corner JF to CF.
  A   ring arm-back: outer radius RO, tangent to B's back at the A/B seam
      (angle phAB = 90 + thB), running on to its front end at angle aE.
  Ch  chaise: hugged by the ring's inner face from the A/B seam to the ring
      end, then a free front curve (cubic Bezier, handles h1/h2) to CF, then
      a straight right side from CF back to the A/B seam at the back.
"""
import math
import numpy as np

XR, YB, H = 3400.0, 1600.0, 750.0

NAMES = ['WC', 'DC', 'Ta', 'dA', 'bt', 'RB', 'thB', 'RO', 'aE', 'TaR', 'ex', 'ey', 'ca', 'cb',
         'Ha', 'hs', 'hw', 'hc', 'hcw', 'zc', 'hp', 'wi', 'dCP', 'Lbr', 'dEo', 'cdep']
# start values: the REV-A layout (old model.py), re-expressed in this construction
BOUNDS = dict(WC=(800, 1700), DC=(750, 1200), Ta=(180, 350), dA=(-100, 150), bt=(150, 400),
              RB=(1500, 30000), thB=(2, 45), RO=(600, 1300), aE=(200, 290), TaR=(180, 350),
              ex=(-600, 900), ey=(-900, 600), ca=(300, 1400), cb=(300, 1400), Ha=(600, 800),
              hs=(380, 520), hw=(330, 480), hc=(380, 520), hcw=(300, 480), zc=(250, 450),
              hp=(20, 180), wi=(10, 260), dCP=(-200, 1500), Lbr=(0, 1200), dEo=(-40, 40), cdep=(10, 90))
P0 = dict(WC=1200, DC=950, Ta=270, dA=0, bt=260, RB=8316, thB=9.9, RO=930, aE=240, TaR=270,
          ex=0, ey=0, ca=690, cb=560, Ha=750, hs=450, hw=400, hc=450, hcw=380,
          zc=342, hp=60, wi=60, dCP=700, Lbr=0, dEo=0, cdep=35)


def U(a):
    return np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])


def bez(p0, p1, p2, p3, n=60):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3


class Form:
    def __init__(self, p):
        self.p = p = dict(p)
        self.xj = XR - p['WC']
        self.CB = np.array([self.xj, YB - p['RB']])
        self.phAB = 90 + p['thB']
        # A/B seam at the end of B's back arc; the arm-back then runs straight on
        # (tangent) for Lbr before curving round the chaise with outer radius RO
        self.tAB = U(self.phAB + 90)
        self.Pb = self.CB + p['RB'] * U(self.phAB)
        self.Pt = self.Pb + p['Lbr'] * self.tAB
        self.OC = self.Pt - p['RO'] * U(self.phAB)
        self.JF = np.array([self.xj, YB - p['DC']])
        self.EC = self.OC + np.array([p['ex'], p['ey']])
        # aim point of the chaise's straight side: on B's back-inner arc (extended past
        # the A/B seam when dCP < 0), dCP mm to the right of the seam. The chaise is
        # clipped by the arm-back, so this only sets the line of the straight side.
        self.phCP = self.phAB - math.degrees(p['dCP'] / (p['RB'] - p['bt']))
        self.CP = self.CB + (p['RB'] - p['bt']) * U(self.phCP)
        ri = p['RO'] - p['TaR']
        self.REi = self.OC + ri * U(p['aE'])
        self.aEo = p['aE'] + p.get('dEo', 0)
        self.REo = self.OC + p['RO'] * U(self.aEo)
        # straight right side: tangent from CP to the ellipse, on the right
        t = np.linspace(0, 2 * np.pi, 1440, endpoint=False)
        E = self.EC + np.column_stack([p['ca'] * np.cos(t), p['cb'] * np.sin(t)])
        ang = np.arctan2(E[:, 1] - self.CP[1], E[:, 0] - self.CP[0])
        rel = (ang - math.atan2(self.EC[1] - self.CP[1], self.EC[0] - self.CP[0]) + np.pi) % (2 * np.pi) - np.pi
        k = int(np.argmax(rel))                      # right-hand tangent (towards the front-right)
        self.CF = E[k]
        self.E, self.Et, self.kT = E, t, k

    # ---------- plan outlines ----------
    def ring_arc(self, r, a0=None, a1=None, n=80):
        a0 = self.phAB if a0 is None else a0
        a1 = self.p['aE'] if a1 is None else a1
        return np.array([self.OC + r * U(a) for a in np.linspace(a0, a1, n)])

    def back_arc(self, r, n=40):
        return np.array([self.CB + r * U(a) for a in np.linspace(90, self.phAB, n)])

    def chaise_outline(self):
        p = self.p
        ri = p['RO'] - p['TaR']
        # angle on the ring where the chaise's straight side starts (CP is on B's back-inner arc;
        # the ring inner face starts at the A/B seam)
        from shapely.geometry import Polygon, Point
        from shapely.ops import unary_union
        hull = Polygon(np.vstack([self.E, [self.CP]])).convex_hull
        # inside of the arm-back: fan from the ellipse centre over the back-inner path
        inner = np.vstack([[self.CP], [self.Pt - p['TaR'] * U(self.phAB)], self.ring_arc(ri, n=120), [self.EC]])
        fill = Polygon(inner).buffer(0)
        d = (self.CF - self.CP) / np.linalg.norm(self.CF - self.CP)
        nrm = np.array([-d[1], d[0]])
        if np.dot(self.EC - self.CP, nrm) < 0:
            nrm = -nrm
        half = Polygon([self.CP - 4000 * d, self.CP + 4000 * d, self.CP + 4000 * d + 6000 * nrm, self.CP - 4000 * d + 6000 * nrm])
        ring = Polygon(np.vstack([self.ring_arc(p['RO'] + 400, a1=self.aEo, n=160), self.ring_arc(ri - 8, n=160)[::-1]]))
        bridge = Polygon([self.Pb + 400 * U(self.phAB), self.Pt + 400 * U(self.phAB),
                          self.Pt - (p['TaR'] + 8) * U(self.phAB), self.Pb - (p['TaR'] + 8) * U(self.phAB)])
        back = Polygon(np.vstack([self.back_arc(p['RB'] + 400), self.back_arc(p['RB'] - p['bt'] - 8)[::-1]]))
        g = unary_union([hull, fill]).intersection(half).difference(unary_union([ring, bridge, back])).buffer(0)
        if g.geom_type != 'Polygon':
            g = max(g.geoms, key=lambda q: q.area)
        self.chaise_poly = g
        return np.array(g.exterior.coords)

    # ---------- named 3D features ----------
    def features(self):
        p = self.p
        xj, crown = self.xj, 0.35 * p['bt']
        f = {}
        f['bc_back_top'] = np.array([[xj, YB - crown, H]])
        ab = self.CB + (p['RB'] - crown) * U(self.phAB)
        f['ab_back_top'] = np.array([[ab[0], ab[1], H]])
        f['bc_seatback'] = np.array([[xj, YB - p['bt'], p['hs'] - 20]])
        f['bc_welt'] = np.array([[xj, YB - p['DC'] + 10, p['hw']]])
        f['bc_seamtop'] = np.array([[xj, y, p['hs']] for y in np.linspace(YB - p['bt'], YB - p['DC'] + 30, 30)])
        f['c_welt'] = np.array([[x, YB - p['DC'] + 10, p['hw']] for x in np.linspace(xj, XR - p['Ta'], 40)])
        f['c_bottom'] = np.array([[x, YB - p['DC'] + 5, p['hp']] for x in np.linspace(xj, XR - p['Ta'], 40)])
        bl = np.array([self.JF + (self.CF - self.JF) * t for t in np.linspace(0, 1, 40)])
        f['b_welt'] = np.column_stack([bl, np.full(40, p['hw'])])
        f['b_bottom'] = np.column_stack([bl, np.full(40, p['hp'])])
        cs = np.array([self.CP + (self.CF - self.CP) * t for t in np.linspace(0, 1, 40)])
        f['chaise_side'] = np.column_stack([cs, np.full(40, p['hc'])])
        cd = p.get('cdep', 35)
        rc = self.ring_arc(p['RO'] - cd, a1=self.aEo)
        f['ring_crease'] = np.column_stack([rc, np.full(len(rc), p['zc'])])
        aw = p['aE'] + p.get('dEo', 0) * (1 - p['wi'] / p['TaR'])
        rw = self.ring_arc(p['RO'] - p['wi'], a1=aw)
        f['ring_welt'] = np.column_stack([rw, np.full(len(rw), p['Ha'] - 15)])
        f['c_arm_crease_out'] = np.array([[XR - cd, YB - p['DC'] - p['dA'] + 60, p['zc']]])
        e = self.OC + (p['RO'] - p['wi']) * U(aw)
        f['ring_end_top'] = np.array([[e[0], e[1], p['Ha'] - 15]])
        e = self.OC + (p['RO'] - cd) * U(self.aEo)
        f['ring_end_crease'] = np.array([[e[0], e[1], p['zc']]])
        f['c_welt_end'] = np.array([[XR - p['Ta'], YB - p['DC'] + 10, p['hw']]])
        f['c_arm_top_front'] = np.array([[XR - p['Ta'] / 2, YB - p['DC'] - p['dA'] + 70, p['Ha']]])
        f['c_seatback'] = np.array([[x, YB - p['bt'], p['hs'] - 20] for x in np.linspace(xj, XR - p['Ta'], 40)])
        f['c_back_top'] = np.array([[x, YB - 50, H - 15] for x in np.linspace(xj, XR - p['Ta'], 40)])
        bb = self.back_arc(p['RB'] - 50)
        f['b_back_top'] = np.column_stack([bb, np.full(len(bb), H - 15)])
        bs = np.array([self.CB + (p['RB'] - p['bt']) * U(a) for a in np.linspace(90, self.phCP, 40)])
        f['b_seatback'] = np.column_stack([bs, np.full(len(bs), p['hs'] - 20)])
        # front of the ellipse from straight ahead of the ring end round to the tangent point
        k, n = self.kT, len(self.E)
        a0 = math.degrees(math.atan2(self.REi[1] - self.EC[1], self.REi[0] - self.EC[0])) % 360
        idx = [(k - j) % n for j in range(n)]
        arc = [i for i in idx if ((math.degrees(self.Et[i]) - a0) % 360) < ((math.degrees(self.Et[k]) - a0) % 360)]
        fr = self.E[arc[::-1]] if arc else self.E[[k]]
        f['chaise_welt'] = np.column_stack([fr, np.full(len(fr), p['hcw'])])
        return f

    def summary(self):
        p = self.p
        ch = self.chaise_outline()
        ring_out = self.ring_arc(p['RO'], n=200)
        xs = np.r_[ring_out[:, 0], ch[:, 0], XR]
        ys = np.r_[ring_out[:, 1], ch[:, 1], YB - p['DC'] - p['dA']]
        return dict(W=XR - xs.min(), D=YB - ys.min(), dCP=p['dCP'],
                    B_back_arc=math.radians(p['thB']) * p['RB'],
                    B_front=float(np.linalg.norm(self.CF - self.JF)),
                    C_seat=p['WC'] - p['Ta'],
                    chaise_side=float(np.linalg.norm(self.CF - self.CP)))
