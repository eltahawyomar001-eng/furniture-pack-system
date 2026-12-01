"""Per-trade packs (edge plan, edge 2), with the leak mark on the CNC files (edge 5).

The full Arabic handoff (send_pack.py) stays with us. Each person at the factory gets one zip, sent to
them directly (not through the courier), holding only the stages they work on:

    factory_owner  stage 01: summary, confirmation sheet, pictures of the agreed shape
    engineer       stages 02, 06, 09: drawing set, sizes, setting-out, QC, receipt, and the shop guide (PDF only)
    purchasing     stage 03: materials lists
    cnc            stage 04: cut files and sheet pictures; every DXF carries this recipient's leak mark
    carpenter      stage 05: frame drawings, cut and timber lists, frame pictures (no shop guide)
    upholsterer    stages 07, 08: foam, templates, sections, fabric map, and pictures of the finished look

No one gets stage 00 (the route through the whole job, the release notes), stage 10 (engineering DXF
drawings, 3D models, editable DOCX, check results), the full file index, or any GLB or DOCX.

Each run that finds new content (a new revision, changed files or changed recipients) makes a new issue.
The issue is recorded in trade_packs/registry.json: who got which files (with SHA-256), the random seed and
symbols of every marked sheet, and a snapshot of the master DXFs. find_leak.py reads it.

  python src/trade_packs.py               # new issue only if something changed
  python src/trade_packs.py --force       # new issue anyway (e.g. the same person gets a fresh copy)
"""
import csv, datetime, hashlib, json, re, secrets, shutil, subprocess, sys, zipfile
from pathlib import Path
from handoff import ROOT, PACK, FOLDERS, REV, REV_AR, assets
import leak_mark as LM

OUT = ROOT / 'trade_packs'                      # our side only: never sent as a whole
REG = OUT / 'registry.json'
RECIPIENTS = ROOT / 'trade_recipients.json'
MCP = Path.home() / '.claude/skills/craft-suite/scripts/craft_mcp.py'

DST = {src: dst for src, dst, _ in assets()}
GUIDE = DST['docs/SF14_shop-guide_AR.pdf']
LOOK = ['previews/3D_SF14_finished.png', 'previews/3D_SF14_finished_left.png', 'previews/3D_SF14_finished_rear.png',
        'reference/original/SF-014-main.png', 'reference/original/SF-014-gallery-01.png', 'reference/original/SF-014-gallery-02.png']


def _renum(dst, folder, n):
    return folder + '/' + f'{n:02d}_' + Path(dst).name.split('_', 1)[1]


TRADES = {
    'factory_owner': dict(ar='صاحب_المصنع', stages=[1]),
    'engineer': dict(ar='المهندس', stages=[2, 6, 9], extra={GUIDE: FOLDERS[2] + '/06_دليل_الورشة_للمهندس_بس.pdf'}),
    'purchasing': dict(ar='المشتريات', stages=[3]),
    'cnc': dict(ar='مشغل_الماكينة', stages=[4], mark=True),
    'carpenter': dict(ar='النجار', stages=[5], drop=[GUIDE],
                      note='ورقة المرحلة بتقول ارجع لدليل الورشة التفصيلي لو فيه نقطة مختلفة. الدليل ده مع المهندس بس: لو أي نقطة مش واضحة أو مختلفة، اسأل المهندس.'),
    'upholsterer': dict(ar='المنجد', stages=[7, 8],
                        extra={DST[s]: _renum(DST[s], FOLDERS[7], 11 + i) for i, s in enumerate(LOOK)}),
}
FORBIDDEN = re.compile(r'\.(glb|docx|json|py)$', re.I)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def plan(trade):
    """(path in the full pack, path in this trade's zip) for every file the trade gets."""
    t = TRADES[trade]; full = ROOT / PACK; out = []
    for s in t['stages']:
        for p in sorted((full / FOLDERS[s]).rglob('*')):
            rel = str(p.relative_to(full))
            if p.is_file() and rel not in t.get('drop', []) and not FORBIDDEN.search(rel):
                out.append((rel, rel))
    out += list(t.get('extra', {}).items())
    return out


