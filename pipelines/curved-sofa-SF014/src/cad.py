"""CADCraft drawing helpers: ISO sheet frame, title block, layers, views.

A sheet is drawn in model space at true size (1 unit = 1 mm). The paper
frame is drawn k times larger (k = scale denominator), and the PDF is
exported with that window at 1:k with fit off, so it prints at true scale.
Views at the sheet scale use m = 1; detail views use m = k / detail_denominator
and get their dimension values written explicitly.
"""
import json, math, os, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- language
# LANG['v'] = 'ar' turns on the Egyptian Arabic shop edition: every string
# passes through tr() (exact match in i18n_ar.AR) and note blocks through
# block() (i18n_ar.BLOCKS). Anything with English words that has no
# translation is collected in MISSING and the build fails, so nothing
# English slips through by accident. DRY['v'] skips CADCraft (collect mode).
import re as _re
LANG = {'v': 'ar'}
DRY = {'v': False}
SEEN, MISSING = [], set()
AR = {
    'Legal owner': 'المالك', 'Document status': 'حالة الرسمة', 'Units / language': 'الوحدة / اللغة', 'mm / ar': 'مللي / عربي',
    'Created by': 'رسمها', 'Approved by': 'اعتمدها', 'Date of issue': 'التاريخ', 'Rev': 'تعديل', 'Sheet': 'لوحة',
    'Scale': 'المقياس', 'Projection': 'الإسقاط', 'Qty / unit': 'العدد للكرسي', 'General tolerances': 'السماح العام',
    'ISO 2768-m': 'ISO 2768-m (متوسط)', 'ISO 2768-c': 'ISO 2768-c (خشن)', 'Mass (calc.)': 'الوزن (حسابي)', 'Edges': 'الحروف',
    'Break 0.5': 'تتكسر نص مللي', 'Material': 'الخامة', 'Finish': 'التشطيب', 'Title': 'اسم الحتة',
    'Identification number': 'رقم الرسمة', 'Product': 'المنتج',
}
BLOCKS = {}
_ARABIC = _re.compile(r'[\u0600-\u06FF]')
_PLAIN = _re.compile(r'^(?:[\d\sØ.,x×±()/:*+°%=-]|PST-\d+|M10|H\d|AF|R\d+|[A-D]\b|kg|g\b|mm\b)*$')
RLM = '\u200f'


def is_ar():
    return LANG['v'] == 'ar'


def tr(s):
    if s is None or s == '':
        return s
    SEEN.append(s)
    if not is_ar():
        return s
    return AR.get(s, s)


def block(lines, key=None):
    key = key or '\n'.join(lines)
    SEEN.append(('BLOCK', key))
    return list(lines)


def has_ar(s):
    return bool(_ARABIC.search(s or ''))


# CADCraft lays out an Arabic line by reversing its space-separated pieces, so
# "10 x 12" would read "12 x 10" and "(2 : 1)" would read "(1 : 2)". Joining
# the operator to its numbers ("10x12", "Ø221.6/Ø242.7", "(2:1)") makes each
# measurement one piece, which reads correctly with or without a bidi engine.
_JOIN = _re.compile(r'(?<=[0-9A-Za-zØ.])\s*([x×/:])\s*(?=[0-9Ø]|M\d)')


def bidi(s):
    """Arabic line: force right-to-left and keep every measurement intact."""
    if not has_ar(s):
        return s
    if _re.search(r'\d-\d', s):
        # CADCraft shows "8-10" as "10-8" inside Arabic: write ranges as "من 8 لـ 10"
        raise ValueError('number-hyphen-number in an Arabic line: ' + s)
    return RLM + _JOIN.sub(r'\1', s)
MCP = os.path.expanduser('~/.claude/skills/craft-suite/scripts/craft_mcp.py')

