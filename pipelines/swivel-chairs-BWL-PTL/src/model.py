"""Parametric model of the two lounge chairs and their shared swivel unit.

Units mm. Axes: x to the sitter's right, y forward (front of the chair = +y),
z up; the swivel axis is the z axis. Every drawing, CNC file and document is
generated from the values here, so change a value and rebuild.

  BWL  bowl swivel lounge chair (yellow round chair, photo 1)
  PTL  petal swivel armchair with folding wings (photo 2)
  SW   swivel unit + steel base, shared by both chairs
"""
import math
from shapely.geometry import Polygon, Point, LineString, LinearRing, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

from geom import bezier, dogbone_slot

OWNER = '[اسم المصنع]'
REVISION = 'B'          # B = after the physical-build audit (see SEND_REV-B/00_WHAT-CHANGED)
ISSUE_DATE = '2026-10-17'
STATUS = 'للمراجعة: عينة أولى'

# ---------------------------------------------------------------- shared
C = dict(
    t=18.0,            # plywood nominal thickness (measure the real board!)
    slot_clear=0.5,    # slot = board + clearance
    tool_d=6.0,        # router end mill used for the slots (dog-bones)
    gap=15.0,          # nest gap between parts and to the sheet edge (6 mm cutter + 9)
    sheet=(2440.0, 1220.0),
    ply_density=620.0,  # kg/m3, poplar/birch plywood (typical, not weighed)
    steel_density=7850.0,
)
C['slot_w'] = C['t'] + C['slot_clear']
C['dog_r'] = C['tool_d'] / 2 + 0.25

# ---------------------------------------------------------------- swivel unit (SW)
SW = dict(
    glide_h=12.0,        # M8 levelling glides, nylon/felt foot
    base_t=10.0,         # steel base disc thickness
    base_d_A=620.0,      # BWL base (visible black disc)
    base_d_B=640.0,      # PTL base (hidden under the seat block)
    glide_pcd_A=560.0,
    glide_pcd_B=580.0,
    glide_n=6,
    glide_tap=6.8,       # tap drill for M8 (tap through the 10 mm plate)
    base_hole_d=65.0,    # centre clearance (bearing insert / shaft end)
    side_t=10.0, side_len=180.0, side_h=120.0, side_gap=160.0,   # two side plates of the stand
    top_t=12.0, top_w=200.0,                                       # stand top plate
    ucf='UCF208', ucf_L=130.0, ucf_J=102.0, ucf_bolt_d=16.0, ucf_A=36.0, ucf_bolt='M14',
    shaft_d=40.0,
    collar_od=50.0, collar_t=10.0,      # must be smaller than the bearing's inner ring
    spider_d=300.0, spider_t=8.0, spider_pcd=250.0, spider_n=6, spider_hole=9.0,
    tnut='M8', tnut_len=13.0, spider_bolt_len=40.0,   # T-nuts driven in from the TOP of the deck
)
SW['base_top'] = SW['glide_h'] + SW['base_t']                      # 22
SW['top_plate_z0'] = SW['base_top'] + SW['side_h']                  # 142
SW['top_plate_z1'] = SW['top_plate_z0'] + SW['top_t']               # 154
SW['ucf_top'] = SW['top_plate_z1'] + SW['ucf_A']                    # 190 housing top
SW['collar_z0'] = SW['ucf_top'] + 7.0                               # inner ring stands ~7 mm proud
SW['collar_z1'] = SW['collar_z0'] + SW['collar_t']
SW['spider_z0'] = SW['collar_z1']
SW['spider_z1'] = SW['spider_z0'] + SW['spider_t']                  # 215 = chair deck underside
SW['shaft_z0'] = SW['base_top'] + 3.0
SW['shaft_z1'] = SW['spider_z1']
SW['shaft_len'] = SW['shaft_z1'] - SW['shaft_z0']

DECK_Z0 = SW['spider_z1']                  # 215
DECK_Z1 = DECK_Z0 + 2 * C['t']             # 251: two glued 18 mm layers
SLOT_Z0, SLOT_Z1 = DECK_Z0, DECK_Z0 + 2 * C['t'] + C['slot_clear']

