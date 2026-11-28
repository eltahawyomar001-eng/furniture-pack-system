"""Build the deliverables from out/final.pkl and out/loo.json:
  form_study/SF14_reference_analysis.pdf   (A4 landscape report)
  form_study/SF14_form_approval_drawings.pdf (A3, true scale)
  form_study/out/fig_*.png, form_study/form_study_results.json"""
import json, math, pickle, collections
import numpy as np
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak, KeepTogether
import cv2
import formmodel as FM
import render as RD
import fit as FT
import drawgeo as DG
import figures as FG
import sheets as SH
from observations import OBS
from common import FS, OUT, PHOTOS

TRUST_W = 3400.0          # trusted dimension: SoftZ's published overall width


def rms_rows(rows):
    return float(np.sqrt(np.mean([e * e for _, _, e in rows])))


def per_feature(rows):
    per = collections.defaultdict(list)
    for n, name, e in rows:
        per[(n, name)].append(e)
    return per


def main():
    full = pickle.load(open(OUT / 'final.pkl', 'rb'))
    loo = json.load(open(OUT / 'loo.json'))
    p = full['p']
    G0 = DG.Geo(p, 1.0)
    k = TRUST_W / G0.dims()['W']
    G = DG.Geo(p, k)
    d = G.dims()
    # the same measurements for each held-out fit (each scaled to its own W = 3400)
    alts = {}
    for h, r in loo.items():
        g0 = DG.Geo(r['p'], 1.0); kk = TRUST_W / g0.dims()['W']
        alts[h] = DG.Geo(r['p'], kk).dims()
    # ---------------- figures
    figs = {}
    for n in ('P1', 'P2', 'P3'):
        FG.features_fig(n, OUT / f'fig_features_{n}.png')
        sc = full['scores'][n]
        FG.outline_fig(n, full['cams'][n], p, OUT / f'fig_fit_{n}.png', f'{n}: fitted form (all three photos used)',
                       f"outline overlap {sc['iou_sofa']*100:.1f}%   chaise overlap {sc['iou_chaise']*100:.1f}%   mean edge gap {sc['edge_sofa']:.1f} px")
        lp = pickle.load(open(OUT / f'loo_{n}.pkl', 'rb'))
        t = loo[n]['test']
        FG.outline_fig(n, lp['cams'][n], lp['p'], OUT / f'fig_heldout_{n}.png', f'{n}: HELD OUT - form fitted to {", ".join(loo[n]["train"])} only',
                       f"outline overlap {t['iou_sofa']*100:.1f}%   chaise overlap {t['iou_chaise']*100:.1f}%   mean edge gap {t['edge_sofa']:.1f} px")
    # ---------------- floor tape points + photo station
    fp = G.footprint().simplify(5)
    ring = fp.exterior
    n_pts = max(24, int(ring.length / 250))
    tape = [ring.interpolate(i / n_pts, normalized=True).coords[0] for i in range(n_pts)]
    cam = full['cams']['P1']
    R, _ = cv2.Rodrigues(cam[1:4]); C = -R.T @ cam[4:7]
    Cd = ((FM.XR - C[0]) * k, (FM.YB - C[1]) * k, C[2] * k)
    fwd = R[2]
    # aim point: where the optical axis passes the middle of the sofa
    ctr = np.array([FM.XR - 1700 / k, FM.YB - 900 / k, 400 / k])
    tt = float(np.dot(ctr - C, fwd))
    aim = C + fwd * tt
    Ad = ((FM.XR - aim[0]) * k, (FM.YB - aim[1]) * k, aim[2] * k)
    feq = 36 * cam[0] / FT.SIZES['P1'][0]
    station = [f'Camera at X {Cd[0]:.0f}, Y {Cd[1]:.0f} (in front of the back line), lens height {Cd[2]:.0f} mm.',
               f'Aim the centre of the frame at X {Ad[0]:.0f}, Y {Ad[1]:.0f}, {Ad[2]:.0f} mm above the floor; keep the camera level side to side.',
               f'Lens: about {feq:.0f} mm full-frame equivalent ({feq/26:.1f}x on a phone main camera), 5:4 crop.',
               'Then lay that photo over SF-014-main at 50 % opacity: the tape must sit under the SoftZ sofa outline.']
    SH.build(G, d, FS / 'SF14_form_approval_drawings.pdf',
             f'Scaled so overall width = {TRUST_W:.0f} (SoftZ). Same fit gives H {d["H"]:.0f}, D {d["D"]:.0f}.', tape, station)
    # ---------------- results json
    res = dict(scale_from='overall width 3400 (SoftZ published)', scale_factor=k, dims={kk: float(v) for kk, v in d.items()},
               heldout={h: dict(test=r['test'], dims={kk: float(v) for kk, v in alts[h].items()}) for h, r in loo.items()},
               fitted_scores=full['scores'], feature_rms_px=rms_rows(full['rows']),
               cameras={n: dict(f_px=float(c[0])) for n, c in full['cams'].items()}, params={kk: float(v) for kk, v in p.items()})
    json.dump(res, open(FS / 'form_study_results.json', 'w'), indent=1)
    report(full, loo, d, alts, k, station)


