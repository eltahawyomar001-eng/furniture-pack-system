# الكنبة الحمرا المقوسة SF14 (من صور SoftZ SF-014)

**نفس طريقة كرسي الجلد الأسود BLC بالظبط**: موديل بالأرقام في `src/model.py`، ملفات CNC من CADCraft، رسومات A3 عربي بمقياس حقيقي، أدلة WordCraft بالعامية المصرية، فحص مستقل، وحزمة تسليم مرقمة بالترتيب. **الفرق الوحيد هو الذراع.**

[افتح فولدر التسليم](./كنبة_حمرا_مقوسة_امشي_بالترتيب_نسخة_ب/) — [خد الحزمة المضغوطة](./كنبة_حمرا_مقوسة_امشي_بالترتيب_نسخة_ب.zip).

**النسخة ب**: الشكل اتحسب من صور المصنع التلاتة مع بعض (فولدر `form_study/`) واتعتمد يوم 2026-11-19 قبل أي رسم. النسخة أ متشالة في `../red-curved-sofa_REV-A_backup/`.

المصدر: https://softzfurniture.com/products/sf-014/ — المنشور 340 × 160 × 75 سم وإن المقاسات ممكن تتعدل. الصور التلاتة الأصلية في `reference/original/`. العمق من الصور طلع 2419 مش 1600؛ اتأكد منه بالتخطيط على الأرض أو اسأل المصنع (مسودة إيميل في `form_study/`).

## الكنبة

| الموديول | إيه هو | المقاس |
|---|---|---|
| أ الشيزلونج | قعدة هاوندستوث نص قمر جوه ضهر ملفوف بيكمل 802 مستقيم من ضهر ب وبعدين بيلف حواليها | القعدة 1344×1582، الضهر الملفوف نص قطر 564 جوه و818 بره |
| ب الوسط | قعدة عريضة + ضهر مقوس (نص قطر 1794، 44.5°، طوله 1394) وخط وصلة مستقيم مع الشيزلونج | من الوصلة مع ج عند x=2074 |
| ج اليمين | قعدة مستقيمة + ضهر + ذراع ملفوف | 1326 عرض × 972 عمق |

الكل: 3400 × 2419 × 720. القعدة 411 من غير حمل والشيزلونج 442، الذراع والضهر 720، الكسرة في الذراع على 353، والرجل ظاهرة 60. الأقمشة زي الصورة: بوكليه أحمر للضهور والذراعين، سادة أحمر للقعدات، هاوندستوث لقعدة الشيزلونج، و3 مخدات.

## الذراع: اللي اتعلمناه من الكرسي

الكرسي الجلد اتنفذ وطلع كويس ما عدا الذراع: **الشكل ما اتعملش، الحتت ماركبتش / ضعيف، والمقاس طلع غلط.** هنا:

1. **الخشب هو الشكل**: الذراع طبقات — أرضية، ضلوع سفلية بالقطاع، لوح كسرة (حرفه هو خط الكسرة اللي بيتدبس فيه)، ضلوع علوية، غطا — وكسوة أبلكاش 4 مم طبقتين ملفوفة على الضلوع. الإسفنج فوقه منتظم بين 15 و45 مم.
2. **الحتة مش هتركب غلط**: كل ضلع بلسان 18 في خرم CNC 18.5 (ربع مللي من كل ناحية) ودايرة تفريغ 3.2 في كل زاوية. الفاحص بيتأكد إن الـ 198 لسان كلهم في خرومهم وإن مفيش أي حتتين متداخلين في الكنبة كلها.
3. **المقاس**: لوحة SF14-200 فيها كل مقاس في الذراع، وشابلونة G1 بتتقص على CNC يقيس بيها المنجد، والموديل النهائي اتطبع على صور المصنع التلاتة بالكاميرات المحسوبة (`reference/SF14_reference_comparison.png`، بوابة: الشكل ≥ 90% والشيزلونج ≥ 78% في كل صورة).
4. نفس قطاع الذراع للذراع المقوس في أ والذراع المستقيم في ج.

## الملفات

- `00_START-HERE_guide_AR.pdf`، `01_CONFIRMATION_AR.pdf`، `00_RELEASE-NOTES_AR.pdf`، `docs/SF14_shop-guide_AR.pdf` (+ `.docx`).
- `SF14_drawing-set_rev-B.pdf`: 17 لوحة A3. اطبع 100% من غير fit. كل لوحة لوحدها في `drawings/pdf` و`drawings/dxf`.
- `cnc/SF14/`: ألواح كونتر 18 وألواح أبلكاش 4 للكسوة، بالعدد الفعلي، وصورة لكل لوح في `preview/`.
- `docs/*.csv`: قوايم الكونتر والكسوة والزان والإسفنج والمشتريات والجودة والمقاسات والتخطيط، UTF-8 BOM لعربي Excel.
- `previews/`: الكنبة، الشاسيه، الذراع طبقة طبقة، التجميع المفكك، وصورة لكل لوحة.
- `models/`: GLB للكنبة النهائية والشاسيه بالمتر ومحور Y لفوق.
- `build/verify_log.txt` و`build/verification.json`: نتيجة الفحص. `build/reference_gate.json`: الموديل على الصور التلاتة. `form_study/`: تحليل الصور والاعتماد.

## إعادة البناء

```sh
../.venv/bin/python src/build_all.py
../.venv/bin/python src/verify.py
```

نفس أدوات BLC: CADCraft عن طريق `~/.claude/skills/craft-suite/scripts/craft_mcp.py`، WordCraft لـ HTML → DOCX → RTL → PDF، `qpdf` و`pdftoppm`. Python فيه numpy وshapely>=2.1 وezdxf وPillow؛ الأدلة بـ python-docx من runtime المرفق.

`src/model.py` مصدر كل الأرقام. لو الكونتر مش 18 عدّل `P['t']` وابني كل حاجة تاني. ماتكبرش DXF.

## حدود التحقق

الفاحص بيقرا كل DXF تاني ويقارنه بالموديل، ويقطع الكنبة شرائح أفقية كل 9.5 مم وعند كل وش لوح ويتأكد إن مفيش تداخل، ويراجع اللسانات والخروم والكسوة وسمك الإسفنج والغلاف الكلي وإطار PDF بالمقياس الحقيقي والعربي وCSV وGLB، والموديل النهائي على الصور التلاتة. ده مش اختبار تحمل ولا ثبات؛ العينة والمهندس هما اللي يعتمدوا. الصور مش مسح ثلاثي الأبعاد: العمق أقل رقم مضمون، وسمك الضهر 260 متساب زي النسخة أ.

---

English: REV-B. Three-module curved sofa (SoftZ SF-014), 3400 × 2419 × 720 mm, seat 411, chaise 442. The outer form was fitted jointly to all three SoftZ photos (form_study/, held-out tested) and approved on 2026-11-19: straight right module, middle back turning 44.5° on R1794, an arm-back that runs straight 802 mm then wraps a half-moon houndstooth chaise. Built with the identical BLC Craft Suite pipeline. The only change is the arm. Both rolled ends are CNC-formed in 18 mm ply (base → lower formers → crease plate → upper formers → top plate, all tab-in-mortise with 0.25 mm clearance), skinned with 2 × 4 mm bent ply. A 1:1 CNC profile gauge and a single all-dimensions arm sheet are included. The finished model is gated against all three photos (outline >= 90 %, chaise >= 78 %). SoftZ publishes 160 cm depth; the photos give 2.2-2.5 m, so confirm the depth with a floor-tape mock-up or SoftZ before cutting, and prototype before production.
