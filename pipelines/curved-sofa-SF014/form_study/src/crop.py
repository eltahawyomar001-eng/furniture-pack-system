"""Gridded zoom crops for reading pixel coordinates off the photos."""
import sys
from PIL import Image, ImageDraw, ImageFont
from common import PHOTOS

def crop(name, x0, y0, x1, y1, step=20, scale=2, out=None):
    im = Image.open(PHOTOS[name]).convert('RGB').crop((x0, y0, x1, y1))
    im = im.resize(((x1 - x0) * scale, (y1 - y0) * scale), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 11)
    for x in range((x0 // step + 1) * step, x1, step):
        major = x % (step * 5) == 0
        d.line(((x - x0) * scale, 0, (x - x0) * scale, im.height), fill=(0, 255, 255) if major else (255, 255, 255), width=1)
        if major:
            d.text(((x - x0) * scale + 2, 2), str(x), font=f, fill=(0, 255, 255))
    for y in range((y0 // step + 1) * step, y1, step):
        major = y % (step * 5) == 0
        d.line((0, (y - y0) * scale, im.width, (y - y0) * scale), fill=(0, 255, 255) if major else (255, 255, 255), width=1)
        if major:
            d.text((2, (y - y0) * scale + 2), str(y), font=f, fill=(0, 255, 255))
    im.save(out)

if __name__ == '__main__':
    n, *c, o = sys.argv[1:]
    x0, y0, x1, y1 = map(int, c[:4])
    step = int(c[4]) if len(c) > 4 else 20
    scale = int(c[5]) if len(c) > 5 else 2
    crop(n, x0, y0, x1, y1, step, scale, o)
