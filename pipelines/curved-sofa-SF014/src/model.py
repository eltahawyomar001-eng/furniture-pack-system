"""SF-14 red curved sofa, three modules. Prototype from the SoftZ SF-014 photos.

REV-C (2026-11-19): REV-B plus the reference details found missing by the
owner and by the independent form checker (harness/, SPEC.md):
  - the rolled outer section (upper roll, crease, lower band) runs round the
    whole back: A arm-back, B back, C back, the C rear corner and the C arm;
  - the crease stops CUFF behind both arm end faces (measured in two photos),
    the end face is one full panel;
  - module seams on the backs read as channels (rounded back ends).
The back frame layout (formers, bearers) is chosen by the CP-SAT model in
layout_or.py and cross-checked in harness/or_crosscheck.py.

REV-B: the outer form is the one approved on 2026-11-19 from the photo form study
(form_study/, three cameras + the finished form fitted jointly to all three SoftZ
photos, held-out tested), scaled so the overall width = 3400. See
form_study/SF14_reference_analysis.pdf. Every plan number below comes from
build/form_rev_b.json (form_study/src/export_rev_b.py), rounded to 0.1 mm.

Coordinates mm: x across (left -> right seen from the front), y front -> rear,
z up from the floor. Finished envelope 3400 x 2419 x 720 (SoftZ publishes
340 x 160 x 75; the photos give the depth 2.2-2.5 m - see the release notes).

Modules
  A  chaise: half-moon houndstooth seat inside an arm-back that runs straight on
     from the middle back, then rolls round the chaise (ring)
  B  middle: wedge seat + curved back (R1794, 44.5 deg)
  C  straight right: seat + back + rolled end arm

Arm rule (lesson from the BLC chair): the rolled arm is built in wood as
base plate -> lower formers -> crease plate -> upper formers -> top plate,
every joint a CNC tab in a CNC mortise, so the frame itself is the double
roll. Both rolled ends (A arm-back and C arm) use one section, ARM_*; the
backs (B, C) carry the same rolled rear on lower and upper back formers.
"""
import math, json
from pathlib import Path
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
from shapely import affinity

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'C'
ISSUE_DATE = '2026-11-19'
OWNER = 'صاحب المشروع'
STATUS = 'مقاسات من الصور - للعينة'
PREFIX = 'SF14'

P = dict(W=3400., D=2419., H=720., t=18., ts=4., layers=2, tool_d=6.,
         sheet_w=2440., sheet_h=1220., gap=15.,
         glide=60., base_z=60., seat_h=411., chaise_h=442., crease=353.,
         Ta=254., DR=972., dgap=10.,
         joint=12., back_seat=260., back_rake=12., foam_back=70., seat_foam=140.,
         ply_density=620., thin_density=600.)
t = P['t']
SK = P['ts'] * P['layers']                     # skin pack thickness, 2 x 4 mm
P['base_top'] = P['base_z'] + t                # 78
P['deck_top'] = P['seat_h'] - P['seat_foam']   # 271
P['deck_z'] = P['deck_top'] - t                # 253
P['chaise_foam'] = P['chaise_h'] - P['deck_top']   # 171
RELIEF = P['tool_d'] / 2 + 0.2                 # dog-bone radius
INSET = 10.                                    # end formers sit 10 mm inside plate edges
FIT = 0.25                                     # mortise clearance per side

# frame heights (z of plate bottoms); finished tops are 45 mm of foam above the top plates
BASE_TOP = P['base_top']
CREASE_Z = (P['crease'] - 11, P['crease'] + 7)                  # 342, 360: crease line 7 below the plate top (as REV-A)
TOP_Z = (P['H'] - 45 - t, P['H'] - 45)                         # 657, 675


def U(a):
    a = math.radians(a)
    return (math.cos(a), math.sin(a))


def add2(p, q, k=1.0):
    return (p[0] + k * q[0], p[1] + k * q[1])


# ---------------------------------------------------------------- plan layout (approved form)
# Back line: C straight (y = D) -> B arc (centre CM, outer radius RM, TH degrees)
# -> A/B seam at AJ -> A arm-back runs straight on (tangent) for L_STRAIGHT ->
# ring (centre OC, outer radius RO) round the chaise to its end face, which is cut
# on the line from the outer corner at AE_OUT to the inner corner at AE_IN.
XRM = 2074.0                                   # B/C joint plane x
CM = (2074.0, 625.2)
RM = 1793.7
TH = 44.5
AJ = 90 + TH                                   # A/B seam angle about CM
T_AJ = U(AJ + 90)                              # direction of the straight run (towards the ring)
PB = add2(CM, U(AJ), RM)                       # seam, outer face
L_STRAIGHT = 802.2
PT = add2(PB, T_AJ, L_STRAIGHT)                # start of the ring, outer face
RO = 817.9
OC = add2(PT, U(AJ), -RO)                      # ring centre (818, 759)
RI = RO - P['Ta']                              # ring finished inner radius, 564
# arm end face: the fit's ring was rounded with r 90 (thin parts removed), so its
# visible end is the cap at 226-235 deg; the flat end face is the line through that
# cap (form_study, 2026-11-19): inner corner 237.5 deg, outer corner 229.5 deg
AE_IN, AE_OUT = 237.5, 229.5
END_IN = add2(OC, U(AE_IN), RI)
END_OUT = add2(OC, U(AE_OUT), RO)
_e = (END_OUT[0] - END_IN[0], END_OUT[1] - END_IN[1]); _el = math.hypot(*_e)
END_D = (_e[0] / _el, _e[1] / _el)             # end face line, inner -> outer
END_N = (-END_D[1], END_D[0])                  # end face normal, pointing out of the arm (forwards)
P.update(TH=TH, RM=RM, AJ=AJ, XRM=XRM, RO=RO, RI=RI, OCx=OC[0], OCy=OC[1], CMx=CM[0], CMy=CM[1],
         L_straight=L_STRAIGHT, aE_in=AE_IN, aE_out=AE_OUT)
YF = P['D'] - P['DR']                          # C seat front (finished), 1447
JF = (XRM, YF)                                 # B/C joint at the seat front


def halfplane(p, d, side):
    """Large polygon on one side of the line through p with direction d (side=+1 left)."""
    n = (-d[1] * side, d[0] * side)
    L = 1e5
    a, b = add2(p, d, -L), add2(p, d, L)
    return Polygon([a, b, add2(b, n, L), add2(a, n, L)])


def ring_sector(center, r0, r1, a0, a1, n=360):
    pts = [add2(center, U(a0 + (a1 - a0) * i / n), r1) for i in range(n + 1)]
    pts += [add2(center, U(a1 - (a1 - a0) * i / n), r0) for i in range(n + 1)]
    return Polygon(pts)


def arm_band(w0, w1, seam_off=0.0, end_off=0.0):
    """Plan band of the A arm-back between offsets w0..w1 outward from its finished
    inner face: straight run + ring. seam_off cuts it back from the A/B seam plane,
    end_off from the end-face line."""
    ui = U(AJ)                                       # outward normal of the straight run
    a = add2(PB, ui, -(P['Ta'] - w1)); b = add2(PT, ui, -(P['Ta'] - w1))
    c = add2(PT, ui, -(P['Ta'] - w0)); d = add2(PB, ui, -(P['Ta'] - w0))
    straight = Polygon([add2(a, T_AJ, -50), add2(b, T_AJ, 1), add2(c, T_AJ, 1), add2(d, T_AJ, -50)])
    ring = ring_sector(OC, RI + w0, RI + w1, AJ - 1, AE_IN + 15, 720)
    g = straight.union(ring).buffer(0)
    g = g.intersection(halfplane(add2(PB, T_AJ, seam_off), U(AJ), +1))          # beyond the seam plane
    g = g.intersection(halfplane(add2(END_IN, END_N, -end_off), END_D, -1))     # behind the end face
    return g.buffer(0)


ARM_SOLID = arm_band(0, P['Ta'])                     # finished arm-back in plan


# Chaise seat (houndstooth): round front = ellipse (EC, CH_A x CH_B); straight right
# side = line L through CP (aim point on the back) and CF (tangent point on the
# ellipse); the back and left fill the arm-back, 10 mm off its finished inner face.
EC = (966.9, 575.7)
CH_A, CH_B = 641.3, 575.8
CP = (820.1, 1697.2)
CF = (1477.3, 924.2)


