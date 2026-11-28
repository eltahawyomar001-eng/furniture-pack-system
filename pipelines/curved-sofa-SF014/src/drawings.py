"""Seventeen A3 drawing sheets, original CADCraft ISO frame and true-scale export (BLC method).

Every view is generated from model.py: frame parts from their CNC outlines and
placements, finished outlines from the swept upholstery sections.
"""
import math, subprocess
import numpy as np
import shapely
from shapely.geometry import box, Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union
import model as M
import meshes as MS
from cad import Sheet

M.parts()
P = M.P
BY = {p['id']: p for p in M.parts()}
for g in M.gauges():
    BY[g['id']] = g
T = 18.
ORDER = [
    ('SF14-001', 'المقاسات الكلية للكنبة', 20),
    ('SF14-002', 'تخطيط المسقط والمراكز والأرجل', 20),
    ('SF14-100', 'الشاسيه وترتيب التجميع', 20),
    ('SF14-110', 'موديول أ قعدة الشيزلونج الأرضية والضلوع', 20),
    ('SF14-111', 'موديول أ قعدة الشيزلونج السطح', 10),
    ('SF14-120', 'موديول أ الذراع الملفوف المقوس', 10),
    ('SF14-130', 'موديول ب الألواح', 20),
    ('SF14-140', 'موديول ب الضلوع والعوارض', 10),
    ('SF14-150', 'موديول ج الألواح', 10),
    ('SF14-160', 'موديول ج الضلوع والعوارض', 10),
    ('SF14-200', 'قطاع الذراع الملفوف كل المقاسات', 5),
    ('SF14-201', 'أضلاع الذراع الملفوف', 5),
    ('SF14-210', 'قطاع الضهر والقعدة وحرف الشيزلونج', 5),
    ('SF14-300', 'طبقات الإسفنج', 5),
    ('SF14-301', 'الشابلونات للمنجد', 5),
    ('SF14-302', 'أماكن الأقمشة والفواصل', 20),
    ('SF14-400', 'الأرجل والوصلات بين الموديولات', 2),
]


def xf(S, x, y, m=1.0):
    a, b = S.P(x, y)
    return lambda u, v: (a + u * m, b + v * m)


def poly(S, g, X, layer='VIS'):
    old = S.cur
    S.layer(layer)
    gs = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    for q in gs:
        S.pline([X(*p) for p in list(q.exterior.coords)[:-1]], closed=True)
        for h in q.interiors:
            S.pline([X(*p) for p in list(h.coords)[:-1]], closed=True)
    S.layer(old)


def line(S, pts, X, layer='VIS', closed=False):
    old = S.cur
    S.layer(layer)
    S.pline([X(*p) for p in pts], closed=closed)
    S.layer(old)


def label(S, x, y, s, h=3.0, j='MC'):
    S.text(S.P(x, y), s, h, j)


def notes(S, items, x=403, y=262, w=46, h=2.5, step=5):
    for item in items:
        words = item.split()
        ln = ''
        for wd in words:
            if len(ln) + len(wd) > w:
                S.text(S.P(x, y), ln, h, 'BR'); y -= step; ln = wd
            else:
                ln = (ln + ' ' + wd).strip()
        if ln:
            S.text(S.P(x, y), ln, h, 'BR'); y -= step + 1
    return y


def dimbox(S, g, X, off=8):
    a, b, c, d = g.bounds
    k = S.k
    S.dim(X(a, b), X(c, b), X((a + c) / 2, b - off * k), text=f'{c - a:.1f}')
    S.dim(X(c, b), X(c, d), X(c + off * k, (b + d) / 2), text=f'{d - b:.1f}', rotation=90)


def piece(S, pid, x, y, name=None):
    p = BY[pid]
    a, b, c, d = p['g'].bounds
    X = xf(S, x - a / S.k, y - b / S.k)
    poly(S, p['g'], X)
    dimbox(S, p['g'], X)
    label(S, x + (c - a) / S.k / 2, y + (d - b) / S.k + 4, f"{pid}   {name or p['ar']}", 2.4)
    q = p['qty'] if p.get('note') != 'gauge' else 1
    mat = '18 mm' if p['mat'] == 'ply18' else '4 mm x2'
    label(S, x + (c - a) / S.k / 2, y - 14, f"{q}x   {mat}", 2.3)
    return X


def layout(S, pids, x0=28, y0=262, x1=292, y1=70):
    """Shelf layout of parts in paper space, top-down; returns end y."""
    x, y, rowh = x0, y0, 0
    for pid in pids:
        a, b, c, d = BY[pid]['g'].bounds
        lab = len(pid) + len(BY[pid]['ar']) + 3
        pw = (c - a) / S.k
        w, h = max(pw + 16, lab * 1.6 + 6), (d - b) / S.k + 26
        if x + w > x1:
            x, y, rowh = x0, y - rowh, 0
        piece(S, pid, x + (w - pw - 12) / 2, y - h + 18)     # part (and its centred label) in the middle of its slot
        x += w
        rowh = max(rowh, h)
    return y - rowh


# ------------------------------------------------------------------ geometry for views
def placed_pts(q, ring):
    o, u, v = q['origin'], q['u'], q['v']
    return [tuple(o[j] + a * u[j] + b * v[j] for j in range(3)) for a, b in ring]


_UP = None


def upholstery():
    global _UP
    if _UP is None:
        _UP = MS.upholstery()
    return _UP


