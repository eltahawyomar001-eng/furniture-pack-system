#!/usr/bin/env python3
"""BWL bowl swivel lounge chair: drawing set (Egyptian Arabic notes)."""
import math, os, sys
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import A, C, SW, DECK_Z0, DECK_Z1, SLOT_Z0, SLOT_Z1
import views as V
from cad import Sheet, ex
from dwg import *

PRODUCT = 'BWL كرسي طاسة دوّار (الكرسي الأصفر المدوّر)'
MASS = M.masses()


def swivel_section(S, xf, solid=True, detail=False):
    """Swivel unit + base cut at x = 0 (y, z), simplified for the assembly views."""
    t = SW
    R = t['base_d_A'] / 2
    section(S, box(-R, t['glide_h'], R, t['base_top']), xf, solid=solid, angle=45)
    for sgn in (-1, 1):
        y = sgn * t['glide_pcd_A'] / 2
        outline(S, box(y - 15, 0, y + 15, t['glide_h']), xf)
    # side plates are at x = ±80..90: behind the cut, seen as outlines
    outline(S, box(-t['side_len'] / 2, t['base_top'], t['side_len'] / 2, t['top_plate_z0']), xf, layer='THIN')
    section(S, box(-t['top_w'] / 2, t['top_plate_z0'], t['top_w'] / 2, t['top_plate_z1']), xf, solid=solid, angle=-45)
    # bearings (outline), shaft (not hatched), collar, spider
    L = t['ucf_L'] / 2
    outline(S, box(-L, t['base_top'], L, t['base_top'] + t['ucf_A']), xf, layer='THIN')
    outline(S, box(-L, t['top_plate_z1'], L, t['ucf_top']), xf, layer='THIN')
    outline(S, box(-t['shaft_d'] / 2, t['shaft_z0'], t['shaft_d'] / 2, t['shaft_z1']), xf)
    section(S, box(-t['collar_od'] / 2, t['collar_z0'], -t['shaft_d'] / 2, t['collar_z1']), xf, solid=solid, angle=45)
    section(S, box(t['shaft_d'] / 2, t['collar_z0'], t['collar_od'] / 2, t['collar_z1']), xf, solid=solid, angle=45)
    section(S, box(-t['spider_d'] / 2, t['spider_z0'], -t['shaft_d'] / 2, t['spider_z1']), xf, solid=solid, angle=-45)
    section(S, box(t['shaft_d'] / 2, t['spider_z0'], t['spider_d'] / 2, t['spider_z1']), xf, solid=solid, angle=-45)


def cut_marks_vertical(S, xf, x, y0, y1, letter, arrow_dir=-1):
    """Cutting plane drawn as a vertical line on the sheet (plan x = const), arrows along -x/+x."""
    k = S.k
    S.layer('THIN')
    for y, sgn in ((y0, -1), (y1, 1)):
        a = xf(x, y)
        b = xf(x, y + sgn * 6 * k / 1.0 * 0)    # placeholder to keep the API symmetric
        S.add(ex('pline', vertices=[list(xf(x, y)), [xf(x, y)[0], xf(x, y)[1] + sgn * 7 * k]], width=round(0.7 * k, 3)))
        p0 = (xf(x, y)[0], xf(x, y)[1] + sgn * 4 * k)
        S.arrow_pline([p0, (p0[0] + arrow_dir * 8 * k, p0[1])], 0.25 * k, 2.5 * k, 1.2 * k)
        S.layer('TXT')
        S.text((p0[0] + arrow_dir * 11 * k, p0[1]), letter, 4.0, 'MC')
        S.layer('THIN')
    S.layer('CEN')
    S.line(xf(x, y0), xf(x, y1))
    S.layer('VIS')


