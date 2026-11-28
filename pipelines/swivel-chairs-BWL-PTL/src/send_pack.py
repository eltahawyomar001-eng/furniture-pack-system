#!/usr/bin/env python3
"""SEND_REV-<rev>: the folder (and zip) to hand to the person who goes to the factory.
Every file name carries the revision, plus a 'what changed' note that says what to do
with anything already made from the previous revision."""
import json, os, shutil, subprocess, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import A, B, C, SW
from cad import ROOT
from docs import Doc, f

REV = M.REVISION
OUT = os.path.join(ROOT, f'SEND_REV-{REV}')


def note():
    d = Doc()
    wedge = {nm: M.A_rib_data(a)['wedge'] for nm, a, q in M.A_rib_types()}
    d.h1(f'تحديث مهم: نسخة {REV} من ملفات الكرسيين')
    d.note('الملفات اللي وصلتك قبل كده اسمها نسخة A. ماتستعملهاش وامسحها من الفلاشة والموبايل. استعمل الفولدر ده بس.')
    d.p(f'تعرف الجديد إزاي: كل ملف هنا آخر اسمه REV-{REV}، وكل رسمة مكتوب في خانة "تعديل" حرف {REV}، وكل ملف CNC مكتوب تحته "نسخة {REV}".')
    d.p('ليه اتغيرت: اتعملت مراجعة كاملة كأن الكرسي بيتصنع فعلا، ولقينا 10 حاجات كانت هتعمل مشكلة في المصنع واتصلحت. الجدول ده بيقولك كل حاجة اتغيرت، ولو كنت اشتغلت بالنسخة القديمة تعمل إيه.')

    d.h2('اللي اتغير، ولو كنت اشتغلت بالقديم')
    d.table(['الحاجة اللي اتغيرت', 'في نسخة A (القديمة)', f'في نسخة {REV} (الجديدة)', 'لو اتعمل بالقديم: تعمل إيه'], [
        ['أرضية البتلات PTL-101 (اللوح 1 من 3)', 'خروم التخفيف كانت داخلة في مكان تعشيق 6 زعانف', 'خروم أصغر ومكانها بين الزعانف', 'الأرضيتين بس يتقصوا تاني من الملف PTL-101_decks-only_RECUT (لوح واحد). باقي حتت اللوح سليمة.'],
        ['ضلوع الطاسة الجانبية BWL-103 (B و C و D و E و F)', 'راس الضلع أعلى من اللازم', f"راس الضلع أوطى من 1.6 لـ 3.3 مم (D أكتر واحد: {f(wedge['103D'])} مم)", 'ماترميهاش: اسحج راس كل ضلع جانبي بالفارة أو الصنفرة لحد ما الطوق يقعد مستوي عليه.'],
        ['أرضية الطاسة BWL-101', 'مفيش علامة قدام ولا حروف', 'خرم Ø8 = قدام، والحرف مكتوب جنب كل مجرى', 'اخرم Ø8 بالشنيور في المكان اللي في الرسمة BWL-101، واكتب الحروف بالقلم من الرسمة.'],
        ['صواميل الشوكة ومسمار العنكبوت', 'تتدق من تحت، ومسمار M8x30', 'تتدق من فوق (الوش اللي عليه الإسفنج)، ومسمار M8x40', 'لو اتدقت من تحت: اخلعها ودقها من فوق، وهات مسامير M8x40.'],
        ['طوق الحديد SW-05', 'Ø54', 'Ø50', 'لو اتقص Ø54: يتخرط لـ Ø50 أو يتقص تاني (حتة صغيرة).'],
        ['ملف الحديد لليزر', 'كل شكل مرة واحدة (طقم ناقص)', 'ملف طلبية بالعدد الحقيقي للكرسيين: 12 حتة', 'اطلب من الليزر بالملف SW_steel_order_2-chairs بس.'],
        ['قلب جناح البتلات PTL-107 والمفصلة', 'القلب جنب القضيب', 'القلب واقف على النص اللي بره من القضيب، والمفصلة على الوش اللي بره للاتنين', 'مفيش قص جديد: التركيب بس زي الرسمة PTL-107.'],
        ['إسفنج الجناح', 'من غير شطفة', 'شطفة 60 مم من تحت ناحية بره', 'للمنجد: يشطف الإسفنج قبل الجلد.'],
        ['ترتيب تركيب قضبان البتلات', 'غير مكتوب', 'القضبان على الحلقة اللي فوق الأول وهي لوحدها، وبعدين الحلقة على الزعانف', 'لو الحلقة اتركبت: فكها (غرا لسه طري) أو ثبّت القضبان بزوايا حديد من فوق.'],
        ['ترتيب القص على الـ CNC', 'غير مكتوب', 'الخروم، ثم الحتت اللي جوه حتت تانية، ثم الكبيرة', 'لو حتة اتحركت واتقصت غلط: اقصها تاني من نفس الملف.'],
    ])
    d.p('أي حاجة تانية ماتغيرتش في الشكل: نفس المقاسات الكلية للكرسيين، ونفس عدد ألواح الخشب (لوح للطاسة و3 للبتلات)، ونفس الخامات.')

    d.h2('الفولدر ده فيه إيه، ولمين')
    d.table(['الملف في الفولدر', 'لمين', 'فيه إيه'], [
        [f'00_WHAT-CHANGED_REV-{REV}_AR.pdf', 'الكل: يتقري الأول', 'الورقة دي'],
        [f'01_CONFIRMATION_REV-{REV}_AR.pdf', 'صاحب الشغل + المسؤول', 'هيطلع إيه في الآخر، والـ 5 بوابات بالأرقام'],
        [f'02_START-HERE_guide_REV-{REV}_AR.pdf', 'المسؤول عن الشغل', 'الدليل البسيط: الملفات، التركيب والتنجيد بالصور، الخامات'],
        [f'03_shop-guide_REV-{REV}_AR.pdf', 'المهندس ورؤسا الورش', 'دليل الورشة التفصيلي'],
        [f'04_drawing-set_REV-{REV}.pdf', 'المهندس + كل ورشة صفحاتها', '12 رسمة: اطبع A3 مقاس فعلي 100%'],
        ['CNC_wood (فولدر)', 'أسطى الـ CNC', 'لوح الطاسة + 3 ألواح البتلات، وصورة لكل لوح'],
        ['CNC_wood/only-if-cut-from-rev-A (فولدر)', 'أسطى الـ CNC', 'الأرضيتين بتوع البتلات بس: لو اللوح 1 اتقص من النسخة القديمة'],
        ['CNC_steel_laser (فولدر)', 'محل الليزر / الحداد', 'طلبية الحديد للكرسيين (12 حتة)'],
        ['lists_excel (فولدر)', 'المشتريات', 'قوايم التقطيع والمشتريات والجودة'],
    ])
    d.h2('أول خطوة')
    d.p('بوابة 1 من ملف التأكيد: قص لوح الطاسة بس، وجرّب ضلع في مجرى الأرضية بالإيد، وقيس الضلع G. لو تمام كمّل، ولو لأ ابعت الرقم.')
    return d


