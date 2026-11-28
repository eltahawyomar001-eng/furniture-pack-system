"""Photo measurements for the spec, through the cameras solved in the form study.
Independent of src/: cameras from form_study/out/final.pkl and the affine in
build/form_rev_b.json; arm geometry from the approved form only.

  python harness/measure.py  ->  harness/out/measurements.json
"""
import json, math, pickle
from pathlib import Path
import numpy as np
import cv2

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / 'build/form_rev_b.json').read_text())
SIZE = {'P1': (1350, 1080), 'P2': (1280, 1024), 'P3': (1290, 1032)}


def cameras():
    fit = pickle.load(open(ROOT / 'form_study/out/final.pkl', 'rb'))
    k, B = F['affine']['k'], np.array([F['affine']['bx'], F['affine']['by'], 0.0])
    out = {}
    for n, c in fit['cams'].items():
        R, _ = cv2.Rodrigues(np.asarray(c[1:4], float))
        out[n] = (float(c[0]), R, k * np.asarray(c[4:7], float) - R @ B)
    return out


CAMS = cameras()


def proj(n, X):
    f, R, tm = CAMS[n]; w, h = SIZE[n]
    c = np.asarray(X) @ R.T + tm
    return np.column_stack([f * c[:, 0] / c[:, 2] + w / 2, f * c[:, 1] / c[:, 2] + h / 2])


OC, RO = np.array(F['OC']), F['RO']


def ring_pts(S, Z, depth):
    """Outer ring surface `depth` in from the outer face, S = arc length back from angle 230 deg."""
    r = RO - depth
    a = np.radians(230.0 - np.degrees(np.asarray(S) / r))
    return np.column_stack([OC[0] + r * np.cos(a), OC[1] + r * np.sin(a), Z])


def locate(n, uv, depth):
    S, Z = np.meshgrid(np.linspace(-400, 700, 1101), np.linspace(60, 720, 331))
    q = proj(n, ring_pts(S.ravel(), Z.ravel(), depth))
    d = np.hypot(q[:, 0] - uv[0], q[:, 1] - uv[1]); i = d.argmin()
    return float(S.ravel()[i]), float(Z.ravel()[i]), float(d[i])


# traced on 4x gridded crops (original photo pixels)
TRACE = {
    'P3': dict(tip=[(688, 890)], corner=[(785, 878)], note='end face edge-on (84 deg); outer corner = piping line'),
    'P2': dict(tip=[(335, 695)], corner=[(392, 690), (400, 690), (410, 690)],
               note='end face visible at 53 deg; outer corner = start of the shading change (392-410 px)'),
}


def main():
    out = dict(cuff={}, seams={})
    vals = []
    for n, t in TRACE.items():
        s_tip = locate(n, t['tip'][0], 9)[0]
        cs = [locate(n, c, 0)[0] for c in t['corner']]
        cuff = [s_tip - c for c in cs]
        vals += cuff
        out['cuff'][n] = dict(tip_s=round(s_tip), corner_s=[round(c) for c in cs], cuff_mm=[round(c) for c in cuff], note=t['note'])
    out['cuff']['estimate_mm'] = round(float(np.mean(vals)))
    out['cuff']['range_mm'] = [round(min(vals)), round(max(vals))]
    # back seam grooves: pixel -> position along the rear face from the A/B seam (B arc, then C straight)
    D, XRM, CM, RM, AJ = F['D'], F['XRM'], np.array(F['CM']), F['RM'], F['AJ']
    LB = np.radians(AJ - 90) * RM
    def back_pt(u, s, z):
        u = np.asarray(u, float); o = np.zeros((len(u), 3)); o[:, 2] = z
        b = u <= LB; a = np.radians(AJ - np.degrees(u[b] / RM))
        o[b, 0] = CM[0] + (RM - s) * np.cos(a); o[b, 1] = CM[1] + (RM - s) * np.sin(a)
        o[~b, 0] = XRM + u[~b] - LB; o[~b, 1] = D - s
        return o
    U_ = np.linspace(-200, LB + 1300, 3001)
    for n, x, y, seam in (('P1', 500, 520, 'A/B'), ('P1', 892, 500, 'B/C'), ('P2', 897, 330, 'B/C')):
        best = min(((float(np.hypot(*(proj(n, back_pt(U_, s_, z_)) - (x, y)).T).min()), s_, z_)
                    for z_ in np.linspace(450, 720, 28) for s_ in (110, 150, 190)))
        q = proj(n, back_pt(U_, best[1], best[2])); i = int(np.hypot(*(q - (x, y)).T).argmin())
        u = float(U_[i]); ref = 0.0 if seam == 'A/B' else LB
        out['seams'][f'{n} {seam}'] = dict(px=[x, y], offset_from_seam_mm=round(u - ref), resid_px=round(best[0], 2))
    q = proj('P1', np.array([[XRM - 50, D - 150, 600], [XRM + 50, D - 150, 600]]))
    mmpx = 100 / float(np.hypot(*(q[1] - q[0])))
    out['seams']['P1 B/C dark band'] = dict(px=13, mm=round(13 * mmpx), mm_per_px=round(mmpx, 2))
    print(json.dumps(out, indent=1))
    (ROOT / 'harness/out').mkdir(parents=True, exist_ok=True)
    (ROOT / 'harness/out/measurements.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
