"""Run with Blender --background --python src/render3d.py.

Frame meshes use model.py's exact CNC outlines, holes and 3D placements.
Upholstery is an illustrative sculpting envelope, not a leather pattern.
"""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1]
MODEL=json.loads((ROOT/'build/model.json').read_text());P=MODEL['dimensions_mm']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=32
scene.cycles.use_denoising=True;scene.cycles.device='CPU'
scene.render.resolution_x=1300;scene.render.resolution_y=1050;scene.render.resolution_percentage=100
scene.world.color=(0.22,0.22,0.22)
scene.view_settings.view_transform='AgX'
frame=[];timber=[];finished=[];seams=[]

def mat(name,color,roughness=.4):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=roughness
    return m
ply=mat('18 mm plywood',(0.52,.32,.14),.6)
wood=mat('Beech cleats',(.69,.45,.25),.6)
metal=mat('Bought foot',(.045,.045,.045),.4)
leather=mat('Black leather',(.012,.014,.017),.32)
bs=leather.node_tree.nodes.get('Principled BSDF');bs.inputs['Coat Weight'].default_value=.18
noise=leather.node_tree.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=420
noise.inputs['Detail'].default_value=3
bump=leather.node_tree.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.16;bump.inputs['Distance'].default_value=.0007
leather.node_tree.links.new(noise.outputs['Fac'],bump.inputs['Height']);leather.node_tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
thread=mat('Leather seam',(.022,.024,.025),.55)

def box(name,center,size,material,group,bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=tuple(v/1000 for v in center));o=bpy.context.object;o.name=name
    o.dimensions=tuple(v/1000 for v in size);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new('Soft rounded profile','BEVEL');mod.width=bevel/1000;mod.segments=8
        norm=o.modifiers.new('Smooth normals','WEIGHTED_NORMAL')
        for f in o.data.polygons:f.use_smooth=True
    group.append(o);return o

for i,p in enumerate(json.loads((ROOT/'build/frames3d.json').read_text())):
    u=Vector(p['u']);v=Vector(p['v']);n=u.cross(v);org=Vector(p['origin']);t=p['t']
    verts=[];faces=[];ids={}
    def vertex(a,b,z):
        key=(round(a,6),round(b,6),z)
        if key not in ids:
            ids[key]=len(verts);q=(org+u*a+v*b+n*z)/1000;verts.append(tuple(q))
        return ids[key]
    for tri in p['triangles']:
        faces.append(tuple(vertex(a,b,0) for a,b in reversed(tri)))
        faces.append(tuple(vertex(a,b,t) for a,b in tri))
    for ring in p['rings']:
        for a,b in zip(ring,ring[1:]):faces.append((vertex(*a,0),vertex(*b,0),vertex(*b,t),vertex(*a,t)))
    me=bpy.data.meshes.new(p['id']);me.from_pydata(verts,[],faces);me.update()
    o=bpy.data.objects.new(f"{p['id']}_{i+1:02d}",me);bpy.context.collection.objects.link(o);o.data.materials.append(ply)
    mod=o.modifiers.new('Edge easing illustrative','BEVEL');mod.width=.0008;mod.segments=1
    o['part_id']=p['id'];o['source']='CNC geometry model.py';frame.append(o)

for x in (-350,350):
    for y in (90,760):
        box('BLC-T01 foot block',(x,y,70),(70,70,60),wood,timber,2)
        box('M8 bought glide',(x,y,20),(65,65,40),metal,timber,8)
for x in (-285,285):
    for y,l in ((169,302),(490,304)):box('BLC-T02 seat cleat',(x,y,293),(30,l,30),wood,timber,1)
angle=math.radians(P['back_angle'])
for x in (-315,24,315):
    o=box('BLC-T04 back cleat',(x,690+170*math.sin(angle)+15*math.cos(angle),308+170*math.cos(angle)-15*math.sin(angle)),(30,30,340),wood,timber,1)
    o.rotation_euler.x=-angle

# Lower bodies leave a shadow gap, with paired arm caps and a single wide back.
for s in (-1,1):
    box(f'Leather arm body {s}',(s*415,315,275),(270,740,490),leather,finished,90)
    box(f'Leather arm crown {s}',(s*435,230,519),(230,430,102),leather,finished,48)
