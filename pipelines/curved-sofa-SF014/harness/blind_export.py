"""Blind test for a human judge, as for the Shiftfy optimiser: unlabelled pairs.

For each detail the owner looks at, the original SoftZ photo crop is shown next to
two renders through the same solved camera: one is REV-B, the other REV-C. Which
is which is not on the page; the order is random with a fixed seed per pair. The
answer key is written outside the project: ~/craft-suite/projects/sf14-blind-key/key.json.

  python harness/blind_export.py  ->  harness/blind/blind-test.html (self-contained)
"""
import base64, io, json, random, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'harness'))
from check_form import read_glb
from measure import CAMS, SIZE

PHOTOS = {'P1': 'SF-014-main.png', 'P2': 'SF-014-gallery-01.png', 'P3': 'SF-014-gallery-02.png'}
PAIRS = [
    ('arm_end_P3', 'P3', (60, 520, 820, 1032), 'Arm end from above: where the crease starts behind the end face'),
    ('arm_end_P2', 'P2', (60, 380, 560, 940), 'Arm end from the chaise side'),
    ('back_top_P3', 'P3', (40, 0, 640, 440), 'Top of the arm-back towards the middle module'),
    ('backs_P1', 'P1', (380, 420, 1300, 640), 'Backs of the middle and right modules, joints between modules'),
    ('whole_P1', 'P1', (0, 300, 1350, 900), 'Whole sofa, front three-quarter'),
]
COL = {'boucle': (150, 28, 34), 'plain': (175, 32, 38), 'hound': (160, 40, 46), 'metal': (190, 192, 196)}


def render(objs, cam_name):
    """Perspective render through a solved photo camera: flat Lambert shading, painter's order."""
    f, R, tm = CAMS[cam_name]
    w, h = SIZE[cam_name]
    C = -R.T @ tm                                           # camera centre
    light = np.array([-0.35, -0.55, 0.76]); light /= np.linalg.norm(light)
    tris, depth, shade = [], [], []
    for ob in objs:
        if ob['name'].lower().startswith('cushion'):
            continue                                        # loose accessories, not part of the form
        V = ob['v']; F = ob['f']
        c = V @ R.T + tm
        z = np.maximum(c[:, 2], 1.0)
        uv = np.column_stack([f * c[:, 0] / z + w / 2, f * c[:, 1] / z + h / 2])
        T = V[F]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        view = C - T.mean(1)
        n *= np.sign((n * view).sum(1, keepdims=True) + 1e-12)   # face the camera (two-sided)
        lam = 0.32 + 0.68 * np.clip(n @ light, 0, 1)
        base = np.array(COL.get(ob.get('kind', 'boucle'), COL['boucle']), float)
        tris.append(uv[F]); depth.append(z[F].mean(1))
        shade.append(np.clip(lam[:, None] * base[None, :], 0, 255))
    T = np.concatenate(tris); D = np.concatenate(depth); Sh = np.concatenate(shade)
    img = np.full((h, w, 3), 246, np.uint8)
    for i in np.argsort(-D):
        cv2.fillConvexPoly(img, np.round(T[i] * 4).astype(np.int32), tuple(int(x) for x in Sh[i]), lineType=cv2.LINE_AA, shift=2)
    return img


def kinds(objs):
    for ob in objs:
        n = ob['name']
        ob['kind'] = 'hound' if n == 'A seat' else ('plain' if n.endswith('seat') else ('metal' if n.startswith('glide') else 'boucle'))
    return objs


def b64(arr, q=86):
    buf = io.BytesIO(); Image.fromarray(arr).save(buf, 'JPEG', quality=q)
    return base64.b64encode(buf.getvalue()).decode()


def main():
    revs = {'B': ROOT / 'harness/baseline/SF14_sofa_finished_REV-B.glb',
            'C': sorted((ROOT / 'models').glob('SF14_sofa_finished_REV-C.glb'))[-1]}
    objs = {k: kinds(read_glb(p)[1]) for k, p in revs.items()}
    renders = {(k, n): render(objs[k], n) for k in revs for n in {p[1] for p in PAIRS}}
    photos = {n: np.asarray(Image.open(ROOT / 'reference/original' / fn).convert('RGB')) for n, fn in PHOTOS.items()}
    key, sections = {}, []
    for i, (pid, cam, (x0, y0, x1, y1), title) in enumerate(PAIRS, 1):
        order = ['B', 'C']
        random.Random(f'sf14-{pid}').shuffle(order)
        key[pid] = dict(X=order[0], Y=order[1])
        crop = lambda a: a[y0:y1, x0:x1]
        imgs = [('Photo (SoftZ original)', crop(photos[cam]))] + [(f'Render {lab}', crop(renders[(rv, cam)])) for lab, rv in zip('XY', order)]
        cells = ''.join(f'<figure><img alt="{t}" src="data:image/jpeg;base64,{b64(a)}"><figcaption>{t}</figcaption></figure>' for t, a in imgs)
        sections.append(f'<section><h2>{i}. {title}</h2><div class=row>{cells}</div>'
                        f'<p class=q>Which render matches the photo better? &nbsp; <label><input type=radio name={pid} value=X> X</label> '
                        f'<label><input type=radio name={pid} value=Y> Y</label> <label><input type=radio name={pid} value=same> same</label></p></section>')
    page = ('<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
            '<title>SF14 Blind Test</title><style>'
            ':root{--bg:#f6f4f1;--fg:#1d1a17;--muted:#6b645c;--line:#e2ddd6;--card:#fff}'
            '@media (prefers-color-scheme:dark){:root{--bg:#141210;--fg:#ece7e1;--muted:#a39b91;--line:#2c2824;--card:#1c1916}}'
            'body{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0;padding:16px;max-width:1500px;margin:auto}'
            'section{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:16px 0}'
            '.row{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}figure{margin:0}'
            'img{width:100%;height:auto;border-radius:8px;display:block}figcaption{color:var(--muted);font-size:13px;margin-top:4px}'
            '.q{font-weight:600}label{margin-right:14px;font-weight:400}pre{white-space:pre-wrap;background:var(--bg);padding:8px;border-radius:8px}'
            '</style><h1>SF14 blind test: two renders per detail</h1>'
            '<p>Each row shows the original SoftZ photo and two renders of the 3D model through the same solved camera. '
            'One render is the previous revision, the other the new one; which is which is not on this page. '
            'Throw cushions are left out of the renders (loose accessories). Pick the render that matches the photo better, then press the button and send the line it shows.</p>'
            + ''.join(sections) +
            '<p><button id=go>Show my answers</button></p><pre id=out></pre>'
            '<script>document.getElementById("go").onclick=()=>{const a=[...document.querySelectorAll("input:checked")].map(i=>i.name+"="+i.value);'
            'document.getElementById("out").textContent=a.join(" ")||"(nothing picked yet)"};</script></html>')
    out = ROOT / 'harness/blind'; out.mkdir(parents=True, exist_ok=True)
    (out / 'blind-test.html').write_text(page)
    kd = Path.home() / 'craft-suite/projects/sf14-blind-key'; kd.mkdir(parents=True, exist_ok=True)
    (kd / 'key.json').write_text(json.dumps(dict(note='X/Y -> revision per pair; B = REV-B, C = REV-C', key=key), indent=1))
    for (rv, n), im in renders.items():
        Image.fromarray(im).save(ROOT / f'harness/out/render_{n}_REV-{rv}.jpg', quality=85)
    print('blind test:', out / 'blind-test.html', round((out / 'blind-test.html').stat().st_size / 1e6, 2), 'MB; key outside the project:', kd / 'key.json')


if __name__ == '__main__':
    main()
