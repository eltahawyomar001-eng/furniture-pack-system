"""GPU-free renderer and portable glTF export (same method as the BLC chair).

Frame: exact CNC geometry from frames3d.json, skins bent from their developed
shapes. Upholstery: the finished sections of model.py swept along the same plan
paths. Rasterizes triangles on CPU with a depth buffer.
"""
import json, math, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import model as M
import meshes as MS

ROOT = M.ROOT
W_IMG, H_IMG = 1600, 1100
FONT = '/System/Library/Fonts/Supplemental/Arial.ttf'
OC = np.array(M.OC)

HT = ["11110001", "11110010", "11110100", "11111000", "00011110", "00101110", "01001110", "10001110"]
HT = np.array([[int(c) for c in r] for r in HT])


def houndstooth(u, v, cell=7.0):
    i = np.floor(u / cell).astype(int) % 8
    j = np.floor(v / cell).astype(int) % 8
    return HT[j, i]


def vnoise(p, s):
    q = np.floor(p / s).astype(np.int64)
    h = (q[..., 0] * 73856093) ^ (q[..., 1] * 19349663) ^ (q[..., 2] * 83492791)
    return ((h % 1000) / 1000.0) - 0.5


class Camera:
    def __init__(self, direction=None, center=(1700, 800, 350), scale=.3, pos=None, target=None, f=None, roll=0.0):
        self.persp = pos is not None
        if self.persp:
            self.pos = np.array(pos, float)
            fwd = np.array(target, float) - self.pos
            fwd /= np.linalg.norm(fwd)
            right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right)
            up = np.cross(right, fwd)
            if roll:
                c, s = math.cos(roll), math.sin(roll)
                right, up = c * right + s * up, -s * right + c * up
            self.R = np.stack([right, up, fwd])
            self.f = f
        else:
            d = np.array(direction, float); d /= np.linalg.norm(d)
            right = np.cross([0, 0, 1], d); right /= np.linalg.norm(right)
            up = np.cross(d, right); up /= np.linalg.norm(up)
            self.R = np.stack([right, up, d])
            self.center = np.array(center, float)
            self.scale = scale
        self.view = None

    def project(self, v, W, H):
        if self.persp:
            c = (v - self.pos) @ self.R.T
            z = np.maximum(c[:, 2], 1)
            x = self.f * c[:, 0] / z + W / 2
            y = -self.f * c[:, 1] / z + H / 2
            return np.column_stack([x, y]), -c[:, 2]
        c = (v - self.center) @ self.R.T
        return np.column_stack([c[:, 0] * self.scale + W / 2, -c[:, 1] * self.scale + H * .56]), c[:, 2]

    def view_dir(self, pts):
        if self.persp:
            d = self.pos - pts
            return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
        return np.broadcast_to(self.R[2], pts.shape)


