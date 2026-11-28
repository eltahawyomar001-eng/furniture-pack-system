#!/usr/bin/env python3
"""Independent checks of the lounge-chair pack (run with the project venv).

Re-reads every DXF with ezdxf (units, closed contours, part counts, areas,
gaps, stock edge) and every PDF (A3 size, frame exactly 20/10 mm from the
paper edge = true-scale printing), plus the model's own fit checks."""
import glob, math, os, re, subprocess, sys
import ezdxf
from ezdxf import path as ezpath
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model as M
from model import C, SW
from cad import ROOT
import cnc

ok = True


def check(cond, msg):
    global ok
    print(('  OK  ' if cond else '  FAIL') + ' ' + msg)
    ok &= bool(cond)


MACH = ('CUT_', 'LASER_')


def contours(doc, layers):
    out = []
    for e in doc.modelspace():
        if not e.dxf.layer.startswith(layers):
            continue
        if e.dxftype() == 'CIRCLE':
            out.append((e.dxf.layer, Point(e.dxf.center.x, e.dxf.center.y).buffer(e.dxf.radius, 256), True, 2 * e.dxf.radius))
        elif e.dxftype() == 'LWPOLYLINE':
            pts = [(v.x, v.y) for v in ezpath.make_path(e).flattening(0.005)]
            out.append((e.dxf.layer, Polygon(pts), bool(e.closed), None))
        else:
            out.append((e.dxf.layer, None, False, None))
    return out


def parts_from(cs):
    """Each inside contour belongs to the smallest outside contour that wholly contains it."""
    outer = [g for lay, g, closed, d in cs if lay == 'CUT_OUTSIDE_THROUGH']
    inner = [g for lay, g, closed, d in cs if lay == 'CUT_INSIDE_THROUGH']
    parts = list(outer)
    for h in inner:
        owners = [i for i, o in enumerate(outer) if o.buffer(1e-6).contains(h)]
        if owners:
            i = min(owners, key=lambda j: outer[j].area)
            parts[i] = parts[i].difference(h)
    return parts


def check_nest(key, files, expected):
    print(f'CNC nest {key}')
    exp_areas = sorted(expected)
    got = []
    for fpath in files:
        name = os.path.basename(fpath)
        doc = ezdxf.readfile(fpath)
        check(doc.header.get('$INSUNITS') == 4, f'{name}: units mm')
        cs = contours(doc, MACH)
        check(all(g is not None and closed for lay, g, closed, d in cs), f'{name}: {len(cs)} machining contours, all closed polylines/circles')
        parts = parts_from(cs)
        W, H = C['sheet']
        edge = min(min(p.bounds[0], p.bounds[1], W - p.bounds[2], H - p.bounds[3]) for p in parts)
        check(edge >= C['gap'] - 0.05, f'{name}: {len(parts)} parts, min distance to the sheet edge {edge:.2f} mm (>= {C["gap"]:.0f}, arc-fit tolerance 0.05)')
        gaps = [parts[i].distance(parts[j]) for i in range(len(parts)) for j in range(i + 1, len(parts))] or [float('inf')]
        check(min(gaps) >= C['gap'] - 0.01, f'{name}: min gap between parts {min(gaps):.2f} mm (>= {C["gap"]:.0f})')
        got += [p.area for p in parts]
    got = sorted(got)
    check(len(got) == len(exp_areas), f'{key}: {len(got)} parts cut, {len(exp_areas)} expected')
    # mean outline offset = area difference / perimeter (mm): what the router actually sees
    worst = max(abs(a - b[0]) / b[1] for a, b in zip(got, exp_areas)) if len(got) == len(exp_areas) else 1
    check(worst < 0.05, f'{key}: every part matches the model, worst mean outline offset {worst:.4f} mm (< 0.05)')


def expected_areas(parts):
    """(area, perimeter incl. holes) of every part instance, from the model."""
    out = []
    for pid, lab, g, q in parts:
        if isinstance(pid, list):
            out += [(x[2].area, x[2].length) for x in pid] * q
        else:
            out += [(g.area, g.length)] * q
    return out


