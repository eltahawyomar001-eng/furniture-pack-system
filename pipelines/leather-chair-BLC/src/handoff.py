"""One naming map for the Egyptian Arabic handoff and every printed reference.

Source/generator names remain stable in the authoring workspace. Every folder
and filename in the recipient's ZIP is Arabic, with zero-padded workflow order.
File extensions and machining-layer/part identifiers stay technically valid.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PACK='كرسي_الجلد_الأسود_امشي_بالترتيب_نسخة_أ'
FOLDERS=[
 '00_ابدأ_هنا_وافهم_المشوار',
 '01_اتفق_على_شكل_الكرسي_مع_صاحب_الشغل',
 '02_راجع_المقاسات_مع_المهندس',
 '03_هات_الخامات_حسب_القوايم',
 '04_ودي_الخشب_للقص_على_الماكينة',
 '05_خلي_النجار_يركب_الشاسيه',
 '06_خلي_المهندس_يفحص_الشاسيه',
 '07_خلي_المنجد_يعمل_عينة_بالقماش',
 '08_بعد_الموافقة_كمل_الجلد_والتشطيب',
 '09_راجع_الكرسي_واستلمه',
 '10_تفاصيل_زيادة_للمهندس_لو_طلبها',
]
DRAWING_TITLES={
 'BLC-001':'مقاسات_الكرسي_وارتفاع_القعدة',
 'BLC-100':'الشاسيه_بيتركب_إزاي',
 'BLC-101':'مقاسات_الأرضية_وسطح_القعدة',
 'BLC-102':'مقاسات_الجنبين_وجوه_الذراع',
 'BLC-103':'مقاسات_العوارض_وضلوع_الذراع',
 'BLC-104':'مقاسات_سطح_الذراع_ولوح_الضهر',
 'BLC-105':'مقاسات_سندات_الضهر_والرباط_اللي_ورا',
 'BLC-200':'الرجول_وربط_الخشب_ببعضه',
 'BLC-300':'الإسفنج_وطبقات_التنجيد',
 'BLC-301':'فواصل_الجلد_وأجزاء_الكسوة',
}

def assets():
    """source, Arabic relative destination, recipient's plain-language purpose."""
    out=[]
    def add(src,stage,name,purpose):out.append((src,FOLDERS[stage]+'/'+name,purpose))
    add('00_START-HERE_guide_AR.pdf',0,'02_شرح_بالصور_للمشوار_من_أوله_لآخره.pdf','دليل بالصور يشرح رحلة الخشب لحد الكرسي')
    add('00_RELEASE-NOTES_AR.pdf',0,'03_إيه_المطلوب_في_النسخة_دي_قبل_أي_شغل.pdf','حدود الشغل وإن المقاسات لسه للعينة')
    add('01_CONFIRMATION_AR.pdf',1,'01_وريه_الصورة_والمقاسات_وخليه_يوافق_على_العينة.pdf','صورة المصدر والشكل المقترح وورقة تسجيل الموافقة')
    add('previews/3D_BLC_finished.png',1,'02_صورة_الكرسي_بعد_التنجيد_للاتفاق_على_الشكل.png','تصور مقترح للشكل النهائي من غير البوف')
    add('reference/user_photo.png',1,'03_الصورة_اللي_بدأنا_منها_المطلوب_الكرسي_بس.png','الصورة الأصلية؛ البوف اللي فيها مش داخل في الشغل')
    add('BLC_drawing-set_rev-A.pdf',2,'01_كل_الرسومات_اطبعها_للمهندس_على_ورق_كبير.pdf','اللوحات العشرة كلها تطبع مقاس الورقة أ٣ بنسبة مية في المية')
    add('docs/dimensions.csv',2,'02_المقاسات_المقترحة_سجل_جنبها_مقاسات_العينة.csv','افتحها في برنامج الجداول وسجل مقاسات العينة الفعلية')
    add('drawings/pdf/BLC-001.pdf',2,'03_عرض_الكرسي_وعمقه_وارتفاعه_وقعدته.pdf','رسمة المقاسات الخارجية للمهندس')
    add('docs/purchasing_list.csv',3,'02_قائمة_الخامات_والكميات_للمشتريات.csv','قائمة شراء أولية يراجعها المهندس قبل الطلب')
    add('build/handoff/purchases.pdf',3,'01_قائمة_الخامات_اطبعها_وخدها_معاك.pdf','نسخة قراءة وطباعة من قائمة المشتريات')
    for i,word in enumerate(('الأول','التاني','التالت'),1):
        name=f'BLC_ply18_sheet-{i}-of-3'
        add('cnc/BLC/preview/'+name+'.png',4,f'{i*2-1:02d}_صورة_اللوح_{word}_للمراجعة_قبل_القص.png',f'صورة مرجع لترتيب قطع اللوح {word} وليست ملف تشغيل')
        add('cnc/BLC/'+name+'.dxf',4,f'{i*2:02d}_ملف_قص_اللوح_{word}_يتسلم_لمشغل_الماكينة.dxf',f'ملف تشغيل قطع اللوح {word} بالمللي وبالعدد المطلوب')
    add('docs/BLC_cut_list.csv',5,'01_عد_قطع_الكونتر_اللي_استلمتها_قبل_التركيب.csv','قائمة قطع الكونتر؛ لازم المجموع يبقى اتنين وعشرين')
    add('docs/timber_cut_list.csv',5,'02_قائمة_الزان_والركنات_للنجار.csv','مقاسات وعدد الخشب المساعد والركنات')
    add('previews/3D_BLC_frame.png',5,'03_صورة_الشاسيه_بعد_التركيب.png','الشكل اللي هتراجع عليه جسم الكرسي الخشب')
    add('previews/3D_BLC_exploded.png',5,'04_صورة_القطع_متباعدة_علشان_يبان_مكانها.png','صورة توضح مواضع القطع قبل تركيبها ببعض')
    for i,num in enumerate(list(DRAWING_TITLES)[1:8],5):
        add('drawings/pdf/'+num+'.pdf',5,f'{i:02d}_رسمة_{DRAWING_TITLES[num]}_للنجار.pdf','رسمة جزء من الشاسيه للنجار والمهندس؛ كود القطعة جوه الرسمة')
    add('docs/BLC_shop-guide_AR.pdf',5,'12_شرح_التركيب_والتنجيد_كله_للمهندس_والأسطوات.pdf','دليل الورشة التفصيلي عند اختلاف أي نقطة')
    add('docs/QC_plan.csv',6,'01_قائمة_الفحص_خلي_المهندس_يسجل_النتيجة.csv','بنود فحص الخامات والربط والقوة والثبات والتنجيد')
    add('docs/foam_cut_list.csv',7,'01_قائمة_الإسفنج_ومقاسات_البلوكات_للمنجد.csv','مقاسات خام للإسفنج؛ تتشكل على الشاسيه')
    add('drawings/pdf/BLC-300.pdf',7,'02_رسمة_الإسفنج_وارتفاع_القعدة_والذراع.pdf','مناسيب وطبقات الإسفنج للمنجد')
    add('drawings/pdf/BLC-301.pdf',8,'01_أماكن_فواصل_الجلد_ودي_مش_باترون_قص.pdf','خريطة أماكن الفواصل؛ الباترون يتاخد من العينة المعتمدة')
    add('build/handoff/receipt.pdf',9,'01_ورقة_الفحص_والاستلام_اطبعها_وسجل_النتيجة.pdf','سجل المقاسات والنتيجة والتوقيعات قبل الاستلام')
    for i,(num,title) in enumerate(DRAWING_TITLES.items(),1):
        add('drawings/dxf/'+num+'.dxf',10,f'01_رسومات_هندسية_لو_المهندس_طلبها/{i:02d}_رسمة_{title}_للبرنامج_الهندسي.dxf','رسم هندسي للمهندس؛ ملفات تشغيل ماكينة القص في مرحلة أربعة بس')
    add('models/BLC_chair_finished_REV-A.glb',10,'02_مجسمات_تتفتح_ببرنامج_عرض/01_مجسم_الكرسي_بعد_التنجيد.glb','مجسم للعرض لو فيه برنامج يدعم نوع الملف')
    add('models/BLC_chair_frame_REV-A.glb',10,'02_مجسمات_تتفتح_ببرنامج_عرض/02_مجسم_الشاسيه_الخشب.glb','مجسم هندسة الشاسيه للمهندس')
    add('docs/BLC_shop-guide_AR.docx',10,'03_نسخة_دليل_الورشة_للتعديل_لو_المهندس_طلبها.docx','نسخة قابلة للتعديل؛ نسخة القراءة في مرحلة خمسة')
    return out

