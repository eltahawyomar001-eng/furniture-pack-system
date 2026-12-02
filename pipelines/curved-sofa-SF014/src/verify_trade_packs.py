"""Check the latest issue of per-trade packs. The build stops on any failure.

Checks:
- need-to-know: each pack holds only its own stages; no GLB, DOCX, JSON, stage 00/10 or full index;
- nothing lost: together the packs carry every file of stages 01 to 09;
- integrity: files unchanged against the full pack (except the marked CNC files) and against the registry;
  zips sound, with UTF-8 names;
- the confidentiality notice names the recipient;
- every marked DXF: the same parts and holes as the master, moved only by the recorded symbols; 15 mm gap
  and edge kept; mm units; labels inside their parts; picture redrawn; it traces back to its own recipient
  and to no one else.
"""
import json, re, sys, zipfile
from pathlib import Path
import ezdxf
from shapely.affinity import translate
from handoff import ROOT, PACK, FOLDERS, REV
import leak_mark as LM
from trade_packs import OUT, REG, TRADES, plan, sha, RECIPIENTS, fingerprint


def main():
    checks = []
    def ck(name, ok, detail=''):
        checks.append(dict(check=name, ok=bool(ok), detail=str(detail)))
    reg = json.loads(REG.read_text(encoding='utf-8'))
    recips = json.loads(RECIPIENTS.read_text(encoding='utf-8'))['recipients']
    fp = fingerprint(recips)
    current = [i for i in reg['issues'] if i['rev'] == REV and i['fingerprint'] == fp]
    if not current:
        print('Trade pack checks: no issue matches the current pack and recipients - run trade_packs.py'); return False
    issue = current[-1]
    idir = next(OUT.glob(f"REV-{REV}_{issue['date']}_{issue['issue']}"))
    full = ROOT / PACK
    ck('every recipient in trade_recipients.json has a pack in this issue',
       {r['id'] for r in recips} == {r['id'] for r in issue['recipients']})
    covered = set()
    for r in issue['recipients']:
        t = TRADES[r['trade']]; zp = idir / r['zip']; pdir = idir / r['zip'][:-4]
        ck('zip hash matches the registry', sha(zp) == r['zip_sha256'], r['zip'])
        with zipfile.ZipFile(zp) as z:
            ck('zip is sound', z.testzip() is None, r['zip'])
            ck('Arabic names stored as UTF-8', all(i.flag_bits & 0x800 for i in z.infolist()), r['zip'])
            members = {n.split('/', 1)[1] for n in z.namelist()}
        ck('zip holds exactly the registered files', members == {f['path'] for f in r['files']}, r['zip'])
        allowed = {FOLDERS[s] for s in t['stages']}
        for f in r['files']:
            p = pdir / f['path']
            ck('file hash matches the registry', sha(p) == f['sha256'], f['path'])
            top = f['path'].split('/')[0]
            ck('only this trade\'s stages', top in allowed or '/' not in f['path'], f['path'])
            ck('no 3D model, editable document, data file or code', not re.search(r'\.(glb|docx|json|py)$', f['path']), f['path'])
        ck('no stage 00 or 10, no full index', not any(f['path'].startswith((FOLDERS[0], FOLDERS[10], '98_لو_بتدور')) for f in r['files']), r['zip'])
        note = (pdir / '00_اقراني_الأول_الملفات_دي_سرية.txt').read_text(encoding='utf-8-sig')
        ck('confidentiality notice names the recipient', r['name'] in note and issue['issue'] in note, r['zip'])
        for src, dst in plan(r['trade']):
            covered.add(src)
            if not (t.get('mark') and (dst.endswith('.dxf') or dst.endswith('.png'))):
                ck('content unchanged from the full pack', sha(full / src) == sha(pdir / dst), dst)
        for name, m in r['marks'].items():
            dst = next(d for s, d in plan(r['trade']) if d.endswith('/' + name))
            master = ROOT / 'trade_packs' / issue['masters'] / name
            marked = pdir / dst
            doc = ezdxf.readfile(marked)
            ck('marked DXF in mm', doc.header.get('$INSUNITS', 0) == 4, name)
            M = LM.parts(ezdxf.readfile(master), LM.CUT); K = LM.parts(doc, LM.CUT)
            ck('same number of parts as the master', len(M) == len(K), f'{name} {len(M)} {len(K)}')
            ok_shape = ok_sym = True
            for g, s in zip(M, m['used']):
                dx, dy = LM.SYMBOLS[s]; want = translate(g['poly'], dx, dy)
                h = min(K, key=lambda h: h['poly'].centroid.distance(want.centroid))
                ok_shape &= want.symmetric_difference(h['poly']).area < 1.0 and len(g['ents']) == len(h['ents'])
                ok_sym &= h['poly'].centroid.distance(want.centroid) < 0.01
            ck('every part the same shape, holes and labels as the master', ok_shape, name)
            ck('every part moved by exactly its recorded symbol', ok_sym, name)
            polys = [h['poly'] for h in K]
            gap = min((a.distance(b) for i, a in enumerate(polys) for b in polys[i + 1:]), default=99)
            ck('15 mm gap between parts kept', gap >= LM.GAP - 0.01, f'{name} {gap:.2f}')
            edge = min(min(p.bounds[0], p.bounds[1], LM.SHEET[0] - p.bounds[2], LM.SHEET[1] - p.bounds[3]) for p in polys)
            ck('15 mm sheet edge kept', edge >= LM.EDGE - 0.01, f'{name} {edge:.2f}')
            labels = [e for e in doc.modelspace() if e.dxftype() == 'TEXT' and e.dxf.layer == 'LABELS']
            inside = sum(any(h['poly'].contains(LM._anchor(e)) for h in K) for e in labels)
            mlabels = [e for e in ezdxf.readfile(master).modelspace() if e.dxftype() == 'TEXT' and e.dxf.layer == 'LABELS']
            minside = sum(any(g['poly'].contains(LM._anchor(e)) for g in M) for e in mlabels)
            ck('labels still sit inside their parts', inside == minside and len(labels) == len(mlabels), name)
            seen = LM.observe(master, marked)
            own, n = LM.score(seen, m['used'], m['options'])
            ck('the mark reads back as this recipient', own == 1.0, f'{name} {own:.2f} over {n} parts')
        # the picture of each marked sheet was redrawn (unless the draw left every part in place, when the
        # master's picture is already right)
        key = lambda s: re.search(r'لوح_(.+)_رقم_(\d+)_من_(\d+)', s).groups()
        moved = {key(n): any(r['marks'][n]['used']) for n in r['marks']}
        for src, dst in plan(r['trade']):
            if t.get('mark') and dst.endswith('.png') and moved.get(key(dst)):
                ck('sheet picture redrawn for this recipient', sha(full / src) != sha(pdir / dst), dst)
    # trace test across the whole issue: each CNC recipient's files point to them, summed over all sheets
    cnc = [r for r in issue['recipients'] if r['marks']]
    others = [r for i in reg['issues'] for r in i['recipients'] if r['marks'] and i['masters'] == issue['masters']]
    for r in cnc:
        pdir = idir / r['zip'][:-4]
        tot = {}
        for name in r['marks']:
            dst = next(d for s, d in plan(r['trade']) if d.endswith('/' + name))
            seen = LM.observe(ROOT / 'trade_packs' / issue['masters'] / name, pdir / dst)
            for o in others:
                if name in o['marks']:
                    m = o['marks'][name]; s, n = LM.score(seen, m['used'], m['options'])
                    a = tot.setdefault(o['id'] + '@' + o['zip'], [0, 0]); a[0] += s * n; a[1] += n
        mine = tot.pop(r['id'] + '@' + r['zip'])
        best_other = max((v[0] / v[1] for v in tot.values() if v[1]), default=0)
        ck('the whole CNC pack traces to its recipient and no one else', mine[0] == mine[1] and best_other < 0.9,
           f"{r['id']}: own {mine[0]:.0f}/{mine[1]}, best other {best_other:.2f}")
    # as_posix: plan() records forward-slash paths; on Windows str() would give backslashes (Windows port fix)
    stage_files = {p.relative_to(full).as_posix() for s in range(1, 10) for p in (full / FOLDERS[s]).rglob('*') if p.is_file()}
    ck('together the packs carry every file of stages 01 to 09', stage_files <= covered, sorted(stage_files - covered)[:5])
    bad = [c for c in checks if not c['ok']]
    (OUT / 'verification.json').write_text(json.dumps(dict(issue=issue['issue'], passed=len(checks) - len(bad), failed=len(bad), checks=checks), ensure_ascii=False, indent=1))
    print(f'Trade pack checks (issue {issue["issue"]}): {len(checks) - len(bad)} passed; {len(bad)} failed')
    for c in bad:
        print('  FAIL', c['check'], c['detail'])
    return not bad


if __name__ == '__main__':
    raise SystemExit(0 if main() else 1)
