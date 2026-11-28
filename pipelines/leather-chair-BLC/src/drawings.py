"""Ten A3 drawing sheets, original CADCraft ISO frame and true-scale export."""
import math,subprocess
import model as M
from shapely.geometry import box,Polygon
from cad import Sheet

ORDER=[('BLC-001','المقاسات الكلية المقترحة',10),('BLC-100','الشاسيه وترتيب التجميع',10),
       ('BLC-101','الأرضية وسطح القعدة',5),('BLC-102','الجنب الخارجي وحائط الذراع',5),
       ('BLC-103','عوارض القعدة وضلوع الذراع',5),('BLC-104','سطح الذراع ولوح الضهر',5),
       ('BLC-105','دعامات الضهر والرباط الخلفي',5),('BLC-200','الأرجل وربط الخشب',2),
       ('BLC-300','قطاعات الإسفنج والتنجيد',5),('BLC-301','الفواصل وخطوات التنجيد',10)]
BY={p['id']:p for p in M.parts()}

def xf(S,x,y,m=1):
    a,b=S.P(x,y)
    return lambda u,v:(a+u*m,b+v*m)

def shape(S,g,X,layer='VIS'):
    old=S.cur;S.layer(layer)
    S.pline([X(*p) for p in list(g.exterior.coords)[:-1]],closed=True)
    for h in g.interiors:S.pline([X(*p) for p in list(h.coords)[:-1]],closed=True)
    S.layer(old)

def label(S,x,y,s,h=3): S.text(S.P(x,y),s,h,'MC')

def notes(S,items,x=403,y=152):
    for item in items:
        # wrap by an intentionally conservative 49 Arabic characters
        words=item.split();line=''
        for w in words:
            if len(line)+len(w)>49:
                S.text(S.P(x,y),line,2.5,'BR');y-=5;line=w
            else:line=(line+' '+w).strip()
        if line:S.text(S.P(x,y),line,2.5,'BR');y-=6

def dimbox(S,g,X):
    a,b,c,d=g.bounds
    S.dim(X(a,b),X(c,b),X((a+c)/2,b-42),text=f'{c-a:.1f}')
    S.dim(X(c,b),X(c,d),X(c+42,(b+d)/2),text=f'{d-b:.1f}',rotation=90)

def piece(S,pid,x,y):
    p=BY[pid];a,b,c,d=p['g'].bounds;X=xf(S,x-a/S.k,y-b/S.k)
    shape(S,p['g'],X);dimbox(S,p['g'],X)
    label(S,x+(c-a)/S.k/2,y+(d-b)/S.k+9,f"{pid}   {p['ar']}")
    label(S,x+(c-a)/S.k/2,y-18,f"{p['qty']}x   18 mm",2.5)
    return X

def rr(x0,y0,x1,y1,r):return box(x0+r,y0+r,x1-r,y1-r).buffer(r,quad_segs=12)