def reference_names():
    out={}
    for src,dst,_ in assets():
        name=Path(dst).name
        out[src]=name
        out[Path(src).name]=name
        if src.startswith('cnc/BLC/') and src.endswith('.dxf'):out[Path(src).stem]=Path(name).stem
    out.update({
        'SEND_REV-A.zip':PACK+'.zip','SEND_REV-A':PACK,
        'drawings/pdf وdrawings/dxf':'رسومات القراءة مع مراحل الشغل، ورسومات البرنامج الهندسي في آخر فولدر',
        'cnc/BLC':'فولدر 04 ودي الخشب للقص على الماكينة',
        'docs/*.csv':'قوايم الخامات والخشب والإسفنج والفحص مع كل مرحلة',
        'previews وmodels':'صور الشرح مع كل مرحلة، والمجسمات في آخر فولدر',
        'drawings/pdf':'رسومات القراءة اللي مع كل مرحلة',
        'drawings/dxf':'فولدر الرسومات الهندسية في آخر الحزمة',
        'src/model.py':'ملف المقاسات عند اللي جهز الحزمة',
    })
    return out

def localize(text):
    # Longest match first; do not replace technical part codes/layer names.
    for old,new in sorted(reference_names().items(),key=lambda p:-len(p[0])):text=text.replace(old,new)
    return text