def silhouette(axes, names=None):
    """Union of the finished meshes projected on a plane (axes = index pair)."""
    out = []
    for ob in upholstery():
        if names and not any(n in ob['name'] for n in names):
            continue
        if ob['kind'] == 'metal':
            continue
        v = ob['v'][:, axes]
        tri = v[ob['f']]
        polys = shapely.polygons(tri)
        polys = polys[shapely.area(polys) > 1e-3]
        out.append(shapely.union_all(polys).buffer(.3).buffer(-.3))
    return unary_union(out)


def draw_outline(S, g, X, layer='VIS', simplify=1.0):
    g = g.simplify(simplify)
    gs = [g] if g.geom_type == 'Polygon' else list(g.geoms)
    for q in gs:
        if q.area < 100:
            continue
        line(S, list(q.exterior.coords), X, layer)


# ------------------------------------------------------------------ sheets
def ga(S):
    F = xf(S, 30, 226)
    sil_f = silhouette([0, 2])
    draw_outline(S, sil_f, F)
    for nm in ('C arm', 'C seat', 'B seat', 'A seat', 'C back', 'B back', 'A ring'):
        draw_outline(S, silhouette([0, 2], [nm]), F, 'THIN')
    Tp = xf(S, 30, 210)
    TP = lambda x, y: Tp(x, -y)
    for k, g in M.finished_plan().items():
        poly(S, g.simplify(1), TP, 'VIS' if k in ('A_seat', 'A_ring', 'C_arm') else 'THIN')
    Sd = xf(S, 222, 104)
    sil_s = silhouette([1, 2])
    draw_outline(S, sil_s, Sd)
    k = S.k
    W, D, H = P['W'], P['D'], P['H']
    S.dim(F(0, 0), F(W, 0), F(W / 2, -7 * k), text=f'{W:.0f}')
    S.dim(F(0, 0), F(0, H), F(-8 * k, H / 2), text=f'{H:.0f}', rotation=90)
    S.dim(F(P['XRM'], 0), F(P['XRM'], P['seat_h']), F(P['XRM'] - 6 * k, P['seat_h'] / 2), text=f"{P['seat_h']:.0f}", rotation=90)
    S.dim(TP(P['XRM'], D), TP(W, D), TP((P['XRM'] + W) / 2, D + 5 * k), text=f"{W - P['XRM']:.0f}")
    S.dim(TP(W, 0), TP(W, D), TP(W + 9 * k, D / 2), text=f'{D:.0f}', rotation=90)
    S.dim(TP(W, M.YF), TP(W, D), TP(W + 4 * k, D - P['DR'] / 2), text=f"{P['DR']:.0f}", rotation=90)
    S.dim(Sd(0, 0), Sd(D, 0), Sd(D / 2, -7 * k), text=f'{D:.0f}')
    label(S, 215, 250, 'واجهة قدام', 3); label(S, 115, 82, 'مسقط من فوق', 3); label(S, 282, 152, 'من الجنب الشمال', 3)
    notes(S, ['الكنبة 3 موديولات: أ شيزلونج قعدته نص قمر جوه ضهر ملفوف بيمشي مستقيم وبعدين بيلف، ب وسط مقوس، ج يمين مستقيم بذراع ملفوف.',
              f'الشكل من الصور التلاتة واتعتمد. العرض {W:.0f} زي SoftZ والعمق {D:.0f} من الصور (SoftZ كاتبة 1600).',
              f"القعدة {P['seat_h']:.0f} من غير حمل وقعدة الشيزلونج {P['chaise_h']:.0f}، والذراع والضهر {H:.0f}.",
              f"قعدة الشيزلونج {P['chaise_w']:.0f}x{P['chaise_d']:.0f}. موديول ج عرضه {W - P['XRM']:.0f} وعمقه {P['DR']:.0f}.",
              'المقاسات اتراجعت على الصور التلاتة بكاميرات محسوبة. شوف ورقة التأكيد.',
              'اعمل عينة إسفنج وقماش رخيص قبل القماش النهائي.'], y=262)
    label(S, 120, 70, 'المقاسات بالمللي   طباعة A3 بنسبة 100%', 2.8)
    S.line(S.P(70, 62), S.P(170, 62)); label(S, 120, 57, '100 mm على الورقة = 2000 mm في الحقيقة', 2.3)


