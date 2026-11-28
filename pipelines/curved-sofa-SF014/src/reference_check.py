"""Photo gate (REV-B): the finished upholstery model from meshes.py, seen through
the three cameras solved in the form study (form_study/out/final.pkl), laid over
the three original SoftZ photos. Scores = overlap of the whole sofa outline and
of the houndstooth chaise with the photo masks (form_study/out/labels_*.npz),
throw cushions excluded (loose accessories). Gate set before the run: outline
>= 90 % and chaise >= 78 % in every photo.
"""
import json, math, pickle, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
import model as M
import meshes as MS

ROOT = M.ROOT
FS = ROOT / 'form_study'
sys.path.insert(0, str(FS / 'src'))
FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'
PHOTOS = {'P1': 'SF-014-main.png', 'P2': 'SF-014-gallery-01.png', 'P3': 'SF-014-gallery-02.png'}
TITLES = {'P1': 'P1 front three-quarter', 'P2': 'P2 chaise side', 'P3': 'P3 high view'}
GATE = dict(outline=0.90, chaise=0.78)


def cameras():
    fit = pickle.load(open(FS / 'out/final.pkl', 'rb'))
    aff = json.loads((ROOT / 'build/form_rev_b.json').read_text())['affine']
    k, B = aff['k'], np.array([aff['bx'], aff['by'], 0.0])
    out = {}
    for n, c in fit['cams'].items():
        R, _ = cv2.Rodrigues(np.asarray(c[1:4], float))
        out[n] = (float(c[0]), R, k * np.asarray(c[4:7], float) - R @ B)
    return out


def labels(objs, cam, size):
    f, R, tm = cam
    w, h = size
    tris, depth, lab = [], [], []
    for ob in objs:
        if ob['name'].startswith('Cushion'):
            continue
        c = ob['v'] @ R.T + tm
        z = np.maximum(c[:, 2], 1.0)
        uv = np.column_stack([f * c[:, 0] / z + w / 2, f * c[:, 1] / z + h / 2])
        T = uv[ob['f']]
        tris.append(T); depth.append(z[ob['f']].mean(1))
        lab.append(np.full(len(T), 2 if ob['name'] == 'A seat' else 1, np.uint8))
    T = np.concatenate(tris); D = np.concatenate(depth); Lb = np.concatenate(lab)
    order = np.argsort(-D)                                   # painter: far first
    img = np.zeros((h, w), np.uint8)
    for i in order:
        cv2.fillConvexPoly(img, np.round(T[i] * 4).astype(np.int32), int(Lb[i]), lineType=cv2.LINE_8, shift=2)
    return img


def iou(a, b, valid):
    a, b = a & valid, b & valid
    u = (a | b).sum()
    return float((a & b).sum() / u) if u else 1.0


def edge(m):
    m = m.astype(np.uint8)
    return (cv2.dilate(m, np.ones((3, 3), np.uint8)) - m) > 0


def gap(a, b, valid):
    ea, eb = edge(a) & valid, edge(b) & valid
    da = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 3)
    db = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, 3)
    return float((da[ea].mean() + db[eb].mean()) / 2)


