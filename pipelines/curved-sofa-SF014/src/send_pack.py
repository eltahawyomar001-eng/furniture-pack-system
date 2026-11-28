"""Ordered Egyptian Arabic recipient package; names shared with printed guides."""
import csv,hashlib,json,re,shutil,zipfile
from pathlib import Path
from handoff import ROOT,PACK,FOLDERS,assets,REV,REV_AR

def build():
    root=ROOT;out=root/PACK
    if out.exists():shutil.rmtree(out)
    out.mkdir();records=[]
    def copy(src,dst,purpose):
        source=root/src;dest=out/dst;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(source,dest);records.append((dst,purpose))
    def write(dst,text,purpose):
        dest=out/dst;dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_text(text,encoding='utf-8-sig');records.append((dst,purpose))
    for folder in FOLDERS:(out/folder).mkdir()
    route='00_ابدأ_بالدليل_ده_قبل_أي_فولدر.pdf'
    copy('build/handoff/route.pdf',route,'دليل البداية وخريطة المشوار وكلام جاهز للشرح وورقة متابعة')
    copy('build/handoff/route.pdf',FOLDERS[0]+'/01_خريطة_المشوار_من_أول_الاتفاق_لحد_الاستلام.pdf','نفس دليل البداية لو فتحت الفولدر ده الأول')
    write('00_لو_مش_عارف_تفتح_الدليل_اقراني.txt',
          'ابدأ من هنا\n\nدي ملفات عينة كنبة حمرا مقوسة 3 موديولات زي صور مصنع SoftZ موديل SF-014.\n'
          'فك الضغط كله الأول. اعرض الملفات كقايمة ورتبها بالاسم تصاعدي.\n'
          'افتح الملف اللي اسمه '+route+'\nلو مش عارف تفتح ملف القراءة، اقرأ الكلام اللي تحت.\n\n'
          'امشي على أرقام الفولدرات من 00 لحد 09. فولدر 10 تفاصيل زيادة للمهندس لو طلبها.\n'
          'جوه كل فولدر أول ملف مكتوب عليه هتقول إيه لمين. افتحه واقرأه قبل أي تسليم.\n'
          'هيقول لك تقابل مين، تقول له إيه، تسلمه أنهي ملفات، وتستلم منه إيه قبل اللي بعده.\n'
          'اسأله يشرح لك بطريقته اللي فهمه، وسجل أي تعديل والميعاد والنتيجة.\n\nالترتيب:\n'+
          '\n'.join(f.replace('_',' ') for f in FOLDERS)+'\n\n'
          'المقاسات: العرض 3400 والعمق 2419 والارتفاع 720 والقعدة 411 مللي. الشكل من صور المصنع التلاتة واتعتمد؛ العمق من الصور ولازم يتأكد بالتخطيط على الأرض.\n'
          'مراجعة المقاسات والربط واختبار القوة والثبات عند المهندس. اعتماد الشكل والراحة عند صاحب الشغل.\n'
          'سيب امتداد الملف اللي بعد النقطة زي ما هو علشان الملفات تفتح صح.\n',
          'تعليمات بسيطة كنص لو قارئ المستندات مش متوفر')
    stage_data=json.loads((root/'build/handoff/stages.json').read_text())
    for i,folder in enumerate(FOLDERS):
        copy(f'build/handoff/stage_{i:02d}.pdf',folder+'/00_افتحني_الأول_هتقول_إيه_لمين.pdf','كلام جاهز للشخص المسؤول وخطوات المرحلة وشرط الانتقال للي بعدها')
        s=stage_data[i]
        write(folder+'/99_نفس_شرح_المرحلة_كنص_لو_ملف_القراءة_مش_بيفتح.txt',
              'هتقابل مين\n'+s['who']+'\n\nاقرأ له الكلام ده\n'+s['say']+'\n\nهتعملوا إيه\n'+
              '\n'.join(f'{n}. {q}' for n,q in enumerate(s['do'],1))+
              '\n\nخليه يشرح لك اللي فهمه\n'+s['ask']+'\n\nلازم تخرج بإيه\n'+s['result']+
              '\n\nتروح للي بعده إمتى\n'+s['gate']+'\n','نفس شرح المرحلة كنص لو قارئ المستندات مش موجود')
    for src,dst,purpose in assets():copy(src,dst,purpose)
    v=json.loads((root/'build/verification.json').read_text())
    write(FOLDERS[10]+'/04_نتيجة_فحص_الملفات_وحدود_الاعتماد.txt',
          f"نتيجة الفحص البرمجي للملفات: {v['passed']} فحص ناجح و{v['failed']} فشل.\n"
          'اتراجعت ملفات القص والعدد والوحدات والفراغات، وعدم تداخل أي قطعتين، وكل لسان في خرمه بسماح ربع مللي.\n'
          f"عدد ملفات القص {len(json.loads((root/'build/SF14_nest.json').read_text()))} لوح.\n"
          'الفحص ده للملفات والهندسة فقط، ومش اختبار تحمل أو شهادة اعتماد للكرسي الفعلي.\n'
          'اختبار القوة والثبات ومراجعة الوصلات وتوقيع الاعتماد مسؤولية المهندس على العينة.\n'
          'أسماء الملفات اتعربت من غير تغيير هندسة ملفات القص ولا الأكواد ولا طبقات التشغيل.\n','ملخص عربي للفحص وحدوده الفنية')
    write(FOLDERS[10]+'/05_المجسمات_للشرح_وتتفتح_ببرنامج_عرض_مناسب.txt',
          'المجسمات بتشرح الشاسيه وشكل التنجيد المقترح.\n'
          'لو البرنامج اللي عندك مش بيفتحها، استخدم الصور اللي مع مرحلة الاتفاق ومرحلة النجارة.\n'
          'الشاسيه من نفس هندسة ملفات القص. التنجيد تصور مقترح مش باترون قص جلد.\n'
          'المجسمات والصور اتولدت من نفس الموديل اللي طلعت منه ملفات القص.\n','طريقة الاستفادة من المجسمات وحدودها')
    index='98_لو_بتدور_على_ملف_شوف_مكانه_هنا.csv'
    with (out/index).open('w',encoding='utf-8-sig',newline='') as fh:
        w=csv.writer(fh);w.writerow(['الملف ومكانه جوه الحزمة','معمول علشان إيه']);w.writerows(sorted(records))
    records.append((index,'فهرس يساعدك تدور على أي ملف وتعرف فايدته'))
    manifest=[]
    for p in sorted(out.rglob('*')):
        assert not re.search('[A-Za-z]',p.stem),p
        assert len(p.name.encode('utf-8'))<=255,p.name
        if p.is_file():manifest.append({'مكان الملف':str(p.relative_to(out)),'حجمه بالبايت':p.stat().st_size,'بصمة الملف':hashlib.sha256(p.read_bytes()).hexdigest()})
    mf=out/FOLDERS[10]/'06_قائمة_سلامة_الملفات_للمهندس.json'
    mf.write_text(json.dumps({'المشروع':'كنبة حمرا مقوسة 3 موديولات','النسخة':REV_AR,'الحالة':'شكل من الصور التلاتة معتمد، لعينة أولى','الملفات':manifest},ensure_ascii=False,indent=2),encoding='utf-8')
    zp=root/(PACK+'.zip')
    with zipfile.ZipFile(zp,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(out.rglob('*')):
            if p.is_file():z.write(p,p.relative_to(root))
    with zipfile.ZipFile(zp) as z:assert z.testzip() is None
    previous=root/'build/previous_handoff'
    for name in ('SEND_REV-A','SEND_REV-A.zip','SEND_REV-B','SEND_REV-B.zip','SEND_REV-C','SEND_REV-C.zip'):
        old=root/name
        if old.exists():
            previous.mkdir(exist_ok=True);dest=previous/name
            if dest.exists():
                if dest.is_dir():shutil.rmtree(dest)
                else:dest.unlink()
            shutil.move(str(old),str(dest))
    print('Arabic handoff:',len(manifest)+1,'files;',round(zp.stat().st_size/1e6,2),'MB')
    print(zp)

if __name__=='__main__':build()
