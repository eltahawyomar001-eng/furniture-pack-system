"""Deterministic shelf nesting + original CADCraft export (same method as BLC).

Two materials: 18 mm plywood (frame, pads, upholstery gauges) and thin ply for
the bent skins (2 x 4 mm, or one 8 mm cross-grain flexible ply). Skins keep
their developed length along the 2440 side so the bend runs the right way.
"""
import json, math, subprocess
from shapely import affinity
from shapely.geometry import LineString
import model as M
from cad import call, ex, run, bidi
from geom import fit_arcs

MATS = {
    'ply18': dict(tag='ply18', ar='كونتر 18', rot=(0, 90), note='18 mm ply | 2440x1220 | net contours | 6 mm tool | holes and mortises first | LABELS/SHEET/MARK NO CUT'),
    'ply4': dict(tag='ply4', ar='أبلكاش 4 للكسوة المرنة', rot=(0,), note='4 mm skin ply x2 layers (or 8 mm cross-grain flex ply x1) | length along 2440 | arrow = bend direction | LABELS/SHEET/MARK NO CUT'),
}


def checked_fit(ring):
    """Arc fit, then read the arcs back; refit tighter or fall back to segments if the
    fitted contour self-touches or leaves the true outline by more than 0.05 mm."""
    import ezdxf
    from ezdxf.path import make_path
    from shapely.geometry import Polygon
    true = Polygon(ring.coords)
    for tol in (0.03, 0.01, None):
        vs = fit_arcs(list(ring.coords), tol=tol) if tol else [(x, y, 0.0) for x, y in list(ring.coords)[:-1]]
        vs = [(round(x, 4), round(y, 4), round(b, 8)) for x, y, b in vs]
        doc = ezdxf.new()
        e = doc.modelspace().add_lwpolyline([(x, y, 0, 0, b) for x, y, b in vs], format='xyseb', close=True)
        q = Polygon([(v.x, v.y) for v in make_path(e).flattening(.005)])
        if q.is_valid and q.exterior.hausdorff_distance(true.exterior) < .05:
            return vs
    return vs


def contour(g):
    def line(ring):
        vs = checked_fit(ring)
        return ex('pline', vertices=[dict(p=[x, y], bulge=b) for x, y, b in vs], closed=True)
    out = [ex('layer.current', name='CUT_OUTSIDE_THROUGH'), line(g.exterior)]
    for h in g.interiors:
        out += [ex('layer.current', name='CUT_INSIDE_THROUGH'), line(h)]
    return out


def items_for(mat):
    out = []
    for p in M.parts():
        if p['mat'] != mat:
            continue
        for i in range(p['qty']):
            out.append((p, i + 1))
    if mat == 'ply18':
        for g in M.gauges():
            out.append((g, 1))
    return out


def nest(mat):
    """Shelf packing is less compact than shape packing but fully repeatable."""
    gap = M.P['gap']; W = M.P['sheet_w']; H = M.P['sheet_h']
    rots = MATS[mat]['rot']
    items = items_for(mat)
    items.sort(key=lambda q: (-max(q[0]['g'].bounds[3] - q[0]['g'].bounds[1], q[0]['g'].bounds[2] - q[0]['g'].bounds[0])
                              if len(rots) > 1 else -(q[0]['g'].bounds[3] - q[0]['g'].bounds[1]), q[0]['id']))
    sheets = []
    for p, num in items:
        g = p['g']; chosen = None
        for si, sh in enumerate(sheets):
            for shelf in sh['shelves']:
                for rot in rots:
                    gr = affinity.rotate(g, rot, origin=(0, 0)); x0, y0, x1, y1 = gr.bounds
                    w, h = x1 - x0, y1 - y0
                    if h <= shelf['h'] + 1e-6 and shelf['x'] + w <= W - gap:
                        chosen = (si, shelf, gr, x0, y0, w, h, rot); break
                if chosen: break
            if chosen: break
            y = gap + sum(s['h'] + gap for s in sh['shelves'])
            for rot in rots:
                gr = affinity.rotate(g, rot, origin=(0, 0)); x0, y0, x1, y1 = gr.bounds; w, h = x1 - x0, y1 - y0
                if y + h <= H - gap and w <= W - 2 * gap:
                    shelf = dict(x=gap, y=y, h=h); sh['shelves'].append(shelf)
                    chosen = (si, shelf, gr, x0, y0, w, h, rot); break
            if chosen: break
        if not chosen:
            gr = g; x0, y0, x1, y1 = gr.bounds; w, h = x1 - x0, y1 - y0
            if (h > H - 2 * gap or w > W - 2 * gap) and 90 in rots:
                gr = affinity.rotate(g, 90, origin=(0, 0)); x0, y0, x1, y1 = gr.bounds; w, h = x1 - x0, y1 - y0
            assert w <= W - 2 * gap and h <= H - 2 * gap, (p['id'], w, h)
            shelf = dict(x=gap, y=gap, h=h); sheets.append(dict(shelves=[shelf], parts=[]))
            chosen = (len(sheets) - 1, shelf, gr, x0, y0, w, h, 0 if gr is g else 90)
        si, shelf, gr, x0, y0, w, h, rot = chosen
        placed = affinity.translate(gr, shelf['x'] - x0, shelf['y'] - y0)
        sheets[si]['parts'].append(dict(id=p['id'], instance=num, ar=p['ar'], g=placed, rot=rot, mat=mat,
                                         gauge=p.get('note') == 'gauge'))
        shelf['x'] += w + gap
    return sheets


