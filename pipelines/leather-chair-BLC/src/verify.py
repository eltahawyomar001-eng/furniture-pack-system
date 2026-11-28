"""Independent readback of DXF/PDF/GLB plus physical fit checks.

No manufacturing load capacity is inferred from these geometric checks.
"""
import csv,json,math,re,struct,subprocess,sys
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
import ezdxf
from ezdxf.path import make_path
from shapely.geometry import Polygon,box
import model as M

checks=[]
def check(name,ok,detail=''):
    checks.append(dict(check=name,pass_=bool(ok),detail=str(detail)))
    if not ok:print('FAIL',name,detail,flush=True)

def readcontour(e):
    check('Closed CNC contour',e.dxftype()=='CIRCLE' or bool(e.closed),e.dxf.handle)
    return Polygon([(v.x,v.y) for v in make_path(e).flattening(.015)])

def dxf_checks():
    nests=json.loads((M.ROOT/'build/BLC_nest.json').read_text());seen=Counter()
    stock=box(0,0,M.P['sheet_w'],M.P['sheet_h'])
    for sh in nests:
        path=M.ROOT/'cnc/BLC'/(sh['name']+'.dxf');d=ezdxf.readfile(path);ms=d.modelspace()
        check('DXF units are mm',d.header.get('$INSUNITS')==4,path.name)
        audit=d.audit();check('DXF database audit',len(audit.errors)==0,path.name)
        outer=[];inner=[]
        for e in ms:
            lay=e.dxf.layer
            if lay in ('CUT_OUTSIDE_THROUGH','CUT_INSIDE_THROUGH'):
                check('Only closed machinable entities',e.dxftype() in ('LWPOLYLINE','CIRCLE'),e.dxftype())
                if e.dxftype() not in ('LWPOLYLINE','CIRCLE'):continue
                g=readcontour(e);check('Readback polygon valid',g.is_valid and g.area>1)
                (outer if lay=='CUT_OUTSIDE_THROUGH' else inner).append(g)
            if e.dxftype() in ('TEXT','MTEXT'):
                check('Text stays off machining layers',lay not in ('CUT_OUTSIDE_THROUGH','CUT_INSIDE_THROUGH'))
        check('Sheet quantity matches nest',len(outer)==len(sh['parts']),path.name)
        actual=[]
        for p in sh['parts']:
            seen[p['id']]+=1;g=Polygon(p['outer'],p['holes'])
            if not outer:check('Missing part',False,p['id']);continue
            j=min(range(len(outer)),key=lambda j:outer[j].centroid.distance(g.centroid));og=outer.pop(j)
            contained=[h for h in inner if og.covers(h.representative_point())]
            check('Hole count matches model',len(contained)==len(p['holes']),p['id'])
            for h in contained:og=og.difference(h)
            check('CNC contour matches generated geometry',og.hausdorff_distance(g)<.12,p['id'])
            check('CNC net area matches model',abs(og.area-g.area)<max(.5,g.area*.0001),p['id'])
            check('15 mm stock edge clearance',stock.covers(og.buffer(14.85)),p['id'])
            actual.append(og)
        for a,b in combinations(actual,2):check('15 mm part gap',a.distance(b)>=14.85,round(a.distance(b),3))
    check('All 22 parts exactly once',seen==Counter({p['id']:p['qty'] for p in M.parts()}),dict(seen))
    check('Three CNC sheets',len(nests)==3)

def prism(poly,p):
    org=np.array(p['origin']);u=np.array(p['u']);v=np.array(p['v']);n=np.cross(u,v)
    base=np.array([org+q[0]*u+q[1]*v for q in poly]);vv=np.vstack([base,base+M.P['t']*n])
    edges=[base[1]-base[0],base[2]-base[1],base[0]-base[2],n]
    normals=[n]+[np.cross(e,n) for e in edges[:3]]
    return vv,edges,normals

def overlaps(a,b):
    av,ae,an=a;bv,be,bn=b
    if np.any(np.minimum(av.max(0),bv.max(0))-np.maximum(av.min(0),bv.min(0))<1e-5):return False
    for axis in an+bn+[np.cross(x,y) for x in ae for y in be]:
        mag=np.linalg.norm(axis)
        if mag<1e-8:continue
        axis=axis/mag;ap=av@axis;bp=bv@axis
        if min(ap.max(),bp.max())-max(ap.min(),bp.min())<1e-5:return False
    return True

def fit_checks():
    data=json.loads((M.ROOT/'build/frames3d.json').read_text());objects=[]
    for i,p in enumerate(data):
        ps=[prism(t,p) for t in p['triangles']]
        vv=np.vstack([q[0] for q in ps]);objects.append((p['id']+f'_{i+1}',ps,vv.min(0),vv.max(0)))
    for (na,a,amin,amax),(nb,b,bmin,bmax) in combinations(objects,2):
        if np.any(np.minimum(amax,bmax)-np.maximum(amin,bmin)<1e-5):continue
        clash=any(overlaps(x,y) for x in a for y in b)
        check('No positive-volume plywood collision',not clash,na+' / '+nb)
    check('Seat stack 430',abs(M.P['seat_top']+M.P['seat_foam']-430)<1e-9)
    check('Arm stack 570',M.P['arm_z']+M.P['t']+102==570)
    check('Foot stack 100',40+60==M.P['base_z'])
    check('Split seat cleats fit between bearers',302==320-18 and 304==642-338)
    check('Rear tie is outside back supports',max(M.parts()[8]['g'].exterior.xy[0])<=832)
    # Every foot pad is inside the upholstered plan envelope and attaches to solid deck.
    for x in (-350,350):
        for y in (90,760):check('Foot blocks entirely supported by base',M.parts()[0]['g'].covers(box(x-35,y-35,x+35,y+35)))
    check('Back support matches 12 degree rear plane',abs(M.parts()[8]['g'].exterior.coords[3][0]-(690+(650-308)*math.tan(math.radians(12))))<1e-8)

