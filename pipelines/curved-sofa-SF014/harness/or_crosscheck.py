"""Cross-check of the back frame layout (src/layout_or.py), as in the Shiftfy optimiser:
the same problem solved three independent ways must give the same optimum.

  1. CP-SAT (the build's solver, src/layout_or.py)
  2. HiGHS MILP via scipy.optimize.milp (same arc model, independent solver)
  3. exact dynamic programme over (last former, last bearer) - no solver at all

The problems come from the build (build/layout_or_cache.json, written by model.py).
  python harness/or_crosscheck.py  ->  harness/out/or_crosscheck.json
"""
import json, math, sys, time
from pathlib import Path
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import layout_or as LO                      # prices and rule limits only (one place), not the solver


def dp(pr):
    """Exact: states (i = last former, j = last bearer), forward over the grid."""
    u, ub, ok, n = pr['u'], pr['ub'], pr['ok'], len(pr['u']) - 1
    INF = float('inf')
    best = {(0, 0): (0.0, None)}
    order = sorted(range(n + 1))
    succ = {i: [] for i in range(n + 1)}
    for i, k, g in pr['ya']:
        succ[i].append((k, g))
    for i in order:
        states = [(s, v) for s, v in best.items() if s[0] == i]
        for (i_, j), (c, _) in states:
            for k, g in succ[i]:
                base = c + LO.arc_cost_y(k, g, n)
                cand = [((k, j), base)]
                if ok[k]:
                    gd = ub[k] - ub[j]
                    if 0 < gd <= LO.DECK_SPAN + 1e-6:
                        cand.append(((k, k), base + LO.arc_cost_z(k, gd)))
                for s, v in cand:
                    if v < best.get(s, (INF,))[0] - 1e-12:
                        best[s] = (v, (i_, j))
    finals = []
    for (i, j), (c, _) in best.items():
        if i != n:
            continue
        if pr['end_gap'] is None:
            if j == n:
                finals.append((c, (i, j)))
        else:
            e = LO.end_cost_z(j, pr)
            if e is not None:
                finals.append((c + e, (i, j)))
    cost, s = min(finals)
    formers, bearers = [], []
    while s is not None:
        i, j = s
        formers.append(i)
        if not bearers or bearers[-1] != j:
            bearers.append(j)
        s = best[s][1]
    return dict(cost=cost, formers=[u[k] for k in sorted(set(formers))], bearers=[u[k] for k in sorted(set(bearers))])