def purposes():
    with (ROOT / PACK / '98_لو_بتدور_على_ملف_شوف_مكانه_هنا.csv').open(encoding='utf-8-sig') as fh:
        rows = list(csv.reader(fh))[1:]
    return {r[0]: r[1] for r in rows if len(r) > 1}


def notice(r, trade, date, issue, marked):
    t = TRADES[trade]
    first = FOLDERS[t['stages'][0]]
    lines = [
        f"الملفات دي سرية ومتسلمة لـ: {r['name']} ({t['ar'].replace('_', ' ')})",
        f"كنبة حمرا مقوسة نسخة {REV_AR}. اتسلمت يوم {date}. رقم التسليم {issue}.",
        '',
        'دي الملفات اللي شغلك محتاجها بس.',
        'ممنوع تبعتها أو تصورها أو تديها لحد تاني، جوه المصنع أو براه، من غير إذن مكتوب من صاحب الشغل.',
        'الملفات دي متسجلة باسمك وبتاريخ التسليم.',
    ]
    if marked:
        lines.append('ملفات القص دي معمولة ليك انت، ومتعلّمة باسمك.')
    if t.get('note'):
        lines.append(t['note'])
    lines += [
        'لو محتاج ملف مش هنا، اطلبه من صاحب الشغل، متطلبوش من حد تاني.',
        '',
        f"ابدأ بفولدر {first.replace('_', ' ')}، وافتح أول ملف فيه: 00 افتحني الأول.",
        'سيب امتداد الملف اللي بعد النقطة زي ما هو علشان الملفات تفتح صح.',
    ]
    return '\n'.join(lines) + '\n'


def render_previews(pairs, work):
    """Redraw each marked sheet's picture so it shows the marked positions (same look as cnc.py's preview)."""
    calls = []
    for dxf, pdf in pairs:
        calls.append({'name': 'execute', 'arguments': {'command': 'open', 'params': {'path': str(dxf)}}})
        for layer in ('CUT_OUTSIDE_THROUGH', 'CUT_INSIDE_THROUGH', 'MARK_NO_CUT', 'LABELS', 'SHEET'):
            calls.append({'name': 'execute', 'arguments': {'command': 'layer.set', 'params': {'name': layer, 'color': 7}}})
        calls.append({'name': 'execute', 'arguments': {'command': 'exportpdf', 'params': dict(
            path=str(pdf), paper='A3', landscape=True, scale='1:7', fit=False, window=[[-100, -400], [2840, 1679]], lineweights=True)}})
    cj = work / 'preview_calls.json'; cj.write_text(json.dumps(calls))
    res = subprocess.run(['python3', str(MCP), 'run', 'cadcraft', str(cj), '--root', str(ROOT)], capture_output=True, text=True)
    errs = [l for l in (res.stdout + res.stderr).splitlines() if 'ISERROR' in l or 'Traceback' in l]
    if errs or not all(Path(p).exists() for _, p in pairs):
        raise RuntimeError('preview render failed: ' + ' | '.join(errs[:4]))
    for _, pdf in pairs:
        subprocess.run(['pdftoppm', '-r', '130', '-png', '-singlefile', str(pdf), str(Path(pdf).with_suffix(''))], check=True)


def fingerprint(recips):
    full = ROOT / PACK; h = hashlib.sha256()
    for trade in TRADES:
        for src, _ in plan(trade):
            h.update(src.encode()); h.update(sha(full / src).encode())
    h.update(json.dumps(recips, ensure_ascii=False, sort_keys=True).encode())
    for code in ('trade_packs.py', 'leak_mark.py'):            # a code change makes a new issue too
        h.update(sha(Path(__file__).with_name(code)).encode())
    return h.hexdigest()