def build_note(path_pdf):
    d = note()
    tmp = os.path.join(ROOT, 'build', 'guide')
    os.makedirs(tmp, exist_ok=True)
    src = os.path.join(tmp, 'what-changed.html')
    open(src, 'w', encoding='utf-8').write(d.html())
    raw = os.path.join(tmp, 'what-changed_raw.docx')
    subprocess.run(['wordcraft-cli', 'convert', src, raw], check=True, capture_output=True)
    cmds = ['select.all={}', 'para.rtl={}', 'layout.sectionRtl={}', 'layout.size={"name":"A4"}', 'layout.orientation={"value":"portrait"}',
            'layout.margins={"preset":"narrow"}', 'caret.docStart={}']
    for head in d.table_heads:
        cmds += ['edit.findNext=' + json.dumps({'text': head}, ensure_ascii=False), 'table.rtl={}',
                 'table.autofit={"mode":"contents"}', 'table.properties={"headerRow":true}']
    docx = os.path.join(tmp, 'what-changed.docx')
    args = ['wordcraft-cli', 'run', '--file', raw]
    for c in cmds:
        args += ['--cmd', c]
    args += ['--save', docx]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-800:], r.stderr[-800:])
        raise SystemExit('WordCraft pass failed')
    subprocess.run(['wordcraft-cli', 'convert', docx, path_pdf], check=True, capture_output=True)
    return docx


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    tag = f'REV-{REV}'
    build_note(os.path.join(OUT, f'00_WHAT-CHANGED_{tag}_AR.pdf'))
    copies = [
        ('01_CONFIRMATION_AR.pdf', f'01_CONFIRMATION_{tag}_AR.pdf'),
        ('00_START-HERE_guide_AR.pdf', f'02_START-HERE_guide_{tag}_AR.pdf'),
        ('docs/LC_shop-guide_AR.pdf', f'03_shop-guide_{tag}_AR.pdf'),
        (f'LC_drawing-set_rev-{REV}.pdf', f'04_drawing-set_{tag}.pdf'),
    ]
    for key in ('BWL', 'PTL'):
        for fp in sorted(os.listdir(os.path.join(ROOT, 'cnc', key))):
            if fp.endswith('.dxf'):
                base = fp[:-4]
                sub = 'CNC_wood/only-if-cut-from-rev-A' if 'RECUT' in base else 'CNC_wood'
                copies.append((f'cnc/{key}/{fp}', f'{sub}/{base}_{tag}.dxf'))
                copies.append((f'cnc/{key}/preview/{base}.png', f'{sub}/{base}_{tag}.png'))
    copies += [('cnc/steel/SW_steel_order_2-chairs.dxf', f'CNC_steel_laser/SW_steel_order_2-chairs_{tag}.dxf'),
               ('cnc/steel/preview/SW_steel_order_2-chairs.png', f'CNC_steel_laser/SW_steel_order_2-chairs_{tag}.png')]
    for fp in sorted(os.listdir(os.path.join(ROOT, 'docs'))):
        if fp.endswith('.csv'):
            copies.append((f'docs/{fp}', f'lists_excel/{fp[:-4]}_{tag}.csv'))
    for src, dst in copies:
        dp = os.path.join(OUT, dst)
        os.makedirs(os.path.dirname(dp), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, src), dp)
    z = OUT + '.zip'
    if os.path.exists(z):
        os.remove(z)
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, _, files in os.walk(OUT):
            for fn in sorted(files):
                p = os.path.join(root, fn)
                zf.write(p, os.path.relpath(p, os.path.dirname(OUT)))
    print('wrote', OUT, 'and', z, f'{os.path.getsize(z) / 1e6:.1f} MB')


if __name__ == '__main__':
    build()