# ---------------------------------------------------------------- BWL bowl chair
A = dict(
    W=1000.0, D=920.0, H=720.0,
    rr=90.0,                 # rim roll radius (finished, Ø180)
    front_top=450.0,         # rim top at the front = seat front edge
    seat_h=420.0,            # finished seat height (uncompressed)
    ring_hw=55.0,            # plywood rim ring: band ±55 around the roll centreline
    br_z0=40.0, br_od=630.0, br_id=470.0,   # bottom ring (skirt foot)
    in_ax=300.0, in_front=300.0, in_back=235.0,   # rib inner edge at deck level (seat zone)
    deck_lap=62.0,           # deck reaches this far past the rib inner edge (egg-crate lap)
    n_ribs=12,
    skin=30.0,               # outer build-up: 6 ply bands + 20 foam + wadding
    back_build=90.0,         # inside back: webbing + 80 foam + wadding
    vent_d=30.0,
)
A['a_c'] = A['W'] / 2 - A['rr']
A['b_c'] = A['D'] / 2 - A['rr']
A['z_back_c'] = A['H'] - A['rr']
A['z_front_c'] = A['front_top'] - A['rr']
A['tan_a'] = (A['z_back_c'] - A['z_front_c']) / (2 * A['b_c'])
A['alpha'] = math.degrees(math.atan(A['tan_a']))
A['z_mid'] = (A['z_back_c'] + A['z_front_c']) / 2
A['br_z1'] = A['br_z0'] + C['t']
A['ring_vt'] = C['t'] / math.cos(math.radians(A['alpha']))      # ring thickness measured vertically


def A_rim_z(y):
    """z of the rim-ring mid-plane (= roll centre plane) above plan point y."""
    return A['z_mid'] - y * A['tan_a']


def A_ring_inplane():
    """Rim ring true shape in its own (tilted) plane: u = x, v = y / cos(alpha)."""
    ca = math.cos(math.radians(A['alpha']))
    n = 720
    cl = [(A['a_c'] * math.sin(2 * math.pi * i / n), A['b_c'] / ca * math.cos(2 * math.pi * i / n)) for i in range(n)]
    ring = LinearRing(cl)
    outer = Polygon(ring).buffer(A['ring_hw'], 128, join_style=1)
    inner = Polygon(ring).buffer(-A['ring_hw'], 128, join_style=1)
    return outer.difference(inner), outer, inner


def _plan_from_inplane(g):
    ca = math.cos(math.radians(A['alpha']))
    return affinity.scale(g, 1.0, ca, origin=(0, 0))


def _ray_hits(poly_outline, theta):
    """Distance from the axis to where the radial ray at theta (0 = front, +x side positive) crosses a closed outline."""
    far = 3000.0
    ray = LineString([(0, 0), (far * math.sin(theta), far * math.cos(theta))])
    hit = ray.intersection(poly_outline.exterior)
    pts = [hit] if hit.geom_type == 'Point' else list(getattr(hit, 'geoms', []))
    return min(math.hypot(p.x, p.y) for p in pts)


def egg(theta, ax, front, back):
    """Radius of a plan 'egg': ellipse with semi-axis ax across, front/back semi-axes along y."""
    b = front if math.cos(theta) >= 0 else back
    return 1.0 / math.sqrt((math.sin(theta) / ax) ** 2 + (math.cos(theta) / b) ** 2)


def A_rib_angles():
    return [i * 360.0 / A['n_ribs'] for i in range(A['n_ribs'])]


