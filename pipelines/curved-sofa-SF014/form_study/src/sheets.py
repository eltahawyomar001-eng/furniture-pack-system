"""A3 approval drawings at true scale (print at 100 %): plan + front view,
two sections, and a full-size floor-tape layout table. Vector PDF via reportlab.
All geometry comes from drawgeo.Geo (the fitted outer form)."""
import math
import numpy as np
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from shapely.geometry import Polygon, LineString
import render as RD
import formmodel as FM

PW, PH = landscape(A3)
GREY = colors.Color(.45, .45, .45)
LIGHT = colors.Color(.75, .75, .75)
ORDER = [RD.PLINTH, RD.BACK, RD.SEAT, RD.ARM, RD.CHAISE]
NAME = {RD.CHAISE: 'chaise', RD.SEAT: 'seats', RD.BACK: 'backs', RD.ARM: 'arms', RD.PLINTH: 'plinth'}


class Paper:
    def __init__(self, c, ox, oy, denom, flipx=True, flipy=False):
        self.c, self.ox, self.oy, self.k = c, ox, oy, denom
        self.fx, self.fy = flipx, flipy

    def P(self, x, y):
        X = self.ox + (-x if self.fx else x) / self.k * mm
        Y = self.oy + (-y if self.fy else y) / self.k * mm
        return X, Y

    def poly(self, g, width=0.5, dash=None, fill=None, stroke=colors.black):
        geoms = [g] if g.geom_type == 'Polygon' else list(getattr(g, 'geoms', []))
        for q in geoms:
            if q.is_empty:
                continue
            path = self.c.beginPath()
            pts = [self.P(*xy) for xy in q.exterior.coords]
            path.moveTo(*pts[0])
            for pt in pts[1:]:
                path.lineTo(*pt)
            path.close()
            self.c.setLineWidth(width); self.c.setStrokeColor(stroke)
            self.c.setDash(*(dash or ([], 0)) if isinstance(dash, tuple) else (dash or []))
            if fill is not None:
                self.c.setFillColor(fill)
            self.c.drawPath(path, stroke=1, fill=1 if fill is not None else 0)
            self.c.setDash([])

    def line(self, a, b, width=0.35, dash=None, color=colors.black):
        self.c.setLineWidth(width); self.c.setStrokeColor(color)
        self.c.setDash(dash or [])
        self.c.line(*self.P(*a), *self.P(*b))
        self.c.setDash([])

    def text(self, at, s, size=7, anchor='l', angle=0, color=colors.black):
        x, y = self.P(*at)
        self.c.saveState(); self.c.translate(x, y); self.c.rotate(angle)
        self.c.setFillColor(color); self.c.setFont('Helvetica', size)
        {'l': self.c.drawString, 'c': self.c.drawCentredString, 'r': self.c.drawRightString}[anchor](0, 0, s)
        self.c.restoreState()

    def dim(self, a, b, off, text=None, size=7):
        """aligned dimension from a to b, offset 'off' (model mm) to the left of a->b"""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a; L = np.linalg.norm(d)
        if L < 1:
            return
        n = np.array([-d[1], d[0]]) / L
        if self.fx != self.fy:
            n = -n
        a2, b2 = a + n * off, b + n * off
        self.line(a + n * off * 0.1, a2 + n * 40, 0.25, color=GREY)
        self.line(b + n * off * 0.1, b2 + n * 40, 0.25, color=GREY)
        self.line(a2, b2, 0.3)
        for p_, s in ((a2, 1), (b2, -1)):
            u = d / L * s * 60
            self.line(p_, p_ + u + n * 15, 0.3); self.line(p_, p_ + u - n * 15, 0.3)
        X0, Y0 = self.P(*a2); X1, Y1 = self.P(*b2)
        ang = math.degrees(math.atan2(Y1 - Y0, X1 - X0))
        if ang > 90 or ang < -90:
            ang += 180
        m = (a2 + b2) / 2 + n * 25
        self.text(m, text if text is not None else f'{L:.0f}', size, 'c', ang)


