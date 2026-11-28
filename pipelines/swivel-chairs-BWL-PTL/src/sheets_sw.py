#!/usr/bin/env python3
"""SW swivel unit + steel base (shared by both chairs): drawings in Egyptian Arabic."""
import math, os, sys
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import SW, C
from cad import Sheet, ex
from dwg import *
import cnc

PRODUCT = 'SW وحدة الدوران والقاعدة الحديد (للكرسيين)'
T = SW


def ucf(S, xf, z0, up=True):
    """UCF208 drawn unsectioned (bought part): flange + boss + inner ring."""
    s = 1 if up else -1
    L = T['ucf_L'] / 2
    f1 = z0 + s * 15
    b1 = z0 + s * T['ucf_A']
    outline(S, box(-L, min(z0, f1), L, max(z0, f1)), xf)
    outline(S, box(-46, min(f1, b1), 46, max(f1, b1)), xf)
    outline(S, box(-27, min(b1, b1 + s * 7), 27, max(b1, b1 + s * 7)), xf)
    S.layer('THIN')
    for x in (-36, 36):
        S.line(xf(x, f1), xf(x, b1))
    S.layer('VIS')


def bolt(S, xf, x, z0, z1, d, head_z=None, csk=False):
    outline(S, box(x - d / 2, z0, x + d / 2, z1), xf, 'THIN')


