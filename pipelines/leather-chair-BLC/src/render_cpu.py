"""GPU-free mesh renderer and portable glTF export. Does not edit the photo.

Exact frame geometry from frames3d.json; proposed upholstery envelope uses
superellipsoid meshes. Rasterizes 3D triangles on CPU with a depth buffer.
"""
import json,math,struct
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import model as M
ROOT=M.ROOT
meshes=[]

def add(name,verts,faces,color,kind):
    meshes.append(dict(name=name,v=np.array(verts,dtype=float),f=np.array(faces,dtype=int),color=color,kind=kind))

def cushion(name,center,size,r=.42,kind='leather',color=(.045,.05,.056)):
    # Parametric superellipsoid with a round rectangular profile.
    verts=[];faces=[];ny=32;nx=64
    sp=lambda a: math.copysign(abs(a)**r,a)
    for j in range(ny+1):
        lat=-math.pi/2+math.pi*j/ny
        for i in range(nx):
            lon=2*math.pi*i/nx
            p=[sp(math.cos(lat))*sp(math.cos(lon)),sp(math.cos(lat))*sp(math.sin(lon)),sp(math.sin(lat))]
            verts.append([center[k]+size[k]/2*p[k] for k in range(3)])
    for j in range(ny):
        for i in range(nx):
            a=j*nx+i;b=j*nx+(i+1)%nx;c=(j+1)*nx+i;d=(j+1)*nx+(i+1)%nx
            faces.extend([(a,b,d),(a,d,c)])
    add(name,verts,faces,color,kind)

def frame():
    for i,p in enumerate(json.loads((ROOT/'build/frames3d.json').read_text())):
        u=np.array(p['u']);v=np.array(p['v']);n=np.cross(u,v);org=np.array(p['origin']);t=p['t']
        vv=[];ff=[];ids={}
        def ix(a,b,z):
            key=(a,b,z)
            if key not in ids: ids[key]=len(vv);vv.append(org+a*u+b*v+z*n)
            return ids[key]
        for tri in p['triangles']:
            ff.append([ix(a,b,0) for a,b in reversed(tri)])
            ff.append([ix(a,b,t) for a,b in tri])
        for ring in p['rings']:
            for (a,b),(c,d) in zip(ring,ring[1:]):
                w=[ix(a,b,0),ix(c,d,0),ix(c,d,t),ix(a,b,t)];ff.extend([w[:3],[w[0],w[2],w[3]]])
        add(f"{p['id']}_{i+1}",vv,ff,(.64,.43,.23),'frame')
    for x in (-350,350):
        for y in (90,760):
            cushion('Beech foot block',(x,y,70),(70,70,60),.12,'timber',(.72,.5,.3))
            cushion('M8 glide',(x,y,20),(65,65,40),.35,'foot',(.06,.065,.07))
    for x in (-285,285):
        for y,l in ((169,302),(490,304)):cushion('Seat edge cleat',(x,y,293),(30,l,30),.12,'timber',(.72,.5,.3))
    a=math.radians(M.P['back_angle'])
    for x in (-315,24,315):
        cushion('Back support cleat',(0,0,0),(30,30,340),.12,'timber',(.72,.5,.3))
        ob=meshes[-1];ob['v']=ob['v']@np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])+[x,690+170*math.sin(a)+15*math.cos(a),308+170*math.cos(a)-15*math.sin(a)]

def upholstery():
    for s in (-1,1):
        cushion('Fixed arm body '+str(s),(s*415,315,275),(270,740,490))
        cushion('Arm crown '+str(s),(s*435,230,519),(230,430,102),.48)
    cushion('Waterfall front',(0,50,225),(680,240,390),.48)
    cushion('Seat cushion',(0,335,378),(620,610,104),.5)
    cushion('Upholstered lower back body',(0,785,290),(1000,290,520),.35)
    cushion('Broad padded back',(0,780,615),(1040,300,410),.45)