def frame(c, title, sub, scale_txt, meta):
    c.setLineWidth(0.7); c.rect(10 * mm, 10 * mm, PW - 20 * mm, PH - 20 * mm)
    c.setFont('Helvetica-Bold', 13); c.drawString(16 * mm, PH - 20 * mm, title)
    c.setFont('Helvetica', 8.5); c.drawString(16 * mm, PH - 26 * mm, sub)
    bx = PW - 150 * mm
    c.rect(bx, 10 * mm, 140 * mm, 26 * mm)
    c.setFont('Helvetica-Bold', 9); c.drawString(bx + 4 * mm, 30 * mm, 'SF14 outer form - for approval (not for production)')
    c.setFont('Helvetica', 7.5)
    for i, s in enumerate([f'Scale {scale_txt} on A3 - print at 100 %, no fit-to-page. Units mm.', meta,
                           'Datum: back line of the right module = Y 0 (Y forwards); right arm outer face = X 0 (X to the left).']):
        c.drawString(bx + 4 * mm, (24 - 5.5 * i) * mm, s)
    # 100 mm check bar at the sheet scale
    c.setLineWidth(1); c.line(16 * mm, 16 * mm, 16 * mm + 100 / float(scale_txt.split(':')[1]) * mm, 16 * mm)
    c.setFont('Helvetica', 7); c.drawString(16 * mm, 18 * mm, f'100 mm at {scale_txt}')
    c.line(16 * mm, 22 * mm, 66 * mm, 22 * mm); c.drawString(16 * mm, 24 * mm, '50 mm on paper (check your print)')


def plan_view(pp, G, d, labels=True):
    plan = G.plan()
    for pid in ORDER:
        for q, g in plan:
            if q == pid:
                pp.poly(g, 0.3 if pid == RD.PLINTH else 0.55, dash=[2, 2] if pid == RD.PLINTH else None,
                        stroke=GREY if pid == RD.PLINTH else colors.black)
    F, k, T = G.F, G.k, G.T
    # module joints and the chaise straight side
    jb, jf = T(np.array([[F.xj, F.CB[1] + F.p['RB']], F.JF]))
    pp.line(jb, jf, 0.6, dash=[6, 2, 1, 2], color=colors.red)
    ab = T(np.array([F.CB + F.p['RB'] * np.array([math.cos(math.radians(F.phAB)), math.sin(math.radians(F.phAB))]), F.CP, F.CF]))
    pp.line(ab[0], ab[1], 0.6, dash=[6, 2, 1, 2], color=colors.red)
    pp.line(ab[1], ab[2], 0.6, dash=[6, 2, 1, 2], color=colors.red)
    if labels:
        cx = T(np.array([[(F.xj + 3400) / 2, F.JF[1] + 300]]))[0]
        pp.text(cx, 'C  right module', 8, 'c')
        bm = T(np.array([(F.CP + F.JF) / 2 + np.array([0, 150])]))[0]
        pp.text(bm, 'B  middle module', 8, 'c')
        cm = T(np.array([F.EC]))[0]
        pp.text(cm, 'A  chaise + curved arm-back', 8, 'c')
    return plan


