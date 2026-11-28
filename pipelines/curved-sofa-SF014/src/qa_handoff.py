"""Render all new recipient guides for visual inspection, without touching assets."""
import subprocess,math,json
from pathlib import Path
from PIL import Image,ImageDraw
from handoff import ROOT

def build():
    out=ROOT/'build/handoff/qa';out.mkdir(exist_ok=True)
    allpages=[]
    for p in sorted((ROOT/'build/handoff').glob('*.pdf')):
        d=out/p.stem;d.mkdir(exist_ok=True)
        subprocess.run(['pdftoppm','-r','100','-png',str(p),str(d/'page')],check=True)
        for q in sorted(d.glob('page-*.png')):allpages.append((p.stem+'/'+q.name,q))
    for start in range(0,len(allpages),4):
        group=allpages[start:start+4];cells=[]
        for label,p in group:
            im=Image.open(p).convert('RGB');w=750;h=round(im.height*w/im.width)
            cell=Image.new('RGB',(w,h+30),'#e2dfd7');cell.paste(im.resize((w,h)),(0,30))
            ImageDraw.Draw(cell).text((8,8),label,fill='black');cells.append(cell)
        H=max(c.height for c in cells);canvas=Image.new('RGB',(1500,H*math.ceil(len(cells)/2)),'#bab7af')
        for i,c in enumerate(cells):canvas.paste(c,((i%2)*750,(i//2)*H))
        canvas.save(out/f'contact_{start//4+1:02d}.jpg')
    (out/'pages.json').write_text(json.dumps([str(p) for _,p in allpages],indent=2))
    print('Rendered',len(allpages),'pages for recipient guide visual QA')

if __name__=='__main__':build()
