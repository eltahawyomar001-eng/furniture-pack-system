"""Report figures: traced features, fitted outlines (onion skin), held-out
overlays, and a coloured label render, all at the photo's own camera."""
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import formmodel as FM
import render as RD
import fit as FT
from observations import OBS
from common import load, OUT

FONT = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 15)
FONTB = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 22)
PALETTE = {RD.CHAISE: (235, 200, 40), RD.SEAT: (80, 170, 255), RD.BACK: (170, 90, 230), RD.ARM: (60, 200, 120), RD.PLINTH: (40, 40, 40)}
FEAT_COL = {}


def fcol(name):
    import colorsys, zlib
    if name not in FEAT_COL:
        h = (zlib.crc32(name.encode()) % 360) / 360
        FEAT_COL[name] = tuple(int(255 * c) for c in colorsys.hsv_to_rgb(h, .9, 1))
    return FEAT_COL[name]


def features_fig(n, path):
    im = Image.fromarray(load(n)).convert('RGB')
    im = Image.blend(im, Image.new('RGB', im.size, (255, 255, 255)), 0.35)
    d = ImageDraw.Draw(im)
    for name, (kind, pts, sig) in OBS[n].items():
        c = fcol(name)
        pts = [tuple(map(float, q)) for q in pts]
        if len(pts) > 1:
            d.line(pts, fill=c, width=3)
        for q in pts:
            d.line((q[0] - 6, q[1] - 6, q[0] + 6, q[1] + 6), fill=c, width=3)
            d.line((q[0] - 6, q[1] + 6, q[0] + 6, q[1] - 6), fill=c, width=3)
        q = pts[0]
        d.text((q[0] + 8, q[1] - 20), name, font=FONT, fill=(0, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255))
    d.text((14, 12), f'{n}: traced features', font=FONTB, fill=(0, 0, 0))
    im.save(path)


def outline_fig(n, cam, p, path, title, score=None):
    F = FM.Form(p)
    V = RD.View(cam, FT.SIZES[n], 1.0)
    L = V.labels(RD.parts(F, step=10))
    photo = load(n).astype(float)
    lab = np.load(OUT / f'labels_{n}.npz')
    col = np.zeros_like(photo)
    for pid, c in PALETTE.items():
        col[L == pid] = c
    m = (L > 0)[..., None]
    out = np.where(m, photo * 0.55 + col * 0.45, photo * 0.85 + 255 * 0.15)
    out = out.astype(np.uint8)
    def edge(mask):
        mask = mask.astype(np.uint8)
        return (cv2.dilate(mask, np.ones((3, 3), np.uint8)) - mask) > 0
    out[edge(lab['sofa'])] = (255, 255, 255)
    out[edge(L > 0)] = (0, 90, 255)
    out[edge(lab['chaise'])] = (255, 255, 255)
    out[edge(L == RD.CHAISE)] = (255, 140, 0)
    dc = lab['dc'] > 0
    out[dc] = (out[dc] * 0.5 + np.array([200, 200, 200]) * 0.5).astype(np.uint8)
    im = Image.fromarray(out)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 44), fill=(255, 255, 255))
    d.text((14, 10), title, font=FONTB, fill=(0, 0, 0))
    if score:
        d.text((14, im.height - 30), score, font=FONT, fill=(0, 0, 0), stroke_width=3, stroke_fill=(255, 255, 255))
    im.save(path)
    return L