def P(t, st):
    return Paragraph(t, st)


def J(path, width, height):
    """JPEG copy for the report (keeps the PDF small)"""
    from PIL import Image as PI
    path = str(path)
    out = OUT / ('rep_' + path.rsplit('/', 1)[-1].rsplit('.', 1)[0] + '.jpg')
    im = PI.open(path).convert('RGB')
    im.thumbnail((1100, 1100))
    im.save(out, quality=82)
    return Image(str(out), width=width, height=height)


def report(full, loo, d, alts, k, station):
    ss = getSampleStyleSheet()
    body = ParagraphStyle('b', parent=ss['BodyText'], fontSize=9.2, leading=12.2)
    small = ParagraphStyle('s', parent=body, fontSize=7.8, leading=10)
    h1 = ParagraphStyle('h1', parent=ss['Heading1'], fontSize=17, spaceAfter=6)
    h2 = ParagraphStyle('h2', parent=ss['Heading2'], fontSize=12.5, spaceBefore=4, spaceAfter=4)
    doc = SimpleDocTemplate(str(FS / 'SF14_reference_analysis.pdf'), pagesize=landscape(A4), leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=12 * mm, bottomMargin=12 * mm, title='SF14 reference analysis', author='SF14 form study')
    W = landscape(A4)[0] - 28 * mm
    S = []
    TS = TableStyle([('FONT', (0, 0), (-1, -1), 'Helvetica', 7.8), ('FONT', (0, 0), (-1, 0), 'Helvetica-Bold', 7.8),
                     ('GRID', (0, 0), (-1, -1), 0.25, colors.grey), ('BACKGROUND', (0, 0), (-1, 0), colors.Color(.92, .92, .92)),
                     ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 1.5), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5)])
    rng = lambda key: (min(a[key] for a in alts.values()), max(a[key] for a in alts.values()))
    sc = full['scores']
    # ---- page 1: summary
    S.append(P('SF14 / SoftZ SF-014 - reference analysis of the outer form', h1))
    S.append(P('Purpose: settle the sofa\'s shape from the photos before anything is rebuilt. CNC files, drawings, guides and the handoff pack are untouched; nothing here is for production until you approve the form.', body))
    S.append(Spacer(1, 4))
    old = dict(B_back=634, B_front=560, C_seat=930, chaise_w=1341, chaise_d=1278)
    rows = [['', 'REV-A (current pack)', 'This study (W = 3400)', 'Held-out spread*'],
            ['Middle module (B): back length', f'{old["B_back"]} (seat part)', f'{d["B_seat_back"]:.0f} seat part / {d["B_back_arc"]:.0f} back arc', '%.0f - %.0f' % rng('B_seat_back')],
            ['Middle module (B): seat front edge', f'{old["B_front"]}', f'{d["B_front"]:.0f}', '%.0f - %.0f' % rng('B_front')],
            ['Right module (C): seat width between arm and joint', f'{old["C_seat"]}', f'{d["C_seat_w"]:.0f}', '%.0f - %.0f' % rng('C_seat_w')],
            ['Chaise: width x depth', f'{old["chaise_w"]} x {old["chaise_d"]}', f'{d["chaise_w"]:.0f} x {d["chaise_d"]:.0f}', '%.0f-%.0f x %.0f-%.0f' % (*rng('chaise_w'), *rng('chaise_d'))],
            ['Overall depth D', '1600', f'{d["D"]:.0f}', '%.0f - %.0f' % rng('D')],
            ['Back / arm height', '750 / 750', f'{d["H"]:.0f} / {d["arm_h"]:.0f}', '%.0f - %.0f' % rng('H')],
            ['Seat height (front crown)', '450', f'{d["seat_h"]:.0f}', '%.0f - %.0f' % rng('seat_h')]]
    t = Table(rows, colWidths=[W * .34, W * .2, W * .26, W * .2]); t.setStyle(TS); S.append(t)
    S.append(P('* range over the three leave-one-photo-out fits, each scaled to W = 3400. It is the honest uncertainty of each number.', small))
    S.append(Spacer(1, 5))
    S.append(P('<b>What the photos say.</b> The middle module was the error. In REV-A the chaise took most of the middle back and the middle seat got only what was left. '
               'Fitted to all three photos at once, the chaise\'s straight side reaches the backrest right at the seam where the curved arm-back meets the middle back, '
               f'so the middle module owns the whole middle back ({d["B_back_arc"]:.0f} mm of back, about {d["B_seat_back"]/old["B_back"]:.1f}x REV-A) and the right seat is wider too. '
               f'The plan is also more L-shaped than REV-A: the right module is straight, the middle back turns about {d["B_angle"]:.0f} deg, the arm-back runs straight for about {d["armback_straight"]:.0f} mm and then wraps the chaise, '
               'so the chaise end faces forward. The other sellers call the same design "L-shaped".', body))
    S.append(P(f'<b>The published 340 x 160 x 75.</b> Scaling by the published width 3400, the same fit gives height {d["H"]:.0f} (published 750: agrees within {abs(d["H"]-750)/7.5:.0f}%) '
               f'but overall depth {d["D"]:.0f} (published 1600: <b>disagrees</b>). The depth comes almost entirely from how far the chaise reaches forward '
               f'({d["chaise_front_from_C_front"]:.0f} mm past the right seat front). Depth is also the least certain number here (see the spread). '
               'Either the 160 is measured differently (for example without the chaise) or the chaise is shorter than these photos suggest. Ask SoftZ (draft email included) or settle it on the floor-tape mock-up.', body))
    S.append(P('<b>How right is it?</b> ' + ', '.join(f"{n}: outline overlap {sc[n]['iou_sofa']*100:.1f}%, chaise {sc[n]['iou_chaise']*100:.1f}%" for n in ('P1', 'P2', 'P3')) +
               f'; traced features {rms_rows(full["rows"]):.1f} px rms. Held out (form fitted without that photo): ' +
               ', '.join(f"{h}: {loo[h]['test']['iou_sofa']*100:.1f}% / {loo[h]['test']['iou_chaise']*100:.1f}%" for h in ('P1', 'P2', 'P3')) + '.', body))
    S.append(PageBreak())
    # ---- page 2: raw material
    S.append(P('1. Raw material', h2))
    S.append(P('SoftZ publishes exactly three images (checked the page source and probed for more): SF-014-main.webp 1350x1080, gallery-01 1280x1024, gallery-02 1290x1032. '
               'Originals are saved in reference/original/. The old reference/SF014_photo_1_main.png had your green tracing, a "Text" box and two dots burnt in (17,748 changed pixels) - it was what REV-A was fitted to; it is not used here. '
               'The other two old copies are pixel-identical to the originals.', body))
    S.append(P('Same design elsewhere (shape check only - other units, other sizes, some images AI-edited): Alibaba listing 1601854106142 (real showroom photos, cream, JASIWAY watermark), '
               'Alibaba 1601851250136 (Foshan Hongan Furniture), Orniture "French Retro Red Houndstooth Chaise Sofa" (lists the red corner set as 3.55 m wide - close to this fit\'s 3.47 m at H 750). '
               'None publishes module sizes. They confirm the layout: a big round chaise inside the curved arm-back and a middle seat about as wide as the straight one. No designer original was found.', body))
    S.append(P('Seller: a draft email asking SoftZ for module sizes and a plan drawing is in form_study/SoftZ_email_DRAFT.txt (not sent).', body))
    ims = [J(PHOTOS[n], width=W / 3 - 4, height=(W / 3 - 4) * 0.8) for n in ('P1', 'P2', 'P3')]
    S.append(Table([ims, ['P1  front three-quarter (main)', 'P2  chaise side (gallery-01)', 'P3  high view along the sofa (gallery-02)']], colWidths=[W / 3] * 3))
    S.append(PageBreak())
    # ---- page 3: feature list
    S.append(P('2. Feature list - every line traced, per photo', h2))
    S.append(P('Each mark is a pixel read off 3x/4x gridded zoom crops of the original image (out/crops/). The seat bottoms in P1 were traced automatically (red-to-black change per column). '
               'Throw cushions are loose accessories and are masked out of every score (grey).', small))
    ims = [J(OUT / f'fig_features_{n}.png', width=W / 3 - 4, height=(W / 3 - 4) * 0.8) for n in ('P1', 'P2', 'P3')]
    S.append(Table([ims], colWidths=[W / 3] * 3))
    MEAN = {'G1': 'glide under chaise (floor)', 'G2': 'glide under chaise (floor)', 'G5': 'glide under right arm (floor)', 'bc_back_top': 'B/C seam at back top',
            'ab_back_top': 'arm-back / B seam at back top', 'bc_seatback': 'B/C joint where seats meet back', 'bc_welt': 'B/C joint at front piping',
            'bc_seamtop': 'B/C joint across seat top', 'c_welt': 'right seat front piping', 'b_welt': 'middle seat front piping', 'c_bottom': 'right seat upholstery bottom',
            'b_bottom': 'middle seat upholstery bottom', 'c_arm_crease_out': 'right arm crease, outer front', 'c_arm_top_front': 'right arm top, front',
            'c_welt_end': 'right seat piping meets arm', 'c_seatback': 'right seat meets back', 'c_back_top': 'right back top line', 'b_back_top': 'middle back top line',
            'b_seatback': 'middle seat meets back', 'chaise_side': 'chaise straight side (meets B seat)', 'chaise_welt': 'chaise top/side piping',
            'ring_crease': 'arm-back crease (outer face)', 'ring_welt': 'arm-back top piping', 'ring_end_top': 'arm-back end, top piping',
            'ring_end_crease': 'arm-back end, crease'}
    per = per_feature(full['rows'])
    names = sorted(set(nm for _, nm in per))
    rows = [['Feature', 'Meaning', 'P1', 'P2', 'P3']]
    for nm in names:
        cells = []
        for n in ('P1', 'P2', 'P3'):
            cells.append(f'{len(OBS[n][nm][1])} pts' if nm in OBS[n] else '-')
        rows.append([nm, MEAN.get(nm, ''), *cells])
    t = Table(rows, colWidths=[W * .2, W * .44, W * .12, W * .12, W * .12], repeatRows=1); t.setStyle(TS); S.append(t)
    S.append(PageBreak())
    # ---- page 4: method + cameras
    S.append(P('3. Method', h2))
    S.append(P('One parametric outer form (finished upholstery) with 26 numbers, three pinhole cameras (focal length, position, rotation) and three floor glides were solved together. '
               'Stage a: robust least squares on the traced features, from three starting guesses (best kept). '
               'Stage b: the same, plus the whole sofa outline and the houndstooth chaise region in every photo (overlap scores), so the form must match silhouettes, not only points I picked. '
               'Held-out test: refit with one photo removed, freeze the form, solve only that photo\'s camera, then score that photo. '
               'Scale: during the fit H = 750 holds the scale; at the end everything is rescaled so the overall width = 3400 (SoftZ). '
               'Assumptions: principal point at the image centre (images look uncropped), straight right module, circular middle back, an arm-back that runs straight on from the middle back and then curves round the chaise, '
               'chaise front = ellipse with a straight side tangent to it, seats and arms with rounded edges and a two-roll arm section.', body))
    rows = [['Photo', 'focal (px)', 'camera position (fit frame, mm)', 'looking (unit vector)']]
    for n, c in full['cams'].items():
        R, _ = cv2.Rodrigues(c[1:4]); C = -R.T @ c[4:7]
        rows.append([n, f'{c[0]:.0f}', f'{C[0]:.0f}, {C[1]:.0f}, {C[2]:.0f}', ', '.join(f'{v:.2f}' for v in R[2])])
    t = Table(rows, colWidths=[W * .1, W * .15, W * .4, W * .35]); t.setStyle(TS); S.append(t)
    S.append(P('Focal length and camera distance trade against each other in single product shots; this is why depth is the least certain dimension.', small))
    S.append(PageBreak())
    # ---- page 5: measurement table
    S.append(P('4. Measurement table (W = 3400 scale)', h2))
    keys = [('W', 'overall width', 'P1 P2 P3', 'scale (fixed)'), ('D', 'overall depth', 'P1 P2 P3', 'chaise reach forward'), ('H', 'back height', 'P1 P2', ''),
            ('arm_h', 'arm / arm-back height', 'P1 P2 P3', ''), ('seat_h', 'seat height (front crown)', 'P1 P3', ''), ('chaise_h', 'chaise seat height', 'P1 P2 P3', ''),
            ('crease_h', 'arm crease height', 'P1 P2 P3', ''), ('plinth_h', 'upholstery clear of floor', 'P1', ''), ('C_width', 'right module width', 'P1 P2 P3', ''),
            ('C_seat_w', 'right seat width', 'P1', ''), ('C_depth', 'right module depth', 'P1 P3', ''), ('arm_w', 'right arm width', 'P1', ''),
            ('back_t', 'back thickness at seat', 'P1 P3', 'hit the model lower limit'), ('B_back_arc', 'middle back length (arc)', 'P1 P2 P3', ''),
            ('B_back_R', 'middle back radius', 'P1 P2 P3', ''), ('B_seat_back', 'middle seat along the back', 'P1 P2 P3', ''), ('B_front', 'middle seat front edge', 'P1 P2 P3', ''),
            ('ring_R_out', 'arm-back outer radius', 'P2 P3', ''), ('ring_w', 'arm-back width', 'P2 P3', ''),
            ('armback_straight', 'arm-back straight run after the middle back', 'P1 P3', 'joint hidden by a cushion'), ('chaise_w', 'chaise width', 'P1 P2 P3', ''),
            ('chaise_d', 'chaise depth', 'P1 P2 P3', ''), ('chaise_side', 'chaise straight side', 'P2 P3', '')]
    rows = [['Measure', 'Ratio to W', 'mm', 'held-out range (mm)', 'photos', 'note']]
    for key, lab, src, note in keys:
        lo, hi = rng(key)
        rows.append([lab, f'{d[key]/d["W"]:.3f}', f'{d[key]:.0f}', f'{lo:.0f} - {hi:.0f}', src, note])
    t = Table(rows, colWidths=[W * .26, W * .1, W * .1, W * .16, W * .13, W * .25], repeatRows=1); t.setStyle(TS); S.append(t)
    S.append(PageBreak())
    # ---- page 6-7: overlays
    S.append(P('5. Overlays at each photo\'s own camera (all three photos used)', h2))
    S.append(P('Colour = model (purple backs, blue seats, green arms, yellow chaise). Blue line = model outline, white = photo outline; orange = model chaise, white = photo chaise. Grey = throw cushions, not scored.', small))
    ims = [J(OUT / f'fig_fit_{n}.png', width=W / 3 - 4, height=(W / 3 - 4) * 0.8) for n in ('P1', 'P2', 'P3')]
    S.append(Table([ims], colWidths=[W / 3] * 3))
    rows = [['Photo', 'outline overlap', 'chaise overlap', 'mean outline gap (px)', 'mean chaise gap (px)']]
    for n in ('P1', 'P2', 'P3'):
        s_ = sc[n]; rows.append([n, f"{s_['iou_sofa']*100:.1f}%", f"{s_['iou_chaise']*100:.1f}%", f"{s_['edge_sofa']:.1f}", f"{s_['edge_chaise']:.1f}"])
    t = Table(rows, colWidths=[W * .12] + [W * .2] * 4); t.setStyle(TS); S.append(t)
    S.append(PageBreak())
    S.append(P('6. Held-out test - the form never saw this photo', h2))
    S.append(P('For each photo: the form was fitted to the other two only, then frozen; only this photo\'s camera was solved (from its features and outline). Targets were 95% (fitted) and 92% (held out).', small))
    ims = [J(OUT / f'fig_heldout_{n}.png', width=W / 3 - 4, height=(W / 3 - 4) * 0.8) for n in ('P1', 'P2', 'P3')]
    S.append(Table([ims], colWidths=[W / 3] * 3))
    rows = [['Held out', 'fitted on', 'outline overlap', 'chaise overlap', 'mean outline gap (px)', 'W at H 750', 'D at W 3400']]
    for h in ('P1', 'P2', 'P3'):
        r = loo[h]; tt = r['test']
        rows.append([h, ' + '.join(r['train']), f"{tt['iou_sofa']*100:.1f}%", f"{tt['iou_chaise']*100:.1f}%", f"{tt['edge_sofa']:.1f}", f"{r['summary']['W']:.0f}", f"{alts[h]['D']:.0f}"])
    t = Table(rows, colWidths=[W * .1, W * .14, W * .15, W * .15, W * .16, W * .14, W * .14]); t.setStyle(TS); S.append(t)
    S.append(PageBreak())
    # ---- page 8: checklist
    S.append(P('7. Feature checklist (final fit)', h2))
    rows = [['Photo', 'Feature', 'mean miss (px)', 'max (px)', 'trace sigma', 'status']]
    for (n, nm), v in sorted(per.items()):
        sig = OBS[n][nm][2]
        ok = np.mean(v) <= 2 * sig
        rows.append([n, nm, f'{np.mean(v):.1f}', f'{np.max(v):.1f}', f'{sig}', 'matched' if ok else 'NOT matched'])
    t = Table(rows, colWidths=[W * .08, W * .3, W * .14, W * .12, W * .12, W * .2], repeatRows=1)
    st = TableStyle(TS.getCommands() + [('TEXTCOLOR', (5, i), (5, i), colors.red) for i, r in enumerate(rows) if r[5] == 'NOT matched'])
    t.setStyle(st); S.append(t)
    S.append(PageBreak())
    # ---- page 9: tape + unknowns
    S.append(P('8. Floor-tape mock-up (independent check)', h2))
    S.append(P('Sheet 3 of SF14_form_approval_drawings.pdf gives the footprint as numbered points (X from the right arm face, Y from the back line). '
               'Tape it full size on the factory floor, then photograph it from the P1 station and lay that photo over SF-014-main.webp at 50% opacity. '
               'If the tape sits under the SoftZ sofa\'s floor outline, the plan is right; where it does not, measure the miss on the floor in mm.', body))
    for s_ in station:
        S.append(P('- ' + s_, body))
    S.append(Spacer(1, 6))
    S.append(P('9. Open unknowns (the photos cannot show these; ranges, not guesses)', h2))
    unk = [f'Overall depth: {rng("D")[0]:.0f}-{rng("D")[1]:.0f} at W 3400, published 1600. Settle with SoftZ or the tape mock-up before freezing the chaise length.',
           'Back cushion rake and thickness: the back thickness at seat level sits at the model\'s lower limit; the held-out fits give up to about 360. The photos only see its top and the seat line.',
           'Underside: plinth inset and glide positions are inferred from a dark band and three visible glides; only the plinth height is measured.',
           'Arm-back inner face: hidden by the throw cushions and the chaise in all three photos; its inner radius comes from the chaise outline, not seen directly.',
           'Back of the sofa: no photo shows it; the back face is assumed vertical and smooth.',
           'Seat cushion softness and crown: the photos show the cushions unloaded; the foam spec decides the final sitting height.',
           'Lens: principal point assumed at the image centre; if SoftZ cropped the photos off-centre, depth shifts further.']
    for u in unk:
        S.append(P('- ' + u, body))
    doc.build(S)


if __name__ == '__main__':
    main()