def setting_out(S):
    Tp = xf(S, 30, 250)
    TP = lambda x, y: Tp(x, -y)
    for k, g in M.finished_plan().items():
        poly(S, g.simplify(1), TP, 'THIN')
    for q in M.placements():
        p = BY[q['id']]
        if abs(q['u'][2]) < 1e-9 and abs(q['v'][2]) < 1e-9 and q['id'].endswith(('01', 'A10')):
            pts = placed_pts(q, list(p['g'].exterior.coords))
            line(S, [(x, y) for x, y, _ in pts], TP, 'HID')
    oc, cm = M.OC, M.CM
    S.center_cross(TP(*oc), 20 * S.k)
    for r in (M.RI, M.RO):
        S.layer('CEN'); S.arc(TP(*oc), r, -M.AE_IN, -M.AJ); S.layer('VIS')
    line(S, [M.END_IN, M.END_OUT], TP, 'CEN')
    line(S, [oc, M.add2(oc, M.U(M.AJ), M.RO + 120)], TP, 'CEN')
    line(S, [(P['XRM'], -40), (P['XRM'], P['D'] + 40)], TP, 'CEN')
    line(S, [M.add2(cm, M.U(M.AJ), M.RM - 600), M.add2(cm, M.U(M.AJ), M.RM + 60)], TP, 'CEN')
    line(S, [M.add2(M.CQ, M.LD, -150), M.add2(M.CF, M.LD, 150)], TP, 'CEN')
    line(S, [M.JF, M.CF], TP, 'CEN')
    S.layer('THIN')
    for i, (m, p) in enumerate(M.GLIDES, 1):
        S.circle(TP(*p), 40)
        label(S, 30 + p[0] / S.k, 250 - p[1] / S.k - 3.2, str(i), 1.8)
    S.layer('VIS')
    for b in M.BOLTS:
        S.circle(TP(b['p'][0], b['p'][1]), 60)
    k = S.k
    S.dim(TP(0, oc[1]), TP(oc[0], oc[1]), TP(oc[0] / 2, oc[1] + 4 * k), text=f'{oc[0]:.0f}')
    S.dim(TP(oc[0], 0), TP(oc[0], oc[1]), TP(oc[0] + 4 * k, oc[1] / 2), text=f'{oc[1]:.0f}', rotation=90)
    S.dim(TP(P['XRM'], P['D']), TP(P['W'], P['D']), TP((P['XRM'] + P['W']) / 2, P['D'] + 5 * k), text=f"{P['W'] - P['XRM']:.0f}")
    S.dim(TP(0, P['D']), TP(P['XRM'], P['D']), TP(P['XRM'] / 2, P['D'] + 5 * k), text=f"{P['XRM']:.0f}")
    label(S, 115, 262, 'المسقط والمراكز للتخطيط على الأرض', 3)
    notes(S, [f"ضهر ب قوس نص قطره {M.RM:.1f} ومركزه CM عند x={M.CM[0]:.0f} و y={M.CM[1]:.1f} من ركن الكنبة الشمال قدام، وزاويته {M.TH:.1f}°.",
              f"الوصلة ب ج خط مستقيم عند x={P['XRM']:.0f}. الوصلة أ ب على نص القطر من CM بزاوية {M.AJ:.1f}°.",
              f"بعد الوصلة أ ب الضهر الملفوف بيمشي مستقيم {M.L_STRAIGHT:.0f} وبعدين بيلف حوالين OC عند x={M.OC[0]:.0f} و y={M.OC[1]:.0f}.",
              f"نص قطر الذراع المقوس من جوه {M.RI:.0f} ومن بره {M.RO:.0f} بعد التنجيد. آخره وش مستوي من {M.AE_OUT:.1f}° بره لـ {M.AE_IN:.1f}° جوه.",
              f"خط الوصلة بين قعدة الشيزلونج وقعدة ب مستقيم طوله {P['joint_L']:.0f} من الضهر لقدام.",
              f"قدام قعدة ب خط مستقيم طوله {math.dist(M.JF, M.CF):.0f} من الوصلة مع ج لحد ركن الشيزلونج.",
              f'الدواير المرقمة أماكن الأرجل الـ {len(M.GLIDES)}، والدواير الكبيرة أماكن مسامير الوصل الـ {len(M.BOLTS)}.',
              'الإحداثيات الكاملة في قائمة التخطيط CSV. ملفات CNC هي المرجع للشكل.'], y=262, w=50)


def frame_sheet(S):
    F = xf(S, 30, 236); Tp = xf(S, 30, 224); Sd = xf(S, 225 - M.YF / S.k, 112)
    TP = lambda x, y: Tp(x, -y)
    for q in M.placements():
        p = BY[q['id']]
        pts = placed_pts(q, list(p['g'].simplify(1.5).exterior.coords))
        line(S, [(x, z) for x, y, z in pts], F, 'THIN', closed=True)
        line(S, [(x, y) for x, y, z in pts], TP, 'THIN', closed=True)
    sil = silhouette([1, 2], ['C arm'])
    draw_outline(S, sil, Sd, 'PHAN')
    for q in M.placements():
        if q['id'] in ('SF14-C11', 'SF14-C13', 'SF14-C01', 'SF14-C12', 'SF14-C14', 'SF14-C04', 'SF14-C04J', 'SF14-C06', 'SF14-C06J',
                       'SF14-C07', 'SF14-C05', 'SF14-C03'):
            p = BY[q['id']]
            pts = placed_pts(q, list(p['g'].simplify(1.5).exterior.coords))
            line(S, [(y, z) for x, y, z in pts], Sd, 'THIN', closed=True)
    label(S, 115, 276, 'الشاسيه من قدام', 3); label(S, 115, 97, 'الشاسيه من فوق', 3); label(S, 250, 156, 'موديول ج من الجنب', 3)
    notes(S, ['ترتيب التجميع لكل موديول:',
              '1 الأرضية على ترابيزة مستوية، ودسكات الأرجل وصواميلها من فوق.',
              '2 الضلوع والعوارض تدخل لساناتها في خروم الأرضية لحد ما تقعد.',
              '3 في الذراع الملفوف: الضلوع السفلية ثم لوح الكسرة ثم العلوية ثم الغطا.',
              '4 الضهر زي الذراع: ضلوع الضهر السفلية ثم لوح كسرة الضهر ثم العلوية ثم الغطا.',
              '   وسطح القعدة على العوارض. ركنة ج من ورا: ضلع القطر C08 وC09.',
              '5 غرا ومسامير 4x40 في كل لسان، وركنات زان في الزوايا.',
              '6 الكسوة 4 مم طبقتين بالغرا والدبوس على حروف الضلوع.',
              'كل اللسانات والخروم من ملفات CNC. الحتة اللي مش راكبة بإيدك متتقلش.'], y=262)


def parts_sheet(pids, note_lines):
    def f(S):
        layout(S, pids)
        notes(S, note_lines, y=262)
    return f