def export_glb(path,selected):
    buf=bytearray();views=[];acc=[];nodes=[];mm=[];materials=[]
    def data(arr,component,count,typ,mini=None,maxi=None,target=None):
        while len(buf)%4:buf.append(0)
        start=len(buf);buf.extend(arr.tobytes());vi=len(views)
        view=dict(buffer=0,byteOffset=start,byteLength=len(buf)-start)
        if target:view['target']=target
        views.append(view);a=dict(bufferView=vi,componentType=component,count=count,type=typ)
        if mini is not None:a.update(min=mini,max=maxi)
        acc.append(a);return len(acc)-1
    for ob in selected:
        # glTF Y-up: world x,y,z -> x,z,-y, metres.
        v=ob['v'][:,[0,2,1]].astype('<f4')*.001;v[:,2]*=-1
        fi=ob['f'].astype('<u4').reshape(-1)
        pos=data(v,5126,len(v),'VEC3',v.min(0).tolist(),v.max(0).tolist(),34962)
        idx=data(fi,5125,len(fi),'SCALAR',target=34963)
        materials.append(dict(name=ob['kind'],doubleSided=True,pbrMetallicRoughness=dict(baseColorFactor=[*ob['color'],1],metallicFactor=0,roughnessFactor=.4 if ob['kind']=='leather' else .75)))
        mm.append(dict(name=ob['name'],primitives=[dict(attributes=dict(POSITION=pos),indices=idx,material=len(materials)-1)]))
        nodes.append(dict(name=ob['name'],mesh=len(mm)-1))
    doc=dict(asset=dict(version='2.0',generator='BLC Craft Suite model.py CPU mesh export'),scene=0,
             scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=mm,materials=materials,
             buffers=[dict(byteLength=len(buf))],bufferViews=views,accessors=acc,
             extras=dict(status='Estimated prototype',scope='Chair only. No ottoman.',dimensions_mm=[1100,1000,820]))
    js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*((-len(js))%4);buf+=b'\x00'*((-len(buf))%4)
    path.write_bytes(struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf)