box('Leather waterfall seat front',(0,50,225),(680,240,390),leather,finished,95)
box('Leather seat cushion',(0,335,378),(620,610,104),leather,finished,50)
box('Leather lower back body',(0,785,290),(1000,290,520),leather,finished,95)
box('Leather broad back',(0,780,615),(1040,300,410),leather,finished,115)

def seam(name,points):
    c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=2;c.bevel_depth=.0013;c.bevel_resolution=3
    sp=c.splines.new('POLY');sp.points.add(len(points)-1)
    for p,q in zip(sp.points,points):p.co=(*[a/1000 for a in q],1)
    o=bpy.data.objects.new(name,c);bpy.context.collection.objects.link(o);o.data.materials.append(thread);seams.append(o)

def rounded_loop(cx,cy,z,w,d,r):
    pts=[]
    for x,y,a in [(cx+w/2-r,cy+d/2-r,0),(cx-w/2+r,cy+d/2-r,90),(cx-w/2+r,cy-d/2+r,180),(cx+w/2-r,cy-d/2+r,270)]:
        for i in range(17):
            th=math.radians(a+i*90/16);pts.append((x+r*math.cos(th),y+r*math.sin(th),z))
    return pts+[pts[0]]
seam('Seat perimeter piping',rounded_loop(0,335,407,590,585,55))
for s in (-1,1):seam('Arm seam',rounded_loop(s*435,230,548,195,395,50))
# Subtle shallow creases drawn on front leather face of the broad back.
for x in (-300,-120,140,320):
    seam('Back crease',[(x+5*math.sin(i/4),628-2*math.sin(i/5),500+i*5) for i in range(32)])

floor=mat('Warm studio floor',(.52,.47,.39),.85)
box('Studio floor',(0,350,-30),(200000,200000,50),floor,[],0)

def aim(obj,point):obj.rotation_euler=(Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,power,size):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size
    obj=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(obj);obj.location=pos;aim(obj,(0,.4,.4))
light('Large softbox',(-2.5,-2.5,3.7),450,3)
light('Leather highlight',(2.5,1.3,3.2),650,2)
light('Front fill',(2,-3,1.4),150,2)
camdata=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',camdata);bpy.context.collection.objects.link(cam)
scene.camera=cam;cam.location=(2.15,-2.8,1.75);aim(cam,(0,.42,.43));camdata.type='ORTHO';camdata.ortho_scale=1.9

def visible(obs,yes):
    for o in obs:o.hide_render=not yes;o.hide_set(not yes)
def render(name):scene.render.filepath=str(ROOT/'previews'/name);bpy.ops.render.render(write_still=True)

visible(frame,False);visible(timber,True);render('3D_BLC_finished.png')
visible(finished+seams,False);visible(frame,True);render('3D_BLC_frame.png')
# A real exploded frame, offsets saved in the Blender file as a second scene state JSON.
offsets={}
for o in frame:
    pid=o['part_id'];dz=0
    if pid in ('BLC-105','BLC-106'):dz=.23
    if pid=='BLC-108':dz=.32
    if pid in ('BLC-102','BLC-103'):o.location.x=.12 if o.name.endswith(('03','05')) else -.12
    o.location.z=dz;offsets[o.name]=list(o.location)
camdata.ortho_scale=2.15;aim(cam,(0,.42,.55));render('3D_BLC_exploded.png')
(ROOT/'build/exploded_offsets.json').write_text(json.dumps(offsets,indent=2))
for o in frame:o.location=(0,0,0)
camdata.ortho_scale=1.9;aim(cam,(0,.42,.43))
visible(finished+seams,True);visible(frame,False)
scene['status']='Estimated prototype, chair only. Hidden original construction not established.'
scene['dimensions_mm']='1100 W x 1000 D x 820 H; seat 430'
scene['render_note']='Upholstery is an illustrative envelope. Frame is exact CNC geometry.'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'models/BLC_chair_REV-A.blend'))
print('Saved chair-only finished, frame and exploded renders and native Blender model')
