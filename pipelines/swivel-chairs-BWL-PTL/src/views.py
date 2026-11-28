"""Finished (upholstered) envelopes and frame sections for the drawing views.

All functions return shapely geometry or point lists in view coordinates:
  front view  (x, z)   seen from the front, sitter's right on the right (the chairs are symmetric)
  section A-A (y, z)   cut at x = 0, seen from the chair's right side, front (+y) to the right
  plan        (x, y)   seen from above, front (+y) down on the sheet (y is flipped by the caller)
"""
import math
from shapely.geometry import Polygon, Point, LineString, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

import model as M
from model import A, B, C, SW, DECK_Z0, DECK_Z1, SLOT_Z0, SLOT_Z1

# ================================================================== BWL
def A_centerline(n=240):
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = A['a_c'] * math.sin(t), A['b_c'] * math.cos(t)
        out.append((x, y, M.A_rim_z(y)))
    return out


def _profile_z(prof, z):
    """s on a (s, z) profile at height z (profile z increasing), or None."""
    for (s0, z0), (s1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return s0 + (s1 - s0) * (z - z0) / (z1 - z0)
    return None


_PROFILES = None


def A_profiles():
    global _PROFILES
    if _PROFILES is None:
        _PROFILES = [(ang, M.A_finished_profile(ang)) for ang in range(0, 360, 5)]
    return _PROFILES


def A_shell_silhouette(axis):
    """Lower shell outline in front (axis='x') or side (axis='y') view."""
    right, left = [], []
    for z in range(int(A['br_z0']), 700, 4):
        hi, lo = None, None
        for ang, prof in A_profiles():
            s = _profile_z(prof, z)
            if s is None:
                continue
            th = math.radians(ang)
            v = s * (math.sin(th) if axis == 'x' else math.cos(th))
            hi = v if hi is None else max(hi, v)
            lo = v if lo is None else min(lo, v)
        if hi is None:
            continue
        right.append((hi, z))
        left.append((lo, z))
    return Polygon(right + list(reversed(left)))


def A_roll_view(axis):
    pts = A_centerline()
    return unary_union([Point(p[0] if axis == 'x' else p[1], p[2]).buffer(A['rr'], 24) for p in pts])


def A_front_view():
    sil = unary_union([A_shell_silhouette('x'), A_roll_view('x')])
    # front half of the roll: its top contour is visible across the seat front
    front = [p for p in A_centerline(480) if p[1] > 0]
    top = []
    for i in range(-int(A['a_c'] + A['rr']) + 2, int(A['a_c'] + A['rr']) - 1, 5):
        best = None
        for (xc, yc, zc) in front:
            d = i - xc
            if abs(d) < A['rr']:
                z = zc + math.sqrt(A['rr'] ** 2 - d * d)
                best = z if best is None else max(best, z)
        if best is not None:
            top.append((float(i), best))
    # crease where the roll sits on the lower shell (front half, approx. 50° below the roll equator)
    crease = [(xc, zc - A['rr'] * 0.77) for (xc, yc, zc) in sorted(front, key=lambda p: p[0]) if abs(xc) < A['a_c'] * 0.97]
    return sil, top, crease


def A_side_view():
    return unary_union([A_shell_silhouette('y'), A_roll_view('y')])


def A_ring_section(yc_sign):
    """Rim ring cross-section in the x = 0 plane (front: +1, back: -1), as (y, z) polygon."""
    al = math.radians(A['alpha'])
    ca, sa = math.cos(al), math.sin(al)
    vc = A['b_c'] / ca
    pts = []
    for dv, dn in ((-A['ring_hw'], -1), (A['ring_hw'], -1), (A['ring_hw'], 1), (-A['ring_hw'], 1)):
        v = yc_sign * (vc + dv)
        y = v * ca
        z = M.A_rim_z(y)
        pts.append((y + dn * C['t'] / 2 * sa, z + dn * C['t'] / 2 * ca))
    return Polygon(pts)


def A_section():
    """Frame parts cut by x = 0 (y, z) and the finished outline."""
    parts = {}
    f = M.A_rib(0.0)
    b = affinity.scale(M.A_rib(180.0), -1, 1, origin=(0, 0))
    parts['rib_front'] = f
    parts['rib_back'] = b
    d0, d180 = M.A_rib_data(0.0), M.A_rib_data(180.0)
    deck = box(-d180['R_d'], DECK_Z0, d0['R_d'], DECK_Z1)
    deck = deck.difference(box(d0['R_m'], DECK_Z0 - 1, d0['R_d'] + 1, DECK_Z1 + 1))
    deck = deck.difference(box(-d180['R_d'] - 1, DECK_Z0 - 1, -d180['R_m'], DECK_Z1 + 1))
    parts['deck'] = deck
    parts['ring_front'] = A_ring_section(1)
    parts['ring_back'] = A_ring_section(-1)
    ri, ro = A['br_id'] / 2, A['br_od'] / 2
    parts['br'] = unary_union([box(ri, A['br_z0'], ro, A['br_z1']), box(-ro, A['br_z0'], -ri, A['br_z1'])])
    return parts


def A_finished_section():
    """Finished outline in the x = 0 plane: outer skin, rolls, seat, inner back."""
    pf = M.A_finished_profile(0.0)
    pb = [(-s, z) for s, z in M.A_finished_profile(180.0)]
    roll_f = Point(A['b_c'], A['z_front_c']).buffer(A['rr'], 64)
    roll_b = Point(-A['b_c'], A['z_back_c']).buffer(A['rr'], 64)
    # inner back surface: rib inner edge moved in by the back build-up
    d, b0, b1, outer, inner = M.A_rib_curves(180.0)
    back_in = [(-(s - A['back_build']), z) for s, z in inner]
    return dict(skin_front=pf, skin_back=pb, roll_front=roll_f, roll_back=roll_b, back_in=back_in)


def A_plan():
    cl = A_centerline(360)
    roll = unary_union([Point(p[0], p[1]).buffer(A['rr'], 24) for p in cl])
    seat = []
    for i in range(360):
        th = 2 * math.pi * i / 360
        Rr = M.egg(th, A['in_ax'], A['in_front'], A['in_back']) - A['back_build']
        seat.append((Rr * math.sin(th), Rr * math.cos(th)))
    return roll, Polygon(seat)


# ================================================================== PTL
def B_block_front():
    """Seat block in front/side view: rounded rectangle (top edge R60, bottom R30)."""
    def rr(w, z0, z1, rt, rb):
        g = box(-w, z0 + rb, w, z1 - rt)
        g = unary_union([g, box(-w + rt, z1 - rt, w - rt, z1), box(-w + rb, z0, w - rb, z0 + rb),
                         Point(-w + rt, z1 - rt).buffer(rt, 32), Point(w - rt, z1 - rt).buffer(rt, 32),
                         Point(-w + rb, z0 + rb).buffer(rb, 32), Point(w - rb, z0 + rb).buffer(rb, 32)])
        return g
    return rr(B['A'], B['br_z0'], B['seat_h'], 60, 30), rr(B['B'], B['br_z0'], B['seat_h'], 60, 30)


def B_wing_slab(open_deg=0.0, side=1):
    """Finished wing in the front view (x, z): slab 18 + 2 x foam thick, round top."""
    t = C['t'] + 2 * B['foam_petal']
    xc = B['rail_x_out'] - C['t'] / 2          # core stands on the rail's outer half; hinge axis at the rail's top outer edge
    z0 = B['seat_h']
    z1 = B['rail_z1'] + B['wing_h'] + 40
    g = unary_union([box(xc - t / 2, z0, xc + t / 2, z1 - t / 2), Point(xc, z1 - t / 2).buffer(t / 2, 32)])
    # foam bevel at the outer bottom corner: lets the wing open without crushing the seat block
    xo = xc + t / 2
    c = B['wing_bevel']
    g = g.difference(Polygon([(xo - c, z0 - 1), (xo + 1, z0 - 1), (xo + 1, z0 + c)]))
    if open_deg:
        g = affinity.rotate(g, -open_deg, origin=(B['rail_x_out'], B['rail_z1']))
    if side < 0:
        g = affinity.scale(g, -1, 1, origin=(0, 0))
    return g


def B_back_petal_front(side):
    """Back petal seen from the front (x, z): rounded top, fanned (width x cos fan)."""
    w = (B['back_w'] + 2 * 40) * math.cos(math.radians(B['back_fan']))
    h = (B['back_h'] + 40) * math.cos(math.radians(B['back_recline']))
    z0 = B['rail_z0'] + B['back_rail_h']
    r = min(w / 2, B['back_r'] + 40)
    g = unary_union([box(-w / 2, z0, w / 2, z0 + h - r), box(-w / 2 + r, z0 + h - r, w / 2 - r, z0 + h),
                     Point(-w / 2 + r, z0 + h - r).buffer(r, 32), Point(w / 2 - r, z0 + h - r).buffer(r, 32)])
    return affinity.translate(g, side * B['back_x'], 0)


B_BACK_Y = -340.0      # back petal core bottom (front face) position, y


def B_back_petal_side():
    """Back petal seen from the side (y, z): reclined slab."""
    t = C['t'] + 2 * B['foam_petal']
    h = B['back_h'] + 40
    z0 = B['rail_z0'] + B['back_rail_h']
    g = unary_union([box(-t / 2, 0, t / 2, h - t / 2), Point(0, h - t / 2).buffer(t / 2, 32)])
    g = affinity.rotate(g, B['back_recline'], origin=(0, 0))
    return affinity.translate(g, B_BACK_Y - C['t'] / 2, z0)


def B_wing_side():
    """Wing seen from the side (y, z): petal outline + 40 mm all round."""
    g = M.petal(B['wing_w'] + 80, B['wing_h'] + 40 + (B['rail_z1'] - B['seat_h']), B['wing_r'] + 40)
    return affinity.translate(g, B['wing_y'], B['seat_h'])


def B_plan():
    block = M.B_outline(B['A'], B['B'])
    t = C['t'] + 2 * B['foam_petal']
    xc = B['rail_x_out'] - C['t'] / 2
    wings = []
    for sgn in (-1, 1):
        g = box(xc - t / 2, B['wing_y'] - B['wing_w'] / 2 - 40, xc + t / 2, B['wing_y'] + B['wing_w'] / 2 + 40)
        wings.append(affinity.scale(g, sgn, 1, origin=(0, 0)))
    backs = []
    depth = t * math.cos(math.radians(B['back_recline'])) + (B['back_h'] + 40) * math.sin(math.radians(B['back_recline']))
    for sgn in (-1, 1):
        w = B['back_w'] + 80
        g = box(-w / 2, B_BACK_Y - depth, w / 2, B_BACK_Y)
        g = affinity.rotate(g, sgn * B['back_fan'], origin=(0, B_BACK_Y))
        backs.append(affinity.translate(g, sgn * B['back_x'], 0))
    return block, wings, backs


def B_section():
    """Frame parts cut by x = 0 (y, z)."""
    parts = {}
    d0 = M.B_fin_data(0.0)
    d180 = M.B_fin_data(180.0)
    parts['fin_front'] = M.B_fin(0.0)
    parts['fin_back'] = affinity.scale(M.B_fin(180.0), -1, 1, origin=(0, 0))
    deck = box(-d180['s_o'], DECK_Z0, d0['s_o'], DECK_Z1)
    deck = deck.difference(box(d0['R_m'], DECK_Z0 - 1, d0['s_o'] + 1, DECK_Z1 + 1))
    deck = deck.difference(box(-d180['s_o'] - 1, DECK_Z0 - 1, -d180['R_m'], DECK_Z1 + 1))
    # lightening holes on the centre line
    for (x, y), rr in M.B_deck_lightening():
        if abs(x) < 1:
            deck = deck.difference(box(y - rr, DECK_Z0 - 1, y + rr, DECK_Z1 + 1))
    parts['deck'] = deck
    so_f, so_b = d0['s_o'], d180['s_o']
    tb, bb = B['tr_band'], B['br_band']
    parts['top_ring'] = unary_union([box(so_f - tb, B['tr_z0'], so_f, B['tr_z1']), box(-so_b, B['tr_z0'], -so_b + tb, B['tr_z1'])])
    parts['bottom_ring'] = unary_union([box(so_f - bb, B['br_z0'], so_f, B['br_z1']), box(-so_b, B['br_z0'], -so_b + bb, B['br_z1'])])
    return parts
