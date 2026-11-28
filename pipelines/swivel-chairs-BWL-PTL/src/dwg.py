"""Drawing helpers on top of cad.Sheet: views, shapely outlines, sections,
Arabic parts tables, notes. All sheets are A3 landscape, true scale."""
import math, os
from shapely.geometry import Polygon, MultiPolygon, LineString, GeometryCollection
from cad import Sheet, ROOT, ex, has_ar, bidi, r, pt
import model as M

OUT_DXF = os.path.join(ROOT, 'drawings', 'dxf')
OUT_PDF = os.path.join(ROOT, 'drawings', 'pdf')

SHEETS = []          # (number, title) in issue order, filled by the generators


def fmt(v, d=1):
    s = f'{v:.{d}f}'.rstrip('0').rstrip('.')
    return s if s != '-0' else '0'


def meta(number, title, scale, qty, material, finish, mass='', tol='ISO 2768-c', edges='Break 0.5', product=''):
    return dict(owner=M.OWNER, status=M.STATUS, drawn='CADCraft', approved='', date=M.ISSUE_DATE, rev=M.REVISION,
                sheet=sheet_no(number), scale=scale, qty=qty, tol=tol, mass=mass, edges=edges,
                material=material, finish=finish, title=title, number=number, product=product)


ORDER = ['BWL-001', 'BWL-100', 'BWL-103', 'BWL-101', 'BWL-300',
         'SW-100', 'SW-101',
         'PTL-001', 'PTL-100', 'PTL-101', 'PTL-107', 'PTL-300']


def sheet_no(number):
    return f'{ORDER.index(number) + 1} / {len(ORDER)}' if number in ORDER else ''


def view(S, ox, oy, m=1.0, flip_y=False, mirror_x=False):
    """Model point (a, b) of a view -> sheet model coords. (ox, oy) paper position of the view origin."""
    X0, Y0 = S.P(ox, oy)
    sx = -1.0 if mirror_x else 1.0
    sy = -1.0 if flip_y else 1.0
    return lambda a, b: (X0 + sx * a * m, Y0 + sy * b * m)


def _polys(g):
    if g is None or g.is_empty:
        return []
    if isinstance(g, Polygon):
        return [g]
    if isinstance(g, (MultiPolygon, GeometryCollection)):
        return [p for p in g.geoms if isinstance(p, Polygon)]
    return []


def outline(S, g, xf, layer='VIS', holes=True):
    prev = S.cur
    S.layer(layer)
    for p in _polys(g):
        S.pline([xf(*c) for c in list(p.exterior.coords)[:-1]], closed=True)
        if holes:
            for h in p.interiors:
                S.pline([xf(*c) for c in list(h.coords)[:-1]], closed=True)
    S.layer(prev)


def curve(S, pts, xf, layer='VIS', closed=False):
    prev = S.cur
    S.layer(layer)
    S.pline([xf(*c) for c in pts], closed=closed)
    S.layer(prev)


def lines(S, g, xf, layer='VIS'):
    """Draw any line geometry (LineString / Multi)."""
    if g is None or g.is_empty:
        return
    geoms = [g] if isinstance(g, LineString) else [x for x in getattr(g, 'geoms', []) if isinstance(x, LineString)]
    for ls in geoms:
        curve(S, list(ls.coords), xf, layer)


def section(S, g, xf, angle=45, solid=False, spacing=1.6):
    for p in _polys(g):
        S.section_poly([xf(*c) for c in list(p.exterior.coords)[:-1]], angle=angle, spacing_paper=spacing, solid=solid)


def table(S, x_right, y_top, head, rows, widths, h=2.2, row_h=5.0, head_h=2.0):
    """Right-to-left parts table: first column is the rightmost. Returns the bottom y."""
    prev = S.cur
    S.layer('TB')
    W = sum(widths)
    n = len(rows) + 1
    S.rect(S.P(x_right - W, y_top - n * row_h), S.P(x_right, y_top))
    for i in range(1, n):
        S.line(S.P(x_right - W, y_top - i * row_h), S.P(x_right, y_top - i * row_h))
    x = x_right
    for w in widths[:-1]:
        x -= w
        S.line(S.P(x, y_top), S.P(x, y_top - n * row_h))
    S.layer('TXT')
    for ri, row in enumerate([head] + rows):
        x = x_right
        yy = y_top - ri * row_h - row_h / 2
        for w, cell in zip(widths, row):
            cell = str(cell)
            hh = head_h if ri == 0 else h
            per = 0.55 if has_ar(cell) else 0.62
            if len(cell) * hh * per > w - 1.6:
                hh = max(1.3, (w - 1.6) / (len(cell) * per))
            S.text(S.P(x - 0.8, yy), cell, hh, 'MR')
            x -= w
    S.layer(prev)
    return y_top - n * row_h


def notes(S, x_right, y_top, head, items, h=2.4, step=4.4, width=None):
    """Numbered Arabic notes, right-aligned. Long items are wrapped by words."""
    prev = S.cur
    S.layer('TXT')
    S.text(S.P(x_right, y_top), head, 3.2, 'BR')
    y = y_top - step - 1.6
    width = width or 150
    max_chars = int(width / (h * 0.6))
    for i, it in enumerate(items, 1):
        words = it.split(' ')
        line, first = '', True
        out = []
        for w in words:
            if len(line) + len(w) + 1 > max_chars and line:
                out.append(line)
                line = w
            else:
                line = (line + ' ' + w).strip()
        out.append(line)
        for j, ln in enumerate(out):
            txt = (f'{i}. ' if j == 0 else '    ') + ln
            S.text(S.P(x_right - (0 if j == 0 else 3), y), txt, h, 'BR')
            y -= step
    S.layer(prev)
    return y


def label(S, at_paper, text, h=3.0, justify='MC'):
    prev = S.cur
    S.layer('TXT')
    S.text(S.P(*at_paper), text, h, justify)
    S.layer(prev)


def leader_note(S, tip, knee_paper, text, h=2.2, side=1):
    """Leader from a model point to a note at paper position."""
    S.note_leader(tip, S.P(*knee_paper), text, h=h, side=side)


def dim(S, a, b, at, text=None):
    S.dim(a, b, at, text=text)


def finish(S, number, title, m):
    S.frame(m)
    SHEETS.append((number, title))
    return S.export(number, OUT_DXF, OUT_PDF)
