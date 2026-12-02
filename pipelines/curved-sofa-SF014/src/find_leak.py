"""Who leaked this? Give it the leaked cut files: one DXF, a folder or a zip. Labels may be stripped and layers
renamed. It matches every DXF to a master sheet from any issue, reads where each part sits, and compares
that with every recipient's recorded mark. Evidence is added up over all the sheets found.

  python src/find_leak.py LEAKED.dxf|FOLDER|ZIP
"""
import json, sys, tempfile, zipfile
from math import prod
from pathlib import Path
import ezdxf
import leak_mark as LM
from trade_packs import OUT, REG


def dxfs(path):
    p = Path(path)
    if p.suffix.lower() == '.zip':
        d = Path(tempfile.mkdtemp())
        with zipfile.ZipFile(p) as z:
            z.extractall(d)
        p = d
    # dedupe: on Windows '*.dxf' and '*.DXF' match the same files, which counted every sheet twice (Windows port fix)
    return [p] if p.is_file() else sorted({q.resolve() for q in list(p.rglob('*.dxf')) + list(p.rglob('*.DXF'))})


def which_master(leaked, masters):
    """EVERY master sheet with the same parts (by area). ODN fix: re-issues keep the same part shapes, so stopping at
    the first match compared the leak with an older issue's recipients only."""
    L = sorted(round(g['poly'].area) for g in LM.parts(ezdxf.readfile(leaked), None))
    hits = []
    for m in masters:
        A = sorted(round(g['poly'].area) for g in LM.parts(ezdxf.readfile(m), LM.CUT))
        if len(A) == len(L) and all(abs(a - b) <= max(2, 1e-4 * a) for a, b in zip(A, L)):
            hits.append(m)
    return hits


def main(path):
    reg = json.loads(REG.read_text(encoding='utf-8'))
    masters = sorted((OUT / 'masters').rglob('*.dxf'))
    tally = {}
    for f in dxfs(path):
        hits = which_master(f, masters)
        if not hits:
            print('no master matches', f.name); continue
        print(f'{f.name}: matches ' + ', '.join(f'{m.parent.name}/{m.name}' for m in hits))
        for m in hits:
            seen = LM.observe(m, f)
            mdir = m.parent.relative_to(OUT).as_posix()      # registry stores forward slashes (Windows port fix)
            for i in reg['issues']:
                if i['masters'] != mdir:
                    continue
                for r in i['recipients']:
                    mk = r['marks'].get(m.name)
                    if not mk:
                        continue
                    s, n = LM.score(seen, mk['used'], mk['options'])
                    chance = prod(1 / o for a, o in zip(seen, mk['options']) if a is not None and o > 1)
                    key = (i['issue'], i['date'], r['id'], r['name'])
                    t = tally.setdefault(key, [0.0, 0, 1.0]); t[0] += s * n; t[1] += n; t[2] *= chance
    if not tally:
        print('nothing to compare'); return
    rows = sorted(tally.items(), key=lambda kv: -kv[1][0] / max(1, kv[1][1]))
    print('\nissue    date        recipient            parts matching')
    for (iss, date, rid, name), (hit, n, chance) in rows:
        print(f'{iss}  {date}  {rid:18s} {hit:.0f}/{n}  ({name})')
    (iss, date, rid, name), (hit, n, chance) = rows[0]
    second = rows[1][1][0] / rows[1][1][1] if len(rows) > 1 and rows[1][1][1] else 0
    if hit == n and n and second < 0.9:
        print(f'\nMost likely source: {name} ({rid}), issue {iss} of {date}. All {n} movable parts match; '
              f'the next best matches {second:.0%}. The chance that an unrelated copy matches all of them is about {chance:.1e}.')
    else:
        print('\nNo clean match: the files may have been re-nested, mixed from several recipients, or come from an unrecorded issue.')


if __name__ == '__main__':
    main(sys.argv[1])
