"""Diagnostics: fitted feature curves over the photos + plan view."""
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import formmodel as FM
import fit as FT
from observations import OBS
from common import load, OUT

FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 14)
COL = {}


def color(name):
    if name not in COL:
        h = (hash(name) % 360) / 360
        import colorsys
        COL[name] = tuple(int(255 * c) for c in colorsys.hsv_to_rgb(h, 1, 1))
    return COL[name]


def overlay(s, tag):
    F = FM.Form(s['p']); feats = F.features()
    outs = []
    for n, cam in s['cams'].items():
        im = Image.fromarray(load(n)); d = ImageDraw.Draw(im)
        for name, (kind, pts, sig) in OBS[n].items():
            X = s['gl'][name][None] if name in FT.GLIDES else feats[name]
            uv, _ = FT.project(cam, X, FT.SIZES[n])
            c = color(name)
            if len(uv) > 1:
                d.line([tuple(q) for q in uv], fill=c, width=2)
            for q in uv[:1] if len(uv) == 1 else []:
                d.ellipse((q[0] - 5, q[1] - 5, q[0] + 5, q[1] + 5), outline=c, width=2)
            for o in pts:
                d.line((o[0] - 5, o[1] - 5, o[0] + 5, o[1] + 5), fill=(255, 255, 255), width=2)
                d.line((o[0] - 5, o[1] + 5, o[0] + 5, o[1] - 5), fill=(255, 255, 255), width=2)
            d.text((pts[0][0] + 6, pts[0][1] - 16), name, font=FONT, fill=c)
        # plan outline at floor and seat height
        for poly, z, c in plan_polys(F):
            X = np.column_stack([poly, np.full(len(poly), z)])
            uv, _ = FT.project(cam, X, FT.SIZES[n])
            d.line([tuple(q) for q in uv], fill=c, width=1)
        im.save(OUT / f'diag_{tag}_{n}.png'); outs.append(im)
    plan(F, tag)


def plan_polys(F):
    p = F.p
    ch = F.chaise_outline()
    ro = F.ring_arc(p['RO']); ri = F.ring_arc(p['RO'] - p['TaR'])
    ringp = np.vstack([ro, ri[::-1], ro[:1]])
    bo = F.back_arc(p['RB']); bi = F.back_arc(p['RB'] - p['bt'])
    xj = F.xj
    C = np.array([[xj, FM.YB], [FM.XR, FM.YB], [FM.XR, FM.YB - p['DC'] - p['dA']], [FM.XR - p['Ta'], FM.YB - p['DC'] - p['dA']],
                  [FM.XR - p['Ta'], FM.YB - p['DC']], [xj, FM.YB - p['DC']], [xj, FM.YB]])
    Bseat = np.vstack([bi, [F.CP], [F.CF], [F.JF], bi[:1]])
    return [(np.vstack([ch, ch[:1]]), p['hc'], (255, 255, 0)), (ringp, p['Ha'], (0, 255, 0)),
            (C, p['hs'], (0, 200, 255)), (Bseat, p['hs'], (255, 0, 255)), (np.vstack([bo, bi[::-1], bo[:1]]), FM.H, (255, 128, 0))]


def plan(F, tag):
    S = 0.25
    im = Image.new('RGB', (1100, 900), (250, 250, 250)); d = ImageDraw.Draw(im)
    ox, oy = 200, 820
    T = lambda q: (ox + q[0] * S, oy - q[1] * S)
    for poly, z, c in plan_polys(F):
        d.line([T(q) for q in poly], fill=tuple(int(v * 0.8) for v in c), width=2)
    for g in (0, 1000, 2000, 3000):
        d.line((T((g, -900)), T((g, 1700))), fill=(220, 220, 220))
    for g in (-500, 0, 500, 1000, 1500):
        d.line((T((-600, g)), T((3500, g))), fill=(220, 220, 220))
    d.text((10, 10), f'{tag}: ' + ', '.join(f'{k}={v:.0f}' for k, v in F.summary().items()), font=FONT, fill=(0, 0, 0))
    im.save(OUT / f'plan_{tag}.png')