def highs(pr):
    """Same arc model as CP-SAT, solved as a MILP by HiGHS."""
    n = len(pr['u']) - 1
    ya, za = pr['ya'], pr['za']
    ends = [] if pr['end_gap'] is None else [(k, LO.end_cost_z(k, pr)) for k in range(n + 1) if LO.end_cost_z(k, pr) is not None]
    ny, nz, ne = len(ya), len(za), len(ends)
    N = ny + nz + 2 * (n + 1) + ne
    X0, B0, E0 = ny + nz, ny + nz + n + 1, ny + nz + 2 * (n + 1)
    c = np.zeros(N)
    for k, (i, j, g) in enumerate(ya):
        c[k] = LO.arc_cost_y(j, g, n)
    for k, (i, j, g) in enumerate(za):
        c[ny + k] = LO.arc_cost_z(j, g)
    for k, (node, cost) in enumerate(ends):
        c[E0 + k] = cost
    rows, lo, hi = [], [], []
    def row(coefs, l, h):
        rows.append(coefs); lo.append(l); hi.append(h)
    iny = {k: [] for k in range(n + 1)}; outy = {k: [] for k in range(n + 1)}
    for k, (i, j, g) in enumerate(ya):
        outy[i].append(k); iny[j].append(k)
    inz = {k: [] for k in range(n + 1)}; outz = {k: [] for k in range(n + 1)}
    for k, (i, j, g) in enumerate(za):
        outz[i].append(ny + k); inz[j].append(ny + k)
    endv = {node: E0 + k for k, (node, _) in enumerate(ends)}
    row({X0: 1}, 1, 1); row({X0 + n: 1}, 1, 1)
    row({k: 1 for k in outy[0]}, 1, 1); row({k: 1 for k in iny[n]}, 1, 1)
    for k in range(1, n):
        row({**{a: 1 for a in iny[k]}, X0 + k: -1}, 0, 0)
        row({**{a: 1 for a in outy[k]}, X0 + k: -1}, 0, 0)
    row({B0: 1}, 1, 1)
    for k in range(n + 1):
        row({B0 + k: 1, X0 + k: -1}, -np.inf, 0)
        if not pr['ok'][k]:
            row({B0 + k: 1}, 0, 0)
    if pr['end_gap'] is None:
        row({B0 + n: 1}, 1, 1); row({a: 1 for a in inz[n]}, 1, 1)
        for k in range(1, n):
            row({**{a: 1 for a in inz[k]}, B0 + k: -1}, 0, 0)
            row({**{a: 1 for a in outz[k]}, B0 + k: -1}, 0, 0)
        row({a: 1 for a in outz[0]}, 1, 1)
    else:
        for k in range(n + 1):
            outs = outz[k] + ([endv[k]] if k in endv else [])
            if k == 0:
                row({a: 1 for a in outs}, 1, 1)
            else:
                row({**{a: 1 for a in inz[k]}, B0 + k: -1}, 0, 0)
                row({**{a: 1 for a in outs}, B0 + k: -1}, 0, 0)
    A = lil_matrix((len(rows), N))
    for r, coefs in enumerate(rows):
        for k, v in coefs.items():
            A[r, k] = v
    res = milp(c, constraints=LinearConstraint(A.tocsr(), lo, hi), integrality=np.ones(N), bounds=Bounds(0, 1),
               options=dict(time_limit=300, mip_rel_gap=0))
    assert res.success, res.message
    x = res.x
    formers = [pr['u'][k] for k in range(n + 1) if x[X0 + k] > .5]
    bearers = [pr['u'][k] for k in range(n + 1) if x[B0 + k] > .5]
    return dict(cost=float(res.fun), formers=formers, bearers=bearers, status=res.message)


def main():
    probs = json.loads((ROOT / 'build/layout_or_cache.json').read_text())
    out = {}
    for name, entry in sorted(probs.items()):
        pr = entry['problem']
        pr['ya'] = [tuple(a) for a in pr['ya']]; pr['za'] = [tuple(a) for a in pr['za']]
        r = {}
        t0 = time.time(); r['cpsat'] = LO.solve_cpsat(pr); r['cpsat']['seconds'] = round(time.time() - t0, 2)
        t0 = time.time(); r['highs'] = highs(pr); r['highs']['seconds'] = round(time.time() - t0, 2)
        t0 = time.time(); r['dp'] = dp(pr); r['dp']['seconds'] = round(time.time() - t0, 2)
        costs = [r[k]['cost'] for k in ('cpsat', 'highs', 'dp')]
        r['agree'] = max(costs) - min(costs) < 1e-3 + 1e-6 * max(costs) * 1000
        r['repriced'] = {k: LO.cost_of(pr, [pr['u'].index(f) for f in r[k]['formers']], [pr['u'].index(b) for b in r[k]['bearers']])
                         for k in ('cpsat', 'highs', 'dp')}
        out[name] = r
        print(f"{name}: CP-SAT {r['cpsat']['cost']:.3f} ({r['cpsat']['status']}, bound {r['cpsat']['bound']:.3f})  "
              f"HiGHS {r['highs']['cost']:.3f}  DP {r['dp']['cost']:.3f}  -> {'AGREE' if r['agree'] else 'DIFFER'}")
        print(f"   formers {len(r['dp']['formers'])}: {[round(x) for x in r['dp']['formers']]}  bearers {[round(x) for x in r['dp']['bearers']]}")
    (ROOT / 'harness/out').mkdir(parents=True, exist_ok=True)
    (ROOT / 'harness/out/or_crosscheck.json').write_text(json.dumps(out, indent=1, default=float))
    return out


if __name__ == '__main__':
    main()