def raster(objs, cam, W=W_IMG, H=H_IMG, bg=(226, 222, 213), shadow=True, offsets=None):
    depth = np.full((H, W), -1e30)
    pix = np.zeros((H, W, 3), float)
    pix[:] = bg
    if shadow:
        sh = Image.new('L', (W, H), 0)
        dr = ImageDraw.Draw(sh)
        # contact shadow from the projected footprint
        foot = []
        for ob in objs:
            if ob['kind'] in ('frame', 'boucle', 'plain', 'hound', 'skin'):
                v = ob['v'][::7].copy(); v[:, 2] = 0
                xy, _ = cam.project(v, W, H)
                foot.append(xy)
        if foot:
            pts = np.vstack(foot)
            for p in pts[::3]:
                dr.ellipse((p[0] - 26, p[1] - 10, p[0] + 26, p[1] + 10), fill=60)
            sh = sh.filter(ImageFilter.GaussianBlur(30))
            pix *= (1 - np.array(sh)[:, :, None] / 330)
    light = np.array([-.35, -.6, .95]); light /= np.linalg.norm(light)
    fill = np.array([.6, -.3, .4]); fill /= np.linalg.norm(fill)
    for ob in objs:
        vv = ob['v'] if offsets is None else ob['v'] + offsets(ob)
        xy, zz = cam.project(vv, W, H)
        faces = ob['f']
        tris = vv[faces]
        ns = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        lens = np.linalg.norm(ns, axis=1)
        valid = lens > 1e-9
        ns[valid] /= lens[valid, None]
        smooth = ob['kind'] in ('boucle', 'plain', 'hound', 'metal')
        if smooth:
            vn = np.zeros_like(vv)
            for j in range(3):
                np.add.at(vn, faces[:, j], ns)
            vn /= np.maximum(np.linalg.norm(vn, axis=1)[:, None], 1e-9)
        base = np.array(ob['color']) * 255
        kind = ob['kind']
        for fi, inds in enumerate(faces):
            if not valid[fi]:
                continue
            p = xy[inds]; z = zz[inds]
            x0 = max(0, int(math.floor(p[:, 0].min()))); x1 = min(W - 1, int(math.ceil(p[:, 0].max())))
            y0 = max(0, int(math.floor(p[:, 1].min()))); y1 = min(H - 1, int(math.ceil(p[:, 1].max())))
            if x1 < x0 or y1 < y0:
                continue
            a, b, c = p
            den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(den) < 1e-9:
                continue
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            w0 = ((b[1] - c[1]) * (xx - c[0]) + (c[0] - b[0]) * (yy - c[1])) / den
            w1 = ((c[1] - a[1]) * (xx - c[0]) + (a[0] - c[0]) * (yy - c[1])) / den
            w2 = 1 - w0 - w1
            dz = w0 * z[0] + w1 * z[1] + w2 * z[2]
            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (dz > depth[y0:y1 + 1, x0:x1 + 1])
            if not mask.any():
                continue
            if smooth:
                nn = w0[..., None] * vn[inds[0]] + w1[..., None] * vn[inds[1]] + w2[..., None] * vn[inds[2]]
                nn /= np.maximum(np.linalg.norm(nn, axis=2)[..., None], 1e-8)
            else:
                nn = np.broadcast_to(ns[fi], (*w0.shape, 3))
            P = w0[..., None] * tris[fi, 0] + w1[..., None] * tris[fi, 1] + w2[..., None] * tris[fi, 2]
            vd = cam.view_dir(P)
            # two-sided lighting for thin shells
            flip = np.sum(nn * vd, axis=2) < 0
            nn = np.where(flip[..., None], -nn, nn)
            dif = np.maximum(0, nn @ light)
            dif2 = np.maximum(0, nn @ fill)
            col = np.broadcast_to(base, (*w0.shape, 3)).copy()
            if kind == 'hound':
                ang = np.arctan2(P[..., 1] - OC[1], P[..., 0] - OC[0]) * 560
                top = np.abs(nn[..., 2]) > .55
                u = np.where(top, P[..., 0], ang + P[..., 0] * 0)
                v = np.where(top, P[..., 1], P[..., 2])
                if ob['name'].startswith('Cushion'):
                    u, v = P[..., 0] + P[..., 1], P[..., 2]
                dark = houndstooth(u, v)
                col = np.where(dark[..., None] == 1, np.array([.30, .03, .05]) * 255, np.array([.86, .36, .36]) * 255)
            if kind == 'boucle':
                n1 = vnoise(P, 5.0) * .22 + vnoise(P + 2.5, 11.0) * .14
                col = col * (1 + n1[..., None])
            if kind == 'plain':
                col = col * (1 + vnoise(P, 3.0)[..., None] * .05)
            if kind in ('frame', 'skin'):
                g = np.sin((P[..., 0] * .9 + P[..., 1] * .4 + P[..., 2] * .2) / 3.5) * .05
                col = col * (1 + g[..., None])
            spec = np.zeros(w0.shape)
            if kind == 'metal':
                h = light + vd; h /= np.linalg.norm(h, axis=2)[..., None]
                spec = np.maximum(0, np.sum(nn * h, axis=2)) ** 30 * 160
            sheen = np.zeros(w0.shape)
            if kind in ('hound', 'plain'):
                sheen = (1 - np.abs(np.sum(nn * vd, axis=2))) ** 3 * 40
            rgb = col * (.42 + .62 * dif[..., None] + .18 * dif2[..., None]) + (spec + sheen)[..., None]
            tgt = pix[y0:y1 + 1, x0:x1 + 1]
            tgt[mask] = rgb[mask]
            depth[y0:y1 + 1, x0:x1 + 1][mask] = dz[mask]
    return np.uint8(np.clip(pix, 0, 255)), depth