def arm_section(S):
    k = S.k
    X = xf(S, 58, 70)
    A = M.ARM
    poly(S, M.ARM_FINISHED, X, 'PHAN')
    rects = [box(A['base'][0], A['base_z'][0], A['base'][1], A['base_z'][1]), box(A['crease'][0], A['crease_z'][0], A['crease'][1], A['crease_z'][1]),
             box(A['top'][0], A['top_z'][0], A['top'][1], A['top_z'][1])]
    for w0, w1, z0, z1 in (A['skin_in'], A['skin_lo'], A['skin_up']):
        rects.append(box(w0, z0, w1, z1))
    for r in rects:
        poly(S, r, X)
    poly(S, BY['SF14-C11']['g'], X)
    poly(S, BY['SF14-C13']['g'], X)
    S.layer('HID'); S.line(X(-25, P['seat_h']), X(300, P['seat_h'])); S.layer('VIS')
    Ta, H, cr = P['Ta'], P['H'], P['crease']
    lo = [M.Z0, M.ZB, M.ZB + 52, M.ZC0 - 18, M.ZC0]
    hi = [cr, M.ZC1, M.ZC1 + 56, M.ZT0, M.ZT1, H]
    for i, z in enumerate(lo):
        S.dim(X(0, 0), X(0, z), X(-(6 + 4.6 * i) * k, z / 2), text=f'{z:.0f}', rotation=90)
    for i, z in enumerate(hi):
        S.dim(X(Ta, 0), X(Ta, z), X(Ta + (6 + 4.6 * i) * k, z / 2), text=f'{z:.0f}', rotation=90)
    for i, w in enumerate([30, 38, A['base'][1], A['crease'][1], A['skin_lo'][0]]):
        S.dim(X(0, 0), X(w, 0), X(w / 2, -(5 + 4.6 * i) * k), text=f'{w:.0f}')
    for i, w in enumerate([A['skin_lo'][1], A['skin_up'][0], A['skin_up'][1], 229, Ta]):
        S.dim(X(0, H), X(w, H), X(w / 2, H + (5 + 4.6 * i) * k), text=f'{w:.0f}')
    label(S, 85, 271, 'قطاع الذراع الملفوف 1:5', 3)
    label(S, 58 + 260 / k, 70 + P['seat_h'] / k, f"خط القعدة {P['seat_h']:.0f}", 2.2, 'ML')
    # detail of the crease at 1:2
    m = k / 2
    D = xf(S, 150 - 134 * m / k, 150 - (P['crease'] - 52) * m / k, m)
    clip = box(134, P['crease'] - 52, 269, P['crease'] + 88)
    for g in [M.ARM_FINISHED.intersection(clip)]:
        poly(S, g, D, 'PHAN')
    for g in rects + [BY['SF14-C11']['g'], BY['SF14-C13']['g']]:
        gg = g.intersection(clip)
        if not gg.is_empty and gg.area > 1:
            poly(S, gg, D)
    cz = P['crease']
    S.dim(D(A['crease'][1], cz - 2), D(A['skin_up'][1], cz - 2), D((A['crease'][1] + A['skin_up'][1]) / 2, cz - 42), text=f"{A['skin_up'][1] - A['crease'][1]:.0f}")
    S.dim(D(A['skin_lo'][1], cz - 22), D(A['skin_up'][1], cz - 22), D((A['skin_lo'][1] + A['skin_up'][1]) / 2, cz - 30), text=f"{A['skin_up'][1] - A['skin_lo'][1]:.0f}")
    label(S, 182, 250, 'تفصيلة الكسرة 1:2', 3)
    # plan of the C arm with stations, 1:5
    Pn = xf(S, 225, 77)
    xa = P['W'] - P['Ta']
    for q in M.placements():
        if q['id'] in ('SF14-C11', 'SF14-C12', 'SF14-C14'):
            p = BY[q['id']]
            pts = placed_pts(q, list(p['g'].simplify(.8).exterior.coords))
            line(S, [(x - xa, y - M.YF) for x, y, z in pts], Pn, 'THIN', closed=True)
    ys = sorted(set(round(q['origin'][1], 1) for q in M.placements() if q['id'] == 'SF14-C11'))
    for i, y in enumerate(ys):
        S.dim(Pn(A['top'][1], 0), Pn(A['top'][1], y - M.YF), Pn(A['top'][1] + (6 + 3.2 * i) * k, (y - M.YF) / 2), text=f'{y - M.YF:.1f}', rotation=90)
    label(S, 252, 272, 'مسقط ذراع ج والضلوع 1:5', 2.6)
    notes(S, ['كل مقاسات الذراع على اللوحة دي. الخط المتقطع الطويل شكل التنجيد النهائي.',
              f"الذراع {P['Ta']:.0f} عرض و{P['H']:.0f} ارتفاع. الكسرة على ارتفاع {P['crease']:.0f}.",
              f"لوح الكسرة طرفه عند {M.ARM['crease'][1]:.0f} يعني جوه الكسوة العلوية بـ {M.ARM['skin_up'][1] - M.ARM['crease'][1]:.0f} والسفلية بـ {M.ARM['skin_lo'][1] - M.ARM['crease'][1]:.0f}.",
              'المنجد بيشد خط الكسرة بشريط مخيط ويدبسه في حرف لوح الكسرة.',
              'الإسفنج: 40 على الدحروجة العلوية، 35 السفلية، 45 فوق، 30 من جوه.',
              'المقاسات من مسقط الذراع بتتقاس من وش الذراع قدام بعد التنجيد.',
              'نفس القطاع من بره للضهر كله: أ (المستقيم وحوالين OC) وب وج من ورا.',
              f"آخر الذراع: الكسرة بتقف قبل الوش بـ {M.CUFF:.0f} وتختفي على {M.CUFF_FADE:.0f} (بلوك F10)، والوش لوح واحد كامل."], y=262, w=40, x=403)




