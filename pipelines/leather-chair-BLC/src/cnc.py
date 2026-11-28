"""Deterministic conservative rectangular nesting + original CADCraft export."""
import json, math, subprocess
from shapely import affinity
import model as M
from cad import call,ex,run,pt,bidi
from geom import fit_arcs

def contour(g):
    def line(ring):
        vs=fit_arcs(list(ring.coords))
        return ex('pline',vertices=[dict(p=[round(x,4),round(y,4)],bulge=round(b,8)) for x,y,b in vs],closed=True)
    out=[ex('layer.current',name='CUT_OUTSIDE_THROUGH'),line(g.exterior)]
    for h in g.interiors: out += [ex('layer.current',name='CUT_INSIDE_THROUGH'),line(h)]
    return out

def nest():
    """Shelf packing is less compact than shape packing but fully repeatable."""
    gap=M.P['gap']; W=M.P['sheet_w']; H=M.P['sheet_h']
    items=[]
    for p in M.parts():
        for i in range(p['qty']): items.append((p,i+1))
    items.sort(key=lambda q:-max(q[0]['g'].bounds[2]-q[0]['g'].bounds[0],q[0]['g'].bounds[3]-q[0]['g'].bounds[1]))
    sheets=[]
    for p,num in items:
        g=p['g']; chosen=None
        for si,sh in enumerate(sheets):
            for shelf in sh['shelves']:
                for rot in (0,90):
                    gr=affinity.rotate(g,rot,origin=(0,0));x0,y0,x1,y1=gr.bounds
                    w,h=x1-x0,y1-y0
                    if h<=shelf['h']+1e-6 and shelf['x']+w<=W-gap:
                        chosen=(si,shelf,gr,x0,y0,w,h,rot);break
                if chosen: break
            if chosen:break
            y=gap+sum(s['h']+gap for s in sh['shelves'])
            for rot in (0,90):
                gr=affinity.rotate(g,rot,origin=(0,0));x0,y0,x1,y1=gr.bounds;w,h=x1-x0,y1-y0
                if y+h<=H-gap and w<=W-2*gap:
                    shelf=dict(x=gap,y=y,h=h);sh['shelves'].append(shelf)
                    chosen=(si,shelf,gr,x0,y0,w,h,rot);break
            if chosen:break
        if not chosen:
            gr=g;x0,y0,x1,y1=gr.bounds;w,h=x1-x0,y1-y0
            if h>H-2*gap: gr=affinity.rotate(g,90,origin=(0,0));x0,y0,x1,y1=gr.bounds;w,h=x1-x0,y1-y0
            assert w<=W-2*gap and h<=H-2*gap
            shelf=dict(x=gap,y=gap,h=h);sheets.append(dict(shelves=[shelf],parts=[]))
            chosen=(len(sheets)-1,shelf,gr,x0,y0,w,h,0)
        si,shelf,gr,x0,y0,w,h,rot=chosen
        placed=affinity.translate(gr,shelf['x']-x0,shelf['y']-y0)
        sheets[si]['parts'].append(dict(id=p['id'],instance=num,ar=p['ar'],g=placed))
        shelf['x']+=w+gap
    return sheets

def build():
    sheets=nest(); data=[]
    out=M.ROOT/'cnc/BLC'; (out/'preview').mkdir(parents=True,exist_ok=True)
    for i,sh in enumerate(sheets,1):
        name=f'BLC_ply18_sheet-{i}-of-{len(sheets)}'
        cs=[call('new_drawing',metric=True),ex('units',insunits=4)]
        for n,c in [('CUT_OUTSIDE_THROUGH',1),('CUT_INSIDE_THROUGH',5),('MARK_NO_CUT',3),('LABELS',8),('SHEET',9)]: cs += [ex('layer.new',name=n,color=c)]
        cs += [ex('layer.current',name='SHEET'),ex('rectang',p1=[0,0],p2=[M.P['sheet_w'],M.P['sheet_h']])]
        rec=[]
        for p in sh['parts']:
            cs+=contour(p['g']); rp=p['g'].representative_point()
            cs += [ex('layer.current',name='LABELS'),ex('text',at=[rp.x,rp.y],height=15,text=f"{p['id']} / {p['instance']}",justify='MC')]
            rec.append(dict(id=p['id'],instance=p['instance'],outer=list(p['g'].exterior.coords),holes=[list(h.coords) for h in p['g'].interiors]))
        cs += [ex('layer.current',name='LABELS'),ex('text',at=[1220,-35],height=21,text=bidi('للعينة فقط مقاسات تقديرية كرسي واحد نسخة A'),justify='MC'),
               ex('text',at=[1220,-65],height=17,text='18 mm ply | 2440x1220 | net contours | 6 mm tool | holes first | LABELS/SHEET NO CUT',justify='MC'),
               call('save',path=str(out/(name+'.dxf')))]
        # Keep CAM layer colours in DXF; publish a legible white paper preview.
        for layer in ('CUT_OUTSIDE_THROUGH','CUT_INSIDE_THROUGH','MARK_NO_CUT','LABELS','SHEET'):
            cs.append(ex('layer.set',name=layer,color=7))
        print_pdf=M.ROOT/'build'/(name+'_print.pdf')
        cs.append(ex('exportpdf',path=str(print_pdf),paper='A3',landscape=True,scale='1:7',fit=False,
                     window=[[-100,-400],[2840,1679]],lineweights=True))
        errors=run(name,cs)
        if errors: raise RuntimeError(errors)
        subprocess.run(['pdftoppm','-r','130','-png','-singlefile',str(print_pdf),str(out/'preview'/name)],check=True)
        data.append(dict(name=name,parts=rec))
    (M.ROOT/'build/BLC_nest.json').write_text(json.dumps(data,indent=2))
    # This chair has no fabricated swivel or mechanism. Do not send old steel files.
    (M.ROOT/'cnc/steel/README.txt').write_text('BLC chair only: no fabricated steel or laser DXF is required.\nBuy four M8 feet and mating inserts. See BLC-200 and purchasing_list.csv.\nDo not reuse the BWL/PTL swivel steel files from the parent project.\n',encoding='utf-8')
    print('CNC:',len(sheets),'sheets; 22 plywood parts; no footstool')

if __name__=='__main__': build()
