#!/usr/bin/env python3
"""PTL petal swivel armchair with folding wings: drawing set (Egyptian Arabic notes)."""
import math, os, sys
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely import affinity

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import B, C, SW, DECK_Z0, DECK_Z1, SLOT_Z0, SLOT_Z1
import views as V
from cad import Sheet, ex
from dwg import *

PRODUCT = 'PTL كرسي بتلات دوّار بجناحين بيتفتحوا (الكرسي الأصفر التاني)'
MASS = M.masses()
ST = M.stability()


def back_rail_plan(sgn):
    """Back rail footprint in plan (x, y): 36 thick, along the petal width, fanned."""
    L, t = B['back_rail_len'], 2 * C['t']
    g = box(-L / 2, -t / 2, L / 2, t / 2)
    g = affinity.rotate(g, sgn * B['back_fan'], origin=(0, 0))     # outer end forward: the petals turn in toward the sitter
    return affinity.translate(g, sgn * B['back_x'], V.B_BACK_Y - C['t'] / 2 - t / 2 + 13)


def side_rail_plan(sgn):
    g = box(B['rail_x_in'], B['rail_y0'], B['rail_x_out'], B['rail_y0'] + B['rail_len'])
    return affinity.scale(g, sgn, 1, origin=(0, 0))