def ga(S):
    F=xf(S,105,188)
    shape(S,rr(-520,380,520,820,90),F)
    for s in (-1,1):
        shape(S,rr(s*435-115,30,s*435+115,570,90),F)
    shape(S,rr(-340,30,340,430,85),F)
    S.dim(F(-550,30),F(550,30),F(0,-80),text='1100')
    S.dim(F(-550,0),F(-550,820),F(-680,410),text='820',rotation=90)
    S.dim(F(340,0),F(340,430),F(620,215),text='430',rotation=90)
    label(S,105,280,'واجهة أمامية',3)
    side=xf(S,245,188)
    shape(S,rr(-70,30,730,570,95),side)
    shape(S,Polygon([(580,340),(630,780),(730,820),(850,800),(930,80),(860,30),(650,30)]).buffer(15).buffer(-15),side)
    S.dim(side(-70,0),side(930,0),side(430,-80),text='1000')
    label(S,285,280,'من الجنب',3)
    T=xf(S,105,157)
    # Plan below front view: depth projects downwards (first angle).
    Tp=lambda x,y:T(x,-y)
    shape(S,rr(-550,-70,550,930,100),Tp)
    shape(S,rr(-520,630,520,930,80),Tp,'THIN')
    shape(S,rr(-310,30,310,640,60),Tp,'THIN')
    for s in (-1,1): shape(S,rr(s*435-115,-40,s*435+115,600,65),Tp,'THIN')
    label(S,105,167,'مسقط من فوق',3)
    notes(S,['كل المقاسات هنا تقديرية من الصورة وليست مقاسات أصلية.',
             'المنتج كرسي واحد بالذراعين فقط. البوف خارج نطاق الشغل.',
             'القعدة صافي مقترح 600x590 وارتفاع الذراع 570.',
             'الظهر ثابت ومائل 12° عن الرأسي. مفيش دوران.',
             'اعمل عينة إسفنج وقماش قبل الجلد والاعتماد.'],y=157)
    label(S,105,35,'المقاسات بالمللي   طباعة A3 بنسبة 100%',2.8)
    S.line(S.P(55,24),S.P(155,24));label(S,105,17,'100 mm على الورقة = 1000 mm في الحقيقة',2.3)

def frame(S):
    # Orthographic frame projections from placements rather than separate guessed diagrams.
    F=xf(S,104,183); T=xf(S,104,151);R=xf(S,238,183)
    for p in M.placements():
        g=BY[p['id']]['g'];o,u,v=p['origin'],p['u'],p['v']
        pts=[]
        for a,b in g.exterior.coords:pts.append(tuple(o[j]+a*u[j]+b*v[j] for j in range(3)))
        for X,axes in ((F,(0,2)),(R,(1,2))):
            S.pline([X(q[axes[0]],q[axes[1]]) for q in pts],closed=True)
        S.pline([T(q[0],-q[1]) for q in pts],closed=True)
    label(S,105,275,'الشاسيه من قدام',3);label(S,280,275,'الشاسيه من الجنب',3)
    label(S,105,161,'الشاسيه من فوق',3)
    notes(S,['1 الأرضية عند منسوب 100 والوش فوق عند 118.',
             '2 الجنبين ثم الحيطان الداخلية وعوارض القعدة.',
             '3 الضلوع داخل الذراع ثم سطحي الذراع عند 450.',
             '4 ركب دعامات الضهر والرباط الخلفي ثم الضهر المائل.',
             '5 سطح القعدة عند 308 ووشه فوق عند 326.',
             '6 وصلات غرا وركنات خشب ومسامير. مفيش تعشيق.',
             'كل القطع نفس هندسة ملفات CNC والرندر.'],y=155)

def joints(S):
    X=xf(S,88,105)
    # foot section: exposed bought glide 40, timber block 60, deck 18.
    shape(S,box(-45,0,45,12),X);shape(S,box(-12,12,12,40),X)
    shape(S,box(-35,40,35,100),X);shape(S,box(-90,100,90,118),X)
    S.layer('HID');S.line(X(0,40),X(0,60));S.layer('VIS')
    S.dim(X(-35,40),X(35,40),X(0,25),text='70')
    S.dim(X(35,40),X(35,100),X(65,70),text='60',rotation=90)
    S.dim(X(-45,0),X(-45,40),X(-70,20),text='40',rotation=90)
    label(S,88,179,'قطاع الرجل والخشبة',3)
    Y=xf(S,215,120)
    shape(S,box(0,0,18,150),Y);shape(S,box(18,102,48,132),Y)
    shape(S,box(18,132,180,150),Y)
    label(S,260,209,'سندة سطح القعدة 30x30',3)
    notes(S,['4 أرجل M8 مركبة في خشب زان 70x70x60.',
             'ارتفاع الجزء الظاهر من الرجل 40. راجع العينة المشتراة.',
             'مراكز الأرجل x=±350 وy=90 أو 760 من قدام الأرضية.',
             'ثبّت كل خشبة بأربع مسامير 5x60 من فوق الأرضية.',
             'خرم إرشاد حسب الخشب والمسمار الفعلي قبل الربط.',
             'صامولة M8 من تحت الخشبة. ماتربطش في الكونتر بس.',
             'لكل جنب قضيبان 30x30 بطول 302 و304 بين العوارض.',
             'ركنات غرا 30x30x60 ومسامير 4x40 حسب التجميع.'],x=403,y=118)