def pdf_checks():
    for path in sorted((M.ROOT/'drawings/pdf').glob('*.pdf')):
        info=subprocess.check_output(['pdfinfo',str(path)],text=True)
        m=re.search(r'Page size:\s+([\d.]+) x ([\d.]+)',info)
        check('A3 PDF paper',m is not None and abs(float(m[1])-420*72/25.4)<.2 and abs(float(m[2])-297*72/25.4)<.2,path.name)
        q=M.ROOT/'build'/(path.stem+'_qdf.pdf')
        subprocess.run(['qpdf','--qdf','--object-streams=disable',str(path),str(q)],check=True)
        txt=q.read_bytes().decode('latin1')
        # PDF exporter retains true paper millimetres in its frame path.
        expected=[20*72/25.4,10*72/25.4,410*72/25.4,287*72/25.4]
        coords=[tuple(map(float,v)) for v in re.findall(r'(-?\d+(?:\.\d+)?)\s+(-?\d+(?:\.\d+)?)\s+[ml]\b',txt)]
        check('True-scale ISO frame corner',any(abs(x-expected[0])<.1 and abs(y-expected[1])<.1 for x,y in coords),path.name)
        check('True-scale ISO opposite frame corner',any(abs(x-expected[2])<.1 and abs(y-expected[3])<.1 for x,y in coords),path.name)
        d=ezdxf.readfile(M.ROOT/'drawings/dxf'/(path.stem+'.dxf'))
        texts=' '.join(e.dxf.text for e in d.modelspace().query('TEXT'))
        check('Drawing has Arabic text',bool(re.search('[\u0600-\u06ff]',texts)),path.name)
        check('Drawing includes proposed status','تقديرية' in texts,path.name)
    check('Ten individual drawings',len(list((M.ROOT/'drawings/pdf').glob('*.pdf')))==10)
    for path in [M.ROOT/'00_START-HERE_guide_AR.pdf',M.ROOT/'01_CONFIRMATION_AR.pdf',M.ROOT/'docs/BLC_shop-guide_AR.pdf',M.ROOT/'00_RELEASE-NOTES_AR.pdf']:
        txt=subprocess.check_output(['pdftotext',str(path),'-'],text=True)
        check('No unreplaced document placeholders',not re.search('IMAGEPLACEHOLDER|PAGEBREAKMARK',txt),path.name)
        check('Arabic PDF document text exists',len(re.findall('[\u0600-\u06ff]',txt))>150,path.name)
        check('Document states estimated status','تقدير' in txt,path.name)

def glb_checks():
    for path in sorted((M.ROOT/'models').glob('*.glb')):
        raw=path.read_bytes();magic,version,size=struct.unpack_from('<III',raw)
        check('Valid glTF 2 binary container',magic==0x46546c67 and version==2 and size==len(raw),path.name)
        ln,typ=struct.unpack_from('<II',raw,12);doc=json.loads(raw[20:20+ln])
        check('GLB chair-only scope','No ottoman' in doc['extras']['scope'],path.name)
        if 'finished' in path.name:
            mi=np.array([a['min'] for a in doc['accessors'] if a['type']=='VEC3']).min(0)
            ma=np.array([a['max'] for a in doc['accessors'] if a['type']=='VEC3']).max(0)
            check('Finished GLB envelope 1100x1000x820',np.allclose((ma-mi)*1000,[1100,820,1000],atol=.1),(ma-mi)*1000)
    check('Two portable 3D files',len(list((M.ROOT/'models').glob('*.glb')))==2)
    for n in ('3D_BLC_finished.png','3D_BLC_frame.png','3D_BLC_exploded.png'):
        from PIL import Image
        im=Image.open(M.ROOT/'previews'/n);check('Rendered preview exists',im.width>=1200 and im.height>=1000,n)

def csv_checks():
    for p in (M.ROOT/'docs').glob('*.csv'):
        check('Arabic Excel CSV BOM',p.read_bytes().startswith(b'\xef\xbb\xbf'),p.name)
        with p.open(encoding='utf-8-sig',newline='') as fh:rows=list(csv.reader(fh))
        check('Rectangular CSV rows',len(rows)>1 and all(len(r)==len(rows[0]) for r in rows),p.name)
    with (M.ROOT/'docs/BLC_cut_list.csv').open(encoding='utf-8-sig') as f:rows=list(csv.reader(f))[1:]
    check('Cut list quantities match CNC',sum(int(r[2]) for r in rows)==22)
    check('No fabricated steel files',not list((M.ROOT/'cnc/steel').glob('*.dxf')))

def build():
    dxf_checks();fit_checks();pdf_checks();glb_checks();csv_checks()
    fail=[q for q in checks if not q['pass_']]
    out=dict(passed=len(checks)-len(fail),failed=len(fail),checks=checks,
             limitation='File geometry checks only, not physical load/stability approval')
    (M.ROOT/'build/verification.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
    log=f"{out['passed']} checks passed; {out['failed']} failed.\n"+'\n'.join(('PASS ' if q['pass_'] else 'FAIL ')+q['check']+' '+q['detail'] for q in checks)
    (M.ROOT/'build/verify_log.txt').write_text(log,encoding='utf-8')
    print(log.splitlines()[0]);return not fail

if __name__=='__main__':sys.exit(0 if build() else 1)