# =================================================================== PTL-001 general arrangement
def ga():
    k = 10
    S = Sheet(k)
    blk_f, blk_s = V.B_block_front()
    wR, wL = V.B_wing_slab(0, 1), V.B_wing_slab(0, -1)
    bR, bL = V.B_back_petal_front(1), V.B_back_petal_front(-1)
    occ = unary_union([wR, wL, blk_f])
    # ---------------- front view
    fx = view(S, 88, 170)
    outline(S, blk_f, fx)
    outline(S, wR, fx)
    outline(S, wL, fx)
    outline(S, bR.difference(occ), fx)
    outline(S, bL.difference(unary_union([occ, bR])), fx)
    outline(S, V.B_wing_slab(B['wing_open_max'], 1), fx, 'PHAN')
    R = SW['base_d_B'] / 2
    outline(S, box(-R, SW['glide_h'], R, SW['base_top']), fx)
    for sgn in (-1, 1):
        outline(S, box(sgn * 250 - 15, 0, sgn * 250 + 15, SW['glide_h']), fx, 'THIN')
    S.layer('CEN')
    S.line(fx(0, -15), fx(0, 960))
    S.layer('THIN')
    S.line(fx(-560, 0), fx(820, 0))
    S.layer('VIS')
    H = max(bR.bounds[3], wR.bounds[3])
    Wt = wR.bounds[2]
    dim(S, fx(-B['A'], 200), fx(B['A'], 200), fx(0, -60), text=fmt(2 * B['A']))
    dim(S, fx(-Wt, 600), fx(Wt, 600), fx(0, H + 50), text=fmt(2 * Wt))
    dim(S, fx(-B['A'], 0), fx(-B['A'] + 20, H), fx(-B['A'] - 60, H / 2), text=fmt(H))
    label(S, (148, 256), fmt(B['wing_open_max']) + '° أقصى فتحة', 2.4)
    dim(S, fx(B['A'], 0), fx(B['A'], B['seat_h']), fx(B['A'] + 70, 220), text=fmt(B['seat_h']) + ' *')
    label(S, (88, 152), 'منظر أمامي (الجناح اليمين مفتوح بالخط المتقطع)', 3.2)

    # ---------------- side view (from the right, front to the right)
    sx = view(S, 222, 170)
    wing_s = V.B_wing_side()
    back_s = V.B_back_petal_side()
    outline(S, blk_s, sx)
    outline(S, wing_s, sx)
    outline(S, back_s.difference(unary_union([wing_s, blk_s])), sx)
    outline(S, box(-R, SW['glide_h'], R, SW['base_top']), sx)
    S.layer('CEN')
    S.line(sx(0, -15), sx(0, 960))
    S.layer('THIN')
    S.line(sx(-620, 0), sx(500, 0))
    S.layer('VIS')
    y_back = back_s.bounds[0]
    dim(S, sx(y_back, 300), sx(B['B'], 300), sx((y_back + B['B']) / 2, -110), text=fmt(B['B'] - y_back))
    dim(S, sx(-B['B'], 100), sx(B['B'], 100), sx(0, -55), text=fmt(2 * B['B']))
    label(S, (222, 152), 'منظر جانبي (من اليمين)', 3.2)
    # balloons
    S.balloon(sx(200, 250), (275, 150), '1')
    S.balloon(sx(-100, 700), (275, 238), '2')
    S.balloon(sx(y_back + 80, 850), (175, 280), '3')
    S.balloon(sx(0, 17), (190, 145), '4')
    S.balloon(fx(B['rail_x_out'] + 5, B['rail_z1']), (148, 210), '6')

    # ---------------- plan (front down)
    px = view(S, 88, 78, flip_y=True)
    blk, wings, backs = V.B_plan()
    top = unary_union(wings + backs)
    outline(S, blk.difference(top), px)
    for w in wings:
        outline(S, w, px)
    outline(S, backs[1], px)
    outline(S, backs[0].difference(backs[1]), px)
    S.layer('HID')
    S.circle(px(0, 0), SW['base_d_B'])
    S.layer('VIS')
    S.center_cross(px(0, 0), 40)
    label(S, (88, 22), 'مسقط من فوق (الوش لتحت)', 3.2)

    rows = [['1', 'شاسيه القعدة الخشب (البلوك)', '1', 'PTL-100'],
            ['2', 'الجناح: قلب كونتر + إسفنج + جلد', '2', 'PTL-107'],
            ['3', 'بتلة الضهر: قلب كونتر + إسفنج + جلد', '2', 'PTL-107'],
            ['4', 'وحدة الدوران + قاعدة Ø640 (مستخبية)', '1', 'SW-100'],
            ['5', 'إسفنج وجلد البلوك والمخدة', '1', 'PTL-300'],
            ['6', 'مفصلة مسند راس تكتكة، مداها 45°', '4', 'شراء'],
            ['7', 'مخدة سايبة 500x350', '1', 'PTL-300']]
    yb = table(S, 405, 284, ['البند', 'الاسم', 'العدد', 'الرسمة'], rows, [12, 76, 12, 24])
    notes(S, 405, yb - 8, 'ملحوظات', [
        'الكرسي بنفس روح اللي في الصورة، والمقاسات متقدرة من الصورة: اعمل عينة أولى قبل الجلد.',
        'الجناحين بيتفتحوا لبره على مفصلتين مسند راس (تكتكة) لكل جناح: 0° و15° و30° و45°. الوقفة عند 45° جوه المفصلة نفسها. شوف PTL-107.',
        'بتلات الضهر ثابتة على زاوية ' + fmt(B['back_recline']) + '° بكانات حديد: الضهر بيشيل وزن الضهر كله، والمفصلة هنا هتبقى نقطة ضعف.',
        'الكرسي بيلف 360° على نفس وحدة الدوران بتاعة الكرسي الطاسة (SW-100) بقاعدة Ø640.',
        f"تحذير: لو حد قعد على طرف الجناح وهو مفتوح 45°، الكرسي ممكن يتقلب عند حوالي {ST['B_wing_tip_N'] / 9.81:.0f} كجم. لازم ملصق: الجناح للإيد مش للقعدة.",
        '* ارتفاع القعدة قبل ما الإسفنج ينضغط. اطبع على المقاس الفعلي 100%.',
    ], width=112)
    m = meta('PTL-001', 'الرسم العام', '1:10', '1', 'شوف الجدول', 'جلد طبيعي + قاعدة حديد إلكتروستاتيك أسود',
             f"{MASS['B_total']:.0f} kg", product=PRODUCT)
    return finish(S, 'PTL-001', 'الرسم العام', m)