def caption(img, sub, cap):
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT, 27); s = ImageFont.truetype(FONT, 19)
    d.text((55, 42), 'SF14  /  RED CURVED SOFA  /  3 MODULES', font=f, fill=(40, 39, 35))
    d.text((55, 82), sub, font=s, fill=(90, 87, 80))
    d.text((55, img.height - 62), cap + '  /  REV ' + M.REVISION, font=s, fill=(65, 62, 55))
    return img


SUB = 'REV-%s  |  form from the photos, approved  |  %d W x %d D x %d H mm  |  Seat %d mm' % (M.REVISION, M.P['W'], M.P['D'], M.P['H'], M.P['seat_h'])


def render(name, objs, cam, cap, offsets=None, W=W_IMG, H=H_IMG):
    pix, _ = raster(objs, cam, W, H, offsets=offsets)
    img = caption(Image.fromarray(pix), SUB, cap)
    img.save(ROOT / 'previews' / name)
    print('Rendered', name, flush=True)


def export_glb(path, selected, scope):
    buf = bytearray(); views = []; acc = []; nodes = []; mm = []; materials = []
    def data(arr, component, count, typ, mini=None, maxi=None, target=None):
        while len(buf) % 4:
            buf.append(0)
        start = len(buf); buf.extend(arr.tobytes()); vi = len(views)
        view = dict(buffer=0, byteOffset=start, byteLength=len(buf) - start)
        if target:
            view['target'] = target
        views.append(view)
        a = dict(bufferView=vi, componentType=component, count=count, type=typ)
        if mini is not None:
            a.update(min=mini, max=maxi)
        acc.append(a)
        return len(acc) - 1
    for ob in selected:
        v = ob['v'][:, [0, 2, 1]].astype('<f4') * .001
        v[:, 2] *= -1
        fi = ob['f'].astype('<u4').reshape(-1)
        pos = data(v, 5126, len(v), 'VEC3', v.min(0).tolist(), v.max(0).tolist(), 34962)
        idx = data(fi, 5125, len(fi), 'SCALAR', target=34963)
        materials.append(dict(name=ob['kind'], doubleSided=True, pbrMetallicRoughness=dict(
            baseColorFactor=[*ob['color'], 1], metallicFactor=.8 if ob['kind'] == 'metal' else 0,
            roughnessFactor=.35 if ob['kind'] == 'metal' else .85)))
        mm.append(dict(name=ob['name'], primitives=[dict(attributes=dict(POSITION=pos), indices=idx, material=len(materials) - 1)]))
        nodes.append(dict(name=ob['name'], mesh=len(mm) - 1))
    body = np.concatenate([ob['v'] for ob in selected if not ob['name'].startswith('Cushion')])
    dims = [int(round(float(c))) for c in body.max(0) - body.min(0)]          # floor to top, throw cushions loose
    doc = dict(asset=dict(version='2.0', generator='SF14 Craft Suite model.py CPU mesh export'), scene=0,
               scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=mm, materials=materials,
               buffers=[dict(byteLength=len(buf))], bufferViews=views, accessors=acc,
               extras=dict(status='Estimated prototype', revision=M.REVISION, scope=scope, dimensions_mm=dims))
    js = json.dumps(doc, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4); buf += b'\x00' * ((-len(buf)) % 4)
    path.write_bytes(struct.pack('<III', 0x46546c67, 2, 12 + 8 + len(js) + 8 + len(buf)) + struct.pack('<II', len(js), 0x4e4f534a)
                     + js + struct.pack('<II', len(buf), 0x004e4942) + buf)