def assembly():
    k = 2
    S = Sheet(k)
    xf = view(S, 120, 102)
    X = 175.0     # broken view half width
    # base plate (broken at ±X), centre hole
    for a, b in ((-X, -T['base_hole_d'] / 2), (T['base_hole_d'] / 2, X)):
        section(S, box(a, T['glide_h'], b, T['base_top']), xf, angle=45)
    S.layer('THIN')
    for sgn in (-1, 1):
        x = sgn * X
        S.pline([xf(x, T['glide_h'] - 4), xf(x - 3, T['glide_h'] + 2), xf(x + 3, T['glide_h'] + 8), xf(x, T['base_top'] + 4)])
    S.layer('VIS')
    # side plates (cut) + top plate (cut, centre hole Ø52)
    for sgn in (-1, 1):
        x0 = sgn * T['side_gap'] / 2
        x1 = x0 + sgn * T['side_t']
        section(S, box(min(x0, x1), T['base_top'], max(x0, x1), T['top_plate_z0']), xf, angle=-45)
    for a, b in ((-T['top_w'] / 2, -26), (26, T['top_w'] / 2)):
        section(S, box(a, T['top_plate_z0'], b, T['top_plate_z1']), xf, angle=45)
    # bearings, bolts
    ucf(S, xf, T['base_top'], up=True)
    ucf(S, xf, T['top_plate_z1'], up=True)
    J = T['ucf_J'] / 2
    for sgn in (-1, 1):
        x = sgn * J
        outline(S, Polygon([(x - 14, T['glide_h']), (x + 14, T['glide_h']), (x + 7, T['glide_h'] + 7), (x - 7, T['glide_h'] + 7)]), xf, 'THIN')
        bolt(S, xf, x, T['glide_h'] + 7, T['base_top'] + 15 + 14, 14)
        outline(S, box(x - 11, T['base_top'] + 15, x + 11, T['base_top'] + 15 + 12), xf, 'THIN')
        bolt(S, xf, x, T['top_plate_z0'] - 14, T['top_plate_z1'] + 15 + 9, 14)
        outline(S, box(x - 11, T['top_plate_z1'] + 15, x + 11, T['top_plate_z1'] + 15 + 9), xf, 'THIN')
        outline(S, box(x - 11, T['top_plate_z0'] - 12, x + 11, T['top_plate_z0']), xf, 'THIN')
    # shaft (not hatched), collar, spider (cut)
    outline(S, box(-T['shaft_d'] / 2, T['shaft_z0'], T['shaft_d'] / 2, T['shaft_z1']), xf)
    S.layer('CEN')
    S.line(xf(0, 0), xf(0, 275))
    S.layer('VIS')
    for a, b in ((-T['collar_od'] / 2, -T['shaft_d'] / 2), (T['shaft_d'] / 2, T['collar_od'] / 2)):
        section(S, box(a, T['collar_z0'], b, T['collar_z1']), xf, angle=-45)
    for a, b in ((-T['spider_d'] / 2, -T['shaft_d'] / 2), (T['shaft_d'] / 2, T['spider_d'] / 2)):
        section(S, box(a, T['spider_z0'], b, T['spider_z1']), xf, angle=45)
    # chair deck (phantom) + M8 bolts in T-nuts
    S.layer('PHAN')
    S.rect(xf(-X, M.DECK_Z0), xf(X, M.DECK_Z1))
    S.layer('VIS')
    r8 = T['spider_pcd'] / 2
    for sgn in (-1, 1):
        x = sgn * r8
        bolt(S, xf, x, T['spider_z0'] - 6, T['spider_z0'] + T['spider_bolt_len'], 8)
        outline(S, box(x - 6.5, T['spider_z0'] - 6, x + 6.5, T['spider_z0']), xf, 'THIN')
    # glide (seen beyond the cut)
    for sgn in (-1, 1):
        x = sgn * 150
        outline(S, box(x - 15, 0, x + 15, 4), xf, 'THIN')
        outline(S, box(x - 4, 4, x + 4, T['glide_h']), xf, 'THIN')
    S.layer('THIN')
    S.line(xf(-X - 10, 0), xf(X + 10, 0))
    S.layer('VIS')
    # levels (right side)
    xr = X + 8
    for i, (z, txt) in enumerate(((T['base_top'], fmt(T['base_top'])), (T['top_plate_z1'], fmt(T['top_plate_z1'])), (T['spider_z1'], fmt(T['spider_z1'])))):
        dim(S, xf(T['top_w'] / 2 if i == 1 else (X if i == 0 else T['spider_d'] / 2), z), xf(xr, 0), xf(xr + 14 + 14 * i, z / 2), text=txt)
    dim(S, xf(-T['side_gap'] / 2, 60), xf(T['side_gap'] / 2, 60), xf(0, 80), text=fmt(T['side_gap']))
    dim(S, xf(-T['top_w'] / 2, T['top_plate_z0']), xf(T['top_w'] / 2, T['top_plate_z0']), xf(0, T['top_plate_z0'] - 22), text=fmt(T['top_w']))
    dim(S, xf(-T['spider_d'] / 2, T['spider_z1']), xf(T['spider_d'] / 2, T['spider_z1']), xf(0, M.DECK_Z1 + 18), text='Ø' + fmt(T['spider_d']))
    label(S, (120, 92), 'قطاع في الحامل (1:2)، القاعدة مقطوعة الطرفين', 3.2)
    # balloons
    bl = [((-X + 30, 17), (42, 74), '1'), ((-85, 80), (34, 140), '2'), ((-90, T['top_plate_z0'] + 6), (34, 172), '3'),
          ((-10, 120), (34, 200), '4'), ((-24, T['collar_z0'] + 5), (60, 236), '5'), ((-120, T['spider_z0'] + 4), (40, 226), '6'),
          ((55, 50), (205, 118), '7'), ((J, T['glide_h'] + 3), (190, 100), '8'), ((J + 6, T['top_plate_z1'] + 20), (205, 186), '9'),
          ((r8 + 4, T['spider_z1'] + 10), (205, 230), '10'), ((150, 2), (160, 96), '11')]
    for tip, c, n in bl:
        S.balloon(xf(*tip), c, n)
    rows = [['1', 'SW-01 قاعدة حديد 10 مم: Ø620 للطاسة / Ø640 للبتلات', '1', 'S235'],
            ['2', 'SW-02 جنب الحامل 180x120x10', '2', 'S235'],
            ['3', 'SW-03 سقف الحامل 200x200x12', '1', 'S235'],
            ['4', 'SW-04 عمود Ø40 مجلّخ، طول ' + fmt(T['shaft_len']), '1', 'C45'],
            ['5', f"SW-05 طوق Ø{fmt(T['collar_od'])} / Ø40.5 تخانة 10", '1', 'S235'],
            ['6', 'SW-06 عنكبوت Ø300 تخانة 8', '1', 'S235'],
            ['7', 'بلية بكرسي فلانشة UCF208 (عمود 40)', '2', 'شراء'],
            ['8', 'مسمار M14x40 راس مسلوب + صامولة + وردة', '4', 'درجة 8.8'],
            ['9', 'مسمار M14x45 سداسي + صامولة + وردة', '4', 'درجة 8.8'],
            ['10', 'مسمار M8x40 + وردة في صامولة شوكة M8 (مدقوقة من فوق)', '6', 'درجة 8.8'],
            ['11', 'رجل قابلة للظبط M8 بقاعدة Ø30', '6', 'شراء']]
    yb = table(S, 405, 284, ['البند', 'الاسم', 'العدد', 'الخامة'], rows, [10, 92, 11, 20])
    notes(S, 405, yb - 7, 'ترتيب الشغل في الحدادة', [
        'قص ليزر أو بلازما من الملف cnc/steel/SW_steel-parts_laser.dxf، وشيل الرايش.',
        'خرم القاعدة اللي تحت البلية: تخويش 90° من تحت لقطر 28 عشان راس المسمار المسلوب تبقى لاطة. خروم الرجول Ø6.8 تتقلوظ M8.',
        'لحّم الجنبين على القاعدة على العلامة الخضرا، وبعدين السقف: لحام زاوية 6 مم من الناحيتين، وقايم 90° بالزاوية. السقف لازم يبقى موازي للقاعدة (الفرق أقل من 0.5 مم على 200).',
        'لحّم الطوق والعنكبوت على العمود قبل البلي: العنكبوت قايم على العمود 90° (اعمل إسطمبة)، والطوق لازق تحت العنكبوت. قيس قطر الحلقة الجوانية للبلية: الطوق لازم يبقى أصغر منها علشان مايحكش في الكاوتش.',
        'دهان إلكتروستاتيك أسود مطفي لكل الحديد بعد اللحام وقبل البلي. ماتدهنش العمود مكان البلي.',
    ], width=130, h=2.2, step=4.0)
    notes(S, 222, 70, 'التركيب', [
        'اربط البلية اللي تحت (مسامير 8) وبعدين دخّل العمود من فوق في البلية اللي فوق ثم اللي تحت، واربط البلية اللي فوق (مسامير 9) بعزم 80 نيوتن.متر.',
        'الطوق لازم يركب على الحلقة الجوانية للبلية مش على جسمها. اقفل مسامير الزنق بتاعة البليتين بلوكتايت.',
        'لف باليد: لازم يلف خفيف 360° من غير لعب ولا تزييق. اشحم البلي لو مش مشحومة.',
    ], width=190, h=2.2, step=4.0)
    m = meta('SW-100', 'وحدة الدوران (تجميعة)', '1:2', '1', 'حديد S235 + C45', 'إلكتروستاتيك أسود مطفي',
             f"{M.masses()['SW']:.1f} kg", tol='ISO 2768-m', product=PRODUCT)
    return finish(S, 'SW-100', 'وحدة الدوران (تجميعة)', m)