# =================================================================== PTL-100 frame assembly
def frame():
    k = 5
    S = Sheet(k)
    px = view(S, 72, 222, m=0.5, flip_y=True)
    deck = M.B_deck()
    ring = M.B_top_ring()
    hole = Polygon(ring.interiors[0])
    outline(S, ring, px)
    outline(S, deck.intersection(hole), px)
    for ang in M.B_fin_angles():
        d = M.B_fin_data(ang)
        th = math.radians(ang)
        u = (math.sin(th), math.cos(th))
        n = (math.cos(th), -math.sin(th))
        h = C['t'] / 2
        pts = [(u[0] * d['s_i'] + n[0] * h, u[1] * d['s_i'] + n[1] * h), (u[0] * d['s_o'] + n[0] * h, u[1] * d['s_o'] + n[1] * h),
               (u[0] * d['s_o'] - n[0] * h, u[1] * d['s_o'] - n[1] * h), (u[0] * d['s_i'] - n[0] * h, u[1] * d['s_i'] - n[1] * h)]
        curve(S, pts, px, 'HID', closed=True)
    for sgn in (-1, 1):
        outline(S, side_rail_plan(sgn), px)
        outline(S, back_rail_plan(sgn), px)
    S.center_cross(px(0, 0), 60)
    label(S, (72, 280), 'مسقط الشاسيه من فوق (1:10)، الوش لتحت', 3.2)
    label(S, (72, 168), 'المتقطع = الزعانف PTL-103 تحت الحلقة', 2.4)
    S.note_leader(px(B['rail_x_out'] - 18, B['rail_y0'] + 150), S.P(150, 262), 'PTL-105 قضيب المفصلة', h=2.2, side=1)
    S.note_leader(px(B['back_x'], V.B_BACK_Y), S.P(150, 252), 'PTL-106 قضيب الضهر', h=2.2, side=1)

    # ---------------- section A-A (1:5), front to the right
    sx = view(S, 290, 150)
    P = V.B_section()
    for key, ang in (('deck', 45), ('top_ring', -45), ('bottom_ring', 45)):
        section(S, P[key], sx, angle=ang)
    outline(S, P['fin_front'], sx)
    outline(S, P['fin_back'], sx)
    # beyond the cut (left half): side rail with its 45° bevel, back rail
    rail = box(B['rail_y0'], B['rail_z0'], B['rail_y0'] + B['rail_len'], B['rail_z1'])
    outline(S, rail, sx)
    br = back_rail_plan(-1)
    outline(S, box(br.bounds[1], B['rail_z0'], br.bounds[3], B['rail_z0'] + B['back_rail_h']), sx)
    S.layer('PHAN')
    t = SW
    S.rect(sx(-t['spider_d'] / 2, t['spider_z0']), sx(t['spider_d'] / 2, t['spider_z1']))
    S.rect(sx(-t['top_w'] / 2, t['top_plate_z0']), sx(t['top_w'] / 2, t['top_plate_z1']))
    S.rect(sx(-t['side_len'] / 2, t['base_top']), sx(t['side_len'] / 2, t['top_plate_z0']))
    S.rect(sx(-t['base_d_B'] / 2, t['glide_h']), sx(t['base_d_B'] / 2, t['base_top']))
    S.layer('CEN')
    S.line(sx(0, -10), sx(0, 460))
    S.layer('THIN')
    S.line(sx(-430, 0), sx(430, 0))
    S.layer('VIS')
    d0 = M.B_fin_data(0)
    dim(S, sx(-d0['s_o'], B['br_z0']), sx(d0['s_o'], B['br_z0']), sx(0, 40), text=fmt(2 * B['B_f']))
    dim(S, sx(B['rail_y0'], B['rail_z1']), sx(B['rail_y0'] + B['rail_len'], B['rail_z1']), sx(B['rail_y0'] + B['rail_len'] / 2, B['rail_z1'] + 25), text=fmt(B['rail_len']))
    dim(S, sx(d0['s_o'], 0), sx(d0['s_o'], B['tr_z1']), sx(d0['s_o'] + 30, B['tr_z1'] / 2), text=fmt(B['tr_z1']))
    dim(S, sx(B['rail_y0'] + B['rail_len'], 0), sx(B['rail_y0'] + B['rail_len'], B['rail_z1']), sx(B['rail_y0'] + B['rail_len'] + 30, B['rail_z1'] / 2 + 80), text=fmt(B['rail_z1']))
    label(S, (290, 128), 'قطاع A-A (1:5): ورا القطع باين قضيب المفصلة وقضيب الضهر الشمال', 3.0)

    table(S, 168, 150, ['المنسوب من الأرض', 'من', 'لـ'],
          [['حلقة القاعدة PTL-104', fmt(B['br_z0']), fmt(B['br_z1'])],
           ['الأرضية PTL-101 (طبقتين)', fmt(DECK_Z0), fmt(DECK_Z1)],
           ['الحلقة اللي فوق PTL-102 (طبقتين)', fmt(B['tr_z0']), fmt(B['tr_z1'])],
           ['قضيب المفصلة (محور الجناح فوق)', fmt(B['rail_z0']), fmt(B['rail_z1'])],
           ['قضيب الضهر', fmt(B['rail_z0']), fmt(B['rail_z0'] + B['back_rail_h'])]], [62, 40, 40])
    notes(S, 168, 112, 'ترتيب التجميع', [
        'الأرضية طبقتين والحلقة اللي فوق طبقتين: غرا D3 + بنز + كبس بالزرجينات 24 ساعة. قضبان المفصلة والضهر كمان طبقتين ملزوقين.',
        'دق 6 صواميل شوكة M8 في الأرضية من فوق (الوش اللي عليه الإسفنج)، مش من تحت: كده لما الكرسي يميل الصامولة ماتتخلعش. ركّب الـ 12 زعنفة في مجاري الأرضية (كلهم زي بعض).',
        'حلقة القاعدة تحت الزعانف والحلقة اللي فوق فوقهم: غرا + مسمارين خشب 5x50 في كل زعنفة.',
        'لف كونتر مرن 5 مم حوالين الجنب (من حلقة القاعدة لحد الحلقة اللي فوق) ودبّسه في كل زعنفة.',
        'مهم: ركّب القضبان على الحلقة اللي فوق وهي لسه لوحدها على الترابيزة (غرا + 4 مسامير 5x60 من تحت + زاويتين حديد)، وبعدين ركّب الحلقة بالقضبان على الزعانف بمسامير من فوق بعيد عن القضبان. لو اتعكس الترتيب مش هتعرف توصل للمسامير. الوش اللي بره لقضيب المفصلة لازم يبقى قايم ومستوي: عليه المفصلة.',
        'قضبان الضهر على الحلقة بنفس الطريقة، مايلة ' + fmt(B['back_fan']) + '° زي المسقط.',
        'حزام مطاط 70 مم متشبّك (6 طول و5 عرض)، مشدود 8%: الطولي على الحلقة قدام وعلى قضبان الضهر من قدام، والعرضي على الوش الجواني لقضبان المفصلة.',
    ], width=140, h=2.2, step=4.0)
    m = meta('PTL-100', 'شاسيه القعدة (تجميعة)', '1:5', '1', 'كونتر 18 مم + كونتر مرن 5 مم', 'خام', f"{MASS['B_ply']:.1f} kg", product=PRODUCT)
    return finish(S, 'PTL-100', 'شاسيه القعدة (تجميعة)', m)


