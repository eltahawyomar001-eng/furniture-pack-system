"""Photo label maps: sofa silhouette (masks.py), houndstooth chaise region
(local contrast), and hand-drawn 'don't care' polygons over the loose throw
cushions, which are accessories that move between shots."""
import cv2
import numpy as np
from common import load, OUT
from masks import mask as sofa_mask

CUSHIONS = {
    'P1': [[(206, 458), (420, 438), (458, 582), (228, 606)],          # plain, left
           [(551, 426), (735, 416), (770, 556), (570, 577)],          # houndstooth
           [(950, 431), (1160, 436), (1160, 562), (938, 562)]],       # plain, right
    'P2': [[(213, 288), (432, 231), (535, 482), (300, 430)],
           [(553, 222), (747, 197), (856, 410), (622, 472)],
           [(1022, 183), (1280, 178), (1280, 425), (1058, 402)]],
    'P3': [[(160, 300), (243, 93), (472, 330), (474, 562), (320, 560)],
           [(246, 0), (482, 0), (472, 245), (416, 245), (248, 70)],
           [(596, 0), (705, 0), (702, 52), (618, 52)]],
}
WIN = {'P1': 9, 'P2': 15, 'P3': 15}
TH = {'P1': 0.30, 'P2': 0.27, 'P3': 0.24}
# generous box around the chaise; outside it GrabCut may not label houndstooth
ROI = {'P1': (140, 560, 675, 860), 'P2': (460, 460, 1135, 930), 'P3': (0, 0, 1290, 1032)}


def dontcare(name, shape):
    m = np.zeros(shape[:2], np.uint8)
    for poly in CUSHIONS[name]:
        cv2.fillPoly(m, [np.array(poly, np.int32)], 1)
    return cv2.dilate(m, np.ones((9, 9), np.uint8))


def hound(name):
    # houndstooth = high local contrast relative to local brightness (works in shade too);
    # thin seam/edge lines also score high, so the map is smoothed and opened
    im = load(name).astype(np.float32)
    g = im.mean(2) + 1
    k = WIN[name]
    mu = cv2.blur(g, (k, k)); sd = np.sqrt(np.maximum(cv2.blur(g * g, (k, k)) - mu * mu, 0))
    cvm = cv2.blur(sd / mu, (2 * k + 1, 2 * k + 1))
    m = (cvm > TH[name]).astype(np.uint8) & sofa_mask(name)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2 * k + 1, 2 * k + 1), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m[dontcare(name, m.shape) > 0] = 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    m = (lab == keep).astype(np.uint8)
    inv = 1 - m
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 4)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    for j in range(1, n):
        if j not in border and st[j, cv2.CC_STAT_AREA] < 20000:
            m[lab == j] = 1
    return m


def hound_grabcut(name, it=6):
    """GrabCut on colour, seeded by the contrast map: confident houndstooth
    = probable foreground, the rest of the sofa = probable background,
    background and cushions = sure background."""
    im = load(name)
    sofa = sofa_mask(name)
    seed = hound(name)
    gc = np.full(sofa.shape, cv2.GC_PR_BGD, np.uint8)
    gc[sofa == 0] = cv2.GC_BGD
    gc[cv2.dilate(seed, np.ones((41, 41), np.uint8)) > 0] = cv2.GC_PR_FGD
    gc[cv2.erode(seed, np.ones((21, 21), np.uint8)) > 0] = cv2.GC_FGD
    gc[dontcare(name, sofa.shape) > 0] = cv2.GC_BGD
    x0, y0, x1, y1 = ROI[name]
    roi = np.zeros_like(gc); roi[y0:y1, x0:x1] = 1
    gc[roi == 0] = cv2.GC_BGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(im[..., ::-1].copy(), gc, None, bg, fg, it, cv2.GC_INIT_WITH_MASK)
    m = ((gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    inv = 1 - m
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 4)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    for j in range(1, n):
        if j not in border and st[j, cv2.CC_STAT_AREA] < 20000:
            m[lab == j] = 1
    return m


def maps(name):
    s = sofa_mask(name)
    return dict(sofa=s, chaise=hound_grabcut(name), dc=dontcare(name, s.shape))


if __name__ == '__main__':
    for n in ('P1', 'P2', 'P3'):
        L = maps(n)
        np.savez_compressed(OUT / f'labels_{n}.npz', **L)
        im = load(n).copy()
        over = (im * 0.5).astype(np.uint8)
        over[L['sofa'] > 0] = (over[L['sofa'] > 0] * 0.6 + np.array([0, 0, 120])).astype(np.uint8)
        over[L['chaise'] > 0] = (over[L['chaise'] > 0] * 0.4 + np.array([200, 200, 0])).astype(np.uint8)
        over[L['dc'] > 0] = (over[L['dc'] > 0] * 0.4 + np.array([0, 150, 0])).astype(np.uint8)
        cv2.imwrite(str(OUT / f'labels_{n}.png'), over[..., ::-1])
        print(n, {k: int(v.sum()) for k, v in L.items()})