def parts():
    k = 5
    S = Sheet(k)
    P = cnc.steel_parts()
    for key, ox, oy, D, pcd, title in (('SW-01A', 82, 200, T['base_d_A'], T['glide_pcd_A'], 'SW-01A قاعدة الكرسي الطاسة Ø620'),
                                       ('SW-01B', 225, 200, T['base_d_B'], T['glide_pcd_B'], 'SW-01B قاعدة كرسي البتلات Ø640')):
        xf = view(S, ox, oy)
        outline(S, P[key], xf)
        S.layer('CEN')
        S.circle(xf(0, 0), pcd)
        S.layer('THIN')
        for sgn in (-1, 1):
            x0 = sgn * T['side_gap'] / 2
            S.rect(xf(x0, -T['side_len'] / 2), xf(x0 + sgn * T['side_t'], T['side_len'] / 2))
        S.layer('VIS')
        S.center_cross(xf(0, 0), 40)
        dim(S, xf(-D / 2, 0), xf(D / 2, 0), xf(0, D / 2 + 30), text='Ø' + fmt(D))
        dim(S, xf(-T['ucf_J'] / 2, -T['ucf_J'] / 2), xf(T['ucf_J'] / 2, -T['ucf_J'] / 2), xf(0, -D / 2 + 60), text=fmt(T['ucf_J']))
        label(S, (ox, oy - D / 2 / k - 9), title, 3.0)
        label(S, (ox, oy - D / 2 / k - 14), f'6 خروم Ø6.8 قلاووظ M8 على Ø{fmt(pcd)}، 4 خروم Ø16 تخويش لـ Ø28 من تحت، الخرم اللي في النص Ø{fmt(T["base_hole_d"])}', 2.2)
    # spider, top plate, side plate, collar, shaft
    xf = view(S, 345, 230)
    outline(S, P['SW-06'], xf)
    S.layer('CEN')
    S.circle(xf(0, 0), T['spider_pcd'])
    S.layer('VIS')
    dim(S, xf(-T['spider_d'] / 2, 0), xf(T['spider_d'] / 2, 0), xf(0, T['spider_d'] / 2 + 25), text='Ø' + fmt(T['spider_d']))
    label(S, (345, 192), 'SW-06 العنكبوت 8 مم: 6 خروم Ø9 على Ø250، النص Ø40.5', 2.4)
    xf = view(S, 330, 150)
    outline(S, P['SW-03'], xf)
    dim(S, xf(-T['top_w'] / 2, T['top_w'] / 2), xf(T['top_w'] / 2, T['top_w'] / 2), xf(0, T['top_w'] / 2 + 25), text=fmt(T['top_w']))
    label(S, (330, 124), 'SW-03 السقف 12 مم: 4 خروم Ø16 على 102، النص Ø52', 2.4)
    xf = view(S, 380, 150)
    outline(S, P['SW-02'], view(S, 380 - T['side_len'] / 2 / k, 150 - T['side_h'] / 2 / k))
    label(S, (380, 135), 'SW-02 الجنب 180x120x10، العدد 2', 2.4)
    xf = view(S, 255, 95)
    outline(S, P['SW-05'], xf)
    label(S, (255, 86), f"SW-05 الطوق Ø{fmt(T['collar_od'])}/Ø40.5x10", 2.4)
    xf = view(S, 300, 75)
    outline(S, box(0, -T['shaft_d'] / 2, T['shaft_len'], T['shaft_d'] / 2), xf)
    dim(S, xf(0, T['shaft_d'] / 2), xf(T['shaft_len'], T['shaft_d'] / 2), xf(T['shaft_len'] / 2, T['shaft_d'] / 2 + 25), text=fmt(T['shaft_len']))
    label(S, (319, 66), 'SW-04 العمود Ø40 h7 مجلّخ C45', 2.4)
    notes(S, 222, 100, 'ملحوظات', [
        'كل الحتت دي في ملف الليزر cnc/steel/SW_steel-parts_laser.dxf ما عدا العمود (بيتقص من عمود مجلّخ جاهز).',
        'الخط الرفيع على القواعد = مكان لحام الجنبين (علامة بس، ماتتقصش).',
        'السماح: ISO 2768-m. الخروم ±0.2. استوائية القاعدة بعد اللحام: أقل من 1 مم.',
        'القاعدة الطاسة باينة: الحرف يتكسر 1 مم ويتصنفر قبل الدهان.',
    ], width=190, h=2.2, step=4.0)
    m = meta('SW-101', 'حتت الحديد (ليزر)', '1:5', 'حسب الجدول', 'حديد S235', 'إلكتروستاتيك أسود مطفي', tol='ISO 2768-m', product=PRODUCT)
    return finish(S, 'SW-101', 'حتت الحديد', m)


ALL = ['assembly', 'parts']

if __name__ == '__main__':
    errs = []
    for n in (sys.argv[1:] or ALL):
        errs += globals()[n]() or []
    sys.exit(1 if errs else 0)