def ellipse(offset=0.0, n=720):
    e = affinity.translate(affinity.scale(Point(0, 0).buffer(1, quad_segs=n // 4), CH_A, CH_B), *EC)
    return e.buffer(offset, quad_segs=32) if offset else e


_l = math.dist(CF, CP)
LD = ((CF[0] - CP[0]) / _l, (CF[1] - CP[1]) / _l)        # joint line L, from the back to the front
NB = (-LD[1], LD[0])                                      # normal toward the middle seat (B)


def side_of_L(offset, side):
    """Half-plane on `side` ('A' or 'B') of the line L shifted `offset` toward B."""
    p = (CP[0] + NB[0] * offset, CP[1] + NB[1] * offset)
    return halfplane(p, LD, +1 if side == 'B' else -1)


def _chaise():
    hull = unary_union([ellipse(n=4000), Point(CP).buffer(1)]).convex_hull
    inner = [CP] + [add2(OC, U(AJ + (AE_IN - AJ) * i / 400), RI) for i in range(401)] + [EC]
    inner = [add2(PB, U(AJ), -P['Ta'])] + inner
    fill = Polygon(inner).buffer(0)
    back = ring_sector(CM, RM - P['back_seat'] - P['dgap'], RM + 500, 80, AJ + 0.01, 720)
    g = unary_union([hull, fill]).intersection(side_of_L(0, 'A'))
    g = g.difference(ARM_SOLID.buffer(P['dgap'])).difference(back).buffer(0)
    if g.geom_type != 'Polygon':
        g = max(g.geoms, key=lambda q: q.area)
    g = Polygon(g.exterior).buffer(-60, join_style=1).buffer(60, join_style=1)     # no thin hook round the arm end
    if g.geom_type != 'Polygon':
        g = max(g.geoms, key=lambda q: q.area)
    return Polygon(g.exterior)


CHAISE = _chaise()
# where L meets the arm-back (the chaise's straight side runs from here to CF)
_lq = LineString([add2(CP, LD, -2000), add2(CP, LD, 3000)]).intersection(CHAISE.buffer(0.01).exterior)
_lq = [c for g in (_lq.geoms if hasattr(_lq, 'geoms') else [_lq]) for c in g.coords]
CQ = min(_lq, key=lambda q: math.dist(q, CP))
P.update(chaise_a=CH_A, chaise_b=CH_B, chaise_w=CHAISE.bounds[2] - CHAISE.bounds[0],
         chaise_d=CHAISE.bounds[3] - CHAISE.bounds[1], joint_L=math.dist(CQ, CF))


# Middle seat (B), finished, in plan: front line JF -> CF, L back to the arm-back,
# along the A arm-back inner face to the seam, B's back front face to the C joint.
def _seat_b():
    ui = U(AJ)
    a_in0 = add2(PB, ui, -P['Ta'])                  # A inner face at the seam
    a_in1 = add2(PT, ui, -P['Ta'])
    q = LineString([CF, add2(CF, LD, -4000)]).intersection(LineString([add2(a_in0, T_AJ, -400), a_in1]))
    q = (q.x, q.y)
    rb = RM - P['back_seat']
    arc = [add2(CM, U(AJ - (AJ - 90) * i / 200), rb) for i in range(201)]
    g = Polygon([JF, CF, q, a_in0] + arc + [(XRM, CM[1] + rb)]).buffer(0)
    return g, q


SEAT_B, BQ = _seat_b()
P.update(B_back_arc=math.radians(TH) * RM, B_front=math.dist(JF, CF), B_seat_back=math.radians(TH) * (RM - P['back_seat']))


def perp(d):
    """Horizontal normal of a vertical plane whose in-plane axis is d: d x z."""
    return (d[1], -d[0])
# ---------------------------------------------------------------- sections
def fillet_poly(verts, n=10):
    """Closed polygon through (x, y, r) vertices, each corner filleted with r."""
    pts = []
    m = len(verts)
    for i in range(m):
        x0, y0, _ = verts[i - 1]
        x1, y1, r = verts[i]
        x2, y2, _ = verts[(i + 1) % m]
        if r <= 0:
            pts.append((x1, y1))
            continue
        a = (x0 - x1, y0 - y1)
        b = (x2 - x1, y2 - y1)
        la, lb = math.hypot(*a), math.hypot(*b)
        a, b = (a[0] / la, a[1] / la), (b[0] / lb, b[1] / lb)
        ang = math.acos(max(-1, min(1, a[0] * b[0] + a[1] * b[1])))
        d = r / math.tan(ang / 2)
        p0 = (x1 + a[0] * d, y1 + a[1] * d)
        p1 = (x1 + b[0] * d, y1 + b[1] * d)
        bis = (a[0] + b[0], a[1] + b[1])
        lbis = math.hypot(*bis)
        c = (x1 + bis[0] / lbis * r / math.sin(ang / 2), y1 + bis[1] / lbis * r / math.sin(ang / 2))
        s0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
        s1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
        sweep = (s1 - s0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            s = s0 + sweep * k / n
            pts.append((c[0] + r * math.cos(s), c[1] + r * math.sin(s)))
    return Polygon(pts).buffer(0)


TAN = math.tan(math.radians(P['back_rake']))
SKH = SK / math.cos(math.radians(P['back_rake']))   # raked skin, 8 mm thick, measured level

# Rolled arm section (w from finished inner face outward, z up). One section
# for the A arm-back and the C arm, 254 finished (approved form). Foam stays
# 30-45 mm everywhere; the crease groove is 14 mm of foam over the crease plate.
Z0, ZB, ZC0, ZC1, ZT0, ZT1 = P['base_z'], BASE_TOP, CREASE_Z[0], CREASE_Z[1], TOP_Z[0], TOP_Z[1]
ARM = dict(
    base=(30., 149.), base_z=(Z0, ZB),
    lower=[(38, ZB), (149, ZB), (186, ZB + 52), (186, ZC0 - 18), (170, ZC0), (38, ZC0)],
    crease=(38., 170.), crease_z=(ZC0, ZC1),
    upper=[(38, ZC1), (170, ZC1), (170, ZC1 + 13), (206, ZC1 + 56), (206, ZT0), (38, ZT0)],
    top=(30., 214.), top_z=(ZT0, ZT1),
    skin_in=(30., 38., ZB, ZT0), skin_lo=(186., 194., ZB + 52, ZC0 - 18), skin_up=(206., 214., ZC1 + 56, ZT0),
)
_cr, _H = P['crease'], P['H']
ARM_FINISHED = fillet_poly([(0, Z0, 0), (184, Z0, 25), (229, Z0 + 55, 55), (229, _cr - 42, 45), (184, _cr, 8),
                            (254, _cr + 58, 70), (254, _H, 85), (0, _H, 85)])
ARM['crease_line'] = _cr

# Arm end cuff (REV-C, photo measurement harness/out/measurements.json): the crease
# stops CUFF behind the end face and fades over CUFF_FADE; the end is one full panel
# (the lower band and the crease are filled out to the upper roll face in foam).
CUFF, CUFF_FADE = 90.0, 60.0                       # groove visibly ends ~108 (P2, P3: 95-122)
ARM_CUFF = fillet_poly([(0, Z0, 0), (P['Ta'] - 45, Z0, 25), (P['Ta'], Z0 + 55, 55), (P['Ta'], _H, 85), (0, _H, 85)])
SEAM_R = 50.0                                       # back ends rounded at module seams: a 43 mm dark channel in P1
CORNER_R = 80.0                                     # C rear corner, finished plan radius (foam over the mitred frame corner)


def E(w):
    """Arm offset w (from the finished inner face) -> depth e from the outer roll face."""
    return P['Ta'] - w


# Back section (s from the finished rear face toward the seat, z up). B and C.
# REV-C: the rear carries the arm's rolled profile (e = 254 - w), so the crease runs
# round the whole back. Lower and upper back formers sit either side of a back crease
# plate, like the arm; the seat side keeps the raked front of REV-B.
BS = 182.0                                         # former front edge at seat height
def back_front(z):
    return BS + (P['seat_h'] - z) * TAN
BACK = dict(
    lower=[(E(149), ZB), (240, ZB), (240, P['deck_z']), (back_front(P['deck_z']), P['deck_z']),
           (back_front(ZC0), ZC0), (E(170), ZC0), (E(186), ZC0 - 18), (E(186), ZB + 52)],
    upper=[(E(170), ZC1), (back_front(ZC1), ZC1), (back_front(ZT0), ZT0), (E(206), ZT0), (E(206), ZC1 + 56), (E(170), ZC1 + 13)],
    crease=(E(170), back_front(ZC1)), crease_z=(ZC0, ZC1),
    top=(E(214), back_front(ZT0) + SKH), top_z=(ZT0, ZT1),
    base=E(149),
    skin_lo=(E(194), E(186), ZB + 52, ZC0 - 18), skin_up=(E(214), E(206), ZC1 + 56, ZT0),
    deck_rear=back_front(P['deck_top']) + SKH,     # deck stops at the front skin
)
_zl = P['seat_h'] - 150
_fx = lambda z: P['back_seat'] - (z - P['seat_h']) * TAN
BACK_FINISHED = fillet_poly([(E(184), Z0, 25), (E(229), Z0 + 55, 55), (E(229), _cr - 42, 45), (E(184), _cr, 8),
                             (0, _cr + 58, 70), (0, _H, 85), (_fx(_H), _H, 60), (_fx(_zl), _zl, 0), (_fx(_zl), Z0, 0)])
SEAT_FRONT = 35.                                   # foam on seat fronts; skin outer face
SEAT_SKIN = SEAT_FRONT + SK                        # 43, inner face of front skin = base edge
SEAT_FINISHED = fillet_poly([(35, Z0, 0), (0, Z0 + 45, 30), (0, P['seat_h'], 70), (700, P['seat_h'], 0), (700, Z0, 0)])
DRUM_W = 560.                                      # chaise edge section drawn 560 deep
DRUM_FINISHED = fillet_poly([(0, Z0, 0), (DRUM_W - 40, Z0, 20), (DRUM_W, Z0 + 50, 40), (DRUM_W, P['chaise_h'], 95), (0, P['chaise_h'], 0)])
DRUM_FOAM = 35.                                    # chaise side foam; skin outer face at outline - 35

# ---------------------------------------------------------------- part bank
PARTS = {}
PLACE = []
SKINS = []
GLIDES = []
BOLTS = []
TABS = []        # (former instance key, plate id, footprint polygon in plan)


def part(pid, ar, en, g, qty=0, mat='ply18', module='', layers=1, note=''):
    g = g.buffer(0)
    assert g.is_valid and g.geom_type == 'Polygon', (pid, g.geom_type)
    if pid not in PARTS:
        PARTS[pid] = dict(id=pid, ar=ar, en=en, g=g, qty=qty, mat=mat, module=module, layers=layers,
                          t=t if mat == 'ply18' else P['ts'], note=note)
    return PARTS[pid]


def place(pid, origin, u, v):
    PLACE.append(dict(id=pid, origin=tuple(origin), u=tuple(u), v=tuple(v)))
    PARTS[pid]['qty'] = sum(1 for p in PLACE if p['id'] == pid)


def mortise(fp):
    """Through mortise from a tab footprint (rectangle in plan): +FIT per side, 4 dog-bones."""
    c = fp.centroid
    pts = list(fp.exterior.coords)[:4]
    e1 = (pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
    e2 = (pts[2][0] - pts[1][0], pts[2][1] - pts[1][1])
    l1, l2 = math.hypot(*e1), math.hypot(*e2)
    d1, d2 = (e1[0] / l1, e1[1] / l1), (e2[0] / l2, e2[1] / l2)
    h1, h2 = l1 / 2 + FIT, l2 / 2 + FIT
    corners = [(c.x + s1 * h1 * d1[0] + s2 * h2 * d2[0], c.y + s1 * h1 * d1[1] + s2 * h2 * d2[1])
               for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    rect = Polygon(corners)
    k = RELIEF / math.sqrt(2)
    bones = [Point(x - s1 * k * d1[0] - s2 * k * d2[0], y - s1 * k * d1[1] - s2 * k * d2[1]).buffer(RELIEF, quad_segs=16)
             for (x, y), (s1, s2) in zip(corners, ((-1, -1), (1, -1), (1, 1), (-1, 1)))]
    return unary_union([rect] + bones)


def tabs_on(poly, edges, relief=True):
    """Add tabs to a former outline in (a, z). edges: list of (a0, a1, zline, dz).
    dz<0 tab hangs below zline, dz>0 rises above. Root corners get dog-bone relief."""
    g = poly
    for a0, a1, zl, dz in edges:
        g = g.union(box(a0, min(zl, zl + dz), a1, max(zl, zl + dz)))
    for a0, a1, zl, dz in edges:
        if relief:
            s = 1 if dz < 0 else -1          # relief goes into the former body
            k = RELIEF / math.sqrt(2)
            for a, sa in ((a0, -1), (a1, 1)):
                g = g.difference(Point(a + sa * k, zl + s * k).buffer(RELIEF, quad_segs=16))
    return g.buffer(0)


class Station:
    """Vertical plane: in-plane horizontal axis d from plan point q; part thickness centred."""
    def __init__(self, q, d, key):
        self.q, self.d, self.key = q, d, key
        self.n = perp(d)

    def P(self, a):
        return add2(self.q, self.d, a)

    def placement(self, pid):
        o = add2(self.q, self.n, -t / 2)
        place(pid, (o[0], o[1], 0.0), (self.d[0], self.d[1], 0.0), (0.0, 0.0, 1.0))

    def footprint(self, a0, a1):
        p0, p1 = self.P(a0), self.P(a1)
        n = self.n
        return Polygon([add2(p0, n, -t / 2), add2(p1, n, -t / 2), add2(p1, n, t / 2), add2(p0, n, t / 2)])


def radial(center, r0, ang, key):
    return Station(add2(center, U(ang), r0), U(ang), key)


def radial_in(center, r_outer, ang, key):
    """Station measuring s inward from the outer finished radius."""
    d = U(ang)
    return Station(add2(center, d, r_outer), (-d[0], -d[1]), key)


def offset_station(center, r0, ang, off, toward, key, inward=False, r_outer=None):
    """Plane parallel to the radial plane at ang, shifted by off toward the angle
    side `toward` (+1 = increasing angle). Coordinates a are measured so that
    a point at radius r on the plane has a = sqrt(r^2 - off^2) - sqrt(r0^2 - off^2)."""
    d = U(ang)
    nrm = U(ang + 90 * toward)
    # Each vertex is mapped with the face of the 18 mm part that is critical for it:
    # edges on the small-radius side use the near face, edges on the large-radius
    # side the far face, so no corner of the part crosses its finished radius.
    lo, hi = off - t / 2, off + t / 2
    if not inward:
        a0 = math.sqrt(r0 ** 2 - off ** 2)
        q = add2(add2(center, nrm, off), d, a0)
        st = Station(q, d, key)
        st.mapw = lambda w: math.sqrt((r0 + w) ** 2 - (lo if w < 120 else hi) ** 2) - a0
    else:
        a0 = math.sqrt(r_outer ** 2 - off ** 2)
        q = add2(add2(center, nrm, off), d, a0)
        st = Station(q, (-d[0], -d[1]), key)
        st.mapw = lambda s: a0 - math.sqrt((r_outer - s) ** 2 - (hi if s < 120 else lo) ** 2)
    return st


def ident(x):
    return x


def map_profile(pts, f):
    """Densify a (w, z) outline then map w -> a."""
    poly = Polygon(pts)
    out = []
    ring = list(poly.exterior.coords)
    for p, q in zip(ring, ring[1:]):
        L = math.dist(p, q)
        n = max(1, int(L / 8))
        for i in range(n):
            w = p[0] + (q[0] - p[0]) * i / n
            z = p[1] + (q[1] - p[1]) * i / n
            out.append((f(w), z))
    return Polygon(out).buffer(0)


def to_local(g):
    """Plan polygon -> (local polygon, origin, u, v) using its minimum rotated rectangle."""
    mrr = g.minimum_rotated_rectangle
    c = list(mrr.exterior.coords)[:4]
    e = [(c[(i + 1) % 4][0] - c[i][0], c[(i + 1) % 4][1] - c[i][1]) for i in range(4)]
    i = max(range(4), key=lambda k: math.hypot(*e[k]))
    ang = math.degrees(math.atan2(e[i][1], e[i][0]))
    ang = (ang + 90) % 180 - 90
    rg = affinity.rotate(g, -ang, origin=(0, 0))
    x0, y0, _, _ = rg.bounds
    loc = affinity.translate(rg, -x0, -y0)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    org = (x0 * ca - y0 * sa, x0 * sa + y0 * ca)
    return loc, org, (ca, sa), (-sa, ca)


def plate(pid, ar, en, plan, z, module, holes=()):
    for h in holes:
        plan = plan.difference(h)
    loc, org, u, v = to_local(plan.buffer(0))
    part(pid, ar, en, loc, 0, module=module)
    place(pid, (org[0], org[1], z), (u[0], u[1], 0.0), (v[0], v[1], 0.0))
    PARTS[pid]['plan'] = plan.buffer(0)
    PARTS[pid]['z'] = z


def vents(plan, spacing, d=30., inset=110., avoid=()):
    """Grid of Ø30 vents inside a deck, clear of edges and bearer lines."""
    x0, y0, x1, y1 = plan.bounds
    core = plan.buffer(-inset)
    for a in avoid:
        core = core.difference(a.buffer(45))
    out = []
    y = y0 + spacing / 2
    while y < y1:
        x = x0 + spacing / 2
        while x < x1:
            if core.contains(Point(x, y)):
                out.append(Point(x, y).buffer(d / 2, quad_segs=32))
            x += spacing
        y += spacing
    return out


def glide_holes(points):
    return [Point(p).buffer(5, quad_segs=24) for p in points]


def vertical_traces(module):
    """Plan footprints of every vertical part placed so far in a module."""
    out = []
    for q in PLACE:
        p = PARTS[q['id']]
        if p['module'] != module or abs(q['v'][2] - 1) > 1e-9:
            continue
        x0, _, x1, _ = p['g'].bounds
        o, u = q['origin'], q['u']
        n = (u[1], -u[0])
        a = (o[0] + u[0] * x0, o[1] + u[1] * x0); b = (o[0] + u[0] * x1, o[1] + u[1] * x1)
        out.append(Polygon([a, b, add2(b, n, t), add2(a, n, t)]))
    return unary_union(out)


def clear_spot(p, traces, inside, need=62.0):
    """Nearest point to p whose 45 mm glide pad clears every vertical part (need = 45 + margin)
    and stays inside the base."""
    ok = lambda q: traces.distance(Point(q)) >= need and inside.contains(Point(q))
    if ok(p):
        return p
    for r in range(10, 300, 10):
        for k in range(24):
            q = add2(p, U(k * 15), r)
            if ok(q):
                return q
    raise ValueError(f'no clear glide spot near {p}')


# ---------------------------------------------------------------- formers
def arm_former_parts(module):
    """Lower/upper rolled-arm formers in w (radial) coordinates, before mapping."""
    lo_tabs = [(50, 100, ZB, -t), (99, 139, ZB, -t), (50, 100, ZC0, t)]
    up_tabs = [(104, 159, ZC1, -t), (55, 115, ZT0, t), (134, 194, ZT0, t)]
    return lo_tabs, up_tabs


def build_arm(stations, module, prefix, base_pid, crease_pid, top_pid, z):
    """Formers on stations; returns tab footprints for each plate."""
    lo_tabs, up_tabs = arm_former_parts(module)
    fps = {base_pid: [], crease_pid: [], top_pid: []}
    for st in stations:
        f = getattr(st, 'mapw', ident)
        lo = map_profile(ARM['lower'], f)
        up = map_profile(ARM['upper'], f)
        lt = [(*sorted((f(a0), f(a1))), zl, dz) for a0, a1, zl, dz in lo_tabs]
        ut = [(*sorted((f(a0), f(a1))), zl, dz) for a0, a1, zl, dz in up_tabs]
        lo = tabs_on(lo, lt)
        up = tabs_on(up, ut)
        lid = f'{prefix}-{st.lid}'
        uid = f'{prefix}-{st.uid}'
        part(lid, 'ضلع الذراع السفلي', 'Rolled arm lower former', lo, module=module, note=st.key)
        part(uid, 'ضلع الذراع العلوي', 'Rolled arm upper former', up, module=module, note=st.key)
        st.placement(lid)
        st.placement(uid)
        for a0, a1, zl, dz in lt:
            fps[base_pid if zl == ZB else crease_pid].append(st.footprint(a0, a1))
        for a0, a1, zl, dz in ut:
            fps[crease_pid if zl == ZC1 else top_pid].append(st.footprint(a0, a1))
    return fps


def back_former_shapes(f):
    """Lower and upper back formers (REV-C) either side of the back crease plate; s mapped by f."""
    srt = lambda a, b, zl, dz: (*sorted((f(a), f(b))), zl, dz)
    lo_t = [srt(120, 165, ZB, -t), srt(190, 230, ZB, -t), srt(95, 138, ZC0, t)]
    up_t = [srt(146, 181, ZC1, -t), srt(62, 112, ZT0, t)]
    lo = tabs_on(map_profile(BACK['lower'], f), lo_t)
    up = tabs_on(map_profile(BACK['upper'], f), up_t)
    return lo, up, lo_t, up_t


def back_pair(st, f, m, lid, uid, ar_note='', en_note='', holes_lo=(), holes_up=()):
    """Place a lower + upper back former on a station; returns tab footprints by level."""
    lo, up, lo_t, up_t = back_former_shapes(f)
    for (s_, z_) in holes_lo:
        lo = lo.difference(Point(f(s_), z_).buffer(4.5, quad_segs=24))
    for (s_, z_) in holes_up:
        up = up.difference(Point(f(s_), z_).buffer(4.5, quad_segs=24))
    part(lid, 'ضلع الضهر السفلي' + ar_note, 'Back former, lower' + en_note, lo, module=m)
    part(uid, 'ضلع الضهر العلوي' + ar_note, 'Back former, upper' + en_note, up, module=m)
    st.placement(lid); st.placement(uid)
    fp = dict(base=[], crease=[], top=[])
    for a0, a1, zl, dz in lo_t:
        fp['base' if zl == ZB else 'crease'].append(st.footprint(a0, a1))
    for a0, a1, zl, dz in up_t:
        fp['crease' if zl == ZC1 else 'top'].append(st.footprint(a0, a1))
    return fp


def bearer_tabs(a0, a1):
    L = a1 - a0
    if L < 260:
        xs = [(a0 + L / 2 - 30, a0 + L / 2 + 30)]
    else:
        xs = [(a0 + 50, a0 + 110), (a1 - 110, a1 - 50)]
    tabs = []
    for b0, b1 in xs:
        tabs += [(b0, b1, P['base_top'], -t), (b0, b1, P['deck_z'], t)]
    return tabs


JOINT_BOLTS_L = (0.38, 0.70)       # A/B seat bolts, fractions along L from the backrest end


def joint_rib(region, off, side):
    """Rib parallel to L at offset `off` from L on `side`, clipped to `region` (2 mm inside).
    Returns station from the front end toward the backrest, length and bolt positions."""
    o = off if side == 'B' else -off
    p0 = (CP[0] + NB[0] * o - LD[0] * 3000, CP[1] + NB[1] * o - LD[1] * 3000)
    p1 = (CP[0] + NB[0] * o + LD[0] * 3000, CP[1] + NB[1] * o + LD[1] * 3000)
    segs = []
    for k in (-1, 0, 1):
        sh = (NB[0] * k * (t / 2 + 2), NB[1] * k * (t / 2 + 2))
        seg = LineString([add2(p0, sh), add2(p1, sh)]).intersection(region.buffer(-2))
        seg = seg if seg.geom_type == 'LineString' else max(seg.geoms, key=lambda q: q.length)
        proj = sorted(((q[0] - CP[0]) * LD[0] + (q[1] - CP[1]) * LD[1]) for q in seg.coords)
        segs.append((proj[0], proj[-1]))
    s0 = max(q[0] for q in segs); s1 = min(q[1] for q in segs)
    front = (CP[0] + NB[0] * o + LD[0] * s1, CP[1] + NB[1] * o + LD[1] * s1)
    st = Station(front, (-LD[0], -LD[1]), 'L')
    bolts = [s1 - f * _l for f in JOINT_BOLTS_L]
    return dict(st=st, L=math.floor(s1 - s0), bolts=bolts, s0=s0, s1=s1)


# ================================================================= MODULE C
LAYOUT = {}                        # CP-SAT back layouts (layout_or.py), per module
PROBE = {}                         # geometry helpers kept for the harness cross-check


def corner_station():
    """C rear corner: one former on the diagonal through the outer corner, carrying the
    rolled profile round the corner (mitre). a runs from the outer corner inward; each
    profile point is mapped with the face of the 18 mm part that keeps it inside."""
    d = (-math.sqrt(.5), -math.sqrt(.5))
    st = Station((P['W'], P['D']), d, 'C0K')
    def mapw(w):
        lam = min(1.0, max(0.0, (160.0 - w) / 100.0))     # outer edge: +t/2 clear of both skins; inner edge: -t/2
        return E(w) * math.sqrt(2) + (t / 2) * (1 - 2 * lam)
    st.mapw = mapw
    return st


def module_c():
    import layout_or as LO
    m = 'C'
    x0 = XRM + P['joint']              # C end members start
    xa = P['W'] - P['Ta']              # finished arm inner face
    xin = xa + ARM['skin_in'][0]       # arm inner skin
    yf = YF                            # finished front
    yb = yf + SEAT_SKIN                # base front edge, inside front skin
    yr = P['D'] - BACK['base']         # base rear edge (rolled rear: 105 in from the back)
    # arm stations along y: front end former 10 mm inside the base edge; the last one
    # stops clear of the corner former (which reaches 216 in from both outer faces)
    y0e, y1e = yb + INSET + t, P['D'] - 240
    ys = [y0e] + [y0e + (y1e - t - y0e) * i / 5 + t / 2 for i in range(1, 5)] + [y1e]
    arm_st = []
    for i, y in enumerate(ys):
        st = Station((xa, y - t / 2), (1.0, 0.0), f'C1{i + 1}')
        st.lid, st.uid = 'C11', 'C13'
        arm_st.append(st)
    stK = corner_station(); stK.lid, stK.uid = 'C08', 'C09'
    fps = build_arm(arm_st + [stK], m, PREFIX, f'{PREFIX}-C01', f'{PREFIX}-C12', f'{PREFIX}-C14', 0)
    for pid, ar, en in ((f'{PREFIX}-C08', 'ضلع الركنة السفلي', 'Corner former, lower (diagonal)'),
                        (f'{PREFIX}-C09', 'ضلع الركنة العلوي', 'Corner former, upper (diagonal)')):
        PARTS[pid]['ar'], PARTS[pid]['en'] = ar, en
    # back formers along x: positions from the CP-SAT layout (bearers in front of chosen ones)
    xj0, xj1 = x0 + INSET + t / 2, xin - INSET - t / 2
    ybk = P['D'] - 240                 # back ledge front
    a1 = ybk - yb                      # bearer length: ledge to the inside of the front skin
    pr = LO.build_problem(xj1 - xj0, lambda u: a1 >= 180, 1.0)
    sol = LO.solve(pr, 'C')
    LAYOUT['C'] = dict(problem=dict(L=pr['L'], grid=LO.GRID), solution=sol)
    xs = [xj0 + u for u in sol['formers']]
    xb = [xj0 + u for u in sol['bearers']]
    bear_fp, back_fp = [], dict(base=[], crease=[], top=[])
    for i, x in enumerate(xs):
        joint = i == 0
        if x in xb:
            st = Station((x, ybk), (0.0, -1.0), f'C02_{i + 1}')   # a = distance forward from ledge
            g = box(0, P['base_top'], a1, P['deck_z'])
            tb = bearer_tabs(0, a1)
            if joint:
                g = g.difference(Point(a1 - 120, 160).buffer(4.5, quad_segs=24)).difference(Point(250, 160).buffer(4.5, quad_segs=24))
            bid = f'{PREFIX}-C02' + ('J' if joint else '')
            part(bid, 'عارضة القعدة' + (' عند الوصلة' if joint else ''), 'Seat bearer' + (' at joint' if joint else ''), tabs_on(g, tb), module=m)
            st.placement(bid)
            for a0, a1_, zl, dz in tb:
                (bear_fp if zl == P['base_top'] else BEARDECK.setdefault('C', [])).append(st.footprint(a0, a1_))
            LINES.setdefault('C03', []).append(st.footprint(0, a1))
        sb = Station((x, P['D']), (0.0, -1.0), f'C04_{i + 1}')
        sfx = 'J' if joint else ''
        fp = back_pair(sb, ident, m, f'{PREFIX}-C04{sfx}', f'{PREFIX}-C06{sfx}',
                       ' عند الوصلة' if joint else '', ' at joint' if joint else '', holes_up=((110, 520),) if joint else ())
        for k in back_fp:
            back_fp[k] += fp[k]
        if joint:
            BOLTS.append(dict(joint='B/C', p=(XRM, ybk - (a1 - 120), 160)))
            BOLTS.append(dict(joint='B/C', p=(XRM, ybk - 250, 160)))
            BOLTS.append(dict(joint='B/C', p=(XRM, P['D'] - 110, 520)))
    # base plate C01 (seat + arm footprint), rear and outer edges under the rolled profile
    base = box(x0, yb, xa + ARM['base'][1], yr)
    xm = (x0 + xa) / 2
    gl = [(x0 + 75, yb + 75), (x0 + 75, yr - 75), (xm, yb + 75), (xm, yr - 75), (xa + 85, yb + 95), (xa + 85, yr - 95)]
    tr = vertical_traces(m)
    gl = [clear_spot(g_, tr, base.buffer(-50)) for g_ in gl]
    GLIDES.extend([(m, p) for p in gl])
    plate(f'{PREFIX}-C01', 'أرضية الموديول ج', 'Module C base', base, P['base_z'], m,
          [mortise(f) for f in fps[f'{PREFIX}-C01'] + bear_fp + back_fp['base']] + glide_holes(gl))
    # crease plates: arm (to the rear crease line) + back (to the arm), butting at the arm inner skin line
    cr = box(xa + ARM['crease'][0], yb, xa + ARM['crease'][1], P['D'] - BACK['crease'][0])
    plate(f'{PREFIX}-C12', 'لوح الكسرة في الذراع', 'Arm crease plate', cr, ARM['crease_z'][0], m,
          [mortise(f) for f in fps[f'{PREFIX}-C12']])
    bcr = box(x0, P['D'] - BACK['crease'][1], xa + ARM['crease'][0], P['D'] - BACK['crease'][0])
    bcr = bcr.difference(box(xa + ARM['skin_in'][0] - FIT, yb, xa + ARM['crease'][0] + 1, yr + FIT))   # notch round the arm inner skin end
    plate(f'{PREFIX}-C07', 'لوح كسرة الضهر ج', 'Module C back crease plate', bcr, BACK['crease_z'][0], m,
          [mortise(f) for f in back_fp['crease']])
    # top plates: arm top to the rear roll face, back top up to the arm
    tp = box(xa + ARM['top'][0], yb, xa + ARM['top'][1], P['D'] - BACK['top'][0])
    plate(f'{PREFIX}-C14', 'غطاء الذراع العلوي', 'Arm top plate', tp, ARM['top_z'][0], m,
          [mortise(f) for f in fps[f'{PREFIX}-C14']])
    # seat deck: front edge flush with front skin outer face, rear stops at back front skin
    yd0 = yf + SEAT_FRONT
    yd1 = P['D'] - BACK['deck_rear']
    deck = box(x0, yd0, xin, yd1)
    plate(f'{PREFIX}-C03', 'سطح القعدة ج', 'Module C seat deck', deck, P['deck_z'], m,
          [mortise(f) for f in BEARDECK['C']] + vents(deck, 230, avoid=LINES['C03']))
    btp = box(x0, P['D'] - BACK['top'][1], xa + ARM['top'][0], P['D'] - BACK['top'][0])
    plate(f'{PREFIX}-C05', 'غطاء الضهر العلوي ج', 'Module C back top plate', btp, BACK['top_z'][0], m,
          [mortise(f) for f in back_fp['top']])
    for p in gl:
        pad(m, p)
    # skins (flat)
    L = xin - x0
    skin_plane(f'{PREFIX}-C21', 'كسوة قدام القعدة ج', 'Seat front skin', m,
               (x0, yf + SEAT_FRONT, P['base_z']), (1, 0, 0), (0, 0, 1), L, P['deck_z'] - P['base_z'], flip=True)
    # rolled rear: lower band and upper roll, each running on to the arm's outer skin at the corner
    s0, s1, z0, z1 = BACK['skin_lo']
    skin_plane(f'{PREFIX}-C22', 'كسوة الضهر السفلية من ورا ج', 'Back rear skin, lower band', m,
               (x0, P['D'] - s0, z0), (1, 0, 0), (0, 0, 1), P['W'] - E(186) - x0, z1 - z0)
    s0, s1, z0, z1 = BACK['skin_up']
    skin_plane(f'{PREFIX}-C27', 'كسوة الضهر العلوية من ورا ج', 'Back rear skin, upper roll', m,
               (x0, P['D'] - s0, z0), (1, 0, 0), (0, 0, 1), P['W'] - E(206) - x0, z1 - z0)
    # raked front skin of back: inner face on formers
    z0, z1 = P['deck_top'], ZT0
    s0 = back_front(z0) + SKH
    org = (x0, P['D'] - s0, z0)
    dz = (0.0, TAN / math.hypot(1, TAN) * 1.0, 1 / math.hypot(1, TAN))
    Ls = (z1 - z0) * math.hypot(1, TAN)
    skin_plane(f'{PREFIX}-C23', 'كسوة الضهر من قدام ج', 'Back front skin (raked)', m, org, (1, 0, 0), dz, L, Ls, flip=True)
    # arm skins: inner to the base rear edge; outer bands on to the rear skins' outer faces
    skin_plane(f'{PREFIX}-C24', 'كسوة الذراع من جوه', 'Arm inner skin', m,
               (xa + ARM['skin_in'][0], yb, ARM['skin_in'][2]), (0, 1, 0), (0, 0, 1), yr - yb, ARM['skin_in'][3] - ARM['skin_in'][2])
    skin_plane(f'{PREFIX}-C25', 'كسوة الذراع السفلية من بره', 'Arm lower outer skin', m,
               (xa + ARM['skin_lo'][1], yb, ARM['skin_lo'][2]), (0, 1, 0), (0, 0, 1), P['D'] - BACK['skin_lo'][0] - yb,
               ARM['skin_lo'][3] - ARM['skin_lo'][2], flip=True)
    skin_plane(f'{PREFIX}-C26', 'كسوة الذراع العلوية من بره', 'Arm upper outer skin', m,
               (xa + ARM['skin_up'][1], yb, ARM['skin_up'][2]), (0, 1, 0), (0, 0, 1), P['D'] - BACK['skin_up'][0] - yb,
               ARM['skin_up'][3] - ARM['skin_up'][2], flip=True)


BEARDECK = {}
LINES = {}


def pad(m, p):
    g = Point(0, 0).buffer(45, quad_segs=32).difference(Point(0, 0).buffer(5, quad_segs=24))
    part(f'{PREFIX}-K01', 'دسك تقوية الرجل', 'Glide pad', g, module='ABC')
    place(f'{PREFIX}-K01', (p[0], p[1], P['base_top']), (1, 0, 0), (0, 1, 0))


def skin_plane(pid, ar, en, m, org, du, dv, L, H, flip=False):
    """Flat skin: developed L x H; 3D thickness SK along +/- (du x dv)."""
    part(pid, ar, en, box(0, 0, L, H), module=m, mat='ply4', layers=P['layers'])
    n = (du[1] * dv[2] - du[2] * dv[1], du[2] * dv[0] - du[0] * dv[2], du[0] * dv[1] - du[1] * dv[0])
    if flip:
        n = tuple(-c for c in n)
    SKINS.append(dict(id=pid, kind='plane', org=org, du=du, dv=dv, n=n, L=L, H=H, T=SK))


def skin_cyl(pid, ar, en, m, center, r_in, a0, a1, z0, z1, note=''):
    """Cylinder band, inner radius r_in, thickness SK outward, angles a0..a1."""
    rm = r_in + SK / 2
    L = rm * math.radians(a1 - a0)
    part(pid, ar, en, box(0, 0, L, z1 - z0), module=m, mat='ply4', layers=P['layers'], note=note)
    SKINS.append(dict(id=pid, kind='cyl', center=center, r=r_in, a0=a0, a1=a1, z0=z0, z1=z1, T=SK))


def skin_curve(pid, ar, en, m, pts, side, z0, z1, note=''):
    """Vertical skin following any plan curve (oval drum, concave seat face).
    pts: finished-side face as an open polyline; thickness SK toward `side`
    (+1 left of the walking direction, -1 right). Developed on the mid-surface."""
    line = LineString(pts)
    mid = line.offset_curve(side * SK / 2, quad_segs=16, join_style='round')
    L = mid.length
    part(pid, ar, en, box(0, 0, L, z1 - z0), module=m, mat='ply4', layers=P['layers'], note=note)
    SKINS.append(dict(id=pid, kind='curve', pts=[tuple(c) for c in line.coords], side=side, z0=z0, z1=z1, T=SK, L=L))


SKIN_R_MIN = 300.          # tightest bend allowed for 2 x 4 mm ply (tighter corners are built up in foam)


def local_radii(pts, step=15.0):
    """(arc position, radius of curvature) along a polyline, sampled every `step` mm."""
    ln = LineString(pts)
    n = max(3, int(ln.length / step))
    Q = [ln.interpolate(ln.length * i / n).coords[0] for i in range(n + 1)]
    out = []
    for i in range(1, n):
        a, b, c = Q[i - 1], Q[i], Q[i + 1]
        ab, bc, ca = math.dist(a, b), math.dist(b, c), math.dist(c, a)
        area2 = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        out.append((ln.length * i / n, ab * bc * ca / (2 * area2) if area2 > 1e-9 else 1e9))   # circumradius abc/(4*area)
    return out


def trim_tight_ends(pts, rmin=SKIN_R_MIN):
    """Drop the ends of a skin path where it bends tighter than rmin."""
    ln = LineString(pts)
    rr = local_radii(pts)
    s0 = 0.0
    for sp, r in rr:
        if r >= rmin:
            break
        s0 = sp + 15
    s1 = ln.length
    for sp, r in reversed(rr):
        if r >= rmin:
            break
        s1 = sp - 15
    k = max(2, int((s1 - s0) / 5))
    return [ln.interpolate(s0 + (s1 - s0) * i / k).coords[0] for i in range(k + 1)]


def split_tight(pts, rmin=SKIN_R_MIN, min_len=150.0):
    """Cut a skin path into pieces that never bend tighter than rmin (tight runs dropped, 15 mm margin)."""
    ln = LineString(pts)
    rr = local_radii(pts)
    bad = [sp for sp, r in rr if r < rmin]
    cuts, run = [], None
    for sp in bad:
        if run and sp - run[1] <= 20:
            run[1] = sp
        else:
            run = [sp, sp]; cuts.append(run)
    keep, s0 = [], 0.0
    for a, b in cuts:
        keep.append((s0, a - 15)); s0 = b + 15
    keep.append((s0, ln.length))
    out = []
    for a, b in keep:
        if b - a >= min_len:
            k = max(2, int((b - a) / 5))
            out.append([ln.interpolate(a + (b - a) * i / k).coords[0] for i in range(k + 1)])
    return out


def boundary_arc(poly, p0, p1, ccw=True, n=600):
    """Points along a polygon boundary from the point nearest p0 to the point nearest p1."""
    ring = poly.exterior
    if ring.is_ccw != ccw:
        ring = LineString(list(ring.coords)[::-1])
    L = ring.length
    d0, d1 = ring.project(Point(p0)), ring.project(Point(p1))
    span = (d1 - d0) % L
    return [tuple(ring.interpolate((d0 + span * i / n) % L).coords[0]) for i in range(n + 1)]


def ray_hit(poly, c, ang, far=3000):
    """Distance from c along direction ang to the polygon boundary."""
    hit = LineString([c, add2(c, U(ang), far)]).intersection(poly.exterior)
    pts = [hit] if hit.geom_type == 'Point' else list(getattr(hit, 'geoms', []))
    return min(math.dist(c, (q.x, q.y)) for q in pts)


def skin_cone(pid, ar, en, m, center, r_lo, z_lo, r_hi, z_hi, a0, a1, side):
    """Conical band (raked curved back front). Inner face passes (r_lo,z_lo)-(r_hi,z_hi).
    Thickness SK on side (+1 outward radius, -1 inward). Developed annular sector."""
    slant = math.hypot(r_lo - r_hi, z_hi - z_lo)
    sinph = abs(r_lo - r_hi) / slant               # cone half angle sine
    rm_lo = r_lo + side * SK / 2 * (z_hi - z_lo) / slant
    rm_hi = r_hi + side * SK / 2 * (z_hi - z_lo) / slant
    R1, R0 = rm_lo / sinph, rm_hi / sinph            # developed radii
    phi = math.radians(a1 - a0) * sinph
    n = 200
    pts = [(R1 * math.cos(phi * i / n), R1 * math.sin(phi * i / n)) for i in range(n + 1)]
    pts += [(R0 * math.cos(phi * (n - i) / n), R0 * math.sin(phi * (n - i) / n)) for i in range(n + 1)]
    g = Polygon(pts)
    loc, _, _, _ = to_local(g)
    part(pid, ar, en, loc, module=m, mat='ply4', layers=P['layers'])
    SKINS.append(dict(id=pid, kind='cone', center=center, r_lo=r_lo, z_lo=z_lo, r_hi=r_hi, z_hi=z_hi,
                      a0=a0, a1=a1, side=side, T=SK))


# ================================================================= MODULE B
_DF = ((CF[0] - JF[0]) / math.dist(CF, JF), (CF[1] - JF[1]) / math.dist(CF, JF))   # B seat front line, C joint -> chaise
_NF_IN = (-_DF[1], _DF[0]) if (-_DF[1] * 0 + _DF[0] * 1) > 0 else (_DF[1], -_DF[0])   # inward (towards the back)
if _NF_IN[1] < 0:
    _NF_IN = (-_NF_IN[0], -_NF_IN[1])
_A_IN0 = add2(PB, U(AJ), -P['Ta'])                 # A arm-back inner face at the seam


def b_front(off):
    """Region behind the B seat front line moved `off` inward."""
    p0 = add2(JF, _NF_IN, off)
    side = +1 if (-_DF[1] * _NF_IN[0] + _DF[0] * _NF_IN[1]) > 0 else -1
    return halfplane(p0, _DF, side)


def away_from_A(off):
    """Region on the seat side of the A arm-back's straight inner face, `off` clear of it."""
    return halfplane(add2(_A_IN0, U(AJ), -off), T_AJ, +1)


def b_c_side(off):
    return halfplane((XRM - off, 0.0), (0.0, 1.0), +1)


def module_b():
    m = 'B'
    keepA = lambda o: side_of_L(o, 'A')
    keepB = lambda o: side_of_L(o, 'B')
    dJ = U(AJ)
    nJ = U(AJ - 90)                                                     # toward B interior
    endJ_p = add2(CM, nJ, P['joint'])
    clipB = b_c_side(P['joint']).intersection(halfplane(endJ_p, dJ, -1))
    disc = lambda r: Point(CM).buffer(r, quad_segs=256)
    seat_clip = lambda off_front, off_side: (b_front(off_front).intersection(b_c_side(P['joint']))
                                             .intersection(keepB(P['joint'] + off_side)).intersection(away_from_A(P['joint'] + 35 + off_side)))
    # stations: radial back formers between two parallel end formers. How many, where, and
    # which carry a seat bearer is the CP-SAT layout (layout_or.py, rules H1-H5).
    import layout_or as LO
    off = P['joint'] + INSET + t / 2
    stR = offset_station(CM, None, 90, off, +1, 'B04R', inward=True, r_outer=RM)
    stJ = offset_station(CM, None, AJ, off, -1, 'B04J', inward=True, r_outer=RM)
    angR = 90 + math.degrees(off / (RM - 120))
    angJ = AJ - math.degrees(off / (RM - 120))
    stR.ang, stJ.ang = angR, angJ
    bear_zone = seat_clip(SEAT_SKIN, INSET + t + 2).intersection(disc(RM - 230))
    def bearer_run(st):
        """Shortest of three parallel lines (bearer faces) from the back ledge forward inside the seat."""
        a_s = st.mapw(240.0)
        Ls = []
        for side in (-1, 0, 1):
            sh = (st.n[0] * side * (t / 2 + 2), st.n[1] * side * (t / 2 + 2))
            p0 = add2(st.P(a_s), sh)
            ray = LineString([p0, add2(p0, st.d, 3000)])
            seg = ray.intersection(bear_zone.union(Point(p0).buffer(40)))
            segs = [seg] if seg.geom_type == 'LineString' else list(getattr(seg, 'geoms', []))
            segs = [sg for sg in segs if sg.geom_type == 'LineString' and math.dist(sg.coords[0], p0) < 1]
            Ls.append(segs[0].length if segs else 0)
        return min(Ls), a_s
    rs = RM - BACK['skin_up'][1]                          # rear skin span measured on the upper roll skin
    rl = RM - 240                                         # deck span measured at the back ledge
    Lu = math.radians(angJ - angR) * rs
    ang_of = lambda u: angR + math.degrees(u / rs)
    def station_at(u):
        if u <= 1e-6:
            return stR
        if u >= Lu - 1e-6:
            return stJ
        st = radial_in(CM, RM, ang_of(u), 'B04'); st.mapw = ident; st.ang = ang_of(u)
        return st
    # the chaise-joint bearer (B02L, along L) closes the deck span on the A side
    zone = seat_clip(SEAT_SKIN + 1, 0).intersection(disc(RM - 262))
    lb = joint_rib(zone, P['joint'] + INSET + t / 2, 'B')
    Lline = LineString([lb['st'].P(0), lb['st'].P(lb['L'])])
    runs = {}
    def run_of(u):
        k = round(u, 3)
        if k not in runs:
            runs[k] = bearer_run(station_at(u))
        return runs[k]
    def end_gap(u):
        """Widest deck span between the radial bearer at u and the chaise-joint bearer:
        distance from points along the radial bearer to the L bearer line."""
        Lr, a_s = run_of(u)
        st = station_at(u)
        return max(Lline.distance(Point(st.P(a_s + Lr * f_))) for f_ in (0.0, 0.5, 1.0))
    PROBE.update(run_of=run_of, station_at=station_at, Lline=Lline, Lu=Lu)
    pr = LO.build_problem(Lu, lambda u: run_of(u)[0] >= 180, rl / rs, end_gap=end_gap)
    sol = LO.solve(pr, 'B')
    LAYOUT['B'] = dict(problem=dict(L=pr['L'], grid=LO.GRID), solution=sol)
    fan = [station_at(u) for u in sol['formers']]
    bear_u = set(sol['bearers'])
    back_fp, bear_base, bear_deck, lines = dict(base=[], crease=[], top=[]), [], [], []
    nb = len(fan)
    for i, (u, st) in enumerate(zip(sol['formers'], fan)):
        jR, jJ = i == 0, i == nb - 1
        sfx = 'R' if jR else ('J' if jJ else '')
        fp = back_pair(st, st.mapw, m, f'{PREFIX}-B04{sfx}', f'{PREFIX}-B06{sfx}',
                       ' عند الوصلة' if (jR or jJ) else '', ' at joint' if (jR or jJ) else '',
                       holes_lo=((110, 180),) if jJ else (), holes_up=((110, 520),) if (jR or jJ) else ())
        for k in back_fp:
            back_fp[k] += fp[k]
        if u not in bear_u:
            continue
        Lr, a_s = run_of(u)
        Lb = math.floor(Lr)
        bst = Station(st.P(a_s), st.d, f'B02_{i + 1}')
        gb = box(0, P['base_top'], Lb, P['deck_z'])
        tb2 = bearer_tabs(0, Lb)
        bid = f'{PREFIX}-B02' + ('J' if jR else 'ABCDEFGHIK'[i])
        if jR:
            gb = gb.difference(Point(Lb - 120, 160).buffer(4.5, quad_segs=24)).difference(Point(250, 160).buffer(4.5, quad_segs=24))
        part(bid, 'عارضة القعدة' + (' عند الوصلة' if jR else ''), 'Seat bearer' + (' at joint' if jR else ''),
             tabs_on(gb, tb2), module=m, note=f'L={Lb:.0f}')
        bst.placement(bid)
        for a0, a1, zl, dz in tb2:
            (bear_base if zl == P['base_top'] else bear_deck).append(bst.footprint(a0, a1))
        lines.append(bst.footprint(0, Lb))
    BOLTS.append(dict(joint='A/B', p=(*stJ.P(stJ.mapw(110)), 520)))
    BOLTS.append(dict(joint='A/B', p=(*stJ.P(stJ.mapw(110)), 180)))
    # end bearer of the seat along the straight chaise joint L
    gb = box(0, P['base_top'], lb['L'], P['deck_z'])
    for a in lb['bolts']:
        gb = gb.difference(Point(a, 160).buffer(4.5, quad_segs=24))
    tb2 = bearer_tabs(0, lb['L'])
    part(f'{PREFIX}-B02L', 'عارضة القعدة على وصلة الشيزلونج', 'Seat bearer on chaise joint', tabs_on(gb, tb2), module=m, note=f"L={lb['L']:.0f}")
    lb['st'].placement(f'{PREFIX}-B02L')
    for a0, a1, zl, dz in tb2:
        (bear_base if zl == P['base_top'] else bear_deck).append(lb['st'].footprint(a0, a1))
    lines.append(lb['st'].footprint(0, lb['L']))
    # base plate: under every back former (rear edge under the rolled profile) + the seat
    back_zone = ring_sector(CM, RM - 262, RM - BACK['base'], 89.0, AJ + 1.0, 720).intersection(clipB)
    seat_zone = seat_clip(SEAT_SKIN, 0).intersection(disc(RM - BACK['base']))
    base = back_zone.union(seat_zone).buffer(0)
    base = max(base.geoms, key=lambda g: g.area) if base.geom_type == 'MultiPolygon' else base
    gl = []
    core = base.buffer(-60)
    for f_ in (1 / 6, 1 / 2, 5 / 6):
        a = angR + (angJ - angR) * f_
        pb_ = add2(CM, U(a), RM - 85)
        ray = LineString([pb_, add2(CM, U(a), 50)]).intersection(core)
        segs = [ray] if ray.geom_type == 'LineString' else list(getattr(ray, 'geoms', []))
        segs = [sg for sg in segs if sg.geom_type == 'LineString']
        if not segs:
            continue
        sg = min(segs, key=lambda q: math.dist(q.coords[0], pb_))
        gl.append(tuple(sg.coords[0]))
        if sg.length > 300:
            gl.append(tuple(sg.interpolate(sg.length - 30).coords[0]))
    tr = vertical_traces(m)
    gl = [clear_spot(p, tr, base.buffer(-50)) for p in gl]
    GLIDES.extend([(m, p) for p in gl])
    plate(f'{PREFIX}-B01', 'أرضية الموديول ب', 'Module B base', base, P['base_z'], m,
          [mortise(f) for f in back_fp['base'] + bear_base] + glide_holes(gl))
    for p in gl:
        pad(m, p)
    # deck: front skin outer face, chaise joint, stops at the back front skin
    deck = seat_clip(SEAT_FRONT, 0).intersection(disc(RM - BACK['deck_rear'])).intersection(SEAT_B.buffer(SEAT_FRONT + 5))
    deck = max(deck.geoms, key=lambda g: g.area) if deck.geom_type == 'MultiPolygon' else deck
    tail = deck.buffer(-60).buffer(60)                  # drop thin tails with no bearer under them
    deck = max(tail.geoms, key=lambda g: g.area) if tail.geom_type == 'MultiPolygon' else tail
    plate(f'{PREFIX}-B03', 'سطح القعدة ب', 'Module B seat deck', deck, P['deck_z'], m,
          [mortise(f) for f in bear_deck] + vents(deck, 230, avoid=lines))
    # back crease plate and back top plate (rings)
    bcr = ring_sector(CM, RM - BACK['crease'][1], RM - BACK['crease'][0], 89.0, AJ + 1.0, 720).intersection(clipB)
    plate(f'{PREFIX}-B07', 'لوح كسرة الضهر ب', 'Module B back crease plate', bcr, BACK['crease_z'][0], m,
          [mortise(f) for f in back_fp['crease']])
    btp = ring_sector(CM, RM - BACK['top'][1], RM - BACK['top'][0], 89.0, AJ + 1.0, 720).intersection(clipB)
    plate(f'{PREFIX}-B05', 'غطاء الضهر العلوي ب', 'Module B back top plate', btp, BACK['top_z'][0], m,
          [mortise(f) for f in back_fp['top']])
    def span(r):
        return 90 + math.degrees(math.asin(P['joint'] / r)), AJ - math.degrees(math.asin(P['joint'] / r))
    # rolled rear: lower band skin and upper roll skin (cylinders)
    s0, s1, z0, z1 = BACK['skin_lo']
    aR, aJ = span(RM - s1)
    skin_cyl(f'{PREFIX}-B22', 'كسوة الضهر السفلية من ورا ب', 'Back rear skin, lower band (curved)', m, CM, RM - s1, aR, aJ, z0, z1)
    s0, s1, z0, z1 = BACK['skin_up']
    aR, aJ = span(RM - s1)
    skin_cyl(f'{PREFIX}-B24', 'كسوة الضهر العلوية من ورا ب', 'Back rear skin, upper roll (curved)', m, CM, RM - s1, aR, aJ, z0, z1)
    rl, rh = RM - (back_front(P['deck_top']) + SKH), RM - (back_front(ZT0) + SKH)
    aR, aJ = span(RM - 170)
    skin_cone(f'{PREFIX}-B23', 'كسوة الضهر من قدام ب', 'Back front skin (raked, curved)', m, CM,
              rl, P['deck_top'], rh, ZT0, aR, aJ, +1)
    # seat front skin: flat, along the front line from the C joint to the chaise joint
    face = LineString([add2(add2(JF, _NF_IN, SEAT_FRONT), _DF, -500), add2(add2(JF, _NF_IN, SEAT_FRONT), _DF, 3000)])
    face = face.intersection(b_c_side(P['joint'])).intersection(keepB(P['joint']))
    p0, p1 = face.coords[0], face.coords[-1]
    if p0[0] < p1[0]:
        p0, p1 = p1, p0
    du = ((p1[0] - p0[0]) / math.dist(p0, p1), (p1[1] - p0[1]) / math.dist(p0, p1), 0.0)
    nrm = (du[1], -du[0])
    flip = (nrm[0] * _NF_IN[0] + nrm[1] * _NF_IN[1]) < 0
    skin_plane(f'{PREFIX}-B21', 'كسوة قدام القعدة ب', 'Seat front skin', m, (p0[0], p0[1], P['base_z']), du, (0, 0, 1),
               math.dist(p0, p1), P['deck_z'] - P['base_z'], flip=flip)


# ================================================================= MODULE A
def slant_station(off, key):
    """Former parallel to the cut end face, `off` inside it. a runs from the arm's
    inner face towards the outer face; each profile point is mapped with the face
    of the 18 mm part that keeps it inside its finished radius."""
    n_in = (-END_N[0], -END_N[1])
    line_p = add2(END_IN, n_in, off)
    v = (line_p[0] - OC[0], line_p[1] - OC[1])
    vd = v[0] * END_D[0] + v[1] * END_D[1]
    vv = v[0] ** 2 + v[1] ** 2
    a_in = -vd + math.sqrt(vd * vd - vv + RI * RI)              # on the inner face circle
    q = add2(line_p, END_D, a_in)
    st = Station(q, END_D, key)
    def a_of(R, face):
        u = add2((q[0] - OC[0], q[1] - OC[1]), n_in, face * t / 2)
        ud = u[0] * END_D[0] + u[1] * END_D[1]
        uu = u[0] ** 2 + u[1] ** 2
        return -ud + math.sqrt(max(ud * ud - uu + R * R, 0.0))
    def mapw(w):
        lo, hi = sorted((a_of(RI + w, -1), a_of(RI + w, +1)))
        lam = min(1.0, max(0.0, (160.0 - w) / 100.0))      # inner edge -> outer face, outer edge -> inner face, blended
        return lam * hi + (1 - lam) * lo
    st.mapw = mapw
    return st


def arm_path(w, seam_off, end_off, n_arc=400):
    """Polyline at offset w from the A arm-back's finished inner face, from the seam to the end face."""
    ui = U(AJ)
    p0 = add2(add2(PB, ui, -(P['Ta'] - w)), T_AJ, -100)
    p1 = add2(PT, ui, -(P['Ta'] - w))
    arc = [add2(OC, U(AJ + (AE_IN + 20 - AJ) * i / n_arc), RI + w) for i in range(n_arc + 1)]
    line = LineString([p0, p1] + arc[1:])
    keep = halfplane(add2(PB, T_AJ, seam_off), U(AJ), +1).intersection(halfplane(add2(END_IN, END_N, -end_off), END_D, -1))
    g = line.intersection(keep)
    if g.geom_type != 'LineString':
        g = max(g.geoms, key=lambda q: q.length)
    return [tuple(c) for c in g.coords]


def module_a():
    m = 'A'
    ui = U(AJ)
    a_in = lambda s_: add2(add2(PB, ui, -P['Ta']), T_AJ, s_)     # straight inner face, s_ from the seam
    offJ = P['joint'] + INSET + t / 2
    offE = 43 + t / 2                                         # foam on the flat arm end face
    # ---- arm-back: joint former, straight-run formers, ring radials, two formers parallel to the cut end
    stJ = Station(a_in(offJ), ui, 'A1J'); stJ.lid, stJ.uid = 'A11J', 'A13J'
    stations = [stJ]
    nS = 4
    for i in range(1, nS + 1):
        s_ = offJ + (L_STRAIGHT - offJ) * i / nS
        st = Station(a_in(s_), ui, 'A1'); st.lid, st.uid = 'A11', 'A13'
        stations.append(st)
    st2 = slant_station(offE + 175, 'A1F'); st2.lid, st2.uid = 'A11F', 'A13F'
    stE = slant_station(offE, 'A1E'); stE.lid, stE.uid = 'A11E', 'A13E'
    # last radial: clear of the inner slanted former at the outer face, 150 mm before it
    end_out_ang = math.degrees(math.atan2(*reversed(tuple(c - o for c, o in zip(add2(add2(END_OUT, (-END_N[0], -END_N[1]), offE + 175 + t), END_D, 0), OC)))))
    a_last = (end_out_ang % 360) - math.degrees(150 / RO)
    nR = max(3, round((a_last - AJ) * math.pi / 180 * (RI + 120) / 190))
    for i in range(1, nR + 1):
        a = AJ + (a_last - AJ) * i / nR
        st = radial(OC, RI, a, 'A1'); st.lid, st.uid = 'A11', 'A13'
        stations.append(st)
    stations += [st2, stE]
    base_id, cr_id, top_id = f'{PREFIX}-A10', f'{PREFIX}-A12', f'{PREFIX}-A14'
    fps = build_arm(stations, m, PREFIX, base_id, cr_id, top_id, 0)
    # joint end formers carry the A/B bolt holes (same points as B04J)
    for pid, zb in ((f'{PREFIX}-A11J', 180), (f'{PREFIX}-A13J', 520)):
        PARTS[pid]['g'] = PARTS[pid]['g'].difference(Point(P['Ta'] - 110, zb).buffer(4.5, quad_segs=24))
    band = lambda w0, w1: arm_band(w0, w1, seam_off=P['joint'], end_off=43 - INSET)
    gpath = arm_path(90, P['joint'] + 60, 160)
    gline = LineString(gpath)
    gl = [tuple(gline.interpolate(f, normalized=True).coords[0]) for f in (0.0, 0.45, 1.0)]
    tr = vertical_traces(m)
    gl = [clear_spot(g_, tr, band(ARM['skin_in'][1] + 46, ARM['base'][1] - 45)) for g_ in gl]   # pad clear of the inner skin
    GLIDES.extend([(m, p) for p in gl])
    plate(base_id, 'أرضية الذراع المقوس', 'Arm-back base plate', band(*ARM['base']), P['base_z'], m,
          [mortise(f) for f in fps[base_id]] + glide_holes(gl))
    for p in gl:
        pad(m, p)
    plate(cr_id, 'لوح الكسرة المقوس', 'Arm-back crease plate', band(*ARM['crease']), ARM['crease_z'][0], m,
          [mortise(f) for f in fps[cr_id]])
    plate(top_id, 'غطاء الذراع المقوس', 'Arm-back top plate', band(*ARM['top']), ARM['top_z'][0], m,
          [mortise(f) for f in fps[top_id]])
    for pid, ar, en, (w0, w1, z0, z1), face, side in (
            (f'{PREFIX}-A21', 'كسوة الذراع المقوس من جوه', 'Arm-back inner skin', ARM['skin_in'], 0, -1),
            (f'{PREFIX}-A22', 'كسوة الذراع المقوس السفلية من بره', 'Arm-back lower outer skin', ARM['skin_lo'], 1, +1),
            (f'{PREFIX}-A23', 'كسوة الذراع المقوس العلوية من بره', 'Arm-back upper outer skin', ARM['skin_up'], 1, +1)):
        w = (w0, w1)[face]
        skin_curve(pid, ar, en, m, arm_path(w, P['joint'] + 1, 43 + 1), side, z0, z1)
    # ---- half-moon chaise seat: ribs parallel to the joint line L, one deck, one base
    quad = Polygon([add2(CQ, NB, -2), add2(CF, NB, -2), add2(CF, NB, 300), add2(CQ, NB, 300)])
    shell = unary_union([CHAISE.buffer(0.5), quad]).buffer(0)           # carry the curve past L, cut later
    if shell.geom_type != 'Polygon':
        shell = max(shell.geoms, key=lambda q: q.area)
    keepA = side_of_L(-P['joint'], 'A')
    base_pl = shell.buffer(-(DRUM_FOAM + SK)).intersection(keepA)
    skin_out = shell.buffer(-DRUM_FOAM).intersection(keepA)
    fp_base, fp_deck, lines = [], [], []
    offs = [P['joint'] + INSET + t / 2]
    while True:
        o = offs[-1] + 300
        try:
            r = joint_rib(base_pl, o, 'A')
        except Exception:
            break
        if r['L'] < 220:
            break
        offs.append(o)
    letters = 'BCDEFGH'
    for k, o in enumerate(offs):
        r = joint_rib(base_pl, o, 'A')
        g = box(0, P['base_top'], r['L'], P['deck_z'])
        tabs = bearer_tabs(0, r['L'])
        if k == 0:
            for a_ in r['bolts']:
                g = g.difference(Point(a_, 160).buffer(4.5, quad_segs=24))
            pid, ar = f'{PREFIX}-A03J', 'ضلع قعدة الشيزلونج على الوصلة'
        else:
            pid, ar = f'{PREFIX}-A02{letters[k - 1]}', 'ضلع قعدة الشيزلونج'
        part(pid, ar, 'Chaise seat rib' + (' on joint' if k == 0 else ''), tabs_on(g, tabs), module=m, note=f"L={r['L']:.0f}")
        r['st'].placement(pid)
        for a0, a1, zl, dz in tabs:
            (fp_base if zl == P['base_top'] else fp_deck).append(r['st'].footprint(a0, a1))
        lines.append(r['st'].footprint(0, r['L']))
        if k == 0:
            for a_ in r['bolts']:
                q = r['st'].P(a_)
                BOLTS.append(dict(joint='A/B', p=(*add2(q, NB, offs[0]), 160)))   # on the joint line L
    # glides between ribs
    gl = []
    for k in range(len(offs) - 1):
        o = (offs[k] + offs[k + 1]) / 2
        try:
            r = joint_rib(base_pl.buffer(-70), o, 'A')
        except Exception:
            continue
        for f_ in ((.22, .78) if r['L'] > 500 else (.5,)):
            gl.append(r['st'].P(r['L'] * f_))
    tr = vertical_traces(m)
    gl = [clear_spot(g_, tr, base_pl.buffer(-50)) for g_ in gl]
    GLIDES.extend([(m, p) for p in gl])
    plate(f'{PREFIX}-A01', 'أرضية قعدة الشيزلونج', 'Chaise seat base (half-moon)', base_pl, P['base_z'], m,
          [mortise(f) for f in fp_base] + glide_holes(gl))
    for p in gl:
        pad(m, p)
    plate(f'{PREFIX}-A05', 'سطح قعدة الشيزلونج', 'Chaise seat deck (half-moon)', skin_out, P['deck_z'], m,
          [mortise(f) for f in fp_deck] + vents(skin_out, 260, avoid=lines))
    # curved skin: from the joint line at the arm-back round the back, the arm side and the front to the joint line
    face = shell.buffer(-DRUM_FOAM)
    ring = face.exterior
    cutline = LineString([add2(add2(CP, NB, -P['joint']), LD, -3000), add2(add2(CP, NB, -P['joint']), LD, 3000)])
    ends = ring.intersection(cutline)
    ends = [ends] if ends.geom_type == 'Point' else list(ends.geoms)
    e0 = min(ends, key=lambda q: math.dist((q.x, q.y), CQ)); e1 = min(ends, key=lambda q: math.dist((q.x, q.y), CF))
    pts = max((boundary_arc(face, (e0.x, e0.y), (e1.x, e1.y), ccw=c, n=1200) for c in (True, False)), key=lambda q: LineString(q).length)
    # corners at the joint line and behind the arm-back end are foam, not bent ply: the skin is
    # cut there into pieces that never bend tighter than SKIN_R_MIN; the long front piece is halved
    pieces = split_tight(pts)
    longest = max(range(len(pieces)), key=lambda i: LineString(pieces[i]).length)
    lp = pieces[longest]
    if LineString(lp).length > 1600:
        h = len(lp) // 2
        pieces[longest:longest + 1] = [lp[:h + 1], lp[h:]]
    cen = face.representative_point()
    for i, seg in enumerate(pieces):
        side = 1 if LineString(seg).offset_curve(5).distance(cen) < LineString(seg).offset_curve(-5).distance(cen) else -1
        skin_curve(f'{PREFIX}-A0{6 + i}', f'كسوة جنب قعدة الشيزلونج (جزء {"أبجده"[i]})', f'Chaise seat side skin, part {i + 1}',
                   m, seg, side, P['base_z'], P['deck_z'])


def finished_plan():
    """Finished (upholstered) plan outline per module and per zone, for drawings."""
    g = 1.5
    xa = P['W'] - P['Ta']
    clipB = halfplane((XRM - g, 0), (0, 1), +1).intersection(halfplane(add2(CM, U(AJ - 90), g), U(AJ), -1))
    zones = dict(
        C_arm=box(xa, YF, P['W'], P['D']).difference(box(P['W'] - CORNER_R, P['D'] - CORNER_R, P['W'] + 1, P['D'] + 1))
              .union(Point(P['W'] - CORNER_R, P['D'] - CORNER_R).buffer(CORNER_R, quad_segs=32).intersection(box(xa, YF, P['W'], P['D']))),
        C_back=box(XRM + g, P['D'] - P['back_seat'], xa, P['D']),
        C_seat=box(XRM + g, YF, xa, P['D'] - P['back_seat']),
        B_back=ring_sector(CM, RM - P['back_seat'], RM, 89, AJ + 1, 720).intersection(clipB),
        B_seat=SEAT_B.intersection(side_of_L(g, 'B')).intersection(halfplane((XRM - g, 0), (0, 1), +1)),
        A_ring=arm_band(0, P['Ta'], seam_off=g),
        A_seat=CHAISE,
    )
    for k, v in zones.items():
        if v.geom_type == 'MultiPolygon':
            zones[k] = max(v.geoms, key=lambda q: q.area)
    return zones


# ---------------------------------------------------------------- build
def build():
    PARTS.clear(); PLACE.clear(); SKINS.clear(); GLIDES.clear(); BOLTS.clear(); BEARDECK.clear(); LINES.clear(); LAYOUT.clear()
    module_c(); module_b(); module_a()
    # skins with identical shape share an id; qty counts placements x layers
    for p in PARTS.values():
        if p['mat'] == 'ply4':
            p['qty'] = sum(1 for s in SKINS if s['id'] == p['id']) * p['layers']
        else:
            p['qty'] = sum(1 for q in PLACE if q['id'] == p['id'])
    return PARTS


def parts():
    if not PARTS:
        build()
    return [p for p in PARTS.values()]


def placements():
    if not PARTS:
        build()
    return PLACE


def gauges():
    """Female profile gauges (CNC, 18 ply) for the upholsterer: board minus finished section."""
    out = []
    m = 25
    arm = box(-m, P['crease'] - 50, P['Ta'] + 60, P['H'] + 60).difference(ARM_FINISHED).difference(box(-200, 0, 30, P['crease'] + 70))
    out.append(('G1', 'شابلونة قطاع الذراع الملفوف', 'Rolled arm section gauge', arm))
    bk = (box(-60, P['crease'] - 50, P['back_seat'] + 40, P['H'] + 60).difference(BACK_FINISHED)
          .difference(box(150, 0, 1000, P['seat_h'] - 30)))
    out.append(('G2', 'شابلونة قطاع الضهر الملفوف', 'Rolled back section gauge', bk))
    dr = box(DRUM_W - 180, P['chaise_h'] - 200, DRUM_W + 60, P['chaise_h'] + 30).difference(DRUM_FINISHED)
    out.append(('G3', 'شابلونة حرف قعدة الشيزلونج', 'Chaise seat edge gauge', dr))
    res = []
    for gid, ar, en, g in out:
        g = g.buffer(0)
        if g.geom_type == 'MultiPolygon':
            g = max(g.geoms, key=lambda q: q.area)
        res.append(dict(id=f'{PREFIX}-{gid}', ar=ar, en=en, g=g, qty=1, mat='ply18', module='ABC', layers=1, t=t, note='gauge'))
    return res


def timber():
    return [
        dict(id=f'{PREFIX}-T01', ar='قضيب زان تحت حرف سطح القعدة', en='Beech deck edge cleat, cut to fit', qty=10, w=30, d=30, l=260),
        dict(id=f'{PREFIX}-T02', ar='ركنات غرا وربط', en='Glue and screw blocks', qty=60, w=30, d=30, l=60),
    ]


def foam():
    ch = P['chaise_foam']
    return [
        dict(id='F01', ar='إسفنج قعدة الموديول ج', en='Seat C HR', qty=1, w=1080, d=730, h=P['seat_foam'], density='HR 40 تحت + HR 30 فوق'),
        dict(id='F02', ar='إسفنج قعدة الموديول ب', en='Seat B HR (cut to deck)', qty=1, w=1500, d=1050, h=P['seat_foam'], density='HR 40 تحت + HR 30 فوق'),
        dict(id='F03', ar='إسفنج قعدة الشيزلونج نص القمر', en='Chaise seat HR', qty=1, w=round(P['chaise_w']) + 20, d=round(P['chaise_d']) + 20, h=round(ch), density='HR 40 تحت + HR 30 فوق'),
        dict(id='F04', ar='حزام إسفنج جنب قعدة الشيزلونج', en='Chaise seat side band', qty=1, w=4300, d=35, h=round(P['chaise_h']), density='28-30 كجم/م3'),
        dict(id='F05', ar='إسفنج قدام القعدات', en='Seat front bands', qty=1, w=2000, d=35, h=round(P['seat_h']) - 30, density='28-30 كجم/م3'),
        dict(id='F06', ar='إسفنج الضهر من قدام', en='Back front comfort', qty=1, w=2500, d=70, h=round(P['H'] - P['seat_h']) + 30, density='HR 28-30'),
        dict(id='F07', ar='إسفنج ضهر ب وج الملفوف من ورا (نفس قطاع الذراع)', en='Rolled back rear build-up, B and C', qty=1, w=2800, d=45, h=1100, density='28-30 كجم/م3 + طبقة 20-22 ناعمة'),
        dict(id='F08', ar='إسفنج الذراع الملفوف (بلوكات)', en='Rolled arm build-up', qty=1, w=3300, d=45, h=1350, density='28-30 كجم/م3 + طبقة 20-22 ناعمة'),
        dict(id='F10', ar='بلوك آخر الذراع (يملا الكسرة آخر 170 مم)', en='Arm end cuff fill: crease filled for the last 170 mm', qty=2, w=round(CUFF + CUFF_FADE), d=75, h=round(P['crease'] + 60 - P['base_z']), density='35 كجم/م3 ناشف'),
        dict(id='F09', ar='حشو المخدات الثلاثة', en='Throw cushion inserts', qty=3, w=600, d=150, h=450, density='فايبر سيليكون أو ريش'),
    ]


def summary():
    ps = parts()
    a18 = sum(p['g'].area * p['qty'] for p in ps if p['mat'] == 'ply18') + sum(g['g'].area for g in gauges())
    a4 = sum(p['g'].area * p['qty'] for p in ps if p['mat'] == 'ply4')
    return dict(product='SF14 red curved sofa, 3 modules', revision=REVISION,
                status='ESTIMATED PROTOTYPE - NOT PRODUCTION APPROVED',
                source='SoftZ SF-014: 3 photographs; form fitted to all three (form_study), approved 2026-11-19, scaled to W 3400',
                dimensions_mm=dict(W=P['W'], D=P['D'], H=P['H'], seat=P['seat_h']),
                layout=dict(theta_deg=TH, RM=RM, OC=OC, CM=CM, XRM=XRM, AJ=AJ, straight=L_STRAIGHT, RO=RO, RI=RI,
                            aE_in=AE_IN, aE_out=AE_OUT, chaise=[P['chaise_w'], P['chaise_d']]),
                cnc_ply18_parts=sum(p['qty'] for p in ps if p['mat'] == 'ply18') + len(gauges()),
                cnc_ply4_pieces=sum(p['qty'] for p in ps if p['mat'] == 'ply4'),
                ply18_net_area_m2=a18 / 1e6, ply4_net_area_m2=a4 / 1e6,
                ply_net_mass_kg=(a18 * t * P['ply_density'] + a4 * P['ts'] * P['thin_density']) / 1e9,
                glides=len(GLIDES), joint_bolts=len(BOLTS),
                cuff_mm=CUFF, cuff_fade_mm=CUFF_FADE, seam_channel_r=SEAM_R, corner_r=CORNER_R,
                back_layout={k: dict(formers=len(v['solution']['formers']), bearers=len(v['solution']['bearers']),
                                     status=v['solution']['status'], cost=v['solution']['cost'], bound=v['solution']['bound'],
                                     u=[round(x, 1) for x in v['solution']['formers']], bearer_u=[round(x, 1) for x in v['solution']['bearers']])
                             for k, v in LAYOUT.items()},
                skin_min_radius_mm=min(r for sk in SKINS if sk['kind'] == 'curve' for _, r in local_radii(sk['pts'])),
                unresolved=['original dimensions beyond the published envelope', 'hidden original construction',
                            'fabric patterns after mockup', 'physical strength and stability', 'final foam firmness'])


def export():
    from shapely import constrained_delaunay_triangles
    build()
    (ROOT / 'build').mkdir(exist_ok=True)
    (ROOT / 'build/model.json').write_text(json.dumps(summary(), indent=2, ensure_ascii=False, default=float))
    data = []
    for q in PLACE:
        p = PARTS[q['id']]
        tris = [list(tt.exterior.coords)[:3] for tt in constrained_delaunay_triangles(p['g']).geoms]
        data.append(dict(**q, t=p['t'], module=p['module'],
                         rings=[list(p['g'].exterior.coords)] + [list(h.coords) for h in p['g'].interiors], triangles=tris))
    (ROOT / 'build/frames3d.json').write_text(json.dumps(dict(flat=data, skins=SKINS, glides=GLIDES, bolts=BOLTS), default=float))
    (ROOT / 'build/production_data.json').write_text(json.dumps(dict(
        parameters=P, summary=summary(),
        parts=[dict(id=p['id'], ar=p['ar'], en=p['en'], qty=p['qty'], mat=p['mat'], module=p['module'], layers=p['layers'],
                    bounds=list(p['g'].bounds), note=p.get('note', '')) for p in parts()] +
              [dict(id=g['id'], ar=g['ar'], en=g['en'], qty=1, mat='ply18', module='ABC', layers=1, bounds=list(g['g'].bounds), note='gauge') for g in gauges()],
        timber=timber(), foam=foam(), glides=GLIDES, bolts=BOLTS,
        back_layout_or=LAYOUT,
        sections=dict(arm={k: v for k, v in ARM.items()}, back={k: v for k, v in BACK.items()},
                      arm_finished=list(ARM_FINISHED.exterior.coords), back_finished=list(BACK_FINISHED.exterior.coords))),
        ensure_ascii=False, indent=1, default=float))
    s = summary()
    print('Model: %d ply18 parts, %d ply4 skin pieces, theta %.2f deg, RM %.1f' % (s['cnc_ply18_parts'], s['cnc_ply4_pieces'], TH, RM))


if __name__ == '__main__':
    export()
