"""BLC chair only. Proposed prototype, never measured from the photograph.

Coordinates mm: x across, y front to rear, z up from floor. Geometry in this
file feeds CADCraft, CNC, lists and Blender. No ottoman or swivel mechanism.
"""
import math
from pathlib import Path
from shapely.geometry import box, Polygon, Point

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'A'
ISSUE_DATE = '2026-10-18'
OWNER = 'صاحب المشروع'
STATUS = 'مقاسات تقديرية للعينة'
P = dict(W=1100., D=1000., H=820., seat_h=430., seat_w=600.,
         seat_d=590., arm_h=570., back_angle=12., t=18., tool_d=6.,
         sheet_w=2440., sheet_h=1220., gap=15., base_w=900., base_d=850.,
         base_z=100., seat_z=308., arm_z=450., back_z=308., back_y=690.,
         back_len=480., back_w=864., ply_density=620.)
P['base_top'] = P['base_z'] + P['t']
P['seat_top'] = P['seat_z'] + P['t']
P['seat_foam'] = P['seat_h'] - P['seat_top']
P['back_top'] = P['back_z'] + P['back_len'] * math.cos(math.radians(P['back_angle']))
P['back_top_y'] = P['back_y'] + P['back_len'] * math.sin(math.radians(P['back_angle']))
P['frame_h'] = P['back_top']

def holes(g, coords, d):
    for x, y in coords:
        g = g.difference(Point(x,y).buffer(d/2, quad_segs=32))
    return g

def part(pid, ar, en, g, qty):
    return dict(id=pid, ar=ar, en=en, g=g, qty=qty, t=P['t'])

def parts():
    """All CNC wood. Butt joints bear on cleats; no invented slot fits."""
    z=P['base_top']
    base=box(-450,0,450,850)  # foot block screw pilots are drilled on assembly
    # Top of outer cheek is level under arm cap, then rises behind it.
    cheek=Polygon([(0,z),(850,z),(850,738),(790,738),(600,450),(0,450)])
    # Internal seat panel vents are remote from 30 mm edge cleats and bearers.
    seat=holes(box(-300,0,300,660),[(x,y) for x in (-170,0,170) for y in (160,490)],30)
    back=holes(box(-432,0,432,480),[(x,y) for x in (-250,0,250) for y in (130,320)],30)
    return [
        part('BLC-101','أرضية الشاسيه','Base deck',base,1),
        part('BLC-102','الجنب الخارجي','Outer side cheek',cheek,2),
        part('BLC-103','حائط الذراع الداخلي','Inner arm wall',box(0,z,660,450),2),
        part('BLC-104','عارضة تحت القعدة','Seat bearer',box(-300,z,300,P['seat_z']),3),
        part('BLC-105','سطح القعدة','Seat deck',seat,1),
        part('BLC-106','سطح الذراع','Arm cap',box(300,0,450,600),2),
        part('BLC-107','ضلع داخل الذراع','Arm rib',box(318,z,432,450),6),
        part('BLC-108','لوح الضهر المائل','Inclined back panel',back,1),
        part('BLC-109','دعامة مثلثة للضهر','Back triangular support',
             Polygon([(660,z),(832,z),(832,650),
                      (690+(650-308)*math.tan(math.radians(P['back_angle'])),650),
                      (690,308),(660,308)]),3),
        part('BLC-110','ضهر الشاسيه من تحت','Lower rear tie panel',box(-432,z,432,250),1),
    ]

def placements():
    """Every instance has a true 3D extrusion. u cross v is thickness axis."""
    out=[]
    def add(pid,org,u,v): out.append(dict(id=pid,origin=org,u=u,v=v))
    add('BLC-101',(0,0,P['base_z']),(1,0,0),(0,1,0))
    # y,z plane normal +x
    for x in (-450,432): add('BLC-102',(x,0,0),(0,1,0),(0,0,1))
    for x in (-318,300): add('BLC-103',(x,0,0),(0,1,0),(0,0,1))
    # x,z plane normal -y, so origins are at the rear face of each bearer.
    for y in (18,338,660): add('BLC-104',(0,y,0),(1,0,0),(0,0,1))
    add('BLC-105',(0,0,P['seat_z']),(1,0,0),(0,1,0))
    add('BLC-106',(0,0,P['arm_z']),(1,0,0),(0,1,0))
    add('BLC-106',(-750,0,P['arm_z']),(1,0,0),(0,1,0))
    for dx in (0,-750):
        for y in (18,308,600): add('BLC-107',(dx,y,0),(1,0,0),(0,0,1))
    a=math.radians(P['back_angle'])
    # normal to panel is (0,-cos a,sin a): panel front/upper surface.
    add('BLC-108',(0,P['back_y'],P['back_z']),(1,0,0),(0,math.sin(a),math.cos(a)))
    for x in (-300,-9,282): add('BLC-109',(x,0,0),(0,1,0),(0,0,1))
    add('BLC-110',(0,850,0),(1,0,0),(0,0,1))
    return out

