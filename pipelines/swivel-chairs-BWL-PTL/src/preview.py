"""Quick look at the raw part geometry (not a deliverable)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapely import affinity
from model import *
from geom import ring_coords
from cad import call, ex, run, ROOT, pt

def draw(calls, g, dx, dy):
    for ring in ring_coords(affinity.translate(g, dx, dy)):
        calls.append(ex('pline', vertices=[pt(p) for p in ring[:-1]], closed=True))

calls = [call('new_drawing', metric=True)]
x = 0
for name, ang, q in A_rib_types():
    g = A_rib(ang)
    draw(calls, g, x - g.bounds[0], 0)
    calls.append(ex('text', at=[x + 40, -60], text=f'{name} {ang:.0f}', height=25))
    x += g.bounds[2] - g.bounds[0] + 40
draw(calls, A_deck(), 400, -900)
draw(calls, A_rim_ring(), 1400, -900)
draw(calls, A_bottom_ring(), 2400, -900)
y0 = -2000
x = 0
for name, ang, q in B_fin_types():
    g = B_fin(ang)
    draw(calls, g, x - g.bounds[0], y0)
    x += g.bounds[2] - g.bounds[0] + 40
draw(calls, B_deck(), 500, y0 - 600)
draw(calls, B_top_ring(), 1500, y0 - 600)
draw(calls, B_wing_core(), 2300, y0 - 1000)
draw(calls, B_back_core(), 2800, y0 - 1000)
calls.append(call('save', path=os.path.join(ROOT, 'build', 'preview', 'parts.png')))
run('preview_parts', calls)