def build(force=False):
    full = ROOT / PACK
    assert full.is_dir(), 'run send_pack.py first'
    recips = json.loads(RECIPIENTS.read_text(encoding='utf-8'))['recipients']
    for r in recips:
        assert r['trade'] in TRADES, r
    reg = json.loads(REG.read_text(encoding='utf-8')) if REG.exists() else {'issues': []}
    fp = fingerprint(recips)
    same = [i for i in reg['issues'] if i['rev'] == REV and i['fingerprint'] == fp]
    if same and not force:
        print('trade packs: nothing changed since issue', same[-1]['issue'], '- no new issue')
        return same[-1]
    date = datetime.date.today().isoformat(); issue = secrets.token_hex(4)
    idir = OUT / f'REV-{REV}_{date}_{issue}'
    work = OUT / '_work' / issue
    idir.mkdir(parents=True); work.mkdir(parents=True)
    # snapshot of the master DXFs, so leaks can still be traced after later revisions overwrite them
    masters = OUT / 'masters' / f'REV-{REV}_{fp[:8]}'
    masters.mkdir(parents=True, exist_ok=True)
    sheet_src = {DST[s]: s for s in DST if s.startswith('cnc/SF14/') and s.endswith('.dxf')}
    for dst in sheet_src:
        shutil.copy2(full / dst, masters / Path(dst).name)
    why = purposes(); entry = dict(issue=issue, date=date, rev=REV, fingerprint=fp, masters=str(masters.relative_to(OUT)), recipients=[])
    counts = {}
    for r in recips:
        counts[r['trade']] = counts.get(r['trade'], 0) + 1
    for r in recips:
        trade = r['trade']; t = TRADES[trade]
        name = PACK + '_' + t['ar'] + ('_' + r['name'].replace(' ', '_') if counts[trade] > 1 else '')
        pdir = idir / name; pdir.mkdir()
        files, marks = [], {}
        mark_pairs = []
        for src, dst in plan(trade):
            d = pdir / dst; d.parent.mkdir(parents=True, exist_ok=True)
            if t.get('mark') and dst.endswith('.dxf'):
                seed = secrets.token_hex(8)
                stem = Path(sheet_src[dst]).stem                      # ASCII name for CADCraft
                tmp = work / r['id']; tmp.mkdir(exist_ok=True)
                used, options = LM.embed(full / src, tmp / (stem + '.dxf'), seed)
                shutil.copy2(tmp / (stem + '.dxf'), d)
                marks[Path(dst).name] = dict(seed=seed, used=used, options=options)
                mark_pairs.append((tmp / (stem + '.dxf'), tmp / (stem + '_print.pdf')))
            else:
                shutil.copy2(full / src, d)
        if mark_pairs:
            render_previews(mark_pairs, work)
            png = {DST['cnc/SF14/' + Path(x).stem + '.dxf']: DST['cnc/SF14/preview/' + Path(x).stem + '.png'] for x, _ in mark_pairs}
            for dxf_dst, png_dst in png.items():
                shutil.copy2(work / r['id'] / (Path(sheet_src[dxf_dst]).stem + '_print.png'), pdir / png_dst)
        (pdir / '00_اقراني_الأول_الملفات_دي_سرية.txt').write_text(notice(r, trade, date, issue, bool(marks)), encoding='utf-8-sig')
        with (pdir / '98_الملفات_اللي_معاك.csv').open('w', encoding='utf-8-sig', newline='') as fh:
            w = csv.writer(fh); w.writerow(['الملف ومكانه', 'معمول علشان إيه'])
            for src, dst in plan(trade):
                w.writerow([dst, why.get(src, why.get(dst, ''))])
        for p in sorted(pdir.rglob('*')):
            assert not re.search('[A-Za-z]', p.stem), p
            if p.is_file():
                files.append(dict(path=str(p.relative_to(pdir)), sha256=sha(p)))
        zp = idir / (name + '.zip')
        with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
            for p in sorted(pdir.rglob('*')):
                if p.is_file():
                    z.write(p, p.relative_to(idir))
        with zipfile.ZipFile(zp) as z:
            assert z.testzip() is None
        entry['recipients'].append(dict(id=r['id'], name=r['name'], trade=trade, zip=zp.name, zip_sha256=sha(zp),
                                        files=files, marks=marks))
        print(f"  {t['ar']}: {len(files)} files, {round(zp.stat().st_size / 1e6, 2)} MB" + (f", {len(marks)} marked sheets" if marks else ''))
    shutil.rmtree(work)
    reg['issues'].append(entry)
    REG.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding='utf-8')
    print('trade packs: issue', issue, '->', idir)
    return entry


if __name__ == '__main__':
    build(force='--force' in sys.argv)
