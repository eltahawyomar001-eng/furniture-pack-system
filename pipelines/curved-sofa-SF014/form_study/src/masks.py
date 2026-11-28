"""Sofa silhouette masks from the three photos (red upholstery on a pale studio
background). Thresholds were tuned by eye on the overlays this script writes;
the floor reflection in P1 is pale pink and is cut by the saturation floor."""
import cv2
import numpy as np
from common import load, hsv, OUT

S_MIN = {'P1': 0.33, 'P2': 0.30, 'P3': 0.30}


def mask(name):
    im = load(name)
    v, s = hsv(im)
    r, g, b = (im[..., i].astype(int) for i in range(3))
    red = (s > S_MIN[name]) & (r > g + 25)
    dark = v < 0.22                                   # recessed plinth, houndstooth darks
    m = (red | dark).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    m = (lab == keep).astype(np.uint8)
    # fill holes
    inv = 1 - m
    n, lab, st, _ = cv2.connectedComponentsWithStats(inv, 4)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    for k in range(1, n):
        if k not in border:
            m[lab == k] = 1
    return m


if __name__ == '__main__':
    for n in ('P1', 'P2', 'P3'):
        m = mask(n)
        np.save(OUT / f'mask_{n}.npy', m)
        im = load(n).copy()
        edge = cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
        over = (im * 0.55 + np.dstack([1 - m] * 3) * 110).astype(np.uint8)
        over[edge] = (0, 255, 255)
        cv2.imwrite(str(OUT / f'mask_{n}.png'), over[..., ::-1])
        print(n, 'mask px', int(m.sum()))
