"""Audit actual recipient names, copies, printed references and the final ZIP."""
import csv,hashlib,json,re,subprocess,zipfile
from pathlib import Path
from handoff import ROOT,PACK,FOLDERS,assets

def build():
    out=ROOT/PACK;checks=[]
    def ck(name,ok,detail=''):
        checks.append({'الفحص':name,'ناجح':bool(ok),'ملاحظات':str(detail)})
    for p in out.rglob('*'):
        ck('الاسم عربي ومفيهوش اسم قديم بالإنجليزي',not re.search('[A-Za-z]',p.stem),p.name)
        ck('اسم ينفع يتنقل على أجهزة تانية',len(p.name.encode('utf-8'))<=255 and not any(c in p.name for c in '<>:"\\|?*'),p.name)
    for i,folder in enumerate(FOLDERS):
        ck('رقم الفولدر حسب ترتيب المشوار',folder.startswith(f'{i:02d}_') and (out/folder).is_dir(),folder)
        ck('كل مرحلة ليها شرح يبدأ بالرقم صفر', (out/folder/'00_افتحني_الأول_هتقول_إيه_لمين.pdf').exists(),folder)
    for src,dst,_ in assets():
        ck('محتوى الملف ثابت بعد تعريب اسمه',hashlib.sha256((ROOT/src).read_bytes()).digest()==hashlib.sha256((out/dst).read_bytes()).digest(),dst)
    manifest=json.loads((out/FOLDERS[10]/'06_قائمة_سلامة_الملفات_للمهندس.json').read_text())
    for r in manifest['الملفات']:
        p=out/r['مكان الملف'];ck('بصمة الملف سليمة',p.stat().st_size==r['حجمه بالبايت'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['بصمة الملف'],r['مكان الملف'])
    expected={str(p.relative_to(ROOT)) for p in out.rglob('*') if p.is_file()}
    with zipfile.ZipFile(ROOT/(PACK+'.zip')) as z:
        ck('الملف المضغوط سليم',z.testzip() is None)
        ck('المضغوط فيه نفس الملفات كلها',set(z.namelist())==expected)
        ck('الأسماء العربية متسجلة بصيغة سليمة',all(i.flag_bits&0x800 for i in z.infolist()))
    stale=re.compile(r'SEND_REV|START-HERE|CONFIRMATION_AR|shop-guide_AR|drawing-set_rev|SF14_ply|BLC_ply|purchasing_list\.csv|timber_cut_list\.csv|foam_cut_list\.csv|setting_out\.csv|drawings/pdf|drawings/dxf')
    for p in sorted(out.rglob('*.pdf')):
        # Skip unchanged CAD plots; audit every prose guide including renamed copies.
        if 'رسمة_' in p.name or 'كل_الرسومات' in p.name or p.name.startswith('03_عرض_'):continue
        txt=subprocess.check_output(['pdftotext',str(p),'-'],text=True)
        clean=re.sub('[\u200e\u200f\u202a-\u202e\u2066-\u2069]','',txt)
        hits=stale.findall(clean)
        ck('الدليل مفيهوش أسماء تسليم إنجليزي قديمة',not hits,p.name+' '+str(hits))
        ck('مفيش علامات صور أو صفحات متروكة',not re.search('IMAGEPLACEHOLDER|PAGEBREAKMARK',txt),p.name)
    bad=[x for x in checks if not x['ناجح']]
    result={'عدد الفحوص الناجحة':len(checks)-len(bad),'عدد الفحوص اللي فشلت':len(bad),'الفحوص':checks}
    (ROOT/'build/handoff/verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(f'Handoff checks: {len(checks)-len(bad)} passed; {len(bad)} failed')
    for x in bad:print(x['الفحص'],x['ملاحظات'])
    return not bad

if __name__=='__main__':raise SystemExit(0 if build() else 1)