def formers_sheet(S):
    k = S.k
    for pid, x, y in (('SF14-C11', 40, 140), ('SF14-C13', 110, 120)):
        p = BY[pid]
        a, b, c, d = p['g'].bounds
        X = xf(S, x - a / k, y - b / k)
        poly(S, p['g'], X)
        dimbox(S, p['g'], X)
        label(S, x + (c - a) / k / 2, y + (d - b) / k + 5, f"{pid}   {p['ar']}", 2.6)
    piece(S, 'SF14-B04', 196, 150)
    piece(S, 'SF14-B06', 250, 150)
    notes(S, ['ضلع الذراع السفلي C11 وA11 نفس الشكل. العلوي C13 وA13 نفس الشكل.',
              'A11J وA13J ضلع الوصلة: نفس الشكل وفيه خرم مسمار 9.',
              'A11E وA13E وA11F وA13F ضلوع آخر الذراع: موازية للوش المستوي في الآخر، اتأكد من الكود.',
              'نقط الضلع السفلي w,z: ' + ' '.join(f'({w:.0f},{z:.0f})' for w, z in M.ARM['lower']) + '.',
              'نقط الضلع العلوي: ' + ' '.join(f'({w:.0f},{z:.0f})' for w, z in M.ARM['upper']) + '.',
              'اللسانات عرضها 18 وطولها حسب الملف، ودايرة تفريغ 3.2 عند جذر كل لسان.',
              'ضلع الضهر السفلي B04 = C04 والعلوي B06 = C06، ولوح كسرة الضهر بينهم زي الذراع.',
              'ضهر ب وج من ورا نفس قطاع الذراع: دحروجة فوق، كسرة، ودحروجة تحت. من قدام مايل 12°.'], y=262, w=44)


def back_seat_sheet(S):
    k = S.k
    X = xf(S, 40, 80)
    poly(S, M.BACK_FINISHED.intersection(box(-1, M.Z0 - 5, 400, P['H'] + 10)), X, 'PHAN')
    poly(S, BY['SF14-C04']['g'], X)
    poly(S, BY['SF14-C06']['g'], X)
    A = M.BACK
    poly(S, box(A['top'][0], A['top_z'][0], A['top'][1], A['top_z'][1]), X)
    poly(S, box(A['crease'][0], A['crease_z'][0], A['crease'][1], A['crease_z'][1]), X)
    for s0, s1, z0, z1 in (A['skin_lo'], A['skin_up']):
        poly(S, box(s0, z0, s1, z1), X)
    poly(S, box(A['base'], M.Z0, 262, M.ZB), X)
    S.dim(X(0, P['crease']), X(A['crease'][0], P['crease']), X(A['crease'][0] / 2, P['crease'] - 9 * k), text=f"{A['crease'][0]:.0f}")
    S.dim(X(0, 0), X(0, P['H']), X(-10 * k, P['H'] / 2), text=f"{P['H']:.0f}", rotation=90)
    S.dim(X(0, 0), X(0, P['seat_h']), X(-6 * k, P['seat_h'] / 2), text=f"{P['seat_h']:.0f}", rotation=90)
    S.dim(X(0, P['seat_h']), X(P['back_seat'], P['seat_h']), X(130, P['seat_h'] + 6 * k), text=f"{P['back_seat']:.0f}")
    label(S, 70, 250, 'قطاع الضهر 1:5', 3)
    Y = xf(S, 128, 80)
    poly(S, M.SEAT_FINISHED.intersection(box(-1, M.Z0 - 5, 260, P['seat_h'] + 10)), Y, 'PHAN')
    poly(S, box(35, M.Z0, 43, P['deck_z']), Y)
    poly(S, box(35, P['deck_z'], 260, P['deck_top']), Y)
    poly(S, box(43, M.Z0, 260, M.ZB), Y)
    S.dim(Y(0, 0), Y(0, P['seat_h']), Y(-6 * k, P['seat_h'] / 2), text=f"{P['seat_h']:.0f}", rotation=90)
    S.dim(Y(260, 0), Y(260, P['deck_top']), Y(260 + 6 * k, P['deck_top'] / 2), text=f"{P['deck_top']:.0f}", rotation=90)
    label(S, 154, 200, 'قطاع قدام القعدة 1:5', 3)
    Z = xf(S, 205 - 300 / k, 80)
    dw = M.DRUM_W
    poly(S, M.DRUM_FINISHED.intersection(box(300, M.Z0 - 5, dw + 40, P['chaise_h'] + 10)), Z, 'PHAN')
    poly(S, box(300, M.Z0, dw - M.DRUM_FOAM - M.SK, M.ZB), Z)
    poly(S, box(dw - M.DRUM_FOAM - M.SK, M.Z0, dw - M.DRUM_FOAM, P['deck_z']), Z)
    poly(S, box(300, P['deck_z'], dw - M.DRUM_FOAM, P['deck_top']), Z)
    S.dim(Z(dw, 0), Z(dw, P['chaise_h']), Z(dw + 6 * k, P['chaise_h'] / 2), text=f"{P['chaise_h']:.0f}", rotation=90)
    label(S, 235, 200, 'حرف قعدة الشيزلونج 1:5', 3)
    notes(S, [f"الضهر: وش الإسفنج قدام {P['back_seat']:.0f} من ورا عند القعدة، ومايل 12° عن الرأسي.",
              f"من ورا نفس قطاع الذراع: كسوة علوية من {A['skin_up'][0]:.0f} لـ {A['skin_up'][1]:.0f} وسفلية من {A['skin_lo'][0]:.0f} لـ {A['skin_lo'][1]:.0f}، ولوح الكسرة لحد {A['crease'][0]:.0f}.",
              f"سطح القعدة 18 فوق العوارض، ووشه على {P['deck_top']:.0f}. إسفنج القعدة {P['seat_foam']:.0f}.",
              'قدام القعدة: 35 إسفنج + 8 كسوة، والأرضية لورا من الوش بـ 43.',
              f"قعدة الشيزلونج: ارتفاعها {P['chaise_h']:.0f} (إسفنج {P['chaise_foam']:.0f}) وحرف مدور نص قطره حوالي 95.",
              f"عمق قعدة ج الصافي حوالي {P['DR'] - P['back_seat']:.0f} من غير المخدات."], y=262, w=44)