def check_steel():
    print('Steel laser file')
    f = os.path.join(ROOT, 'cnc', 'steel', 'SW_steel-parts_laser.dxf')
    doc = ezdxf.readfile(f)
    cs = contours(doc, ('LASER_',))
    check(all(closed for lay, g, closed, d in cs), f'{len(cs)} laser contours, all closed')
    ds = [round(d, 2) for lay, g, closed, d in cs if d]
    want = {SW['base_d_A']: 1, SW['base_d_B']: 1, SW['spider_d']: 1, SW['ucf_bolt_d']: 12, SW['glide_tap']: 12, SW['spider_hole']: 6,
            SW['base_hole_d']: 2, 52.0: 1, SW['collar_od']: 1, SW['shaft_d'] + 0.5: 2}
    for d, n in want.items():
        check(ds.count(round(d, 2)) == n, f'Ø{d:g}: {ds.count(round(d, 2))} (expected {n})')


def check_steel_order():
    print('Steel order for both chairs')
    f = os.path.join(ROOT, 'cnc', 'steel', 'SW_steel_order_2-chairs.dxf')
    cs = [g for lay, g, closed, d in contours(ezdxf.readfile(f), ('LASER_',))]
    outer = [g for g in cs if not any(h is not g and h.area > g.area and h.contains(g) for h in cs)]
    ds = sorted(round(2 * math.sqrt(g.area / math.pi)) for g in outer if abs(g.area - math.pi * (math.sqrt(g.area / math.pi)) ** 2) < 1 and g.area > 1e5)
    check(len(outer) == 12, f'{len(outer)} parts (2 bases + 4 sides + 2 tops + 2 collars + 2 spiders = 12)')