# ISO 128 line widths for A3/A4 (group 0.5): wide 0.5, narrow 0.25
LAYERS = [
    # name, colour, linetype, lineweight
    ('VIS', 7, 'Continuous', 0.5),
    ('THIN', 7, 'Continuous', 0.25),
    ('HID', 7, 'HIDDEN2', 0.25),
    ('CEN', 7, 'CENTER2', 0.18),
    ('PHAN', 8, 'PHANTOM2', 0.25),
    ('HATCH', 8, 'Continuous', 0.18),
    ('FILL', 7, 'Continuous', 0.18),
    ('DIM', 7, 'Continuous', 0.25),
    ('TXT', 7, 'Continuous', 0.25),
    ('FRAME', 7, 'Continuous', 0.7),
    ('TB', 7, 'Continuous', 0.35),
]

SIZES = {'A3': (420.0, 297.0), 'A4': (210.0, 297.0)}


def call(name, **arguments):
    return {'name': name, 'arguments': arguments}


def ex(command, **params):
    return call('execute', command=command, params=params)


def r(v):
    return round(float(v), 4)


def pt(p):
    return [r(p[0]), r(p[1])]


class Sheet:
    def __init__(self, k, paper='A3', landscape=True, ltscale=None):
        self.k = float(k)
        self.paper = paper
        w, h = SIZES[paper]
        self.pw, self.ph = (max(w, h), min(w, h)) if landscape else (min(w, h), max(w, h))
        self.landscape = landscape
        self.calls = [call('new_drawing', metric=True), ex('linetype', load='*')]
        for name, color, lt, lw in LAYERS:
            self.calls.append(ex('layer.new', name=name, color=color, linetype=lt, lineweight=lw))
        self.calls += [
            ex('style', name='ISO', font='Arial', height=0, current=True),
            ex('ltscale', scale=(ltscale or self.k)),
            ex('dimstyle', name='ISO', current=True, DIMSCALE=self.k, DIMTXT=3.0, DIMASZ=2.5, DIMEXO=1.0, DIMEXE=2.0,
               DIMGAP=0.8, DIMDEC=1, DIMZIN=8, DIMLUNIT=2, DIMTAD=1, DIMTIH=0, DIMTOH=0, DIMTXSTY='ISO', DIMDSEP='.'),
        ]
        self.n = 0
        self.layer('VIS')

    # ------------------------------------------------------------ basics
    def P(self, u, v):
        """Paper mm -> model coordinates."""
        return (u * self.k, v * self.k)

    def layer(self, name):
        self.calls.append(ex('layer.current', name=name))
        self.cur = name

    def add(self, c):
        self.calls.append(c)

    def line(self, a, b):
        self.add(ex('line', points=[pt(a), pt(b)]))

    def pline(self, pts, closed=False, save=None):
        c = ex('pline', vertices=[pt(p) for p in pts], closed=closed)
        if save:
            c['save_id'] = save
        self.add(c)

    def arrow_pline(self, pts, width, head_len, head_w):
        """Thick polyline ending in an arrowhead (for instructions)."""
        verts = [{'p': pt(p), 'startWidth': width, 'endWidth': width} for p in pts[:-1]]
        # cut the last segment to make room for the head
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        L = math.hypot(x1 - x0, y1 - y0)
        hx, hy = x1 - (x1 - x0) / L * head_len, y1 - (y1 - y0) / L * head_len
        verts.append({'p': pt((hx, hy)), 'startWidth': head_w, 'endWidth': 0})
        verts.append({'p': pt((x1, y1)), 'startWidth': 0, 'endWidth': 0})
        self.add(ex('pline', vertices=verts))

    def rect(self, a, b, save=None, fillet=None):
        c = ex('rectang', p1=pt(a), p2=pt(b), **({'fillet': fillet} if fillet else {}))
        if save:
            c['save_id'] = save
        self.add(c)

    def circle(self, c, d, save=None):
        cc = ex('circle', center=pt(c), diameter=r(d))
        if save:
            cc['save_id'] = save
        self.add(cc)

    def arc(self, c, rad, a0, a1):
        self.add(ex('arc', center=pt(c), radius=r(rad), start=r(a0), end=r(a1)))

    def text(self, at, s, h_paper, justify='BL', rotation=0, model_h=None, raw=False):
        if not raw:
            s = tr(s)
        f = 1.0
        if has_ar(s):
            s = bidi(s)
            f = 1.1
        params = dict(at=pt(at), text=s, height=r((model_h if model_h else h_paper * self.k) * f), justify=justify)
        if rotation:
            params['rotation'] = rotation
        self.add(ex('text', **params))

    def para(self, x, y, lines, h=2.5, step=4.6, head=None, head_h=3.5, right=405.0, key=None):
        """A block of note lines at paper (x, y) going down. Arabic: right-aligned
        at `right` and translated as a whole block."""
        out = block(lines, key)
        yy = y
        if head:
            if is_ar():
                self.text(self.P(right, yy), head, head_h, 'BR')
            else:
                self.text(self.P(x, yy), head, head_h, 'BL')
            yy -= step + 1.4
        for line in out:
            if is_ar():
                self.text(self.P(right, yy), line, h, 'BR', raw=True)
            else:
                self.text(self.P(x, yy), line, h, 'BL', raw=True)
            yy -= step

    def mtext(self, at, s, h_paper, width_paper, justify='TL', spacing=None):
        params = dict(at=pt(at), text=s, height=r(h_paper * self.k), width=r(width_paper * self.k), justify=justify)
        if spacing:
            params['lineSpacing'] = spacing
        self.add(ex('mtext', **params))

    def hatch(self, handle, pattern='ANSI31', angle=0, spacing_paper=1.6):
        # ANSI31 line spacing is 3.175 x scale (drawing units)
        if pattern == 'SOLID':
            self.add(ex('hatch', handles=[handle], pattern='SOLID'))
        else:
            self.add(ex('hatch', handles=[handle], pattern=pattern, angle=angle, scale=r(spacing_paper * self.k / 3.175)))

    def section_poly(self, pts, angle=0, spacing_paper=1.6, solid=False):
        """Closed section outline on VIS, hatched on HATCH (or blacked out)."""
        self.n += 1
        hid = f'S{self.n}'
        prev = self.cur
        self.layer('VIS')
        self.pline(pts, closed=True, save=hid)
        self.layer('FILL' if solid else 'HATCH')
        self.hatch(f'${hid}', 'SOLID' if solid else 'ANSI31', angle, spacing_paper)
        self.layer(prev)

    def dim(self, a, b, at, text=None, rotation=None):
        params = dict(p1=pt(a), p2=pt(b), at=pt(at))
        if text is not None:
            params['text'] = bidi(tr(text))
        if rotation is not None:
            params['rotation'] = rotation
        prev = self.cur
        self.layer('DIM')
        self.add(ex('dimlinear', **params))
        self.layer(prev)

    def dim_dia(self, c, d, ang_deg, text=None):
        prev = self.cur
        self.layer('DIM')
        a = math.radians(ang_deg)
        p = (c[0] + d / 2 * math.cos(a), c[1] + d / 2 * math.sin(a))
        self.add(ex('dimdiameter', center=pt(c), point=pt(p)))
        self.layer(prev)

    def leader(self, pts, text):
        prev = self.cur
        self.layer('DIM')
        self.add(ex('leader', points=[pt(p) for p in pts], text=text))
        self.layer(prev)

    def note_leader(self, tip, knee, text, h=2.5, side=1):
        """Leader with a dot-free arrow and a text on a horizontal landing."""
        prev = self.cur
        self.layer('DIM')
        land = (knee[0] + side * 4 * self.k, knee[1])
        self.add(ex('leader', points=[pt(tip), pt(knee), pt(land)]))
        self.layer('TXT')
        self.text((land[0] + side * 1.0 * self.k, land[1]), text, h, 'ML' if side > 0 else 'MR')
        self.layer(prev)

    def balloon(self, tip, center_paper, label):
        """Item balloon (ISO 6433): circle 8 mm with the item number, leader to the part."""
        prev = self.cur
        c = self.P(*center_paper)
        R = 4.0 * self.k
        dx, dy = tip[0] - c[0], tip[1] - c[1]
        L = math.hypot(dx, dy)
        start = (c[0] + dx / L * R, c[1] + dy / L * R)
        self.layer('THIN')
        self.circle(c, 2 * R)
        self.add(ex('pline', vertices=[pt(start), pt(tip)]))
        self.layer('FILL')
        self.add(ex('donut', center=pt(tip), inside=0, outside=r(0.9 * self.k)))
        self.layer('TXT')
        self.text(c, label, 3.0, 'MC')
        self.layer(prev)

    def center_cross(self, c, size):
        prev = self.cur
        self.layer('CEN')
        self.line((c[0] - size / 2, c[1]), (c[0] + size / 2, c[1]))
        self.line((c[0], c[1] - size / 2), (c[0], c[1] + size / 2))
        self.layer(prev)

    def view_label(self, at_paper, title, scale_text=None):
        prev = self.cur
        self.layer('TXT')
        s = title + (f'  ({scale_text})' if scale_text else '')
        self.text(self.P(*at_paper), s, 3.5, 'BC')
        self.layer(prev)

    def section_marks(self, a_paper_y, x0_paper, x1_paper, letter):
        """Cutting plane line ends with arrows (first angle: arrows show the viewing direction)."""
        prev = self.cur
        k = self.k
        self.layer('THIN')
        for x, side in ((x0_paper, -1), (x1_paper, 1)):
            y = a_paper_y
            self.add(ex('pline', vertices=[pt(self.P(x, y)), pt(self.P(x + side * 6, y))], width=r(0.7 * k)))
            # arrow pointing up (viewing direction away from the plan view toward the section above)
            self.arrow_pline([self.P(x + side * 3, y), self.P(x + side * 3, y + 7)], 0.25 * k, 2.5 * k, 1.2 * k)
            self.layer('TXT')
            self.text(self.P(x + side * 3 + side * 2.5, y + 5), letter, 4.0, 'ML' if side > 0 else 'MR')
            self.layer('THIN')
        self.layer(prev)

    # ------------------------------------------------------------ frame + title block (ISO 5457 / ISO 7200)
    def frame(self, meta):
        k = self.k
        L = lambda u, v: self.P(u, v)
        W, H = self.pw, self.ph
        self.layer('FRAME')
        self.rect(L(20, 10), L(W - 10, H - 10))
        # centring marks
        self.layer('THIN')
        for (a, b) in (((W / 2 + 10, H - 10), (W / 2 + 10, H - 5)), ((W / 2 + 10, 10), (W / 2 + 10, 5)),
                       ((20, H / 2), (15, H / 2)), ((W - 10, H / 2), (W - 5, H / 2))):
            self.line(L(*a), L(*b))
        x0, y0, x1 = W - 190, 10, W - 10
        self.layer('TB')
        rows = [10, 18, 26, 34, 42, 52, 60]
        self.rect(L(x0, y0), L(x1, rows[-1]))
        for y in rows[1:-1]:
            self.line(L(x0, y), L(x1, y))
        cols = {
            0: [x0, x0 + 90, x0 + 135, x1],
            1: [x0, x0 + 45, x0 + 90, x0 + 135, x0 + 155, x1],
            2: [x0, x0 + 25, x0 + 50, x0 + 70, x0 + 115, x0 + 145, x1],
            3: [x0, x0 + 90, x1],
            4: [x0, x0 + 110, x1],
            5: [x0, x1],
        }
        for row, xs in cols.items():
            for x in xs[1:-1]:
                self.line(L(x, rows[row]), L(x, rows[row + 1]))
        cells = {
            (0, 0): ('Legal owner', OWNER_TEXT(meta)), (0, 1): ('Document status', meta.get('status', '')), (0, 2): ('Units / language', 'mm / en' if not is_ar() else 'mm / ar'),
            (1, 0): ('Created by', meta.get('drawn', '')), (1, 1): ('Approved by', meta.get('approved', '')), (1, 2): ('Date of issue', meta.get('date', '')),
            (1, 3): ('Rev', meta.get('rev', '')), (1, 4): ('Sheet', meta.get('sheet', '')),
            (2, 0): ('Scale', meta.get('scale', '')), (2, 1): ('Projection', ''), (2, 2): ('Qty / unit', meta.get('qty', '')),
            (2, 3): ('General tolerances', meta.get('tol', 'ISO 2768-m')), (2, 4): ('Mass (calc.)', meta.get('mass', '')),
            (2, 5): ('Edges', meta.get('edges', 'Break 0.5')),
            (3, 0): ('Material', meta.get('material', '')), (3, 1): ('Finish', meta.get('finish', '')),
            (4, 0): ('Title', meta.get('title', '')), (4, 1): ('Identification number', meta.get('number', '')),
            (5, 0): ('Product', meta.get('product', '')),
        }
        self.layer('TXT')
        for (row, col), (label, value) in cells.items():
            xa, xb = cols[row][col], cols[row][col + 1]
            ya, yb = rows[row], rows[row + 1]
            ar = is_ar()
            self.text(L(xb - 1.2, yb - 1.2) if ar else L(xa + 1.2, yb - 1.2), label, 1.6, 'TR' if ar else 'TL')
            if not value:
                continue
            value = tr(value)
            big = row == 4
            h = 3.5 if big else 2.2
            # shrink long values to fit the cell
            per = 0.55 if has_ar(value) else 0.62
            max_chars = (xb - xa - 2.5) / (h * per)
            if len(value) > max_chars:
                h = max(1.5, (xb - xa - 2.5) / (len(value) * per))
            y_v = ya + (1.5 if not big else 1.4)
            self.text(L(xb - 1.2, y_v) if ar else L(xa + 1.2, y_v), value, h / (1.1 if has_ar(value) else 1.0), 'BR' if ar else 'BL', raw=True)
        # first-angle projection symbol (ISO 5456-2) in cell (2,1)
        cx, cy = x0 + 39.0, 29.0
        hh = 1.7
        self.layer('TB')
        # truncated cone side view: small end left, large end right
        self.pline([L(cx - 8, cy - hh * 0.5), L(cx - 8, cy + hh * 0.5), L(cx - 2, cy + hh), L(cx - 2, cy - hh)], closed=True)
        self.circle(L(cx + 4, cy), 2 * hh * self.k)
        self.circle(L(cx + 4, cy), hh * self.k)
        self.layer('CEN')
        self.line(L(cx - 9.5, cy), L(cx + 7, cy))
        self.line(L(cx + 4, cy - 2.6), L(cx + 4, cy + 2.6))
        self.layer('VIS')

    # ------------------------------------------------------------ output
    def export(self, name, outdir_dxf, outdir_pdf):
        k = self.k
        W, H = self.pw, self.ph
        os.makedirs(outdir_dxf, exist_ok=True)
        os.makedirs(outdir_pdf, exist_ok=True)
        dxf = os.path.join(outdir_dxf, name + '.dxf')
        pdf = os.path.join(outdir_pdf, name + '.pdf')
        win = [[0, 0], [r(W * k), r(H * k)]]
        self.calls += [
            call('save', path=dxf),
            ex('exportpdf', path=pdf, paper=self.paper, landscape=self.landscape, scale=f'1:{int(k) if k == int(k) else k}',
               fit=False, window=win, lineweights=True),
        ]
        return run(name, self.calls)


def OWNER_TEXT(meta):
    return meta.get('owner', '')


def run(name, calls):
    if DRY['v']:
        return []
    os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
    path = os.path.join(ROOT, 'build', name + '.json')
    with open(path, 'w') as fh:
        json.dump(calls, fh, indent=0)
    res = subprocess.run(['python3', MCP, 'run', 'cadcraft', path, '--root', ROOT], capture_output=True, text=True)
    out = res.stdout + res.stderr
    errs = [ln for ln in out.splitlines() if 'ISERROR' in ln or 'Traceback' in ln]
    print(f'{name}: {len(calls)} calls, {len(errs)} errors')
    for e in errs[:8]:
        print('    ', e[:300])
    return errs