# =================================================================== PTL-101 frame parts
def parts():
    k = 5
    S = Sheet(k)
    for g, ox, title, sub in ((M.B_deck(), 70, 'PTL-101 الأرضية (1:10)', 'العدد 2 (طبقتين)'),
                              (M.B_top_ring(), 175, 'PTL-102 الحلقة اللي فوق (1:10)', 'العدد 2 (طبقتين)'),
                              (M.B_bottom_ring(), 280, 'PTL-104 حلقة القاعدة (1:10)', 'العدد 1')):
        xf = view(S, ox, 230, m=0.5, flip_y=True)
        outline(S, g, xf)
        S.center_cross(xf(0, 0), 60)
        b = g.bounds
        dim(S, xf(b[0], 0), xf(b[2], 0), xf(0, -b[3] - 60), text=fmt(b[2] - b[0]))
        dim(S, xf(b[2], b[1]), xf(b[2], b[3]), xf(b[2] + 60, 0), text=fmt(b[3] - b[1]))
        label(S, (ox, 182), title, 2.8)
        label(S, (ox, 177), sub, 2.4)
    xf = view(S, 175, 230, m=0.5, flip_y=True)
    dim(S, xf(-B['A_f'], 0), xf(-B['A_f'] + B['tr_band'], 0), xf(-B['A_f'] + 45, 70), text=fmt(B['tr_band']))
    # fin (one type, 12 off) 1:5
    d = M.B_fin_data(0.0)
    fin = affinity.translate(M.B_fin(0.0), -d['s_i'], -B['br_z1'])
    xf = view(S, 40, 125)
    outline(S, fin, xf)
    fb = fin.bounds
    dim(S, xf(0, fb[3]), xf(fb[2], fb[3]), xf(fb[2] / 2, fb[3] + 20), text=fmt(fb[2]))
    dim(S, xf(fb[2], 0), xf(fb[2], fb[3]), xf(fb[2] + 25, fb[3] / 2), text=fmt(fb[3]))
    dim(S, xf(0, SLOT_Z0 - B['br_z1']), xf(0, 0), xf(-25, (SLOT_Z0 - B['br_z1']) / 2), text=fmt(SLOT_Z0 - B['br_z1']))
    dim(S, xf(0, SLOT_Z1 - B['br_z1']), xf(0, SLOT_Z0 - B['br_z1']), xf(-50, (SLOT_Z0 + SLOT_Z1) / 2 - B['br_z1']), text=fmt(SLOT_Z1 - SLOT_Z0))
    dim(S, xf(0, SLOT_Z1 - B['br_z1']), xf(B['fin_w'] / 2, SLOT_Z1 - B['br_z1']), xf(B['fin_w'] / 4, SLOT_Z1 - B['br_z1'] + 30), text=fmt(B['fin_w'] / 2))
    label(S, (58, 104), 'PTL-103 الزعنفة (1:5)، العدد 12', 2.8)
    label(S, (58, 99), 'كلهم زي بعض', 2.4)
    # rails 1:5
    xf = view(S, 110, 130)
    outline(S, M.B_side_rail(), xf)
    dim(S, xf(0, B['rail_h']), xf(B['rail_len'], B['rail_h']), xf(B['rail_len'] / 2, B['rail_h'] + 20), text=fmt(B['rail_len']))
    dim(S, xf(B['rail_len'], 0), xf(B['rail_len'], B['rail_h']), xf(B['rail_len'] + 22, B['rail_h'] / 2), text=fmt(B['rail_h']))
    label(S, (140, 120), 'PTL-105 قضيب المفصلة: العدد 4 (طبقتين لكل جنب)', 2.6)
    label(S, (140, 115), 'الحرف اللي فوق من بره = محور الجناح', 2.4)
    xf = view(S, 110, 80)
    outline(S, M.B_back_rail(), xf)
    dim(S, xf(0, B['back_rail_h']), xf(B['back_rail_len'], B['back_rail_h']), xf(B['back_rail_len'] / 2, B['back_rail_h'] + 20), text=fmt(B['back_rail_len']))
    dim(S, xf(B['back_rail_len'], 0), xf(B['back_rail_len'], B['back_rail_h']), xf(B['back_rail_len'] + 22, B['back_rail_h'] / 2), text=fmt(B['back_rail_h']))
    label(S, (138, 70), 'PTL-106 قضيب الضهر: العدد 4 (طبقتين لكل بتلة)', 2.6)
    notes(S, 405, 160, 'ملحوظات', [
        'كل الحتت دي في ملفات cnc/PTL (3 ألواح كونتر 18 مم 2440x1220). اللوح التالت فيه حتت قليلة: لو بتعمل أكتر من كرسي حط حتت الكرسي التاني جنبها.',
        'مجاري الأرضية والزعانف: التخانة + نص مللي، وفي آخرها دوج بون للسكينة 6 مم.',
        'الأرضية: 6 خروم Ø10 لصواميل الشوكة M8 على دايرة Ø250 (مكان العنكبوت) + 2 خرم Ø8 للبنز + 6 فتحات تخفيف.',
        'الكونتر المرن 5 مم للجنب: لوح 2440x1220 العِرق بالعرض، يتقص شرايح عرض 240 ويتلف.',
        'البواقي تتقص منها الركنات (40x40) ودعامات الدبّاسة.',
    ], width=170, h=2.2, step=4.0)
    m = meta('PTL-101', 'حتت الشاسيه', '1:5', 'حسب الجدول', 'كونتر 18 مم', 'خام', product=PRODUCT)
    return finish(S, 'PTL-101', 'حتت الشاسيه', m)


