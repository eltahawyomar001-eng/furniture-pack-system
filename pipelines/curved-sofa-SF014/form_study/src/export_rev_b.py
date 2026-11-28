"""Export the approved outer form (out/final.pkl) to ../../build/form_rev_b.json in
model.py coordinates: origin at the front-left of the finished envelope, x to the
right, y to the back, mm, scaled so the overall width = 3400 (approved)."""
import json, math, pickle
import numpy as np
import formmodel as FM
import drawgeo as DG
from common import ROOT, OUT

s = pickle.load(open(OUT / 'final.pkl', 'rb'))
p = s['p']
k = 3400.0 / DG.Geo(p, 1.0).dims()['W']
G = DG.Geo(p, k)
fp = G.footprint()
x0d, y0d, x1d, y1d = fp.bounds                 # datum: x from the right arm face leftwards, y forwards from the back line
W, D = x1d - x0d, y1d - y0d


def M(q):
    """fit frame -> model frame"""
    q = np.asarray(q, float)
    xd, yd = (FM.XR - q[..., 0]) * k, (FM.YB - q[..., 1]) * k
    return np.stack([W - (xd - x0d), D - (yd - y0d)], -1)


F = G.F
deg = lambda a: float(a)
out = dict(
    source='form_study/out/final.pkl, scaled to W = 3400 (approved 2026-11-19)', scale=k,
    W=W, D=D, H=FM.H * k, arm_h=p['Ha'] * k, seat_h=p['hs'] * k, chaise_h=p['hc'] * k, crease=p['zc'] * k,
    plinth=p['hp'] * k,
    XRM=float(M(F.JF)[0]), C_depth=p['DC'] * k, C_arm=p['Ta'] * k,
    CM=M(F.CB).tolist(), RM=p['RB'] * k, TH=p['thB'], AJ=90 + p['thB'],
    Pb=M(F.Pb).tolist(), Pt=M(F.Pt).tolist(), straight=p['Lbr'] * k,
    OC=M(F.OC).tolist(), RO=p['RO'] * k, ring_w_fit=p['TaR'] * k, aE_in=p['aE'], aE_out=float(F.aEo),
    EC=M(F.EC).tolist(), ca=p['ca'] * k, cb=p['cb'] * k,
    CP=M(F.CP).tolist(), CF=M(F.CF).tolist(), JF=M(F.JF).tolist(),
    chaise_outline_fit=M(F.chaise_outline()).tolist(),
    affine=dict(k=k, bx=float(W - (FM.XR * k - x0d)), by=float(D - (FM.YB * k - y0d)),
                note='model = k * fit + (bx, by) in x/y; z_model = k * z_fit'),
)
# angles are unchanged by the mirror-free, uniform transform (x and y keep their senses)
(ROOT / 'build').mkdir(exist_ok=True)
(ROOT / 'build/form_rev_b.json').write_text(json.dumps(out, indent=1))
print({kk: (round(v, 1) if isinstance(v, float) else v) for kk, v in out.items() if kk != 'chaise_outline_fit'})