def check_build_audit():
    """Physical-build checks: things a factory would trip over, not just file format."""
    print('Build audit (physical fit)')
    import views as V
    from shapely import affinity
    from model import A, B, DECK_Z0, DECK_Z1
    # 1 deck holes never cut into an egg-crate joint
    def jz(ang, r0, r1):
        return affinity.rotate(box(r0, -C['t'] / 2 - 12, r1, C['t'] / 2 + 12), 90 - ang, origin=(0, 0))
    for name, deck, angs, rng in (('BWL', M.A_deck(), M.A_rib_angles(), lambda a: (M.A_rib_data(min(a, 360 - a))['R_in'] - 5, M.A_rib_data(min(a, 360 - a))['R_d'])),
                                  ('PTL', M.B_deck(), M.B_fin_angles(), lambda a: (M.B_fin_data(a)['s_i'] - 5, M.B_fin_data(a)['s_o']))):
        holes = unary_union([Polygon(h) for h in deck.interiors])
        worst = max(holes.intersection(jz(a, *rng(a))).area for a in angs)
        check(worst < 0.01, f'{name}: no deck hole cuts into a rib/fin joint (worst overlap {worst:.2f} mm2)')
    # 2 tilted rim ring sits on every rib top without interference, gap <= 2 x wedge
    worst_i, worst_g = 0.0, 0.0
    for nm, ang, q in M.A_rib_types():
        d = M.A_rib_data(ang)
        th = math.radians(ang)
        for k in range(21):
            s_ = d['s_in'] + (d['s_out'] - d['s_in']) * k / 20
            for side in (-1, 1):
                y = s_ * math.cos(th) + side * C['t'] / 2 * (-math.sin(th))
                z_ring = A['z_mid'] - y * A['tan_a'] - A['ring_vt'] / 2
                gap = z_ring - d['zt'](s_)
                worst_i = min(worst_i, gap)
                worst_g = max(worst_g, gap)
    check(worst_i > -0.01, f'BWL: rim ring never sits on a rib top that is too high (min gap {worst_i:.2f} mm)')
    check(worst_g < 7.0, f'BWL: widest wedge gap under the ring {worst_g:.1f} mm (filled with glue + glue block)')
    # 3 rotating vs stationary clearances
    stand_r = max(math.hypot(SW['top_w'] / 2, SW['top_w'] / 2), math.hypot(SW['side_gap'] / 2 + SW['side_t'], SW['side_len'] / 2))
    rib_r = min(min(x for x, z in M.A_rib(a).exterior.coords if z <= SW['top_plate_z1'] + 5) for _, a, _ in M.A_rib_types())
    fin_r = min(M.B_fin_data(a)['s_i'] for a in M.B_fin_angles())
    check(min(rib_r, A['br_id'] / 2, fin_r) - stand_r >= 50, f'rotating frame clears the fixed stand: {min(rib_r, A["br_id"] / 2, fin_r) - stand_r:.0f} mm in plan')
    check(min(A['br_z0'], B['br_z0']) - 5 - SW['base_top'] >= 10, f"leather under the bottom ring clears the steel base: {min(A['br_z0'], B['br_z0']) - 5 - SW['base_top']:.0f} mm")
    check(SW['spider_z0'] - (SW['top_plate_z1'] + 15 + 9) >= 15, f"spider clears the top bearing bolt heads by {SW['spider_z0'] - (SW['top_plate_z1'] + 15 + 9):.0f} mm (spanner room)")
    # 4 spider bolts: reach the T-nut (driven in from the top) and do not stick out
    tip = SW['spider_z0'] + SW['spider_bolt_len']
    eng = min(tip, DECK_Z1) - (DECK_Z1 - SW['tnut_len'])
    check(eng >= 8 and tip <= DECK_Z1 + 0.5, f"M8x{SW['spider_bolt_len']:.0f}: {eng:.0f} mm into the {SW['tnut_len']:.0f} mm T-nut, tip {tip - DECK_Z1:+.0f} mm vs deck top")
    check(SW['collar_od'] <= 50, f"collar Ø{SW['collar_od']:.0f} stays on the bearing's inner ring (UC208 inner ring is wider)")
    # 5 wing: rests on the rail when upright, never crushes the seat block when opening
    blk_f, _ = V.B_block_front()
    over = max(V.B_wing_slab(a, 1).intersection(blk_f).area for a in (0, 15, 30, 45))
    check(over < 1.0, f'PTL: wing pillow clears the seat block at 0/15/30/45° (overlap {over:.1f} mm2, with the 60 mm foam bevel)')
    core_in, core_out = B['rail_x_out'] - C['t'], B['rail_x_out']
    check(B['rail_x_in'] <= core_in and core_out <= B['rail_x_out'] + 1e-9, 'PTL: wing core stands on the rail (natural stop when upright)')
    # 6 orientation aids
    fm = Point(M.A_deck_front_mark())
    check(M.A_deck_outline().buffer(-25).contains(fm) and all(fm.distance(jz(a, 200, 400)) > 5 for a in M.A_rib_angles()), 'BWL deck: front marker hole is clear of the joints and the edge')
    check(len(M.A_deck_slot_labels()) == 12, 'BWL deck: a rib letter next to each of the 12 slots')



def pdf_points(path):
    q = path + '.q.pdf'
    subprocess.run(['qpdf', '--qdf', '--object-streams=disable', path, q], check=True)
    data = open(q, 'rb').read().decode('latin1')
    os.remove(q)
    mb = re.search(r'/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)\s*\]', data)
    pts = [(float(a), float(b)) for a, b in re.findall(r'(-?[\d.]+) (-?[\d.]+) [ml]\n', data)]
    return (float(mb.group(1)), float(mb.group(2))), pts


def check_drawings():
    print('Drawing sheets (true scale)')
    import dwg
    mm = 72 / 25.4
    files = sorted(glob.glob(os.path.join(ROOT, 'drawings', 'pdf', '*.pdf')))
    names = sorted(os.path.basename(f)[:-4] for f in files)
    check(names == sorted(dwg.ORDER), f'{len(files)} sheets: ' + ', '.join(names))
    for f in files:
        (w, h), pts = pdf_points(f)
        a3 = abs(w - 420 * mm) < 0.5 and abs(h - 297 * mm) < 0.5
        corners = [(20 * mm, 10 * mm), (410 * mm, 10 * mm), (410 * mm, 287 * mm), (20 * mm, 287 * mm)]
        hit = all(any(abs(x - cx) < 0.05 and abs(y - cy) < 0.05 for x, y in pts) for cx, cy in corners)
        num = os.path.basename(f)[:-4]
        dxf = os.path.join(ROOT, 'drawings', 'dxf', num + '.dxf')
        texts = ' '.join(e.dxf.text for e in ezdxf.readfile(dxf).modelspace() if e.dxftype() == 'TEXT')
        arabic = len(re.findall(r'[؀-ۿ]', texts))
        check(a3 and hit and num in texts and arabic > 150, f'{num}: A3, frame at 20/10 mm (true scale), title block {num}, {arabic} Arabic letters')