def foam_sheet(S):
    X=xf(S,55,105)
    shape(S,box(0,0,610,18),X)
    shape(S,rr(0,18,610,122,35),X)
    S.dim(X(0,0),X(0,122),X(-45,60),text='122',rotation=90)
    S.dim(X(610,18),X(610,122),X(660,70),text='104',rotation=90)
    label(S,115,148,'القعدة 18 خشب + 104 إسفنج حتى منسوب 430',2.8)
    Y=xf(S,250,155)
    shape(S,box(0,0,150,18),Y);shape(S,rr(-40,18,210,120,35),Y)
    label(S,270,193,'الذراع 450 + 18 + 102 = 570',2.7)
    a=math.radians(M.P['back_angle']);B=xf(S,94,190)
    p=[(0,0),(480*math.sin(a),480*math.cos(a))]
    S.line(B(*p[0]),B(*p[1]));S.line(B(0,0),B(0,480))
    label(S,142,260,'ميل الضهر 12° واللوح طوله 480',2.8)
    notes(S,['أرقام F01 إلى F07 في قائمة الإسفنج مقاسات بلوكات خام.',
             'قص وشكل الإسفنج بالتدريج على الشاسيه.',
             'القعدة HR بكثافة مقترحة من 35 لـ 40 كجم/م³.',
             'الارتفاع 430 للقعدة من غير حمل. الصلابة تجرب بالعينة.',
             'طبقة داكرون خفيفة مع تعويض السمك أثناء النحت.',
             'غطي حروف الخشب ولا تسيب ركن حاد تحت الجلد.',
             'الشكل النهائي مرجع للتنجيد وليس باترون قص جلد.'],y=132)

def sewing(S):
    # Separate unscaled sewing map, never a leather cutting pattern.
    X=xf(S,111,163);T=lambda x,y:X(x,-y)
    shape(S,rr(-550,-70,550,930,100),T)
    for g in [rr(-520,630,520,930,80),rr(-310,150,310,640,55),rr(-340,-70,340,170,60)]:shape(S,g,T,'THIN')
    for s in (-1,1):shape(S,rr(s*435-115,-40,s*435+115,600,65),T,'THIN')
    for x,y,t in [(0,780,'L01'),(0,400,'L02'),(0,50,'L03'),(-435,200,'L04'),(435,200,'L05')]:label(S,111+x/10,163-y/10,t)
    label(S,110,185,'خريطة أجزاء الكسوة من فوق',3)
    notes(S,['L01 الضهر العريض. L02 وش القعدة. L03 المقدمة النازلة.',
             'L04 وL05 الذراعان ثابتان. لا توجد كسوة لبوف.',
             '1 اعمل العينة بقماش رخيص وعدل الراحة والشكل.',
             '2 خذ الباترون من الإسفنج النهائي بقماش باترون.',
             '3 سجل اتجاه الجلد والتمدد ورقم كل جزء يمين وشمال.',
             '4 زود سماح خياطة 12 مم بعد اختبار الماكينة والعينة.',
             '5 جرب الفواصل على القماش ثم قص الجلد الأسود.',
             '6 راجع التماثل والكرمشة وارتفاع القعدة بعد الشد.',
             'رسم الخريطة مرجع مواضع فقط وغير صالح لقص الجلد.'],y=251)

