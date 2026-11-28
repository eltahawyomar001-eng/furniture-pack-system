"""Shared paths and photo loading for the SF-014 form study."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FS = ROOT / 'form_study'
OUT = FS / 'out'
PHOTOS = {
    'P1': ROOT / 'reference/original/SF-014-main.png',        # front three-quarter, 1350x1080
    'P2': ROOT / 'reference/original/SF-014-gallery-01.png',  # chaise close-up, 1280x1024
    'P3': ROOT / 'reference/original/SF-014-gallery-02.png',  # high view over the chaise, 1290x1032
}


def load(name):
    return np.asarray(Image.open(PHOTOS[name]).convert('RGB'))


def hsv(img):
    x = img.astype(float) / 255
    mx, mn = x.max(2), x.min(2)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)
    return mx, s