def foam_sheet(S):
    k = S.k
    X = xf(S, 45, 82)
    A = M.ARM
    frame_env = unary_union([box(A['base'][0], A['base_z'][0], A['base'][1], A['base_z'][1]), BY['SF14-C11']['g'],
                             box(A['crease'][0], A['crease_z'][0], A['crease'][1], A['crease_z'][1]), BY['SF14-C13']['g'],
                             box(A['top'][0], A['top_z'][0], A['top'][1], A['top_z'][1])] +
                            [box(w0, z0, w1, z1) for w0, w1, z0, z1 in (A['skin_in'], A['skin_lo'], A['skin_up'])]).buffer(.01)
    foam = M.ARM_FINISHED.difference(frame_env)
    poly(S, M.ARM_FINISHED, X)
    poly(S, frame_env, X, 'THIN')
    for g in ([foam] if foam.geom_type == 'Polygon' else list(foam.geoms)):
        if g.area > 200:
            S.section_poly([X(*p) for p in list(g.simplify(.5).exterior.coords)[:-1]], 45, 1.2)
    label(S, 72, 250, 'إسفنج الذراع الملفوف 1:5', 3)
    Y = xf(S, 140, 82)
    bf = M.BACK_FINISHED.intersection(box(-1, M.Z0, 400, P['H'] + 10))
    B = M.BACK
    benv = unary_union([BY['SF14-C04']['g'], BY['SF14-C06']['g'], box(B['crease'][0], B['crease_z'][0], B['crease'][1], B['crease_z'][1]),
                        box(B['top'][0], B['top_z'][0], B['top'][1], B['top_z'][1]), box(B['base'], M.Z0, 262, M.ZB)] +
                       [box(s0, z0, s1, z1) for s0, s1, z0, z1 in (B['skin_lo'], B['skin_up'])]).buffer(.01)
    poly(S, bf, Y)
    fb = bf.difference(benv)
    for g in ([fb] if fb.geom_type == 'Polygon' else list(fb.geoms)):
        if g.area > 200:
            S.section_poly([Y(*p) for p in list(g.simplify(.5).exterior.coords)[:-1]], 135, 1.2)
    label(S, 170, 250, 'إسفنج الضهر 1:5', 3)
    notes(S, ['الإسفنج المقترح:',
              'القعدات وقعدة الشيزلونج: 100 HR40 تحت + 40 HR30 فوق + لفة داكرون.',
              'الذراع الملفوف: 28 لـ 30 كجم/م3 بسمك 30 لـ 40، وفوقه 20 ناعم 20 لـ 22.',
              'الضهر من قدام 70 HR30، ومن ورا نفس إسفنج الذراع الملفوف والكسرة.',
              f"آخر كل ذراع: بلوك F10 ناشف يملا الكسرة آخر {M.CUFF + M.CUFF_FADE:.0f} علشان الوش يبقى لوح واحد.",
              'الكسرة: الإسفنج يتقص عند لوح الكسرة ويتشد بالقماش لجوه.',
              'الأرقام F01 لـ F10 في قائمة الإسفنج مقاسات بلوكات خام.',
              'اقطع وشكل بالشابلونة اللي على لوحة 301 لحد ما تقعد صح.'], y=262, w=44)


def gauges_sheet(S):
    layout(S, ['SF14-G1', 'SF14-G2', 'SF14-G3'], y0=262)
    notes(S, ['الشابلونات بتتقص على CNC من كونتر 18 مع ألواح الشاسيه.',
              'G1 قطاع الذراع النهائي: اسحبها على طول الذراع؛ لازم تلمس القماش من غير فراغ ولا ضغط.',
              f"G1 بتقيس الكسرة على {P['crease']:.0f} والدحروجتين والوش الداخلي فوق القعدة.",
              'G2 قطاع الضهر النهائي: ورا (نفس الكسرة) وفوق وقدام. G3 حرف قعدة الشيزلونج.',
              'استخدمها بعد الإسفنج والداكرون وتاني بعد القماش.',
              'لو فيه فرق أكتر من 5 مم صلح الإسفنج قبل القماش النهائي.'], y=262, w=44)