def build():
    objs = MS.upholstery()
    cams = cameras()
    res, panels = {}, []
    F1, F2 = ImageFont.truetype(FONT, 26), ImageFont.truetype(FONT, 20)
    for n, fn in PHOTOS.items():
        photo = np.asarray(Image.open(ROOT / 'reference/original' / fn).convert('RGB'))
        h, w = photo.shape[:2]
        L = labels(objs, cams[n], (w, h))
        ph = np.load(FS / f'out/labels_{n}.npz')
        valid = ph['dc'] == 0
        ms, mc = L > 0, L == 2
        r = dict(outline=iou(ms, ph['sofa'] > 0, valid), chaise=iou(mc, ph['chaise'] > 0, valid),
                 outline_gap_px=gap(ms, ph['sofa'] > 0, valid), chaise_gap_px=gap(mc, ph['chaise'] > 0, valid))
        r['passed'] = r['outline'] >= GATE['outline'] and r['chaise'] >= GATE['chaise']
        res[n] = r
        over = photo.astype(float) * 0.8 + 255 * 0.2
        col = np.zeros_like(over); col[ms] = (60, 120, 255); col[mc] = (255, 170, 0)
        over = np.where((L > 0)[..., None], over * 0.6 + col * 0.4, over).astype(np.uint8)
        over[edge(ph['sofa'] > 0)] = (255, 255, 255); over[edge(ms)] = (0, 60, 230)
        over[edge(ph['chaise'] > 0)] = (255, 255, 255); over[edge(mc)] = (255, 120, 0)
        im = Image.fromarray(over)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w, 70), fill=(255, 255, 255))
        d.text((16, 8), TITLES[n], font=F1, fill=(0, 0, 0))
        d.text((16, 40), f"outline {r['outline']*100:.1f}%  (gate 90)   chaise {r['chaise']*100:.1f}%  (gate 78)   {'PASS' if r['passed'] else 'FAIL'}",
               font=F2, fill=(0, 110, 0) if r['passed'] else (200, 0, 0))
        panels.append(im)
    k = 0.6
    ws = [int(p.width * k) for p in panels]; hs = [int(p.height * k) for p in panels]
    sheet = Image.new('RGB', (sum(ws) + 40, max(hs) + 160), (243, 241, 236))
    x = 10
    for p, ww, hh in zip(panels, ws, hs):
        sheet.paste(p.resize((ww, hh), Image.LANCZOS), (x, 90)); x += ww + 10
    d = ImageDraw.Draw(sheet)
    d.text((14, 20), f'SF14 REV {M.REVISION}  -  finished model (meshes.py) through the three solved cameras, over the original SoftZ photos',
           font=ImageFont.truetype(FONT, 28), fill=(30, 30, 30))
    d.text((14, 56), 'Blue = model outline, white = photo outline; orange = model chaise. Throw cushions are not scored (loose accessories).',
           font=ImageFont.truetype(FONT, 18), fill=(70, 70, 70))
    d.text((14, max(hs) + 110), 'Cameras and form from form_study/ (approved 2026-11-19). Depth and back thickness are the least certain numbers; see the release notes.',
           font=ImageFont.truetype(FONT, 18), fill=(70, 70, 70))
    sheet.save(ROOT / 'reference/SF14_reference_comparison.png')
    # top/side pair kept for the guides: the high photo next to the chaise-side render
    top = Image.open(ROOT / 'reference/original/SF-014-gallery-02.png').convert('RGB')
    left = Image.open(ROOT / 'previews/3D_SF14_finished_left.png').convert('RGB')
    hh = 520
    a = top.resize((int(top.width * hh / top.height), hh), Image.LANCZOS)
    b = left.crop((250, 90, 1500, 1000)).resize((int(1250 * hh / 910), hh), Image.LANCZOS)
    pair = Image.new('RGB', (a.width + b.width + 90, hh + 120), (243, 241, 236))
    pair.paste(a, (30, 80)); pair.paste(b, (60 + a.width, 80))
    ImageDraw.Draw(pair).text((30, 25), 'High photo (left) and the REV-B model from the chaise side (right)', font=F2, fill=(30, 30, 30))
    pair.save(ROOT / 'reference/SF14_top_comparison.png')
    gate = dict(source='reference/original (SoftZ photos as published)', gate=GATE, photos=res,
                passed=all(r['passed'] for r in res.values()),
                limitation='Cameras solved in form_study; single product photos, not a scan. Throw cushions excluded.')
    (ROOT / 'build/reference_gate.json').write_text(json.dumps(gate, indent=2))
    print('Reference gate:', {n: (round(r['outline'], 3), round(r['chaise'], 3)) for n, r in res.items()}, 'PASS' if gate['passed'] else 'FAIL')


if __name__ == '__main__':
    build()