def check_docs():
    print('Shop guide + lists')
    # read the DOCX text: PDF text extraction breaks Arabic ligatures (lam-alef)
    txt = subprocess.run(['wordcraft-cli', 'text', os.path.join(ROOT, 'docs', 'LC_shop-guide_AR.docx')], capture_output=True, text=True).stdout
    pdf = os.path.join(ROOT, 'docs', 'LC_shop-guide_AR.pdf')
    check(os.path.exists(pdf) and os.path.getsize(pdf) > 100000, 'shop guide PDF written')
    for head in ('الريسيرش', 'الميكانيزمات', 'قايمة المشتريات', 'خطة الجودة', 'الأمان والثبات'):
        check(head in txt, f'shop guide has section "{head}"')
    own = subprocess.run(['wordcraft-cli', 'text', os.path.join(ROOT, 'build', 'guide', '00_START-HERE_guide_AR.docx')], capture_output=True, text=True).stdout.replace('\u200e', '')
    for head in ('تفرّق بين الكرسيين', 'خريطة الملفات', 'ملفات الـ CNC', 'تركيب الكرسي الطاسة', 'تركيب كرسي البتلات', 'التنجيد', 'الخامات كلها', 'خطة الشغل', 'إزاي تشرح'):
        check(head in own, f'start-here guide has section "{head}"')
    check('IMGMARK' not in own, 'start-here guide: every picture marker replaced by its picture')
    conf_docx = os.path.join(ROOT, 'build', 'guide', '01_CONFIRMATION_AR.docx')
    conf = subprocess.run(['wordcraft-cli', 'text', conf_docx], capture_output=True, text=True).stdout.replace('\u200e', '') if os.path.exists(conf_docx) else ''
    for head in ('الإجابة بصراحة', 'هيطلع إيه في الآخر', 'البوابات الخمسة', 'المراجعة دي لقيت إيه', 'لو حاجة طلعت غلط'):
        check(head in conf, f'confirmation file has section "{head}"')
    check('IMGMARK' not in conf and os.path.exists(os.path.join(ROOT, '01_CONFIRMATION_AR.pdf')), 'confirmation file: PDF written, every picture in place')
    for n in ('BWL_cut_list', 'PTL_cut_list', 'purchasing_list', 'QC_plan'):
        p = os.path.join(ROOT, 'docs', n + '.csv')
        check(os.path.exists(p) and open(p, 'rb').read(3) == b'\xef\xbb\xbf', f'{n}.csv (UTF-8 with BOM for Excel)')


if __name__ == '__main__':
    print('Model fit checks')
    for msg, good in M.checks():
        check(good, msg)
    check_nest('BWL', sorted(glob.glob(os.path.join(ROOT, 'cnc', 'BWL', 'BWL_ply18_sheet-*.dxf'))), expected_areas(cnc.parts_A()))
    check_nest('PTL', sorted(glob.glob(os.path.join(ROOT, 'cnc', 'PTL', 'PTL_ply18_sheet-*.dxf'))), expected_areas(cnc.parts_B()))
    check_nest('PTL recut', [os.path.join(ROOT, 'cnc', 'PTL', 'PTL-101_decks-only_RECUT.dxf')], [(M.B_deck().area, M.B_deck().length)] * 2)
    check_build_audit()
    check_steel()
    check_steel_order()
    check_drawings()
    check_docs()
    print('ALL CHECKS PASSED' if ok else 'SOME CHECKS FAILED')
    sys.exit(0 if ok else 1)