def marks(p):
    """MARK_NO_CUT helpers: bend arrow on skins, reference lines on gauges."""
    out = []
    g = p['g']; x0, y0, x1, y1 = g.bounds
    if p['mat'] == 'ply4':
        yc = (y0 + y1) / 2
        L = min(300, (x1 - x0) * .4)
        xc = (x0 + x1) / 2
        out += [ex('layer.current', name='MARK_NO_CUT'),
                ex('line', points=[[xc - L, yc - 40], [xc + L, yc - 40]]),
                ex('line', points=[[xc + L, yc - 40], [xc + L - 25, yc - 52]]),
                ex('line', points=[[xc + L, yc - 40], [xc + L - 25, yc - 28]]),
                ex('layer.current', name='LABELS'),
                ex('text', at=[xc, yc - 75], height=14, text=bidi('اتجاه اللف حوالين الضلوع'), justify='MC')]
    return out


def build():
    data = []
    out = M.ROOT / 'cnc/SF14'
    (out / 'preview').mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.dxf'):
        f.unlink()
    for mat, cfg in MATS.items():
        sheets = nest(mat)
        for i, sh in enumerate(sheets, 1):
            name = f"SF14_{cfg['tag']}_sheet-{i}-of-{len(sheets)}"
            cs = [call('new_drawing', metric=True), ex('units', insunits=4)]
            for n, c in [('CUT_OUTSIDE_THROUGH', 1), ('CUT_INSIDE_THROUGH', 5), ('MARK_NO_CUT', 3), ('LABELS', 8), ('SHEET', 9)]:
                cs += [ex('layer.new', name=n, color=c)]
            cs += [ex('layer.current', name='SHEET'), ex('rectang', p1=[0, 0], p2=[M.P['sheet_w'], M.P['sheet_h']])]
            rec = []
            for p in sh['parts']:
                cs += contour(p['g'])
                cs += marks(dict(g=p['g'], mat=mat))
                rp = p['g'].representative_point()
                lab = f"{p['id']} / {p['instance']}"
                bw = min(p['g'].bounds[2] - p['g'].bounds[0], p['g'].bounds[3] - p['g'].bounds[1])
                hgt = 15 if mat == 'ply18' else 18
                if bw < 150:
                    lab = f"{p['id'][5:]}/{p['instance']}"
                    hgt = min(hgt, bw * .9 / (len(lab) * .75))
                cs += [ex('layer.current', name='LABELS'), ex('text', at=[rp.x, rp.y], height=hgt, text=lab, justify='MC')]
                rec.append(dict(id=p['id'], instance=p['instance'], rot=p['rot'], outer=list(p['g'].exterior.coords),
                                holes=[list(h.coords) for h in p['g'].interiors]))
            cs += [ex('layer.current', name='LABELS'),
                   ex('text', at=[1220, -35], height=21, text=bidi('للعينة فقط مقاسات تقديرية كنبة 3 موديولات نسخة A ' + cfg['ar']), justify='MC'),
                   ex('text', at=[1220, -65], height=17, text=cfg['note'], justify='MC'),
                   call('save', path=str(out / (name + '.dxf')))]
            for layer in ('CUT_OUTSIDE_THROUGH', 'CUT_INSIDE_THROUGH', 'MARK_NO_CUT', 'LABELS', 'SHEET'):
                cs.append(ex('layer.set', name=layer, color=7))
            print_pdf = M.ROOT / 'build' / (name + '_print.pdf')
            cs.append(ex('exportpdf', path=str(print_pdf), paper='A3', landscape=True, scale='1:7', fit=False,
                         window=[[-100, -400], [2840, 1679]], lineweights=True))
            errors = run(name, cs)
            if errors:
                raise RuntimeError(errors)
            subprocess.run(['pdftoppm', '-r', '130', '-png', '-singlefile', str(print_pdf), str(out / 'preview' / name)], check=True)
            data.append(dict(name=name, mat=mat, parts=rec))
    (M.ROOT / 'build/SF14_nest.json').write_text(json.dumps(data, indent=1))
    (M.ROOT / 'cnc/steel').mkdir(parents=True, exist_ok=True)
    (M.ROOT / 'cnc/steel/README.txt').write_text(
        'SF14 sofa: no fabricated steel or laser DXF is required.\n'
        'Buy M8 levelling glides, M8 tee nuts, M8 joint bolts with barrel nuts, and sofa interlocking connectors.\n'
        'See purchasing_list.csv. Do not reuse the BWL/PTL swivel steel files from the parent project.\n', encoding='utf-8')
    n18 = sum(1 for d in data if d['mat'] == 'ply18'); n4 = sum(1 for d in data if d['mat'] == 'ply4')
    print('CNC: %d sheets ply18 (%d parts), %d sheets ply4 (%d pieces)' % (
        n18, sum(len(d['parts']) for d in data if d['mat'] == 'ply18'), n4, sum(len(d['parts']) for d in data if d['mat'] == 'ply4')))


if __name__ == '__main__':
    M.parts()
    build()