def render(name,selected,explode=False):
    W,H=1400,1180
    direction=np.array([1.65,-2.6,1.48]);direction/=np.linalg.norm(direction)
    right=np.cross([0,0,1],direction);right/=np.linalg.norm(right)
    up=np.cross(direction,right);up/=np.linalg.norm(up)
    camera=np.stack([right,up,direction],axis=1)
    scale=.67 if explode else .73
    center=np.array([0,420,510 if explode else 420])
    depth=np.full((H,W),-1e30);pix=np.zeros((H,W,3),float)
    # Ground palette and soft contact shadow generated as part of the scene.
    ground=np.zeros((H,W,3),np.uint8);ground[:]=[225,221,211]
    shadow=Image.new('L',(W,H),0);dr=ImageDraw.Draw(shadow)
    dr.ellipse((260,740,1180,1100),fill=90);shadow=shadow.filter(ImageFilter.GaussianBlur(55))
    pix[:]=ground*(1-np.array(shadow)[:,:,None]/500)
    light=np.array([-.45,-.65,.95]);light/=np.linalg.norm(light)
    halfway=light+direction;halfway/=np.linalg.norm(halfway)
    for ob in selected:
        vv=ob['v'].copy()
        if explode and ob['kind']=='frame':
            if ob['name'].startswith(('BLC-105','BLC-106')):vv[:,2]+=220
            if ob['name'].startswith('BLC-108'):vv[:,2]+=350
            if ob['name'].startswith(('BLC-102','BLC-103')):vv[:,0]+=100 if np.mean(vv[:,0])>0 else -100
        proj=(vv-center)@camera
        xy=np.column_stack([proj[:,0]*scale+W/2,-proj[:,1]*scale+H*.56]);zz=proj[:,2]
        faces=ob['f'];tris=vv[faces]
        ns=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0]);lens=np.linalg.norm(ns,axis=1)
        valid=lens>1e-9;ns[valid]/=lens[valid,None]
        smooth=ob['kind'] in ('leather','foot','timber')
        vn=np.zeros_like(vv)
        if smooth:
            for j in range(3):np.add.at(vn,faces[:,j],ns)
            vn/=np.maximum(np.linalg.norm(vn,axis=1)[:,None],1e-9)
        color=np.array(ob['color'])*255
        for fi,inds in enumerate(faces):
            if not valid[fi]:continue
            p=xy[inds];z=zz[inds]
            x0=max(0,int(math.floor(p[:,0].min())));x1=min(W-1,int(math.ceil(p[:,0].max())))
            y0=max(0,int(math.floor(p[:,1].min())));y1=min(H-1,int(math.ceil(p[:,1].max())))
            if x1<x0 or y1<y0:continue
            a,b,c=p;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-8:continue
            yy,xx=np.mgrid[y0:y1+1,x0:x1+1]
            w0=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
            w1=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;w2=1-w0-w1
            dz=w0*z[0]+w1*z[1]+w2*z[2]
            mask=(w0>=-1e-7)&(w1>=-1e-7)&(w2>=-1e-7)&(dz>depth[y0:y1+1,x0:x1+1])
            if not mask.any():continue
            if smooth:
                nn=w0[:,:,None]*vn[inds[0]]+w1[:,:,None]*vn[inds[1]]+w2[:,:,None]*vn[inds[2]]
                nn/=np.maximum(np.linalg.norm(nn,axis=2)[:,:,None],1e-8)
            else:nn=np.broadcast_to(ns[fi],(*w0.shape,3))
            diffuse=np.maximum(0,nn@light)
            # A broad highlight gives the black upholstery its leather-like form.
            spec=np.maximum(0,nn@halfway)**28*(72 if ob['kind']=='leather' else 8)
            rgb=color*(.50+.85*diffuse[:,:,None])+spec[:,:,None]
            if ob['kind']=='leather':
                grain=((xx*17+yy*29)%11-5)*.12;rgb+=grain[:,:,None]
            target=pix[y0:y1+1,x0:x1+1];target[mask]=rgb[mask]
            depth[y0:y1+1,x0:x1+1][mask]=dz[mask]
    img=Image.fromarray(np.uint8(np.clip(pix,0,255)))
    draw=ImageDraw.Draw(img)
    fontpath='/System/Library/Fonts/Supplemental/Arial.ttf'
    font=ImageFont.truetype(fontpath,25);small=ImageFont.truetype(fontpath,19)
    title='BLC  /  CHAIR ONLY'
    draw.text((55,45),title,font=font,fill=(40,39,35))
    draw.text((55,84),'ESTIMATED PROTOTYPE  |  1100 W x 1000 D x 820 H mm  |  Seat 430 mm',font=small,fill=(90,87,80))
    caption='Exploded assembly reference' if explode else ('Proposed upholstered appearance' if 'finished' in name else 'Frame from exact CNC geometry')
    draw.text((55,H-65),caption+'  /  REV A',font=small,fill=(65,62,55))
    img.save(ROOT/'previews'/name)
    print('Rendered',name,flush=True)

def build():
    frame();upholstery()
    final=[x for x in meshes if x['kind'] in ('leather','foot')]
    raw=[x for x in meshes if x['kind']!='leather']
    export_glb(ROOT/'models/BLC_chair_finished_REV-A.glb',final)
    export_glb(ROOT/'models/BLC_chair_frame_REV-A.glb',raw)
    render('3D_BLC_finished.png',final)
    render('3D_BLC_frame.png',raw)
    render('3D_BLC_exploded.png',raw,True)
    (ROOT/'build/renderer_note.txt').write_text('Blender 5.2.2 crashes before Python in the Metal startup check on this host.\nPreviews and GLB models generated with src/render_cpu.py from model.py.\nBlender authoring script retained as src/render3d.py. No .blend file was generated.\n')

if __name__=='__main__':build()