def build(G, d, path, meta, tape_pts, station):
    c = canvas.Canvas(str(path), pagesize=landscape(A3))
    c.setTitle('SF14 outer form approval drawings')
    F, k, T = G.F, G.k, G.T
    fp = G.footprint(); x0, y0, x1, y1 = fp.bounds
    # ---------------- sheet 1: plan + front view, 1:20
    frame(c, 'SF14 outer form - PLAN and FRONT VIEW', 'Fitted to the three SoftZ photos (P1 front, P2 chaise side, P3 high view). Red dash-dot = module joints and the chaise straight side.', '1:20', meta)
    ox = 30 * mm + x1 / 20 * mm
    pp = Paper(c, ox, 60 * mm + (y1 - y0) / 20 * mm + 40 * mm, 20, flipx=True, flipy=True)
    plan_view(pp, G, d)
    # overall dims
    pp.dim((x1, y1 + 60), (x0, y1 + 60), -90, f'{d["W"]:.0f}')
    pp.dim((x1 + 60, y0), (x1 + 60, y1), -90, f'{d["D"]:.0f}')
    pp.dim((0, -40), (d['C_width'], -40), 140, f'C {d["C_width"]:.0f}')
    pp.dim((0, -40), (d['arm_w'], -40), 70, f'{d["arm_w"]:.0f}')
    jf = T(np.array([F.JF]))[0]; cf = T(np.array([F.CF]))[0]; cp = T(np.array([F.CP]))[0]
    pp.dim(jf, cf, -110, f'B front {d["B_front"]:.0f}')
    pp.dim(cp, cf, 110, f'chaise side {d["chaise_side"]:.0f}')
    pp.dim((d['C_width'] + 300, 0), (d['C_width'] + 300, d['C_depth']), 0, f'C depth {d["C_depth"]:.0f}')
    pp.text(T(np.array([F.CB + (F.p['RB'] + 120) * np.array([math.cos(math.radians(90 + F.p['thB'] / 2)), math.sin(math.radians(90 + F.p['thB'] / 2))])]))[0],
            f'B back: arc {d["B_back_arc"]:.0f} on R{d["B_back_R"]:.0f} ({d["B_angle"]:.1f} deg)', 7, 'c')
    pp.text(T(np.array([F.OC + np.array([-F.p['RO'] + 60, -F.p['RO'] * 0.55])]))[0], f'arm-back R{d["ring_R_out"]:.0f} / R{d["ring_R_in"]:.0f}', 6.5, 'l')
    if d.get('armback_straight', 0) > 5:
        mid = T(np.array([(F.Pb + F.Pt) / 2 + 150 * FM.U(F.phAB)]))[0]
        pp.text(mid, f'straight {d["armback_straight"]:.0f}', 6.5, 'c')
    pp.text(T(np.array([F.EC + np.array([0, -F.p['cb'] - 160])]))[0], f'chaise {d["chaise_w"]:.0f} x {d["chaise_d"]:.0f}', 7, 'c')
    pp.text((x1, y0 - 250), 'PLAN  1:20', 10)
    # front view below
    ev = Paper(c, ox, 52 * mm, 20, flipx=True, flipy=False)
    parts = sorted(G.elevation(), key=lambda t: -t[2])          # far first
    for pid, g, _ in parts:
        ev.poly(g, 0.45, fill=colors.white if pid != RD.PLINTH else colors.Color(.85, .85, .85))
    ev.line((x1 + 100, 0), (x0 - 100, 0), 0.4)
    for j, (h, lab) in enumerate(((d['H'], f'back {d["H"]:.0f}'), (d['arm_h'], f'arm {d["arm_h"]:.0f}'), (d['seat_h'], f'seat {d["seat_h"]:.0f}'),
                                  (d['crease_h'], f'crease {d["crease_h"]:.0f}'), (d['plinth_h'], f'plinth {d["plinth_h"]:.0f}'))):
        ev.line((-60, h), (-260 - 300 * (j % 2), h), 0.25, color=GREY)
        ev.text((-270 - 300 * (j % 2), h - 20), lab, 6.5)
    ev.text((x1, -170), 'FRONT VIEW  1:20 (seen from the front)', 10)
    c.showPage()
    # ---------------- sheet 2: sections 1:10
    frame(c, 'SF14 outer form - SECTIONS', 'S1 through the middle of the right seat (C).  S2 through the chaise centre (cuts the curved arm-back behind and the chaise).', '1:10', meta)
    sx = 30 * mm
    for i, (xc, name) in enumerate(((d['arm_w'] + d['C_seat_w'] / 2, 'S1  right seat (C)'),
                                    (float(T(np.array([F.EC]))[0][0]), 'S2  chaise + curved arm-back'))):
        sec = G.section(xc)
        ymax = max((g.bounds[2] for _, polys in sec for g in polys), default=1000)
        sp = Paper(c, 30 * mm, (175 if i == 0 else 62) * mm, 10, flipx=False, flipy=False)
        for pid, polys in sorted(sec, key=lambda t: ORDER.index(t[0])):
            for g in polys:
                sp.poly(g, 0.5, fill=colors.Color(.93, .93, .93) if pid != RD.PLINTH else colors.Color(.8, .8, .8))
                if pid != RD.PLINTH and g.area > 20000:
                    cpt = g.representative_point()
                    sp.text((cpt.x, cpt.y), NAME[pid], 6, 'c', color=GREY)
        sp.line((-100, 0), (ymax + 100, 0), 0.4)
        sp.text((0, -110), f'{name}   1:10   (back on the left, front on the right)', 9)
        sp.dim((0, 0), (0, d['H']), 80, f'{d["H"]:.0f}')
        if i == 0:
            sp.dim((ymax, 0), (ymax, d['seat_h']), -70, f'{d["seat_h"]:.0f}')
            sp.dim((0, d['seat_h'] + 40), (d['back_t'], d['seat_h'] + 40), -60, f'{d["back_t"]:.0f}')
            sp.dim((d['back_t'], d['seat_h'] + 40), (d['C_depth'], d['seat_h'] + 40), -60, f'seat {d["C_seat_d"]:.0f}')
            sp.dim((0, -40), (d['C_depth'], -40), 60, f'{d["C_depth"]:.0f}')
        else:
            sp.dim((ymax, 0), (ymax, d['chaise_h']), -70, f'{d["chaise_h"]:.0f}')
            sp.dim((0, -40), (ymax, -40), 60, f'{ymax:.0f}')
    c.showPage()
    # ---------------- sheet 3: floor tape layout
    frame(c, 'SF14 - FLOOR TAPE LAYOUT (full-size mock-up of the footprint)', 'Tape these points on the factory floor at full size, join them, then photograph from the P1 station below and lay the photo over the SoftZ photo.', '1:20', meta)
    tp = Paper(c, 30 * mm + x1 / 20 * mm, 60 * mm + (y1 - y0) / 20 * mm + 30 * mm, 20, flipx=True, flipy=True)
    plan_view(tp, G, d, labels=False)
    for i, (x, y) in enumerate(tape_pts):
        X, Y = tp.P(x, y); c.setFillColor(colors.red); c.circle(X, Y, 0.8 * mm, stroke=0, fill=1)
        c.setFillColor(colors.black); c.setFont('Helvetica', 5.5); c.drawString(X + 1.2 * mm, Y + 0.6 * mm, str(i + 1))
    # table
    c.setFont('Helvetica-Bold', 8); tx = PW - 150 * mm; ty = PH - 40 * mm
    c.drawString(tx, ty, 'Point   X (from right arm face, to the left)   Y (from back line, forwards)')
    c.setFont('Helvetica', 7)
    col = 0
    for i, (x, y) in enumerate(tape_pts):
        r = i % 36; col = i // 36
        c.drawString(tx + col * 48 * mm, ty - (r + 1) * 3.6 * mm, f'{i + 1:>3}   {x:7.0f}   {y:7.0f}')
    c.setFont('Helvetica-Bold', 8); c.drawString(tx, 66 * mm, 'P1 photo station (to repeat the SoftZ front photo):')
    c.setFont('Helvetica', 7.5)
    for j, s in enumerate(station):
        c.drawString(tx, (62 - 4.2 * j) * mm, s)
    c.showPage()
    c.save()