def timber():
    return [
        dict(id='BLC-T01',ar='قوائم تحت الأرجل',en='Foot blocks',qty=4,w=70,d=70,l=60),
        dict(id='BLC-T02A',ar='قضيب قدام تحت حرف القعدة',en='Front seat edge cleats',qty=2,w=30,d=30,l=302),
        dict(id='BLC-T02B',ar='قضيب ورا تحت حرف القعدة',en='Rear seat edge cleats',qty=2,w=30,d=30,l=304),
        dict(id='BLC-T03',ar='ركنات غرا وربط',en='Glue and screw blocks',qty=36,w=30,d=30,l=60),
        dict(id='BLC-T04',ar='سندة مائلة خلف الضهر',en='Back support cleats cut to fit',qty=3,w=30,d=30,l=340),
    ]

def foam():
    # Rough cutting blocks; sculpt to drawing and test; no sewing templates.
    return [
        dict(id='F01',ar='إسفنج القعدة',en='Seat HR foam',qty=1,w=620,d=610,h=P['seat_foam'],density='HR 35-40 kg/m3'),
        dict(id='F02',ar='كتلة مقدمة القعدة',en='Waterfall front foam block',qty=1,w=680,d=240,h=360,density='30-35 kg/m3'),
        dict(id='F03',ar='حشو جسم الذراع',en='Arm foam build up allowance',qty=2,w=270,d=740,h=500,density='25-30 kg/m3; hollow build-up'),
        dict(id='F04',ar='كاب الذراع',en='Arm crown foam',qty=2,w=250,d=430,h=102,density='HR 30-35 kg/m3'),
        dict(id='F05',ar='حشو الضهر من قدام',en='Back comfort foam blank',qty=1,w=1000,d=100,h=480,density='HR 28-35 kg/m3'),
        dict(id='F06',ar='حشو الضهر من ورا',en='Back rear contour allowance',qty=1,w=1000,d=100,h=480,density='25-30 kg/m3'),
        dict(id='F07',ar='تكملة كسوة الضهر لحد تحت',en='Lower rear foam skin build-up allowance',qty=1,w=1000,d=160,h=520,density='25-30 kg/m3; hollow build-up'),
    ]

def summary():
    area=sum(p['g'].area*p['qty'] for p in parts())
    return dict(product='BLC chair only',revision=REVISION,status='ESTIMATED PROTOTYPE - NOT PRODUCTION APPROVED',
                source='User photograph without scale reference',dimensions_mm=P,
                scope=['one fixed upholstered chair','black leather','two fixed arms','no ottoman'],
                excluded=['ottoman','footstool','leg rest','swivel unit','reclining mechanism'],
                cnc_part_count=sum(p['qty'] for p in parts()),ply_net_area_m2=area/1e6,
                ply_net_mass_kg=area*P['t']*P['ply_density']/1e9,
                unresolved=['actual dimensions','hidden original construction','leather patterns after mockup',
                            'physical strength and stability','final foam firmness'])

def export():
    import json
    from collections import Counter
    assert Counter(p['id'] for p in placements())==Counter({p['id']:p['qty'] for p in parts()})
    (ROOT/'build').mkdir(exist_ok=True)
    (ROOT/'build/model.json').write_text(json.dumps(summary(),indent=2,ensure_ascii=False))
    from shapely import constrained_delaunay_triangles
    data=[]
    byid={p['id']:p for p in parts()}
    for q in placements():
        p=byid[q['id']]
        tris=[list(t.exterior.coords)[:3] for t in constrained_delaunay_triangles(p['g']).geoms]
        data.append(dict(**q,t=p['t'],rings=[list(p['g'].exterior.coords)]+[list(h.coords) for h in p['g'].interiors],triangles=tris))
    (ROOT/'build/frames3d.json').write_text(json.dumps(data))
    (ROOT/'build/production_data.json').write_text(json.dumps(dict(
        parameters=P,summary=summary(),parts=[dict(id=p['id'],ar=p['ar'],en=p['en'],qty=p['qty'],bounds=list(p['g'].bounds)) for p in parts()],
        timber=timber(),foam=foam()),ensure_ascii=False,indent=2))
    print('Model:',summary()['cnc_part_count'],'plywood instances; chair only')

if __name__=='__main__': export()