def build():
    for i,(num,title,k) in enumerate(ORDER,1):
        S=Sheet(k)
        label(S,212,278,title,4)
        if num=='BLC-001':ga(S)
        elif num=='BLC-100':frame(S)
        elif num=='BLC-101':
            piece(S,'BLC-101',39,83);piece(S,'BLC-105',255,101)
            notes(S,['الأرضية 900x850. سطح القعدة 600x660.',
                     '6 فتحات تهوية Ø30 في القعدة فقط.',
                     'مراكز التهوية x=±170 أو صفر، y=160 أو 490.',
                     'الخروم الإرشادية للمسامير على التجميع.'],x=403,y=88)
        elif num=='BLC-102':
            X=piece(S,'BLC-102',43,104);piece(S,'BLC-103',250,159)
            notes(S,['الجنب الخارجي نقطه y,z بالنسبة للأرض:',
                     '(0,118) (850,118) (850,738)',
                     '(790,738) (600,450) (0,450)',
                     'الجنبين نفس الشكل. قلب واحد يمين وواحد شمال.',
                     'الحائط الداخلي 660x332. مفيش مجاري.'],x=403,y=130)
        elif num=='BLC-103':
            piece(S,'BLC-104',46,184);piece(S,'BLC-107',261,148)
            notes(S,['عوارض القعدة 3 قطع 600x190.',
                     'مواقع العوارض y=0 و320 و642. التخانة 18.',
                     'ضلوع الذراع 6 قطع 114x332.',
                     'كل ذراع 3 ضلوع عند y=0 و290 و582.',
                     'ركب الضلوع بركنات غرا وربط قبل إغلاق الذراع.'],x=403,y=124)
        elif num=='BLC-104':
            piece(S,'BLC-108',43,153);piece(S,'BLC-106',285,142)
            notes(S,['الضهر 864x480 و6 فتحات تهوية Ø30.',
                     'مراكز التهوية x=±250 أو صفر وطول=130 أو 320.',
                     'سطح الذراع 150x600 قطعتان.',
                     'الضهر راكب بين الجنبين على دعاماته بميل 12°.',
                     'صنفر الحروف R3 قبل الإسفنج.'],x=403,y=120)
        elif num=='BLC-105':
            piece(S,'BLC-109',46,133);piece(S,'BLC-110',181,203)
            notes(S,['الدعامة 172x532 وعددها 3 على مستوى x=',
                     'من -300 لـ -282 ومن -9 لـ 9 ومن 282 لـ 300.',
                     'الحرف المائل يلامس ظهر اللوح عند ميل 12°.',
                     'ركب قضيب زان 30x30 بطول تقريبي 340 بجنب الميل.',
                     'قص طول القضيب على الطبيعة وثبته في الدعامة.',
                     'الرباط الخلفي 864x132 عند y=832 إلى 850.',
                     'الملفات CNC هي المرجع الكامل لشكل الدعامة.'],x=403,y=170)
        elif num=='BLC-200':joints(S)
        elif num=='BLC-300':foam_sheet(S)
        else:sewing(S)
        S.frame(dict(owner=M.OWNER,status=M.STATUS,drawn='CADCraft',approved='',date=M.ISSUE_DATE,
                     rev=M.REVISION,sheet=f'{i}/{len(ORDER)}',scale=f'1:{k}',qty='1',tol='±1 mm خشب',
                     material='كونتر 18 + إسفنج + جلد',finish='جلد أسود',title=title,number=num,product='كرسي جلد أسود واحد فقط'))
        errors=S.export(num,str(M.ROOT/'drawings/dxf'),str(M.ROOT/'drawings/pdf'))
        if errors:raise RuntimeError(errors)
        subprocess.run(['pdftoppm','-r','100','-png','-singlefile',str(M.ROOT/'drawings/pdf'/(num+'.pdf')),str(M.ROOT/'previews'/num)],check=True)
    pdfs=[str(M.ROOT/'drawings/pdf'/(n+'.pdf')) for n,_,_ in ORDER]
    subprocess.run(['qpdf','--empty','--pages',*pdfs,'--',str(M.ROOT/'BLC_drawing-set_rev-A.pdf')],check=True)

if __name__=='__main__':build()
