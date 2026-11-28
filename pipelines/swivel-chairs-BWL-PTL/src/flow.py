#!/usr/bin/env python3
"""Flow chart: from the files to the finished chair, with the 5 stop/go gates (Arabic)."""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cad import Sheet, ex, ROOT

OUT = os.path.join(ROOT, 'build', 'guide')


def box(S, x, y, w, h, lines, gate=None, fill=False):
    S.layer('VIS' if not gate else 'FRAME')
    S.rect(S.P(x, y), S.P(x + w, y + h))
    S.layer('TXT')
    n = len(lines)
    for i, (t, size) in enumerate(lines):
        S.text(S.P(x + w / 2, y + h / 2 + (n - 1) * 3.2 - i * 6.4), t, size, 'MC')
    if gate:
        S.layer('THIN')
        S.rect(S.P(x - 54, y + 1), S.P(x - 4, y + h - 1))
        S.layer('TXT')
        S.text(S.P(x - 29, y + h / 2 + 3.4), gate[0], 3.0, 'MC')
        S.text(S.P(x - 29, y + h / 2 - 3.4), gate[1], 2.4, 'MC')
        S.layer('THIN')
        S.arrow_pline([S.P(x - 4, y + h / 2), S.P(x - 1, y + h / 2)], 0.3, 1.5, 1.2)


def arrow(S, x0, y0, x1, y1):
    S.layer('VIS')
    S.arrow_pline([S.P(x0, y0), S.P(x1, y1)], 0.5, 3.0, 2.0)


def build():
    S = Sheet(1, paper='A4', landscape=False)
    W = 92
    xr = 110            # main column (wood) left edge
    rows = [
        (262, [('1. الملفات', 4.2), ('BWL الطاسة · PTL البتلات · SW الحديد', 3.0)], None),
        (230, [('2. الـ CNC يقص الخشب', 4.2), ('لوح للطاسة + 3 ألواح للبتلات', 3.0)], ('بوابة 1', 'ضلع يدخل في المجرى بالإيد')),
        (198, [('3. النجار يقفل الشاسيه', 4.2), ('على الناشف الأول، وبعدين غرا ومسامير', 3.0)], ('بوابة 2', 'مقاسات الهيكل زي الرسمة')),
        (134, [('5. تركيب الدوران تحت الشاسيه', 4.2), ('6 مسامير M8x40 في صواميل الشوكة', 3.0)], None),
        (102, [('6. المنجد: عينة بقماش رخيص', 4.2), ('إسفنج + دكرون + قماش', 3.0)], ('بوابة 4', 'اقعد عليها وقارن بالصورة')),
        (70, [('7. الجلد والتشطيب', 4.2), ('باترون من قماش العينة', 3.0)], ('بوابة 5', 'اختبار الثبات والجناح')),
        (38, [('8. الكرسي اللي في الصورة', 4.4), ('BWL أو PTL', 3.0)], None),
    ]
    for y, lines, gate in rows:
        box(S, xr, y, W, 22, lines, gate)
    # steel branch (left), runs in parallel with steps 2 and 3
    xs, ys = 12, 166
    S.layer('VIS')
    S.rect(S.P(xs, ys), S.P(xs + 86, ys + 22))
    S.layer('TXT')
    S.text(S.P(xs + 43, ys + 14.5), '4. الحديد: ليزر ثم حداد ثم دهان', 3.6, 'MC')
    S.text(S.P(xs + 43, ys + 7), 'ملف SW_steel_order_2-chairs', 2.8, 'MC')
    S.layer('THIN')
    S.rect(S.P(xs + 10, ys - 22), S.P(xs + 76, ys - 4))
    S.layer('TXT')
    S.text(S.P(xs + 43, ys - 9.5), 'بوابة 3', 3.0, 'MC')
    S.text(S.P(xs + 43, ys - 16), 'بيلف 360° من غير لعب ولا صوت', 2.4, 'MC')
    for (y0, y1) in ((262, 252), (230, 220), (198, 156), (134, 124), (102, 92), (70, 60)):
        arrow(S, xr + W / 2, y0, xr + W / 2, y1)
    S.layer('VIS')
    S.arrow_pline([S.P(xr, 273), S.P(55, 273), S.P(55, 188)], 0.5, 3.0, 2.0)        # files -> steel
    S.arrow_pline([S.P(98, 177), S.P(104, 177), S.P(104, 148), S.P(xr, 148)], 0.5, 3.0, 2.0)   # steel -> fit the swivel
    S.layer('TXT')
    S.text(S.P(105, 20), 'الطريق من الملفات للكرسي: الخشب والحديد بيمشوا مع بعض في نفس الوقت', 3.4, 'MC')
    S.text(S.P(105, 13), 'ماتعديش أي بوابة غير لما الفحص بتاعها ينجح', 3.4, 'MC')
    os.makedirs(OUT, exist_ok=True)
    pdf = os.path.join(OUT, 'flow.pdf')
    S.calls.append(ex('exportpdf', path=pdf, paper='A4', landscape=False, scale='1:1', fit=False, window=[[0, 0], [210, 297]], lineweights=True))
    from cad import run
    errs = run('flow', S.calls)
    subprocess.run(['pdftoppm', '-r', '150', '-png', '-singlefile', pdf, os.path.join(OUT, 'flow')], check=True)
    return errs


if __name__ == '__main__':
    sys.exit(1 if build() else 0)