def fabric_sheet(S):
    Tp = xf(S, 30, 250)
    TP = lambda x, y: Tp(x, -y)
    z = M.finished_plan()
    for kk, g in z.items():
        g = g.simplify(1)
        poly(S, g, TP)
        c = g.representative_point()
        lab = {'C_arm': 'بوكليه', 'C_back': 'بوكليه', 'B_back': 'بوكليه', 'A_ring': 'بوكليه',
               'C_seat': 'سادة', 'B_seat': 'سادة', 'A_seat': 'هاوندستوث'}[kk]
        S.text(TP(c.x, c.y), lab, 2.6, 'MC')
    F = xf(S, 30, 68)
    draw_outline(S, silhouette([0, 2]), F)
    S.layer('HID')
    for zz in (P['crease'],):
        S.line(F(P['W'] - P['Ta'], zz), F(P['W'], zz))
    S.layer('VIS')
    label(S, 115, 262, 'مسقط أماكن الأقمشة', 3); label(S, 115, 110, 'واجهة', 3)
    notes(S, ['بوكليه أحمر محبب: الضهور والذراعين الملفوفين من كل الجهات.',
              'قماش سادة أحمر: قعدة ب وقعدة ج ووشوشهم، ومخدتين.',
              'هاوندستوث قطيفة: قعدة الشيزلونج فوق وجنب، ومخدة واحدة.',
              f"الفواصل عند وصلات الموديولات، وحرف القعدة فوق، وخط الكسرة على {P['crease']:.0f}.",
              'الذراع والضهر من ورا: قطعة علوية وقطعة سفلية متخيطين في الكسرة بشريط تدبيس.',
              f"وش آخر الذراع لوح كامل ببايبنج، والكسرة تقف قبله بـ {M.CUFF:.0f}. وصلات الضهر قناة نص قطرها {M.SEAM_R:.0f}.",
              'دي خريطة أماكن مش باترون. الباترون يتاخد من العينة بقماش رخيص.',
              'عرض الأتواب المعتاد 140. الأمتار المبدئية في قائمة المشتريات.'], y=262, w=44)


def joints_sheet(S):
    k = S.k
    X = xf(S, 85, 95)
    g_ = P['glide']
    poly(S, box(-20, 0, 20, 10), X)
    poly(S, box(-4, 10, 4, g_ + 36), X)
    poly(S, box(-60, g_, 60, g_ + 18), X)
    poly(S, box(-45, g_ + 18, 45, g_ + 36), X)
    S.layer('HID'); S.line(X(-6, g_), X(-6, g_ + 36)); S.line(X(6, g_), X(6, g_ + 36)); S.layer('VIS')
    S.dim(X(-20, 0), X(20, 0), X(0, -6 * k), text='40')
    S.dim(X(60, 0), X(60, g_), X(60 + 6 * k, g_ / 2), text=f'{g_:.0f}', rotation=90)
    S.dim(X(60, g_), X(60, g_ + 36), X(60 + 12 * k, g_ + 18), text='36', rotation=90)
    label(S, 85, 150, 'الرجل والدسك 1:2', 3)
    Y = xf(S, 165, 120)
    poly(S, box(-52, 0, -34, 140), Y)
    poly(S, box(34, 0, 52, 140), Y)
    S.layer('THIN'); S.rect(Y(-34, -2), Y(34, 142)); S.layer('VIS')
    poly(S, box(-80, 66, 80, 74), Y)
    S.dim(Y(-34, 150), Y(34, 150), Y(0, 150 + 5 * k), text='68')
    label(S, 165, 210, 'مسمار وصل الموديولات 1:2', 3)
    Z = xf(S, 230, 120)
    poly(S, box(0, 0, 60, 18), Z)
    poly(S, box(18.75, 18, 41.25, 36), Z, 'THIN')
    S.layer('THIN'); S.rect(Z(18.5, -1), Z(41.5, 18)); S.layer('VIS')
    poly(S, box(19, 0, 41, 36), Z)
    S.dim(Z(18.75, -1), Z(41.25, -1), Z(30, -6 * k), text='18.5')
    label(S, 260, 210, 'لسان في خرم 1:2', 3)
    notes(S, [f"{len(M.GLIDES)} رجل M8 قاعدة 40 ظاهرة {P['glide']:.0f} (الظل الغامق تحت الكنبة زي الصور)، في صامولة تي M8 جوه أرضية 18 + دسك 18.",
              'الدسك متلزوق فوق الأرضية وخرم 10 فيهم الاتنين من CNC علشان يتطابقوا.',
              'وصل ب مع ج بـ 3 مسامير M8 وصامولة برميل، ووصل أ مع ب بمسمارين.',
              'خروم المسامير 9 من CNC في الضلوع والعوارض اللي على الوصلة.',
              'المسافة بين خشب الموديولين 68 فيها القماش والداكرون. مسمار M8 بطول 110.',
              'وصل قعدة الشيزلونج مع ب بمسمارين على خط الوصلة، ومشبكين مع الذراع المقوس.',
              'اللسان 18 في خرم 18.5 يعني ربع مللي من كل ناحية. ماتوسعش الخروم.'], y=262, w=44)


