"""Visual QA sheets from final PDFs and source DOCX. Internal previews only."""
import subprocess,math
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import model as M
ROOT=M.ROOT
RUNTIME=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python'
RENDER=Path.home()/'.codex/plugins/cache/openai-primary-runtime/documents/26.1013.11914/skills/documents/render_docx.py'

def contact(paths,name,cols=2,width=640):
    cells=[]
    for path in paths:
        im=Image.open(path).convert('RGB');h=round(im.height*width/im.width)
        im=im.resize((width,h));cell=Image.new('RGB',(width,h+30),'#dedbd4');cell.paste(im,(0,30))
        ImageDraw.Draw(cell).text((8,8),path.name,fill='black');cells.append(cell)
    H=max(c.height for c in cells);canvas=Image.new('RGB',(cols*width,math.ceil(len(cells)/cols)*H),'#bcb9b2')
    for i,c in enumerate(cells):canvas.paste(c,((i%cols)*width,(i//cols)*H))
    canvas.save(ROOT/'build/qa'/name)

def build():
    out=ROOT/'build/qa';out.mkdir(exist_ok=True)
    for name in ('00_START-HERE_guide_AR','01_CONFIRMATION_AR','docs/BLC_shop-guide_AR','00_RELEASE-NOTES_AR'):
        label=Path(name).name;dest=out/label;dest.mkdir(exist_ok=True)
        subprocess.run(['pdftoppm','-r','100','-png',str(ROOT/(name+'.pdf')),str(dest/'pdf')],check=True)
        # Required independent DOCX rendering, alongside WordCraft's final PDF render.
        qadir=ROOT/'build/docx_qa'/label
        if qadir.exists():
            import shutil
            shutil.rmtree(qadir)
        subprocess.run([str(RUNTIME),str(RENDER),str(ROOT/(name+'.docx')),'--output_dir',str(qadir),'--emit_pdf'],check=True,capture_output=True)
        pp=sorted(dest.glob('pdf-*.png'))
        contact(pp,label+'_pdf_contact.jpg',2,650)
        dp=sorted(qadir.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[1]))
        contact(dp,label+'_docx_contact.jpg',2,650)
    paths=sorted((ROOT/'previews').glob('BLC-*.png'))
    contact(paths,'drawings_contact.jpg',2,750)
    contact(sorted((ROOT/'cnc/BLC/preview').glob('*.png')),'cnc_contact.jpg',1,1050)
    print('QA contacts and all final PDF/DOCX pages are in build/qa and build/docx_qa')

if __name__=='__main__':build()