# =================================================================== PTL-107 petals + wing mechanism
def petals():
    k = 5
    S = Sheet(k)
    # wing core (hinge line = y 0)
    xf = view(S, 62, 185)
    outline(S, M.B_wing_core(), xf)
    S.layer('CEN')
    S.line(xf(-B['wing_w'] / 2 - 20, 0), xf(B['wing_w'] / 2 + 20, 0))
    for sgn in (-1, 1):
        S.line(xf(sgn * B['hinge_dy'], -20), xf(sgn * B['hinge_dy'], 200))
    S.layer('VIS')
    dim(S, xf(-B['wing_w'] / 2, B['wing_h']), xf(B['wing_w'] / 2, B['wing_h']), xf(0, B['wing_h'] + 20), text=fmt(B['wing_w']))
    dim(S, xf(B['wing_w'] / 2, 0), xf(B['wing_w'] / 2, B['wing_h']), xf(B['wing_w'] / 2 + 25, B['wing_h'] / 2), text=fmt(B['wing_h']))
    dim(S, xf(-B['hinge_dy'], 120), xf(B['hinge_dy'], 120), xf(0, 140), text=fmt(2 * B['hinge_dy']))
    label(S, (62, 280), 'PTL-107 قلب الجناح (1:5)، العدد 2، الأركان R' + fmt(B['wing_r']), 2.8)
    label(S, (62, 177), 'الخط الأفقي = محور المفصلة', 2.2)
    label(S, (62, 172), 'الخطين الرأسيين = مكان المفصلتين', 2.2)
    # back core
    xf = view(S, 150, 175)
    outline(S, M.B_back_core(), xf)
    for sgn in (-1, 1):
        for zz in (40.0, 110.0, 180.0):
            S.circle(xf(sgn * 90, zz), 10)
    dim(S, xf(-B['back_w'] / 2, B['back_h']), xf(B['back_w'] / 2, B['back_h']), xf(0, B['back_h'] + 20), text=fmt(B['back_w']))
    dim(S, xf(B['back_w'] / 2, 0), xf(B['back_w'] / 2, B['back_h']), xf(B['back_w'] / 2 + 25, B['back_h'] / 2), text=fmt(B['back_h']))
    dim(S, xf(-90, 20), xf(90, 20), xf(0, 0), text='180')
    label(S, (150, 282), 'PTL-108 قلب بتلة الضهر (1:5)، العدد 2', 2.8)
    label(S, (150, 166), '6 خروم Ø10 لصواميل شوكة M8 (للكانات)', 2.2)
    # mechanism detail 1:2 (m = 2.5): front section through the wing joint, right side
    m2 = 2.5
    dx = view(S, 292, 160, m=m2)
    rail = box(-B['rail_t'], -B['rail_h'], 0, 0)
    section(S, rail, dx, angle=45)
    ring = box(-B['rail_t'] - 54, -B['rail_h'] - 2 * C['t'], 0, -B['rail_h'])
    section(S, ring, dx, angle=-45)
    core = box(-C['t'], 0, 0, 130)          # on the rail's outer half, outer faces flush
    outline(S, core, dx)
    S.layer('PHAN')
    for ang in (15, 30, B['wing_open_max']):
        S.pline([dx(*p) for p in list(affinity.rotate(core, -ang, origin=(0, 0)).exterior.coords)[:-1]], closed=True)
    S.layer('VIS')
    outline(S, box(0, -80, 3.5, 0), dx, 'THIN')        # hinge leaf on the rail's outer face
    outline(S, box(0, 0, 3.5, 80), dx, 'THIN')         # hinge leaf on the core's outer face
    S.layer('FILL')
    S.add(ex('donut', center=list(dx(0, 0)), inside=0, outside=round(1.6 * k, 3)))
    S.layer('VIS')
    for ang in (0, 15, 30, 45):
        a = math.radians(ang)
        label(S, (292 + 140 * math.sin(a) / k * m2 / 1.0 * 0 + (140 * math.sin(a)) * m2 / k + 3, 160 + (140 * math.cos(a)) * m2 / k + 3), f'{ang}°', 2.2)
    label(S, (282, 74), 'تفصيلة مفصلة الجناح اليمين (1:2)، قطاع من قدام', 2.8)
    S.note_leader(dx(2, -50), S.P(240, 140), 'المفصلة على الوش اللي بره للاتنين', h=2.0, side=-1)
    S.note_leader(dx(-B['rail_t'] / 2, -60), S.P(240, 120), 'PTL-105 القضيب (طبقتين 36)', h=2.0, side=-1)
    S.note_leader(dx(-B['rail_t'] - 20, -B['rail_h'] - 18), S.P(240, 102), 'PTL-102 الحلقة اللي فوق', h=2.0, side=-1)
    S.note_leader(dx(-C['t'] / 2, 110), S.P(345, 236), 'القلب 18 فوق النص اللي بره من القضيب', h=2.0, side=1)
    S.note_leader(dx(-C['t'], 2), S.P(345, 222), 'لجوه مايلفش: بيسند على القضيب', h=2.0, side=1)
    # back bracket (flat bar bent)
    bx = view(S, 384, 200)
    L1, L2 = 110.0, 220.0
    a = math.radians(B['back_recline'])
    curve(S, [(0, 0), (0, L1), (-L2 * math.sin(a), L1 + L2 * math.cos(a))], bx)
    curve(S, [(8, 0), (8, L1), (8 - L2 * math.sin(a), L1 + L2 * math.cos(a))], bx)
    S.layer('TXT')
    S.text(S.P(405, 192), 'PTL-110 كانة الضهر، العدد 4', 2.4, 'BR')
    S.text(S.P(405, 187), 'بسطة 40x8 طول 330 متنية ' + fmt(B['back_recline']) + '°', 2.2, 'BR')
    S.text(S.P(405, 182), 'تحت: 2 مسمار M8 في القضيب', 2.2, 'BR')
    S.text(S.P(405, 177), 'فوق: 3 مسامير M8 في القلب', 2.2, 'BR')
    S.layer('VIS')
    notes(S, 225, 92, 'الميكانيزم: إزاي بيشتغل', [
        'المفصلة: مفصلة مسند راس تكتكة (headrest ratchet) 5 أوضاع، مداها الكلي 45° والوقفة جوه المفصلة نفسها. حديد 3.5 مم على الأقل، وحمل 45 كجم للحتة.',
        'بتتركب بحيث تمسك الجناح ضد الوقوع لبره وتسيبه يطلع لجوه بالتكة: 45° ثم 30° ثم 15° ثم 0° (قايم).',
        'علشان تفتحه: زقه لجوه لآخره (تكة الفك)، هينزل لوحده لحد 45°، وبعدين ارفعه للوضع اللي عايزه.',
        'لو المفصلة اللي لقيتها مداها 60°: ينفع، بس الكرسي يتقلب من وزن أقل على طرف الجناح (شوف الدليل). ماتستعملش مفصلة كنبة سرير مداها 90°.',
        'الخروم: اعمل مسطرة خرم من المفصلة نفسها وخرم على التركيب، مسامير M6 وصواميل شوكة M6. جرّب حتة واحدة قبل ما تشتري الكمية.',
    ], width=200, h=2.2, step=4.0)
    m = meta('PTL-107', 'البتلات وميكانيزم الجناح', '1:5', 'حسب الرسمة', 'كونتر 18 مم + بسطة حديد 40x8', 'خام / إلكتروستاتيك أسود للحديد', product=PRODUCT)
    return finish(S, 'PTL-107', 'البتلات وميكانيزم الجناح', m)