def build():
    A_ids = ['SF14-A01'] + sorted(k for k in BY if k.startswith(('SF14-A02', 'SF14-A03')))
    R_ids = ['SF14-A14', 'SF14-A12', 'SF14-A10']
    sheets = {
        'SF14-001': ga, 'SF14-002': setting_out, 'SF14-100': frame_sheet,
        'SF14-110': parts_sheet(A_ids, [f"قعدة الشيزلونج نص قمر {P['chaise_w']:.0f}x{P['chaise_d']:.0f} بعد التنجيد.",
                                        'من ورا والشمال ماشية مع الضهر الملفوف، وقدام مدورة، ومن اليمين خط مستقيم لحد الضهر.',
                                        'الأضلاع A02 موازية لخط الوصلة. A03J ضلع الوصلة وفيه خرمين مسامير.',
                                        'كسوة الجنب A06 وA07 جزئين، كل جزء طبقتين 4 مم.',
                                        f"{sum(1 for m, _ in M.GLIDES if m == 'A')} رجل تحت الشيزلونج والضهر الملفوف."]),
        'SF14-111': parts_sheet(['SF14-A05'], ['سطح قعدة الشيزلونج A05 وفيه فتحات تهوية 30.',
                                               'السطح قاعد على الأضلاع ولساناتها داخلة في خرومه.',
                                               'حرفه بيغطي حرف كسوة الجنب من فوق.',
                                               f"إسفنج قعدة الشيزلونج {P['chaise_foam']:.0f} فوقه لحد {P['chaise_h']:.0f}."]),
        'SF14-120': parts_sheet(R_ids, [f"الضهر الملفوف: مستقيم {M.L_STRAIGHT:.0f} بعد الوصلة وبعدين حوالين OC بنص قطر {M.RI:.0f} جوه و{M.RO:.0f} بره.",
                                        'A10 أرضية، A12 لوح الكسرة، A14 الغطا. كلهم من CNC بنفس الشكل المستقيم والمقوس.',
                                        f"{BY['SF14-A11']['qty'] + 3} ضلوع سفلية ونفس العدد علوية: عادي + ضلع وصلة J + ضلعين في الآخر F وE.",
                                        'الخروم في الألواح بتحدد مكان كل ضلع وزاويته. مفيش قياس بالشريط.',
                                        'القطاع ومقاساته على لوحة 200.']),
        'SF14-130': parts_sheet(['SF14-B01', 'SF14-B03', 'SF14-B05', 'SF14-B07'],
                                ['موديول ب: أرضية B01 وسطح القعدة B03 وغطا الضهر B05 ولوح كسرة الضهر B07.',
                                 'الحرف ناحية الشيزلونج خط مستقيم على خط الوصلة، وقدام القعدة خط مستقيم كمان.',
                                 'الطرفين على خطوط الوصل. ماتقصش الأطراف بإيدك.']),
        'SF14-140': parts_sheet(['SF14-B04', 'SF14-B04R', 'SF14-B04J', 'SF14-B06', 'SF14-B06R', 'SF14-B06J', 'SF14-B02L'] +
                                sorted(k for k in BY if k.startswith('SF14-B02') and k != 'SF14-B02L'),
                                [f"{len(M.LAYOUT['B']['solution']['formers'])} أزواج ضلوع ضهر (سفلي B04 وعلوي B06): R ناحية ج و J ناحية أ.",
                                 f"أماكنهم وعدد العوارض ({len(M.LAYOUT['B']['solution']['bearers'])}) محسوبين بالتحسين (CP-SAT) ومتراجعين بطريقتين.",
                                 'خط الوصلة مع الشيزلونج مستقيم. الكود مكتوب على كل حتة.',
                                 'B02L العارضة اللي على خط الوصلة مع الشيزلونج وفيها خرمين مسامير.']),
        'SF14-150': parts_sheet(['SF14-C01', 'SF14-C03', 'SF14-C14', 'SF14-C12', 'SF14-C05', 'SF14-C07'],
                                ['موديول ج: الأرضية C01 شايلة القعدة والذراع مع بعض.',
                                 'C12 لوح كسرة الذراع لحد ورا وC07 لوح كسرة الضهر: بيتقابلوا عند كسوة الذراع من جوه.',
                                 'C14 غطا الذراع لحد ورا. C03 سطح القعدة وC05 غطا الضهر.']),
        'SF14-160': parts_sheet(['SF14-C02J', 'SF14-C02', 'SF14-C04J', 'SF14-C04', 'SF14-C06J', 'SF14-C06', 'SF14-C08', 'SF14-C09'],
                                [f"{len(M.LAYOUT['C']['solution']['formers'])} أزواج ضلوع ضهر و{len(M.LAYOUT['C']['solution']['bearers'])} عوارض (CP-SAT). J على الوصلة وفيها خروم المسامير.",
                                 'C08 وC09 ضلع الركنة على القطر: بيلف الكسرة من الضهر للذراع.',
                                 'ضلع الضهر والعارضة على نفس الخط يكملوا بعض.']),
        'SF14-200': arm_section, 'SF14-201': formers_sheet, 'SF14-210': back_seat_sheet,
        'SF14-300': foam_sheet, 'SF14-301': gauges_sheet, 'SF14-302': fabric_sheet, 'SF14-400': joints_sheet,
    }
    for i, (num, title, k) in enumerate(ORDER, 1):
        S = Sheet(k)
        label(S, 212, 280, title, 4)
        sheets[num](S)
        S.frame(dict(owner=M.OWNER, status=M.STATUS, drawn='CADCraft', approved='', date=M.ISSUE_DATE,
                     rev=M.REVISION, sheet=f'{i}/{len(ORDER)}', scale=f'1:{k}', qty='1', tol='±1 mm خشب',
                     material='كونتر 18 + أبلكاش 4 + إسفنج + قماش', finish='بوكليه وسادة وهاوندستوث أحمر',
                     title=title, number=num, product='كنبة حمرا مقوسة 3 موديولات'))
        errors = S.export(num, str(M.ROOT / 'drawings/dxf'), str(M.ROOT / 'drawings/pdf'))
        if errors:
            raise RuntimeError(errors)
        subprocess.run(['pdftoppm', '-r', '100', '-png', '-singlefile', str(M.ROOT / 'drawings/pdf' / (num + '.pdf')),
                        str(M.ROOT / 'previews' / num)], check=True)
    pdfs = [str(M.ROOT / 'drawings/pdf' / (n + '.pdf')) for n, _, _ in ORDER]
    for old in M.ROOT.glob('SF14_drawing-set_rev-*.pdf'):
        old.unlink()
    subprocess.run(['qpdf', '--empty', '--pages', *pdfs, '--', str(M.ROOT / f'SF14_drawing-set_rev-{M.REVISION}.pdf')], check=True)


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        ORDER[:] = [o for o in ORDER if o[0] in sys.argv[1:]]
    build()
