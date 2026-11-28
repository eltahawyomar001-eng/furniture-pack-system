#!/usr/bin/env python3
"""Finished (upholstered) chair envelopes as triangle/quad meshes for the Blender
'what comes out' renders. Same numbers as the drawings (model.py / views.py). Metres."""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import A, B, C, SW, DECK_Z1
import views as V
from shapely import affinity
from shapely.geometry import Polygon
from cad import ROOT

S = 0.001
meshes = []


def add(name, verts, faces, mat, ox=0.0):
    meshes.append(dict(name=name, verts=[[(x + ox) * S, y * S, z * S] for x, y, z in verts], faces=faces, mat=mat))


def loft(rings, closed=True):
    """rings: list of equal-length point lists -> verts, quad faces."""
    n = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(n if closed else n - 1):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append([a, b, b + n, a + n])
    return verts, faces


def cap(verts, faces, ring_start, n, center, flip=False):
    c = len(verts)
    verts.append(center)
    for j in range(n):
        a, b = ring_start + j, ring_start + (j + 1) % n
        faces.append([c, b, a] if flip else [c, a, b])


def extrude(poly2d, to3d, t, name, mat, ox):
    """Closed 2D outline -> slab of thickness t (both faces + sides). to3d(u, v, w) -> xyz."""
    pts = list(poly2d.exterior.coords)[:-1]
    n = len(pts)
    r0 = [to3d(u, v, -t / 2) for u, v in pts]
    r1 = [to3d(u, v, t / 2) for u, v in pts]
    verts, faces = loft([r0, r1])
    cu, cv = poly2d.centroid.x, poly2d.centroid.y
    cap(verts, faces, 0, n, to3d(cu, cv, -t / 2), flip=True)
    cap(verts, faces, n, n, to3d(cu, cv, t / 2))
    add(name, verts, faces, mat, ox)


def disc(name, d, z0, z1, mat, ox, n=96):
    r0 = [(d / 2 * math.cos(2 * math.pi * k / n), d / 2 * math.sin(2 * math.pi * k / n), z0) for k in range(n)]
    r1 = [(x, y, z1) for x, y, _ in r0]
    verts, faces = loft([r0, r1])
    cap(verts, faces, 0, n, (0, 0, z0), flip=True)
    cap(verts, faces, n, n, (0, 0, z1))
    add(name, verts, faces, mat, ox)


# ---------------------------------------------------------------- BWL
OX = 0.0
angs = list(range(0, 360, 3))
profiles = []
for a in angs:
    pr = M.A_finished_profile(float(a if a <= 180 else 360 - a))
    th = math.radians(a)
    profiles.append([(s * math.sin(th), s * math.cos(th), z) for s, z in pr])
# shell: transpose to rings (one ring per profile index)
L = min(len(p) for p in profiles)
rings = [[profiles[i][k] for i in range(len(angs))] for k in range(L)]
verts, faces = loft(rings)
cap(verts, faces, 0, len(angs), (0, 0, A['br_z0']), flip=True)
add('BWL_shell', verts, faces, 'leatherA', OX)
# roll: tube along the rim centreline
N, K = 240, 32
cl = V.A_centerline(N)
ring_pts = []
for i in range(N):
    p0, p1 = cl[i - 1], cl[(i + 1) % N]
    T = [p1[j] - p0[j] for j in range(3)]
    tl = math.sqrt(sum(t * t for t in T)); T = [t / tl for t in T]
    e1 = [T[1], -T[0], 0.0]; l1 = math.hypot(e1[0], e1[1]); e1 = [e / l1 for e in e1]
    e2 = [e1[1] * T[2] - e1[2] * T[1], e1[2] * T[0] - e1[0] * T[2], e1[0] * T[1] - e1[1] * T[0]]
    c = cl[i]
    ring_pts.append([(c[0] + A['rr'] * (math.cos(2 * math.pi * k / K) * e1[0] + math.sin(2 * math.pi * k / K) * e2[0]),
                      c[1] + A['rr'] * (math.cos(2 * math.pi * k / K) * e1[1] + math.sin(2 * math.pi * k / K) * e2[1]),
                      c[2] + A['rr'] * (math.cos(2 * math.pi * k / K) * e1[2] + math.sin(2 * math.pi * k / K) * e2[2])) for k in range(K)])
verts, faces = loft(ring_pts + [ring_pts[0]], closed=True)
add('BWL_roll', verts, faces, 'leatherA', OX)
# seat cushion + inner back (ruled surface from the seat edge up to the roll)
n = 120
seat_edge, roll_in = [], []
for k in range(n):
    th = 2 * math.pi * k / n
    r = M.egg(th, A['in_ax'], A['in_front'], A['in_back']) - A['back_build'] + 10
    seat_edge.append((r * math.sin(th), r * math.cos(th), A['seat_h']))
    rc = M.egg(th, A['a_c'], A['b_c'], A['b_c'])
    y = (rc - 55) * math.cos(th)
    roll_in.append(((rc - 55) * math.sin(th), y, M.A_rim_z(y) - 30))