# =================================================================== PTL-300 upholstery build-up
def upholstery():
    k = 5
    S = Sheet(k)
    sx = view(S, 152, 96)
    P = V.B_section()
    for key, ang in (('deck', 45), ('top_ring', -45), ('bottom_ring', 45)):
        section(S, P[key], sx, angle=ang)
    outline(S, P['fin_front'], sx, 'THIN')
    outline(S, P['fin_back'], sx, 'THIN')
    blk_f, blk_s = V.B_block_front()
    outline(S, blk_s, sx)
    so = M.B_fin_data(0)['s_o']
    sb = M.B_fin_data(180)['s_o']
    for y in (so + 5, -sb - 5):
        S.layer('THIN')
        S.line(sx(y, B['br_z0']), sx(y, B['tr_z1']))
    for y in (so + 25, -sb - 25):
        S.line(sx(y, B['br_z0'] + 10), sx(y, B['tr_z1'] + 10))
    S.line(sx(-sb, B['tr_z1'] + 80), sx(so, B['tr_z1'] + 80))
    S.layer('PHAN')
    S.line(sx(-sb, B['tr_z1'] + 1), sx(so, B['tr_z1'] + 1))
    S.layer('VIS')
    back_s = V.B_back_petal_side()
    outline(S, back_s, sx)
    core = affinity.translate(affinity.rotate(box(-C['t'] / 2, 0, C['t'] / 2, B['back_h']), B['back_recline'], origin=(0, 0)),
                              V.B_BACK_Y - C['t'] / 2, B['rail_z0'] + B['back_rail_h'])
    section(S, core, sx, angle=45)
    S.layer('CEN')
    S.line(sx(0, 0), sx(0, 450))
    S.layer('VIS')
    label(S, (152, 84), 'قطاع A-A: طبقات التنجيد (1:5)', 3.2)
    S.note_leader(sx(100, B['tr_z1'] + 40), S.P(270, 200), 'إسفنج HR كثافة 40 تخانة 80', h=2.2, side=1)
    S.note_leader(sx(200, B['tr_z1'] + 90), S.P(270, 210), 'إسفنج طري 25 تخانة 20 + دكرون', h=2.2, side=1)
    S.note_leader(sx(-100, B['tr_z1']), S.P(270, 190), 'حزام مطاط 70 مم متشبّك', h=2.2, side=1)
    S.note_leader(sx(so + 15, 200), S.P(270, 170), 'كونتر مرن 5 + إسفنج 25 تخانة 20', h=2.2, side=1)
    S.note_leader(sx(so - 10, B['br_z0']), S.P(270, 120), 'الجلد يلف تحت الحلقة ويتدبس + قماش أسود', h=2.2, side=1)
    S.note_leader(sx(V.B_BACK_Y - 60, 650), S.P(270, 250), 'البتلة: قلب 18 + إسفنج 30 تخانة 60 من الناحيتين', h=2.2, side=1)
    S.note_leader(sx(V.B_BACK_Y - 20, 860), S.P(270, 265), 'الحروف: إسفنج 25 مدوّر + دكرون 200 جم', h=2.2, side=1)
    rows = [['القعدة تحت', 'إسفنج HR', '40', '80'],
            ['القعدة فوق', 'إسفنج طري', '25', '20'],
            ['الجنب', 'إسفنج', '25', '20'],
            ['البتلات والجناحين', 'إسفنج', '30', '60 من كل ناحية'],
            ['فوق الكل', 'دكرون/لباد ألياف', '200 جم/م²', '10']]
    table(S, 405, 98, ['المكان', 'الخامة', 'الكثافة كجم/م³', 'التخانة مم'], rows, [28, 40, 30, 30])
    notes(S, 225, 74, 'ملحوظات التنجيد', [
        'الجناح والبتلة كل واحد بيتنجد لوحده كمخدة مقفولة على القلب، وتحت الجناح لسان جلد بيغطي المفصلة ويتدبس في البلوك.',
        'المفصلة بتطلع من فتحة في جلد الجناح من تحت: اعمل الفتحة بعد تجربة الحركة من 0° لحد 45° على العينة.',
        'إسفنج الجناح من تحت ناحية بره بيتشطف 60 مم على 45°: من غيرها الجناح بيدوس على البلوك وهو بيتفتح.',
        'المخدة السايبة 500x350: حشو ألياف سيليكون مقفولة بسوستة.',
        'الجلد: طبيعي من 1.2 لـ 1.4 مم، خياطة بمكنة جلد وخيط بوليستر 40.',
    ], width=190, h=2.2, step=4.0)
    m = meta('PTL-300', 'طبقات التنجيد', '1:5', '1', 'إسفنج + دكرون + جلد طبيعي', 'جلد طبيعي', product=PRODUCT)
    return finish(S, 'PTL-300', 'طبقات التنجيد', m)


ALL = ['ga', 'frame', 'parts', 'petals', 'upholstery']

if __name__ == '__main__':
    errs = []
    for n in (sys.argv[1:] or ALL):
        errs += globals()[n]() or []
    sys.exit(1 if errs else 0)