# =================================================================== BWL-001 general arrangement
def ga():
    k = 10
    S = Sheet(k)
    # ---------------- front view
    fx = view(S, 88, 178)
    sil, top, crease = V.A_front_view()
    outline(S, sil, fx)
    curve(S, top, fx)
    curve(S, crease, fx, 'THIN')
    R = SW['base_d_A'] / 2
    outline(S, box(-R, SW['glide_h'], R, SW['base_top']), fx)
    for sgn in (-1, 1):
        for xg in (SW['glide_pcd_A'] / 2, SW['glide_pcd_A'] / 2 * 0.5):
            outline(S, box(sgn * xg - 15, 0, sgn * xg + 15, SW['glide_h']), fx, 'THIN')
    S.layer('CEN')
    S.line(fx(0, -15), fx(0, A['H'] + 25))
    S.layer('VIS')
    dim(S, fx(-A['W'] / 2, 600), fx(A['W'] / 2, 600), fx(0, A['H'] + 60), text=fmt(A['W']))
    dim(S, fx(-A['W'] / 2, 0), fx(-A['W'] / 2, A['H']), fx(-A['W'] / 2 - 60, A['H'] / 2), text=fmt(A['H']))
    S.layer('THIN')
    S.line(fx(-A['W'] / 2 - 70, 0), fx(A['W'] / 2 + 20, 0))
    S.layer('VIS')
    dim(S, fx(-R, SW['glide_h']), fx(R, SW['glide_h']), fx(0, -55), text='Ø' + fmt(SW['base_d_A']))
    label(S, (88, 160), 'منظر أمامي', 3.5)

    # ---------------- section A-A (x = 0), front to the right
    sx = view(S, 222, 178)
    parts = V.A_section()
    for key in ('deck', 'ring_front', 'ring_back', 'br'):
        section(S, parts[key], sx, solid=True)
    for key in ('rib_front', 'rib_back'):          # ribs cut along their length: not hatched (ISO 128)
        outline(S, parts[key], sx)
    fin = V.A_finished_section()
    roll = unary_union([fin['roll_front'], fin['roll_back']])
    outline(S, roll, sx)
    curve(S, fin['skin_front'], sx)
    curve(S, fin['skin_back'], sx)
    # seat top from the inner back to the front roll
    yb = min(p[0] for p in fin['back_in'] if abs(p[1] - A['seat_h']) < 40)
    seat_line = LineString([(yb - 20, A['seat_h']), (A['b_c'], A['seat_h'])]).difference(fin['roll_front'])
    lines(S, seat_line, sx)
    back = LineString([p for p in fin['back_in'] if p[1] >= A['seat_h']]).difference(fin['roll_back'])
    lines(S, back, sx)
    swivel_section(S, sx)
    S.layer('CEN')
    S.line(sx(0, -15), sx(0, A['H'] + 25))
    S.layer('VIS')
    dim(S, sx(-A['D'] / 2, 650), sx(A['D'] / 2, 650), sx(0, A['H'] + 60), text=fmt(A['D']))
    dim(S, sx(A['D'] / 2, 0), sx(A['D'] / 2, A['front_top']), sx(A['D'] / 2 + 45, A['front_top'] / 2), text=fmt(A['front_top']))
    dim(S, sx(250, 0), sx(250, A['seat_h']), sx(A['D'] / 2 + 100, A['seat_h'] / 2 - 60), text=fmt(A['seat_h']) + ' *')
    dim(S, sx(-A['D'] / 2, 0), sx(-A['D'] / 2, A['H']), sx(-A['D'] / 2 - 50, A['H'] / 2), text=fmt(A['H']))
    S.layer('THIN')
    S.line(sx(-A['D'] / 2 - 60, 0), sx(A['D'] / 2 + 55, 0))
    S.layer('VIS')
    label(S, (222, 160), 'قطاع A-A (من النص، الوش ناحية اليمين)', 3.5)
    # balloons
    S.balloon(sx(-200, 500), (150, 262), '1')
    S.balloon(sx(80, 60), (285, 150), '2')
    S.balloon(sx(-150, A['seat_h'] - 5), (165, 205), '3')
    S.balloon(sx(fin['skin_front'][len(fin['skin_front']) // 2][0], fin['skin_front'][len(fin['skin_front']) // 2][1]), (285, 200), '4')

    # ---------------- plan (front down)
    px = view(S, 88, 96, flip_y=True)
    roll_p, seat_p = V.A_plan()
    outline(S, roll_p, px)
    hole = Polygon(roll_p.interiors[0]) if roll_p.interiors else roll_p
    outline(S, seat_p.intersection(hole), px, 'THIN')
    S.layer('HID')
    S.circle(px(0, 0), SW['base_d_A'])
    S.layer('VIS')
    S.center_cross(px(0, 0), 40)
    cut_marks_vertical(S, px, 0, -A['D'] / 2 - 30, A['D'] / 2 + 30, 'A', arrow_dir=-1)
    label(S, (88, 40), 'مسقط من فوق (الوش لتحت)', 3.5)
    dim(S, px(-A['W'] / 2, -A['D'] / 2 + 140), px(-A['W'] / 2, A['D'] / 2 - 140), px(-A['W'] / 2 - 45, 0), text=fmt(A['D']))

    # ---------------- parts table + notes
    rows = [['1', 'الشاسيه الخشب: ضلوع + أرضية + طوق + حلقة', '1', 'BWL-100'],
            ['2', 'وحدة الدوران + القاعدة الحديد Ø620', '1', 'SW-100'],
            ['3', 'إسفنج القعدة والضهر والبرواز', '1', 'BWL-300'],
            ['4', 'وش جلد طبيعي + قماش أسود من تحت', '1', 'BWL-300'],
            ['5', 'رجل قابلة للظبط M8 بقاعدة نايلون Ø30', '6', 'شراء']]
    yb = table(S, 405, 284, ['البند', 'الاسم', 'العدد', 'الرسمة'], rows, [12, 80, 12, 24])
    notes(S, 405, yb - 8, 'ملحوظات', [
        'الكرسي ده بنفس روح الكرسي اللي في الصورة، مش نسخة طبق الأصل. المقاسات متقدرة من الصورة: اعمل عينة أولى بإسفنج رخيص وقماش واتأكد من القعدة قبل الجلد.',
        'الشاسيه خشب كونتر 18 مم مقصوص على الـ CNC (لوح واحد 2440x1220 للكرسي) ومتجمع تعشيق + غرا + مسامير. شوف BWL-100.',
        'الكرسي بيلف 360° على وحدة دوران حديد: بليتين UCF208 وعمود Ø40. شوف SW-100.',
        'مافيش ميكانيزم في الإيد: الإيد والضهر حتة واحدة (البرواز الملفوف)، وأي مفصلة هتقطع اللفة وتضعفها وتبوظ الشكل.',
        f"الوزن الحسابي حوالي {MASS['A_total']:.0f} كجم. القاعدة الحديد 10 مم هي اللي بتمنع القلبان لقدام: ماتخففهاش من غير حساب.",
        '* ارتفاع القعدة قبل ما الإسفنج ينضغط.',
        'اطبع الرسمة على المقاس الفعلي 100% مش على قد الورقة.',
    ], width=112)
    m = meta('BWL-001', 'الرسم العام', '1:10', '1', 'شوف الجدول', 'جلد طبيعي + قاعدة حديد مدهونة إلكتروستاتيك أسود مطفي',
             f"{MASS['A_total']:.0f} kg", product=PRODUCT)
    return finish(S, 'BWL-001', 'الرسم العام', m)



def _rib_plan(S, px, ang, layer_in='VIS'):
    """A rib in plan: radial strip 18 wide; visible inside the ring hole, hidden under the ring and the deck."""
    d = M.A_rib_data(ang)
    th = math.radians(ang)
    u = (math.sin(th), math.cos(th))
    n = (math.cos(th), -math.sin(th))
    h = C['t'] / 2
    def strip(r0, r1):
        return [(u[0] * r0 + n[0] * h, u[1] * r0 + n[1] * h), (u[0] * r1 + n[0] * h, u[1] * r1 + n[1] * h),
                (u[0] * r1 - n[0] * h, u[1] * r1 - n[1] * h), (u[0] * r0 - n[0] * h, u[1] * r0 - n[1] * h)]
    curve(S, strip(d['R_d'], d['s_in']), px, 'VIS', closed=True)
    curve(S, strip(d['s_in'], d['s_out']), px, 'HID', closed=True)
    curve(S, strip(min(d['R_in'], A['br_id'] / 2 + 5), d['R_d']), px, 'HID', closed=True)
    return d, u


# =================================================================== BWL-100 frame assembly
def frame():
    k = 5
    S = Sheet(k)
    px = view(S, 72, 222, m=0.5, flip_y=True)
    ring_plan = M._RING_PLAN_OUT.difference(M._RING_PLAN_IN)
    outline(S, ring_plan, px)
    deck = M.A_deck()
    outline(S, deck.intersection(M._RING_PLAN_IN), px, 'VIS')
    S.layer('HID')
    S.circle(px(0, 0), A['br_od'] * 0.5)
    S.circle(px(0, 0), A['br_id'] * 0.5)
    S.layer('VIS')
    for name, ang, q in M.A_rib_types():
        for sgn in ((1,) if q == 1 else (1, -1)):
            a = ang * sgn
            d, u = _rib_plan(S, px, a)
            rr = (d['R_d'] + d['s_in']) / 2
            if sgn == 1:
                lab = (u[0] * (d['s_out'] + 70), u[1] * (d['s_out'] + 70))
                label(S, (72 + lab[0] / 10, 222 - lab[1] / 10), name[-1], 2.6)
    S.center_cross(px(0, 0), 60)
    label(S, (72, 280), 'مسقط الشاسيه من فوق (1:10)، الوش لتحت', 3.2)
    label(S, (72, 168), 'الحروف = نوع الضلع (BWL-103)', 2.4)
    label(S, (72, 163), 'المتقطع = تحت الطوق أو تحت الأرضية', 2.4)

    # ---------------- section A-A
    sx = view(S, 282, 132)
    parts = V.A_section()
    for key, ang in (('deck', 45), ('ring_front', -45), ('ring_back', -45), ('br', 45)):
        section(S, parts[key], sx, angle=ang)
    outline(S, parts['rib_front'], sx)
    outline(S, parts['rib_back'], sx)
    S.layer('PHAN')
    t = SW
    S.rect(sx(-t['spider_d'] / 2, t['spider_z0']), sx(t['spider_d'] / 2, t['spider_z1']))
    S.rect(sx(-t['top_w'] / 2, t['top_plate_z0']), sx(t['top_w'] / 2, t['top_plate_z1']))
    S.rect(sx(-t['side_len'] / 2, t['base_top']), sx(t['side_len'] / 2, t['top_plate_z0']))
    S.rect(sx(-t['base_d_A'] / 2, t['glide_h']), sx(t['base_d_A'] / 2, t['base_top']))
    S.layer('CEN')
    S.line(sx(0, -10), sx(0, 660))
    S.layer('THIN')
    S.line(sx(-480, 0), sx(480, 0))
    S.layer('VIS')
    d0, d180 = M.A_rib_data(0), M.A_rib_data(180)
    # ring centre heights; the other levels go in the small table
    dim(S, sx(-A['b_c'], 0), sx(-A['b_c'], A['z_back_c']), sx(-A['D'] / 2 - 30, A['z_back_c'] / 2), text=fmt(A['z_back_c']))
    dim(S, sx(d0['s_out'], 0), sx(A['b_c'], A['z_front_c']), sx(A['D'] / 2 + 25, A['z_front_c'] / 2), text=fmt(A['z_front_c']))
    table(S, 168, 150, ['المنسوب من الأرض', 'من', 'لـ'],
          [['حلقة القاعدة BWL-104', fmt(A['br_z0']), fmt(A['br_z1'])],
           ['الأرضية BWL-101 (طبقتين)', fmt(DECK_Z0), fmt(DECK_Z1)],
           ['مجرى الضلع', fmt(SLOT_Z0), fmt(SLOT_Z1)],
           ['نص الطوق قدام / ورا', fmt(A['z_front_c']), fmt(A['z_back_c'])]], [62, 40, 40])
    dim(S, sx(-A['b_c'], A['z_back_c']), sx(A['b_c'], A['z_front_c']), sx(0, A['H'] - 20), text=fmt(2 * A['b_c']))
    dim(S, sx(-d180['R_d'], DECK_Z0), sx(d0['R_d'], DECK_Z0), sx(0, DECK_Z0 - 60), text=fmt(d0['R_d'] + d180['R_d']))
    dim(S, sx(0, DECK_Z0), sx(d0['R_d'], DECK_Z0), sx(d0['R_d'] / 2, DECK_Z0 - 28), text=fmt(d0['R_d']))
    S.note_leader(sx(-A['b_c'], A['z_back_c'] + 8), S.P(225, 278), 'BWL-102 الطوق مايل ' + fmt(A['alpha'], 1) + '°', side=1)
    S.note_leader(sx(-150, DECK_Z1), S.P(300, 200), 'BWL-101 أرضية 2x18', side=1)
    S.note_leader(sx(-270, A['br_z1']), S.P(215, 118), 'BWL-104 حلقة القاعدة', side=1)
    S.note_leader(sx(d0['s_out'] - 30, 300), S.P(398, 232), 'BWL-103A', side=-1)
    S.note_leader(sx(-d180['s_out'] + 40, 450), S.P(160, 232), 'BWL-103G', side=1)
    label(S, (282, 112), 'قطاع A-A (1:5): الشاسيه بس، وحدة الدوران متقطعة', 3.2)

    notes(S, 405, 104, 'ترتيب التجميع', [
        'قيس تخانة الكونتر الفعلية قبل القص. المجرى = التخانة + نص مللي. لو اللوح مش 18، عدّل الرقم في البرنامج وطلّع الملفات تاني.',
        'الأرضية طبقتين: غرا أبيض D3 + بنزين Ø8 في الخرمين عشان المجاري تيجي على بعض، واكبس بالزرجينات 24 ساعة (كبس عادي، مش المكبس الحراري).',
        'دق 6 صواميل شوكة M8 في الأرضية من فوق (الوش اللي عليه الإسفنج)، مش من تحت: كده لما الكرسي يميل الصامولة ماتتخلعش. واكتب حرف كل ضلع جنب مجراه من الرسمة BWL-101، والخرم الصغير Ø8 = قدام.',
        'ركّب الـ 12 ضلع في مجاري الأرضية (الضلع يدخل من بره لجوه): A قدام، G ورا، والباقي اتنين اتنين. غرا في المجرى.',
    ], width=170, h=2.2, step=4.0)
    notes(S, 168, 118, 'كمّل التجميع', [
        'حلقة القاعدة تحت الضلوع: غرا + مسمارين خشب 5x50 من تحت في كل ضلع (خرم دليل 3 مم الأول).',
        'الطوق فوق الضلوع (راس الضلع مقصوصة على ميل الطوق): غرا + مسمارين 5x60 من فوق + ركنة خشب 40x40 جنب كل ضلع.',
        'قيس: نص الطوق ورا أعلى من قدام بـ ' + fmt(A['z_back_c'] - A['z_front_c']) + ' مم. اقفل البرواز وسيبه ينشف قبل التنجيد.',
        'من بره: شرايح أبلكاش 4 مم عرض 60 ملفوفة أفقي كل 40 مم ومدبّسة في كل ضلع. من جوه: حزام مطاط 50 مم، 5 صفوف، مشدود 10%.',
        'اربط العنكبوت (SW-100) في صواميل الشوكة بـ 6 مسامير M8x40 من تحت + وردة + لوكتايت متوسط. المسمار لازم مايطلعش فوق الأرضية.',
        'الطوق بيقعد على حرف واحد من راس كل ضلع جانبي (الراس مقصوصة أوطى لحد 3.3 مم علشان ميل الطوق)، والفتحة الرفيعة من الناحية التانية بتتملي غرا + الركنة.',
    ], width=128, h=2.2, step=4.0)
    m = meta('BWL-100', 'الشاسيه الخشب (تجميعة)', '1:5', '1', 'كونتر 18 مم حور أو بتولا', 'خام: بدون دهان',
             f"{MASS['A_ply']:.1f} kg", product=PRODUCT)
    return finish(S, 'BWL-100', 'الشاسيه الخشب (تجميعة)', m)


# =================================================================== BWL-103 ribs
def ribs():
    k = 5
    S = Sheet(k)
    x = 30.0
    rows = []
    y0 = 150.0
    for name, ang, q in M.A_rib_types():
        g = M.A_rib(ang)
        d = M.A_rib_data(ang)
        s0 = A['br_id'] / 2 + 5.0          # inner bottom corner = datum
        z0 = A['br_z1']
        xf = view(S, x - (g.bounds[0] - s0) / k, y0, m=1.0)
        gl = affinity.translate(g, -s0, -z0)
        outline(S, gl, xf)
        w = g.bounds[2] - g.bounds[0]
        cx = x + (w / 2) / k
        label(S, (cx, y0 + (g.bounds[3] - z0) / k + 10), 'BWL-' + name, 3.0)
        label(S, (cx, y0 + (g.bounds[3] - z0) / k + 5), f'{ang:.0f}°  العدد {q}', 2.4)
        hi = d['z_top_out'] - z0
        dim(S, xf(d['s_out'] - s0, 0), xf(d['s_out'] - s0, hi), xf(d['s_out'] - s0 + 40, hi / 2), text=fmt(hi))
        dim(S, xf(0, 0), xf(A['br_od'] / 2 - s0, 0), xf((A['br_od'] / 2 - s0) / 2, -30), text=fmt(A['br_od'] / 2 - s0))
        S.layer('FILL')
        S.add(ex('donut', center=list(xf(0, 0)), inside=0, outside=round(1.2 * k, 3)))
        S.layer('VIS')
        rows.append([name[-1], f'{ang:.0f}°', str(q), fmt(d['z_top_in'] - z0), fmt(d['s_in'] - s0), fmt(d['z_top_out'] - z0), fmt(d['s_out'] - s0),
                     fmt(d['R_in'] - s0), fmt(d['R_m'] - d['R_in'])])
        x += w / k + 14
    label(S, (200, 140), 'الضلوع BWL-103 (شكلها الحقيقي). النقطة السودا = الركن اللي جوه تحت (نقطة الصفر للجدول)', 3.0)
    head = ['الضلع', 'الزاوية', 'العدد', 'الركن جوه فوق: ارتفاع', 'الركن جوه فوق: بُعد', 'الركن بره فوق: ارتفاع', 'الركن بره فوق: بُعد', 'بُعد بق المجرى', 'عمق المجرى']
    yb = table(S, 405, 128, head, rows, [12, 14, 11, 32, 30, 32, 30, 26, 22], h=2.2)
    notes(S, 405, yb - 6, 'ملحوظات', [
        'كل المقاسات بالمللي من النقطة السودا: "ارتفاع" لفوق من الحرف اللي تحت، و"بُعد" لبره ناحية الحرف اللي بره.',
        'المجرى: ارتفاعه ' + fmt(SLOT_Z1 - SLOT_Z0) + ' مم (طبقتين أرضية + نص مللي)، وحرفه اللي تحت على ارتفاع ' + fmt(SLOT_Z0 - A['br_z1']) + ' مم، وعمقه ' + fmt(A['deck_lap'] / 2) + ' مم، وفي آخره دوج بون للسكينة 6 مم. الرقم بالسالب في الجدول = لجوه.',
        'الحرف اللي فوق مايل على ميل الطوق: ماتعدلوش بالمنشار. الضلع الشمال زي اليمين بالظبط (اقلب الحتة).',
        'الملف: cnc/BWL/BWL_ply18_sheet-1-of-1.dxf. القص من بره الخط (CUT_OUTSIDE_THROUGH).',
    ], width=380, h=2.3, step=4.2)
    m = meta('BWL-103', 'الضلوع (7 أنواع، 12 حتة)', '1:5', '12', 'كونتر 18 مم', 'خام', product=PRODUCT)
    return finish(S, 'BWL-103', 'الضلوع', m)


# =================================================================== BWL-101 deck + rings
def deck_rings():
    k = 5
    S = Sheet(k)
    px = view(S, 105, 185, flip_y=True)
    deck = M.A_deck()
    outline(S, deck, px)
    S.center_cross(px(0, 0), 50)
    for name, ang, q in M.A_rib_types():
        pass
    d0, d180 = M.A_rib_data(0), M.A_rib_data(180)
    b = deck.bounds
    dim(S, px(b[0], 0), px(b[2], 0), px(0, b[3] + 45), text=fmt(b[2] - b[0]))
    dim(S, px(b[2], b[1]), px(b[2], b[3]), px(b[2] + 45, 0), text=fmt(b[3] - b[1]))
    dim(S, px(b[2] - 120, 0), px(b[2] - 120, b[3]), px(b[2] - 80, b[3] / 2), text=fmt(b[3]) + ' (قدام)')
    S.layer('CEN')
    S.circle(px(0, 0), SW['spider_pcd'])
    S.layer('VIS')
    for t_, (lx, ly) in M.A_deck_slot_labels():
        label(S, (105 + lx / k, 185 - ly / k), t_, 3.2)
    fmx, fmy = M.A_deck_front_mark()
    S.note_leader(px(fmx, fmy), S.P(185, 125), 'خرم Ø8 = قدام (ناحية الضلع A)', side=1)
    S.note_leader(px(*M.tnut_holes()[0]), S.P(170, 255), '6 خروم Ø10 على دايرة Ø250 لصامولة شوكة M8', side=-1)
    S.note_leader(px(*M.A_deck_pins()[1]), S.P(170, 245), '2 خرم Ø8 للبنز (توجيه الطبقتين)', side=-1)
    vent = M.A_deck_vents()[0]
    S.note_leader(px(*vent), S.P(40, 255), f'{len(M.A_deck_vents())} خرم تهوية Ø30', side=1)
    label(S, (105, 110), 'BWL-101 الأرضية: طبقتين متطابقين (1:5)، الوش لتحت', 3.2)

    rx = view(S, 262, 205, m=0.5, flip_y=True)
    ring = M.A_rim_ring()
    outline(S, ring, rx)
    rb = ring.bounds
    dim(S, rx(rb[0], 0), rx(rb[2], 0), rx(0, -rb[3] - 70), text=fmt(rb[2] - rb[0]))
    dim(S, rx(rb[2], rb[1]), rx(rb[2], rb[3]), rx(rb[2] + 70, 0), text=fmt(rb[3] - rb[1]))
    dim(S, rx(rb[0], 0), rx(rb[0] + 2 * A['ring_hw'], 0), rx(rb[0] + A['ring_hw'], -60), text=fmt(2 * A['ring_hw']))
    label(S, (262, 152), 'BWL-102 الطوق (1:10)، العدد 1', 3.0)
    label(S, (262, 147), 'شكله الحقيقي مفرود: بيتركب مايل ' + fmt(A['alpha'], 1) + '°', 2.4)

    bx = view(S, 365, 205, m=0.5)
    outline(S, M.A_bottom_ring(), bx)
    dim(S, bx(-A['br_od'] / 2, 0), bx(A['br_od'] / 2, 0), bx(0, A['br_od'] / 2 + 70), text='Ø' + fmt(A['br_od']))
    dim(S, bx(-A['br_id'] / 2, 0), bx(A['br_id'] / 2, 0), bx(0, -60), text='Ø' + fmt(A['br_id']))
    label(S, (365, 165), 'BWL-104 حلقة القاعدة (1:10)', 3.0)
    label(S, (365, 160), 'العدد 1، بتتقص جوه الطوق', 2.4)

    # slot detail 2:1 (m = k / 0.5 = 10)
    dx = view(S, 330, 125, m=k)            # 1:1
    dd = M.A_rib_data(0.0)
    det = M.A_deck().intersection(box(-22, dd['R_d'] - 42, 22, dd['R_d'] + 2))
    det = affinity.translate(det, 0, -dd['R_d'])
    outline(S, det, dx)
    dim(S, dx(-C['slot_w'] / 2, 0), dx(C['slot_w'] / 2, 0), dx(0, 9), text=fmt(C['slot_w']))
    dim(S, dx(C['slot_w'] / 2, 0), dx(C['slot_w'] / 2, -(dd['R_d'] - dd['R_m'])), dx(C['slot_w'] / 2 + 12, -(dd['R_d'] - dd['R_m']) / 2), text=fmt(dd['R_d'] - dd['R_m']))
    label(S, (330, 72), 'تفصيلة المجرى (1:1): دوج بون نص قطر ' + fmt(C['dog_r'], 2), 3.0)

    notes(S, 225, 96, 'ملحوظات', [
        'الطبقتين بيتقصوا من نفس الملف ويتلزقوا بالبنز: المجاري الـ 12 لازم تيجي على بعض بالظبط، والخرم Ø8 اللي قدام فوق بعض.',
        'الحرف جنب كل مجرى = الضلع اللي بيدخل فيه. اكتبه بالقلم على الأرضية أول ما تطلع من المكنة.',
        'خروم التهوية مهمة مع الجلد: من غيرها الإسفنج بينفخ ويرجع ببطء.',
        'الطوق والحلقة بيتقصوا مع بعض (الحلقة جوه فتحة الطوق) من نفس اللوح.',
        'القص من بره الخط للحتة، ومن جوه الخط للخروم والفتحات (حسب الطبقة في الملف).',
    ], width=190, h=2.3, step=4.2)
    m = meta('BWL-101', 'الأرضية والطوق والحلقة', '1:5', '2 + 1 + 1', 'كونتر 18 مم', 'خام', product=PRODUCT)
    return finish(S, 'BWL-101', 'الأرضية والطوق والحلقة', m)


# =================================================================== BWL-300 upholstery build-up
def offset_curve(pts, dist):
    out = []
    for i in range(len(pts) - 1):
        (x0, z0), (x1, z1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, z1 - z0)
        if L < 1e-9:
            continue
        nx, nz = (z1 - z0) / L, -(x1 - x0) / L
        out.append((x0 + nx * dist, z0 + nz * dist))
    return out


def upholstery():
    k = 5
    S = Sheet(k)
    sx = view(S, 238, 128)
    parts = V.A_section()
    for key, ang in (('deck', 45), ('ring_front', -45), ('ring_back', -45), ('br', 45)):
        section(S, parts[key], sx, angle=ang)
    outline(S, parts['rib_front'], sx, 'THIN')
    outline(S, parts['rib_back'], sx, 'THIN')
    fin = V.A_finished_section()
    outline(S, unary_union([fin['roll_front'], fin['roll_back']]), sx)
    # outer layers (front and back ribs)
    for ang, sgn in ((0.0, 1), (180.0, -1)):
        d, b0, b1, outer, inner = M.A_rib_curves(ang)
        for dist, lay in ((6, 'THIN'), (26, 'THIN'), (A['skin'], 'VIS')):
            pts = [(sgn * x, z) for x, z in offset_curve(outer, dist)]
            if sgn < 0:
                pts = [(x, z) for x, z in pts]
            g = LineString(pts).difference(fin['roll_front' if sgn > 0 else 'roll_back'])
            lines(S, g, sx, lay)
    # inside back layers
    d, b0, b1, outer, inner = M.A_rib_curves(180.0)
    for dist, lay in ((5, 'THIN'), (85, 'THIN'), (A['back_build'], 'VIS')):
        pts = [(-(x - dist), z) for x, z in inner if z >= DECK_Z1]
        g = LineString(pts).difference(fin['roll_back'])
        lines(S, g, sx, lay)
    # seat layers
    yb = -(M.A_rib_data(180)['R_in'] - A['back_build'])
    for z, lay in ((DECK_Z1 + 100, 'THIN'), (DECK_Z1 + 150, 'THIN'), (A['seat_h'], 'VIS')):
        g = LineString([(yb, z), (A['b_c'], z)]).difference(fin['roll_front'])
        lines(S, g, sx, lay)
    # roll core foam
    for c, zc in ((A['b_c'], A['z_front_c']), (-A['b_c'], A['z_back_c'])):
        S.layer('THIN')
        S.circle(sx(c, zc), 2 * (A['rr'] - 6))
    S.layer('VIS')
    S.layer('CEN')
    S.line(sx(0, 0), sx(0, 680))
    S.layer('VIS')
    label(S, (238, 112), 'قطاع A-A: طبقات التنجيد (1:5)', 3.5)

    t = lambda y, z: sx(y, z)
    S.note_leader(t(0, DECK_Z1 + 50), S.P(128, 196), 'إسفنج HR كثافة 40 تخانة 100', h=2.2, side=-1)
    S.note_leader(t(-60, DECK_Z1 + 125), S.P(128, 206), 'إسفنج طري كثافة 25 تخانة 50', h=2.2, side=-1)
    S.note_leader(t(-120, A['seat_h'] - 8), S.P(128, 216), 'دكرون 200 جم + الجلد', h=2.2, side=-1)
    S.note_leader(t(-A['b_c'], A['z_back_c'] + 60), S.P(128, 268), 'البرواز: إسفنج 25 ملفوف لحد Ø180', h=2.2, side=-1)
    pts_back = M.A_rib_curves(180.0)[4]
    mid = pts_back[len(pts_back) // 2]
    S.note_leader(t(-(mid[0] - 45), mid[1]), S.P(128, 240), 'جوه: حزام مطاط + إسفنج 30 تخانة 80', h=2.2, side=-1)
    S.note_leader(t(-mid[0] - 12, mid[1] - 40), S.P(128, 160), 'بره: أبلكاش 4 + إسفنج 25 تخانة 20', h=2.2, side=-1)
    po = M.A_rib_curves(0.0)[3]
    mo = po[len(po) // 3]
    S.note_leader(t(mo[0] + 15, mo[1]), S.P(345, 165), 'نفس الطبقات من بره', h=2.2, side=1)
    S.note_leader(t(A['br_od'] / 2 - 20, A['br_z0']), S.P(345, 140), 'الجلد يلف تحت الحلقة 30 مم', h=2.2, side=1)
    S.note_leader(t(A['b_c'], A['z_front_c'] + A['rr']), S.P(345, 262), 'جلد طبيعي من 1.2 لـ 1.4 مم', h=2.2, side=1)
    S.note_leader(t(A['b_c'] - 40, A['z_front_c'] - 10), S.P(345, 240), 'الطوق BWL-102 جوه البرواز', h=2.2, side=1)

    rows = [['قعدة تحت', 'إسفنج HR (عالي الارتداد)', '40', '100'],
            ['قعدة فوق', 'إسفنج طري', '25', '50'],
            ['ضهر جوه', 'إسفنج', '30', '80'],
            ['البرواز', 'إسفنج طري ملفوف طبقات', '25', 'لحد Ø180'],
            ['بره', 'إسفنج', '25', '20'],
            ['فوق الكل', 'دكرون/لباد ألياف', '200 جم/م²', '10']]
    table(S, 405, 98, ['المكان', 'الخامة', 'الكثافة كجم/م³', 'التخانة مم'], rows, [22, 50, 30, 24])
    notes(S, 225, 96, 'ملحوظات التنجيد', [
        'كل الإسفنج يتلزق ببخاخ غرا إسفنج (مش غرا أصفر سايل) ويتقص بمنشار الإسفنج من فورمة مأخوذة من العينة.',
        'البرواز (اللفة): لف الإسفنج طبقات حوالين الطوق وكبّر لحد قطر 180 بالظبط، وقسه بفورمة نص دايرة كل 15 سم.',
        'الجلد بيتعمل باترون من العينة الأولى (قماش رخيص)، والخياطة بمكنة جلد (دوبل ترانسبورت) وخيط بوليستر 40.',
        'قماش أسود (كامبريك) بيقفل من تحت ويتدبس على الحلقة BWL-104.',
    ], width=190, h=2.2, step=4.0)
    m = meta('BWL-300', 'طبقات التنجيد', '1:5', '1', 'إسفنج + دكرون + جلد طبيعي', 'جلد طبيعي', product=PRODUCT)
    return finish(S, 'BWL-300', 'طبقات التنجيد', m)


ALL = ['ga', 'frame', 'ribs', 'deck_rings', 'upholstery']

if __name__ == '__main__':
    names = sys.argv[1:] or ALL
    errs = []
    for n in names:
        errs += globals()[n]() or []
    sys.exit(1 if errs else 0)
