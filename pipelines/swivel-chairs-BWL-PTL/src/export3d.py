#!/usr/bin/env python3
"""Export every frame part as (rings, thickness, 4x4 placement) for the Blender preview.
Units in the JSON: metres. Same geometry as the CNC files."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import A, B, C, SW, DECK_Z0
import views as V
from shapely.geometry import Polygon, box, Point
from shapely import affinity
from cad import ROOT

S = 0.001
parts = []


def rings(g):
    gs = [g] if isinstance(g, Polygon) else list(g.geoms)
    out = []
    for p in gs:
        p = p.simplify(0.2)
        out.append([[x * S, y * S] for x, y in list(p.exterior.coords)[:-1]])
        for h in p.interiors:
            out.append([[x * S, y * S] for x, y in list(h.coords)[:-1]])
    return out


def add(chair, name, g, t, origin, ax, ay, kind='ply'):
    """origin: world point (mm) of local (0,0,0); ax, ay: world unit vectors of local x, y.
    The part spans local z from 0 to t along ax x ay."""
    az = (ax[1] * ay[2] - ax[2] * ay[1], ax[2] * ay[0] - ax[0] * ay[2], ax[0] * ay[1] - ax[1] * ay[0])
    m = [[ax[0], ay[0], az[0], origin[0] * S], [ax[1], ay[1], az[1], origin[1] * S], [ax[2], ay[2], az[2], origin[2] * S], [0, 0, 0, 1]]
    parts.append(dict(chair=chair, name=name, rings=rings(g), t=t * S, matrix=m, kind=kind))


def flat(chair, name, g, z0, t=C['t'], kind='ply'):
    add(chair, name, g, t, (0, 0, z0), (1, 0, 0), (0, 1, 0), kind)


def radial(chair, name, g, ang):
    th = math.radians(ang)
    u = (math.sin(th), math.cos(th), 0.0)
    n = (math.cos(th), -math.sin(th), 0.0)
    o = (-n[0] * C['t'] / 2, -n[1] * C['t'] / 2, 0.0)
    add(chair, name, g, C['t'], o, u, (0, 0, 1))


def steel(chair, base_d, ox):
    t = SW
    def disc(name, d, z0, th, hole=0):
        g = Point(0, 0).buffer(d / 2, 64)
        if hole:
            g = g.difference(Point(0, 0).buffer(hole / 2, 32))
        add(chair, name, g, th, (ox, 0, z0), (1, 0, 0), (0, 1, 0), 'steel')
    disc('base', base_d, t['glide_h'], t['base_t'], t['base_hole_d'])
    for sgn in (-1, 1):
        g = box(-t['side_len'] / 2, t['base_top'], t['side_len'] / 2, t['top_plate_z0'])
        add(chair, 'side', g, t['side_t'], (ox + sgn * t['side_gap'] / 2 + (0 if sgn > 0 else -t['side_t']), 0, 0), (0, 1, 0), (0, 0, 1), 'steel')
    add(chair, 'top', box(-t['top_w'] / 2, -t['top_w'] / 2, t['top_w'] / 2, t['top_w'] / 2), t['top_t'], (ox, 0, t['top_plate_z0']), (1, 0, 0), (0, 1, 0), 'steel')
    disc('ucf1', t['ucf_L'] * 0.9, t['base_top'], t['ucf_A'])
    disc('ucf2', t['ucf_L'] * 0.9, t['top_plate_z1'], t['ucf_A'])
    disc('shaft', t['shaft_d'], t['shaft_z0'], t['shaft_len'])
    disc('collar', t['collar_od'], t['collar_z0'], t['collar_t'])
    disc('spider', t['spider_d'], t['spider_z0'], t['spider_t'], t['shaft_d'])


# ---------------- BWL at x = -700
OX = -700.0
def shift(g, dx):
    return affinity.translate(g, dx / 1.0, 0)

for layer, z in (('deck1', DECK_Z0), ('deck2', DECK_Z0 + C['t'])):
    add('BWL', layer, M.A_deck(), C['t'], (OX, 0, z), (1, 0, 0), (0, 1, 0))
add('BWL', 'bottom_ring', M.A_bottom_ring(), C['t'], (OX, 0, A['br_z0']), (1, 0, 0), (0, 1, 0))
al = math.radians(A['alpha'])
ca, sa = math.cos(al), math.sin(al)
# ring mid-plane through (0,0,z_mid); local z spans the thickness, so start half a board below
o = (OX, -sa * (-C['t'] / 2) * 1.0, A['z_mid'] - ca * C['t'] / 2)
add('BWL', 'rim_ring', M.A_rim_ring(), C['t'], (OX + 0.0, -sa * C['t'] / 2, A['z_mid'] - ca * C['t'] / 2), (1, 0, 0), (0, ca, -sa))
for ang in M.A_rib_angles():
    a = ang if ang <= 180 else 360 - ang
    g = M.A_rib(a)
    th = math.radians(ang)
    u = (math.sin(th), math.cos(th), 0.0)
    n = (math.cos(th), -math.sin(th), 0.0)
    add('BWL', f'rib{ang:.0f}', g, C['t'], (OX - n[0] * C['t'] / 2, -n[1] * C['t'] / 2, 0), u, (0, 0, 1))
steel('BWL', SW['base_d_A'], OX)

# ---------------- PTL at x = +700
OX = 700.0
for layer, z in (('deck1', DECK_Z0), ('deck2', DECK_Z0 + C['t']), ('top1', B['tr_z0']), ('top2', B['tr_z0'] + C['t'])):
    g = M.B_deck() if 'deck' in layer else M.B_top_ring()
    add('PTL', layer, g, C['t'], (OX, 0, z), (1, 0, 0), (0, 1, 0))
add('PTL', 'bottom_ring', M.B_bottom_ring(), C['t'], (OX, 0, B['br_z0']), (1, 0, 0), (0, 1, 0))
for ang in M.B_fin_angles():
    th = math.radians(ang)
    u = (math.sin(th), math.cos(th), 0.0)
    n = (math.cos(th), -math.sin(th), 0.0)
    add('PTL', f'fin{ang:.0f}', M.B_fin(ang), C['t'], (OX - n[0] * C['t'] / 2, -n[1] * C['t'] / 2, 0), u, (0, 0, 1))
for sgn in (-1, 1):
    for k in range(2):
        x = B['rail_x_in'] + k * C['t']
        xw = sgn * x if sgn > 0 else -(x + C['t'])
        add('PTL', 'side_rail', M.B_side_rail(), C['t'], (OX + xw, B['rail_y0'], B['rail_z0']), (0, 1, 0), (0, 0, 1))
    # wing core: right wing upright, left wing open 45°
    ang = 0.0 if sgn > 0 else B['wing_open_max']
    a = math.radians(ang)
    # local x along +y, local y up (rotated outward), thickness outward
    up = (sgn * math.sin(a), 0.0, math.cos(a))
    out = (sgn * math.cos(a), 0.0, -math.sin(a))
    px = sgn * B['rail_x_out']
    # core stands on the rail's outer half: it spans 18 mm inward of the hinge axis
    org = (OX + px - out[0] * C['t'], B['wing_y'], B['rail_z1'] - out[2] * C['t'])
    # make local z (= x cross y) point outward: for sgn>0 use x=+y, for sgn<0 use x=-y
    ax = (0, 1, 0) if sgn > 0 else (0, -1, 0)
    add('PTL', 'wing_core', M.B_wing_core(), C['t'], org, ax, up)
    # back rails + back cores
    br = (sgn * B['back_x'], V.B_BACK_Y - C['t'] / 2 - C['t'] + 13)
    f = math.radians(sgn * B['back_fan'])
    d = (math.cos(f), math.sin(f), 0.0)
    nrm = (-math.sin(f), math.cos(f), 0.0)
    for k in range(2):
        o = (OX + br[0] - d[0] * B['back_rail_len'] / 2 - nrm[0] * (C['t'] - k * C['t']), br[1] - d[1] * B['back_rail_len'] / 2 - nrm[1] * (C['t'] - k * C['t']), B['rail_z0'])
        add('PTL', 'back_rail', M.B_back_rail(), C['t'], o, d, (0, 0, 1))
    r = math.radians(B['back_recline'])
    upb = (-nrm[0] * math.sin(r), -nrm[1] * math.sin(r), math.cos(r))
    o = (OX + br[0] - nrm[0] * 0, br[1] + C['t'], B['rail_z0'] + B['back_rail_h'])
    add('PTL', 'back_core', M.B_back_core(), C['t'], o, d, upb)
steel('PTL', SW['base_d_B'], OX)

out = os.path.join(ROOT, 'build', 'frames3d.json')
json.dump(parts, open(out, 'w'))
print(out, len(parts), 'parts')