low = [(x * 0.98, y * 0.98, DECK_Z1) for x, y, z in seat_edge]
verts, faces = loft([low, seat_edge])
cap(verts, faces, n, n, (0, 20, A['seat_h'] + 2))
add('BWL_seat', verts, faces, 'leatherA', OX)
verts, faces = loft([seat_edge, roll_in])
add('BWL_inner', verts, faces, 'leatherA', OX)
disc('BWL_base', SW['base_d_A'], SW['glide_h'], SW['base_top'], 'black', OX)

# ---------------------------------------------------------------- PTL
OX = 1500.0
prof = []
for k in range(7):
    ph = math.pi / 2 * k / 6
    prof.append((30 * (1 - math.sin(ph)), B['br_z0'] + 30 * (1 - math.cos(ph))))
for k in range(1, 8):
    ph = math.pi / 2 * k / 7
    prof.append((60 * (1 - math.cos(ph)), B['seat_h'] - 60 + 60 * math.sin(ph)))
nn = 160
rings = []
for inset, z in prof:
    o = M.B_outline(B['A'] - inset, B['B'] - inset, nn)
    rings.append([(x, y, z) for x, y in list(o.exterior.coords)[:-1]])
verts, faces = loft(rings)
cap(verts, faces, 0, nn, (0, 0, B['br_z0']), flip=True)
cap(verts, faces, (len(rings) - 1) * nn, nn, (0, 0, B['seat_h'] + 8))
add('PTL_block', verts, faces, 'leatherB', OX)
t = C['t'] + 2 * B['foam_petal']
wing2d = affinity.translate(M.petal(B['wing_w'] + 80, B['wing_h'] + 40 + (B['rail_z1'] - B['seat_h']), B['wing_r'] + 40), 0, 0)
for side, open_deg in ((1, 0.0), (-1, 45.0)):   # the photo shows the wing on the viewer's right open
    a = math.radians(open_deg)
    px, pz = B['rail_x_out'], B['rail_z1']
    xc = B['rail_x_out'] - C['t'] / 2
    def to3d(u, v, w, side=side, a=a, xc=xc, px=px, pz=pz):
        # u along y (wing width), v up from the seat top, w across (x); rotate about the hinge axis
        x0, z0 = xc + w, B['seat_h'] + v
        dx, dz = x0 - px, z0 - pz
        x1 = px + dx * math.cos(a) + dz * math.sin(a)
        z1 = pz - dx * math.sin(a) + dz * math.cos(a)
        return (side * x1, B['wing_y'] + u, z1)
    extrude(wing2d, to3d, t, f'PTL_wing{side}', 'leatherB', OX)
back2d = M.petal(B['back_w'] + 80, B['back_h'] + 40, B['back_r'] + 40)
for side in (1, -1):
    fan = math.radians(side * B['back_fan'])
    rec = math.radians(B['back_recline'])
    cx, cy = side * B['back_x'], V.B_BACK_Y - t / 2
    def to3d(u, v, w, fan=fan, rec=rec, cx=cx, cy=cy):
        # u along the petal width, v up the petal, w through the thickness (forward = +y before fan)
        yy = w * math.cos(rec) - v * math.sin(rec)
        zz = B['rail_z0'] + B['back_rail_h'] + v * math.cos(rec) + w * math.sin(rec)
        x = cx + u * math.cos(fan) - yy * math.sin(fan)
        y = cy + u * math.sin(fan) + yy * math.cos(fan)
        return (x, y, zz)
    extrude(back2d, to3d, t, f'PTL_back{side}', 'leatherB', OX)
cush = Polygon([(-250, 0), (250, 0), (250, 350), (-250, 350)]).buffer(-40).buffer(40)
def to3d_c(u, v, w):
    rec = math.radians(20)
    yy = -230 + w * math.cos(rec) - v * math.sin(rec)
    return (u + 20, yy, B['seat_h'] + v * math.cos(rec) + w * math.sin(rec))
extrude(cush, to3d_c, 150, 'PTL_cushion', 'leatherB', OX)
disc('PTL_base', SW['base_d_B'], SW['glide_h'], SW['base_top'], 'black', OX)

out = os.path.join(ROOT, 'build', 'finished3d.json')
json.dump(meshes, open(out, 'w'))
print(out, len(meshes), 'meshes', sum(len(m['verts']) for m in meshes), 'verts')
