"""Panel of 4x zoom tiles around candidate points, 10 px grid, centre cross."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
from common import PHOTOS

def panel(items, out, r=40, k=4, cols=4):
    F = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 14)
    ims = {n: Image.open(p).convert('RGB') for n, p in PHOTOS.items()}
    S = 2 * r * k
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (S + 10), rows * (S + 30)), (255, 255, 255))
    for i, (lab, n, x, y) in enumerate(items):
        t = ims[n].crop((x - r, y - r, x + r, y + r)).resize((S, S), Image.NEAREST)
        d = ImageDraw.Draw(t)
        for g in range(0, 2 * r + 1, 10):
            gx = (x - r + g)
            c = (0, 255, 255) if gx % 50 == 0 else (255, 255, 255)
            d.line((g * k, 0, g * k, S), fill=c)
            gy = (y - r + g)
            c = (0, 255, 255) if gy % 50 == 0 else (255, 255, 255)
            d.line((0, g * k, S, g * k), fill=c)
        d.line((S / 2 - 8, S / 2, S / 2 + 8, S / 2), fill=(255, 255, 0), width=2)
        d.line((S / 2, S / 2 - 8, S / 2, S / 2 + 8), fill=(255, 255, 0), width=2)
        cx, cy = (i % cols) * (S + 10), (i // cols) * (S + 30)
        sheet.paste(t, (cx, cy + 22))
        ImageDraw.Draw(sheet).text((cx, cy + 2), f'{lab} {n} ({x},{y})  grid10, x0={x-r} y0={y-r}', font=F, fill=(0, 0, 0))
    sheet.save(out)

if __name__ == '__main__':
    items = json.loads(sys.argv[1])
    panel(items, sys.argv[2], r=int(sys.argv[3]) if len(sys.argv) > 3 else 40)