VIEW_MAIN = dict(direction=(0.55, -2.4, 1.35), center=(1700, M.P['D'] / 2, 330), scale=.30)
VIEW_LEFT = dict(direction=(-1.25, -2.0, 1.9), center=(1500, M.P['D'] / 2 - 100, 300), scale=.30)
VIEW_REAR = dict(direction=(-0.9, 2.3, 1.05), center=(1700, M.P['D'] / 2 + 150, 330), scale=.30)    # from behind: rolled back + crease


def arm_layers():
    """C arm only, layers pulled apart vertically: the build order of the rolled arm."""
    fm = MS.frame_meshes()
    keep = []
    for ob in fm:
        n = ob['name']
        if ob['module'] != 'C':
            continue
        if any(k in n for k in ('C01', 'C11', 'C12', 'C13', 'C14', 'C24', 'C25', 'C26')):
            keep.append(ob)
    lift = {'C01': -170, 'C11': 0, 'C12': 160, 'C13': 330, 'C14': 520, 'C24': 0, 'C25': 0, 'C26': 330}
    def off(ob):
        for k, dz in lift.items():
            if k in ob['name']:
                o = np.zeros(3); o[2] = dz
                if k in ('C24',):
                    o[0] = -260
                if k in ('C25', 'C26'):
                    o[0] = 260
                return o
        return np.zeros(3)
    cam = Camera(direction=(1.6, -1.9, 1.1), center=(M.P['W'] - M.P['Ta'] / 2, (M.YF + M.P['D']) / 2, M.P['H'] / 2 + 200), scale=.62)
    pix, _ = raster(keep, cam, offsets=off)
    img = Image.fromarray(pix)
    d = ImageDraw.Draw(img); s = ImageFont.truetype(FONT, 19)
    caption(img, 'ROLLED ARM = FRAME SHAPE  |  every joint a CNC tab in a CNC mortise', 'Arm build order: base > lower formers > crease plate > upper formers > top plate > skins')
    img.save(ROOT / 'previews' / '3D_SF14_arm_layers.png')
    print('Rendered 3D_SF14_arm_layers.png', flush=True)


def build():
    up = MS.upholstery()
    fm = MS.frame_meshes()
    fin = [o for o in up]
    for old in (ROOT / 'models').glob('SF14_sofa_*_REV-*.glb'):
        old.unlink()
    export_glb(ROOT / f'models/SF14_sofa_finished_REV-{M.REVISION}.glb', fin, 'Sofa only, 3 modules, 3 throw cushions. Proposed upholstery.')
    export_glb(ROOT / f'models/SF14_sofa_frame_REV-{M.REVISION}.glb', fm, 'Sofa only, 3 modules. Frame from exact CNC geometry, skins bent from CNC developed shapes.')
    render('3D_SF14_finished.png', fin, Camera(**VIEW_MAIN), 'Proposed upholstered appearance')
    render('3D_SF14_finished_left.png', fin, Camera(**VIEW_LEFT), 'Proposed upholstered appearance, from the chaise side')
    render('3D_SF14_finished_rear.png', fin, Camera(**VIEW_REAR), 'From behind: the rolled section and its crease run round the whole back')
    render('3D_SF14_frame.png', fm, Camera(**VIEW_MAIN), 'Frame from exact CNC geometry with bent 2 x 4 mm skins')
    bare = [o for o in fm if o['kind'] != 'skin']
    render('3D_SF14_frame_noskins.png', bare, Camera(**VIEW_LEFT), 'Skeleton before skins: formers, plates, tabs and mortises')
    sep = {'A': np.array([-260, -260, 0]), 'B': np.array([0, 60, 0]), 'C': np.array([300, 0, 0]), 'ABC': np.zeros(3), '': np.zeros(3)}
    def off(ob):
        o = sep.get(ob['module'], np.zeros(3)).copy()
        if ob['kind'] in ('frame', 'skin') and any(k in ob['name'] for k in ('A05', 'B03', 'C03')):
            o[2] += 160
        return o
    render('3D_SF14_exploded.png', fm, Camera(**VIEW_MAIN), 'Three modules pulled apart; seat decks lifted', offsets=off)
    arm_layers()
    (ROOT / 'build/renderer_note.txt').write_text('Previews and GLB models generated with src/render_cpu.py from model.py (same CPU method as the BLC chair).\n')


if __name__ == '__main__':
    build()