def A_rib_types():
    """Unique rib shapes: angle 0 (front) .. 180 (back); 30..150 are used twice (left + right)."""
    out = []
    for i in range(A['n_ribs'] // 2 + 1):
        ang = i * 360.0 / A['n_ribs']
        qty = 1 if ang in (0.0, 180.0) else 2
        out.append((f'103{"ABCDEFG"[i]}', ang, qty))
    return out


_RING = A_ring_inplane()
M_RD_FRONT = egg(0.0, A['in_ax'], A['in_front'], A['in_back']) + A['deck_lap']
_RING_PLAN_OUT = _plan_from_inplane(_RING[1])
_RING_PLAN_IN = _plan_from_inplane(_RING[2])


def A_rib_data(ang_deg):
    th = math.radians(ang_deg)
    c = math.cos(th)
    s_out = _ray_hits(_RING_PLAN_OUT, th)
    s_in = _ray_hits(_RING_PLAN_IN, th)
    # ring underside along the rib, lowered by the tilt across the 18 mm thickness so the
    # ring rests on the high edge with no interference (wedge gap on the other face <= 2 x wedge)
    wedge = C['t'] / 2 * A['tan_a'] * abs(math.sin(th))
    zt = lambda s: A['z_mid'] - s * c * A['tan_a'] - A['ring_vt'] / 2 - wedge
    R_in = egg(th, A['in_ax'], A['in_front'], A['in_back'])
    R_d = R_in + A['deck_lap']
    R_m = R_in + A['deck_lap'] / 2
    return dict(theta=ang_deg, s_in=s_in, s_out=s_out, zt=zt, R_in=R_in, R_d=R_d, R_m=R_m, wedge=wedge,
                z_top_in=zt(s_in), z_top_out=zt(s_out))


def A_rib_curves(ang_deg):
    d = A_rib_data(ang_deg)
    b0 = (A['br_id'] / 2 + 5.0, A['br_z1'])           # bottom inner corner
    b1 = (A['br_od'] / 2, A['br_z1'])                 # bottom outer corner (flush with ring)
    top_out = (d['s_out'], d['z_top_out'])
    top_in = (d['s_in'], d['z_top_in'])
    dz = top_out[1] - b1[1]
    ds = top_out[0] - b1[0]
    outer = bezier(b1, (b1[0] + 0.55 * ds, b1[1] + 0.06 * dz), (top_out[0] + 0.02 * ds, top_out[1] - 0.45 * dz), top_out, 120)
    # inner (back support) edge above the deck slot
    p0 = (d['R_in'], SLOT_Z1)
    dzi = top_in[1] - p0[1]
    dsi = top_in[0] - p0[0]
    inner = bezier(p0, (p0[0] + 0.05 * dsi, p0[1] + 0.45 * dzi), (top_in[0] - 0.35 * dsi, top_in[1] - 0.25 * dzi), top_in, 120)
    return d, b0, b1, outer, inner


def A_rib(ang_deg):
    """Rib true shape in its own plane: x = distance from the swivel axis, y = height z."""
    d, b0, b1, outer, inner = A_rib_curves(ang_deg)
    pts = [b0, b1] + outer[1:]                               # bottom edge, outer curve up to the ring
    pts += [(d['s_in'], d['z_top_in'])]                      # top edge under the ring (straight, sloped)
    pts += list(reversed(inner))[1:]                         # inner curve down to the slot top
    pts += [(d['R_in'], SLOT_Z0)]                            # slot mouth (slot cut below)
    pts += [b0]
    poly = Polygon(pts)
    slot = dogbone_slot(d['R_in'] - 5.0, SLOT_Z0, d['R_m'], SLOT_Z1, 'x1', C['dog_r'])
    poly = poly.difference(slot)
    if not poly.is_valid:
        poly = poly.buffer(0)
    return poly


def A_rib_min_width(ang_deg):
    """Narrowest point of the rib above the deck (measured normal to the outer edge, approx.)."""
    poly = A_rib(ang_deg)
    d = A_rib_data(ang_deg)
    worst = 1e9
    for z in range(int(SLOT_Z1) + 10, int(min(d['z_top_in'], d['z_top_out'])) - 5, 5):
        seg = LineString([(0, z), (3000, z)]).intersection(poly)
        if seg.is_empty:
            continue
        L = seg.length
        worst = min(worst, L)
    return worst


def A_deck_outline():
    pts = []
    n = 720
    for i in range(n):
        th = 2 * math.pi * i / n
        R = egg(th, A['in_ax'], A['in_front'], A['in_back']) + A['deck_lap']
        pts.append((R * math.sin(th), R * math.cos(th)))
    return Polygon(pts)


def tnut_holes():
    r = SW['spider_pcd'] / 2
    return [(r * math.sin(math.radians(30 + 60 * i)), r * math.cos(math.radians(30 + 60 * i))) for i in range(SW['spider_n'])]


def A_deck():
    """One deck layer (two are glued together). Plan coordinates, front = +y."""
    g = A_deck_outline()
    for ang in A_rib_angles():
        d = A_rib_data(ang)
        th = math.radians(ang)
        # slot along the radial line from the deck edge inward to R_m (closed end at R_m)
        sl = dogbone_slot(d['R_m'], -C['slot_w'] / 2, d['R_d'] + 10.0, C['slot_w'] / 2, 'x0', C['dog_r'])
        sl = affinity.rotate(sl, 90 - ang, origin=(0, 0))       # x-axis -> radial direction at theta
        g = g.difference(sl)
    holes = [Point(p).buffer(5.0, 64) for p in tnut_holes()]           # Ø10 for M8 T-nuts
    holes += [Point(p).buffer(4.0, 64) for p in A_deck_pins()]         # Ø8 alignment pins (2 layers)
    holes += [Point(p).buffer(A['vent_d'] / 2, 64) for p in A_deck_vents()]
    holes += [Point(A_deck_front_mark()).buffer(4.0, 64)]
    return g.difference(unary_union(holes))


def A_deck_pins():
    return [(-200.0, 0.0), (200.0, 0.0)]


def A_deck_front_mark():
    """Small hole near the front edge, off the centre line: 'this side = front'."""
    return (60.0, M_RD_FRONT - 42.0)


def A_deck_slot_labels():
    """Rib letter next to each deck slot (for the CNC labels and the drawing)."""
    out = []
    for name, ang, q in A_rib_types():
        for a in ((ang,) if q == 1 else (ang, -ang)):
            th = math.radians(a)
            d = A_rib_data(abs(a))
            r = d['R_m'] - 34
            off = 22.0
            x = r * math.sin(th) + off * math.cos(th)
            y = r * math.cos(th) - off * math.sin(th)
            out.append((name[-1], (x, y)))
    return out


def A_deck_vents():
    pts = []
    for x in (-210, -105, 0, 105, 210):
        for y in (-165, -60, 60, 165):
            if abs(x) < 1 and abs(y) < 70:
                continue
            if math.hypot(x, y) < SW['spider_pcd'] / 2 + 30 and math.hypot(x, y) > SW['spider_pcd'] / 2 - 30:
                continue
            pts.append((float(x), float(y)))
    # keep vents inside the deck with a margin
    outline = A_deck_outline().buffer(-70)
    return [p for p in pts if outline.contains(Point(p))]


def A_bottom_ring():
    return Point(0, 0).buffer(A['br_od'] / 2, 256).difference(Point(0, 0).buffer(A['br_id'] / 2, 256))


def A_rim_ring():
    return _RING[0]


# finished (upholstered) envelope, for the general-assembly views
def A_finished_profile(ang_deg, n=60):
    """Outer finished skin in the rib plane (s, z): foot to the roll."""
    d, b0, b1, outer, inner = A_rib_curves(ang_deg)
    out = []
    for i in range(len(outer) - 1):
        (x0, z0), (x1, z1) = outer[i], outer[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        nx, nz = (z1 - z0) / L, -(x1 - x0) / L      # outward normal (right of the path going up)
        out.append((x0 + nx * A['skin'], z0 + nz * A['skin']))
    return [(A['br_od'] / 2 + A['skin'], A['br_z0'])] + out


def A_roll_centre(ang_deg):
    th = math.radians(ang_deg)
    r = egg(th, A['a_c'], A['b_c'], A['b_c'])
    y = r * math.cos(th)
    return r, A_rim_z(y)


# ---------------------------------------------------------------- PTL petal chair
B = dict(
    A=470.0, B=430.0, n=3.0,       # finished seat block plan: superellipse |x/A|^n + |y/B|^n = 1
    skin=30.0,                     # 5 bending ply + 20 foam + wadding
    br_z0=80.0, br_band=80.0,      # bottom ring (skirt foot)
    tr_band=90.0,                  # top ring band (2 x 18)
    seat_h=420.0,
    fin_w=90.0, n_fins=12,
    # wings (fold outward on ratchet hinges)
    rail_len=300.0, rail_y0=-260.0, rail_h=110.0,
    wing_w=340.0, wing_h=420.0, wing_r=150.0, wing_y=-110.0,
    wing_open_max=45.0,            # degrees from upright = end of travel of the headrest ratchet hinge
    hinge_dy=100.0,                # hinges at wing_y ± hinge_dy
    wing_bevel=60.0,               # 45° foam bevel at the outer bottom corner of the wing pillow
    # back petals (fixed)
    back_w=320.0, back_h=480.0, back_r=150.0, back_x=165.0, back_fan=12.0, back_recline=12.0,
    back_rail_len=280.0, back_rail_h=100.0,
    foam_petal=60.0,
)
B['A_f'] = B['A'] - B['skin']
B['B_f'] = B['B'] - B['skin']
B['br_z1'] = B['br_z0'] + C['t']
B['tr_z1'] = 320.0
B['tr_z0'] = B['tr_z1'] - 2 * C['t']
B['rail_z0'] = B['tr_z1']
B['rail_z1'] = B['rail_z0'] + B['rail_h']        # hinge axis height
B['rail_t'] = 2 * C['t']


def superellipse_r(theta, a, b, n):
    s, c = abs(math.sin(theta)), abs(math.cos(theta))
    return 1.0 / ((s / a) ** n + (c / b) ** n) ** (1.0 / n)


def B_outline(a=None, b=None, n_pts=720):
    a = a or B['A_f']
    b = b or B['B_f']
    pts = []
    for i in range(n_pts):
        th = 2 * math.pi * i / n_pts
        r = superellipse_r(th, a, b, B['n'])
        pts.append((r * math.sin(th), r * math.cos(th)))
    return Polygon(pts)


def B_x_at(y, a=None, b=None):
    a = a or B['A_f']
    b = b or B['B_f']
    return a * (1 - abs(y / b) ** B['n']) ** (1 / B['n'])


B['rail_x_out'] = min(B_x_at(B['rail_y0']), B_x_at(B['rail_y0'] + B['rail_len']))
B['rail_x_in'] = B['rail_x_out'] - B['rail_t']


def B_fin_angles():
    return [i * 360.0 / B['n_fins'] for i in range(B['n_fins'])]


def B_fin_types():
    """All PTL fins are the same rectangle with the same slot (radial width and heights
    do not depend on the angle), so there is one part number, 12 off."""
    return [('103', 0.0, B['n_fins'])]


def B_fin_data(ang):
    th = math.radians(ang)
    s_o = superellipse_r(th, B['A_f'], B['B_f'], B['n'])
    return dict(s_o=s_o, s_i=s_o - B['fin_w'], R_m=s_o - B['fin_w'] / 2)


def B_fin(ang):
    d = B_fin_data(ang)
    g = box(d['s_i'], B['br_z1'], d['s_o'], B['tr_z0'])
    slot = dogbone_slot(d['s_i'] - 5.0, SLOT_Z0, d['R_m'], SLOT_Z1, 'x1', C['dog_r'])
    return g.difference(slot)


def B_deck():
    g = B_outline()
    for ang in B_fin_angles():
        d = B_fin_data(ang)
        sl = dogbone_slot(d['R_m'], -C['slot_w'] / 2, d['s_o'] + 10.0, C['slot_w'] / 2, 'x0', C['dog_r'])
        g = g.difference(affinity.rotate(sl, 90 - ang, origin=(0, 0)))
    holes = [Point(p).buffer(5.0, 64) for p in tnut_holes()]
    holes += [Point(p).buffer(4.0, 64) for p in B_deck_pins()]
    holes += [Point(p).buffer(r, 64) for p, r in B_deck_lightening()]
    return g.difference(unary_union(holes))


def B_deck_pins():
    return [(-260.0, 0.0), (260.0, 0.0)]


def B_deck_lightening():
    # between the fins (45°, 135°...) and inside the ring of egg-crate joints (checked in verify.py)
    big = [((sx * 198.0, sy * 198.0), 75.0) for sx in (-1, 1) for sy in (-1, 1)]
    return big + [((0.0, 200.0), 55.0), ((0.0, -200.0), 55.0)]


def B_ring(band):
    o = B_outline()
    return o.difference(o.buffer(-band, 128, join_style=1))


def B_top_ring():
    return B_ring(B['tr_band'])


def B_bottom_ring():
    return B_ring(B['br_band'])


def B_side_rail():
    """Hinge rail, one 18 mm layer (two glued per side). Flat: x = along y of the chair, y = height."""
    return box(0, 0, B['rail_len'], B['rail_h'])


def B_back_rail():
    return box(0, 0, B['back_rail_len'], B['back_rail_h'])


def petal(w, h, r):
    """Petal core: straight bottom edge, big round top corners. Origin at bottom centre."""
    g = box(-w / 2, 0, w / 2, h - r)
    top = box(-w / 2 + r, h - r, w / 2 - r, h)
    corners = [Point(-w / 2 + r, h - r).buffer(r, 128), Point(w / 2 - r, h - r).buffer(r, 128)]
    g = unary_union([g, top] + corners)
    return g


def B_wing_core():
    """Wing core: petal above the hinge line (y = 0). The end stop at 45° is inside the
    headrest ratchet hinge. Hinge bolt holes are drilled on assembly from the hinge (template)."""
    return petal(B['wing_w'], B['wing_h'], B['wing_r'])


def B_back_core():
    return petal(B['back_w'], B['back_h'], B['back_r'])


# ---------------------------------------------------------------- checks + calculations

def checks():
    out = []
    # BWL: every rib wide enough, deck slot inside rib material
    for name, ang, q in A_rib_types():
        w = A_rib_min_width(ang)
        d = A_rib_data(ang)
        out.append((f'BWL rib {name} ({ang:.0f}°) narrowest {w:.0f} mm', w >= 55))
        # rib outer edge at deck height must pass the deck edge with margin
        poly = A_rib(ang)
        seg = LineString([(0, (SLOT_Z0 + SLOT_Z1) / 2), (3000, (SLOT_Z0 + SLOT_Z1) / 2)]).intersection(poly)
        s_max = max(c[0] for c in seg.coords) if seg.geom_type == 'LineString' else max(max(c[0] for c in gg.coords) for gg in seg.geoms)
        out.append((f'BWL rib {name}: outer edge at deck level {s_max:.0f} > deck edge {d["R_d"]:.0f} + 20', s_max > d['R_d'] + 20))
        out.append((f'BWL rib {name}: ring sits on the rib top ({d["s_in"]:.0f}..{d["s_out"]:.0f})', d['s_out'] - d['s_in'] > 100))
    # spider clears ribs and bottom ring
    out.append(('BWL bottom ring clears the swivel stand', A['br_id'] / 2 > SW['top_w'] / math.sqrt(2) + 60))
    # seat foam thickness
    out.append((f"BWL foam over the deck {A['seat_h'] - DECK_Z1:.0f} mm", 140 <= A['seat_h'] - DECK_Z1 <= 200))
    # PTL
    worst = max(B_x_at(y) - B['rail_x_out'] for y in (B['rail_y0'], B['rail_y0'] + B['rail_len'], 0.0) if B['rail_y0'] <= y <= B['rail_y0'] + B['rail_len'])
    out.append((f"PTL hinge rail stands on the top ring band (overhang {worst:.0f} < {B['tr_band'] - B['rail_t']:.0f})", worst < B['tr_band'] - B['rail_t']))
    out.append((f"PTL foam over the top ring {B['seat_h'] - B['tr_z1']:.0f} mm", 90 <= B['seat_h'] - B['tr_z1'] <= 130))
    out.append(('PTL deck below the top ring', DECK_Z1 + 20 < B['tr_z0']))
    out.append(('Swivel deck underside = spider top', abs(DECK_Z0 - SW['spider_z1']) < 1e-9))
    return out


def area(g):
    return g.area


def masses():
    t = C['t'] / 1000.0
    rho = C['ply_density']
    st = C['steel_density']
    m = {}
    # BWL
    ribs = sum(q * A_rib(a).area for _, a, q in A_rib_types())
    m['A_ply'] = (2 * A_deck().area + A_rim_ring().area + A_bottom_ring().area + ribs) * 1e-6 * t * rho
    m['A_ply_area_m2'] = (2 * A_deck().area + A_rim_ring().area + A_bottom_ring().area + ribs) * 1e-6
    m['A_base'] = math.pi * (SW['base_d_A'] / 2000) ** 2 * SW['base_t'] / 1000 * st
    # PTL
    fins = sum(q * B_fin(a).area for _, a, q in B_fin_types())
    ptl = 2 * B_deck().area + 2 * B_top_ring().area + B_bottom_ring().area + fins + 4 * B_side_rail().area + 4 * B_back_rail().area + 2 * B_wing_core().area + 2 * B_back_core().area
    m['B_ply'] = ptl * 1e-6 * t * rho
    m['B_ply_area_m2'] = ptl * 1e-6
    m['B_base'] = math.pi * (SW['base_d_B'] / 2000) ** 2 * SW['base_t'] / 1000 * st
    # swivel unit without the base disc
    side = 2 * SW['side_len'] * SW['side_h'] * SW['side_t']
    top = SW['top_w'] ** 2 * SW['top_t']
    spider = math.pi * (SW['spider_d'] / 2) ** 2 * SW['spider_t']
    shaft = math.pi * (SW['shaft_d'] / 2) ** 2 * SW['shaft_len']
    m['SW'] = (side + top + spider + shaft) * 1e-9 * st + 2 * 2.0     # + 2 x UCF208 (about 2 kg each)
    # foam, leather, webbing, hardware (estimates)
    m['A_soft'] = 9.0
    m['B_soft'] = 13.0
    m['A_total'] = m['A_ply'] + m['A_base'] + m['SW'] + m['A_soft']
    m['B_total'] = m['B_ply'] + m['B_base'] + m['SW'] + m['B_soft'] + 2 * 0.8     # 4 hinges
    return m


def stability():
    """Simplified overbalancing checks (method of EN 1022 for domestic seating):
    forward: 600 N down at 60 mm behind the front edge + 20 N forward at seat height.
    PTL wing: someone leaning 400 N on the tip of a fully opened wing.
    Restoring moment from the chair's own weight about the glide circle."""
    m = masses()
    g = 9.81
    out = {}
    # BWL
    rA = SW['glide_pcd_A'] / 2
    front = A['D'] / 2
    M_over = 600 * (front - 60 - rA) + 20 * A['seat_h']
    M_rest = m['A_total'] * g * rA
    out['A_forward'] = dict(over=M_over / 1000, rest=M_rest / 1000, sf=M_rest / M_over)
    # PTL forward
    rB = SW['glide_pcd_B'] / 2
    frontB = B['B']
    M_over = 600 * (frontB - 60 - rB) + 20 * B['seat_h']
    M_rest = m['B_total'] * g * rB
    out['B_forward'] = dict(over=M_over / 1000, rest=M_rest / 1000, sf=M_rest / M_over)
    # PTL wing tip at the max opening
    phi = math.radians(B['wing_open_max'])
    tip_x = B['rail_x_out'] + (B['wing_h'] + 30) * math.sin(phi)
    M_over = 400 * (tip_x - rB)
    out['B_wing'] = dict(over=M_over / 1000, rest=M_rest / 1000, sf=M_rest / M_over, tip_x=tip_x)
    # how much load on the wing tip tips the chair
    out['B_wing_tip_N'] = M_rest / (tip_x - rB)
    return out


if __name__ == '__main__':
    for msg, ok in checks():
        print(('  OK  ' if ok else '  FAIL') + ' ' + msg)
    print('alpha', round(A['alpha'], 2), 'ring vt', round(A['ring_vt'], 2))
    for name, ang, q in A_rib_types():
        d = A_rib_data(ang)
        b = A_rib(ang).bounds
        print(name, ang, q, 'R_in', round(d['R_in']), 's_in/out', round(d['s_in']), round(d['s_out']), 'top', round(d['z_top_in']), round(d['z_top_out']), 'bbox', [round(v) for v in b])
    print('deck bbox', [round(v) for v in A_deck().bounds], 'vents', len(A_deck_vents()))
    print('ring bbox', [round(v) for v in A_rim_ring().bounds])
    m = masses()
    print({k: round(v, 1) for k, v in m.items()})
    print({k: {kk: round(vv, 2) for kk, vv in v.items()} if isinstance(v, dict) else round(v) for k, v in stability().items()})
    print('PTL rail x', round(B['rail_x_out'], 1), 'deck', [round(v) for v in B_deck().bounds])
