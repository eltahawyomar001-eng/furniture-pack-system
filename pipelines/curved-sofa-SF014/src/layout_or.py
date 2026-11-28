"""Back frame layout as an operations-research problem (REV-C), same method as the
Shiftfy optimiser: hard rules never broken, goals priced in one place, solved with
Google OR-Tools CP-SAT, deterministic, cross-checked by an independent solver
(harness/or_crosscheck.py: HiGHS MILP + exact dynamic programme).

Per module back (B curved, C straight) the decision is:
  x(k)  a back former pair (lower + upper) stands at grid position u(k)
  b(k)  that former also carries a seat bearer in front of it
along the rear face, between the two joint formers (fixed, they carry the bolts).

Hard rules
  H1  joint formers at both ends; the B/C joint former always carries a bearer
  H2  rear skins (2 x 4 mm ply, upper and lower band) span <= SKIN_SPAN between formers
  H3  seat deck (18 mm) spans <= DECK_SPAN between bearers (widest point; B: to the chaise-joint bearer)
  H4  a bearer only where it has >= 180 mm of seat in front of it (geometry from model.py)
  H5  b(k) <= x(k): a bearer stands in front of a former
Goals (points; one place, change here)
  G1  each interior former pair            FORMER points (2 CNC parts, 6 tabs, assembly)
  G2  each bearer                           BEARER points
  G3  skin sag per span   SAG * (span / SKIN_SPAN)^4   (plate deflection ~ span^4)
  G4  deck sag per span   SAG_DECK * (span / DECK_SPAN)^4
The model is a shortest path with a coupled second path (bearers on chosen formers):
arc variables y(i,j) = consecutive formers i -> j, z(i,j) = consecutive bearers.
"""
import hashlib, json
from pathlib import Path
from ortools.sat.python import cp_model

CACHE = Path(__file__).resolve().parents[1] / 'build/layout_or_cache.json'

# H2: 2 x 4 mm ply skin, 2 kPa lean-back load over 330 mm: ~0.9 mm (simply supported strip).
# H3: 18 mm birch ply deck, 3 kPa seat load over 560 mm: ~1.0 mm; 1 kN knee on a 300 mm strip: ~3 mm.
SKIN_SPAN = 330.0
DECK_SPAN = 560.0
GRID = 10.0
FORMER, BEARER, SAG, SAG_DECK = 10.0, 6.0, 10.0, 6.0
SCALE = 100000                     # CP-SAT works in integers: points x 100000


def arcs(u, span, ok=None):
    """Allowed consecutive pairs (i, j) with 0 < u[j] - u[i] <= span (optionally on allowed nodes)."""
    out = []
    for i in range(len(u)):
        for j in range(i + 1, len(u)):
            g = u[j] - u[i]
            if g > span + 1e-6:
                break
            if ok is None or (ok[i] and ok[j]):
                out.append((i, j, g))
    return out


def build_problem(L, bearer_ok, deck_scale, end_gap=None):
    """Grid problem for one module back.
    L           length between the two joint formers along the rear skin
    bearer_ok   f(u) -> bool, H4
    deck_scale  ledge length per unit u (B: ledge radius / skin radius; C: 1)
    end_gap     f(u) -> widest deck span from a bearer at u to the closing bearer on the far
                side (B: the chaise-joint bearer along L); None = the end joint former closes"""
    n = int(round(L / GRID))
    u = [L * k / n for k in range(n + 1)]
    ok = [True] + [bool(bearer_ok(x)) for x in u[1:]]
    ya = arcs(u, SKIN_SPAN)
    ub = [x * deck_scale for x in u]
    za = [(i, j, g) for (i, j, g) in arcs(ub, DECK_SPAN, ok)]
    eg = None if end_gap is None else [end_gap(x) if ok[k] else None for k, x in enumerate(u)]
    return dict(L=L, u=u, ok=ok, ya=ya, za=za, ub=ub, end_gap=eg, deck_scale=deck_scale)


def arc_cost_y(j, g, n):
    return (FORMER if j != n else 0.0) + SAG * (g / SKIN_SPAN) ** 4


def arc_cost_z(j, g):
    return BEARER + SAG_DECK * (g / DECK_SPAN) ** 4


def end_cost_z(i, pr):
    """Closing deck span from the last bearer i to the far-side bearer."""
    g = pr['end_gap'][i]
    if g is None or g > DECK_SPAN + 1e-6:
        return None
    return SAG_DECK * (g / DECK_SPAN) ** 4


def solve(pr, name):
    """CP-SAT solution, cached by a hash of the problem and the prices (every script imports
    model.py; the layout is solved once per change and reused)."""
    key = hashlib.sha256(json.dumps([pr['u'], pr['ok'], pr['ya'], pr['za'], pr['end_gap'], SKIN_SPAN, DECK_SPAN,
                                     FORMER, BEARER, SAG, SAG_DECK, GRID], default=float).encode()).hexdigest()
    try:
        cache = json.loads(CACHE.read_text())
    except (OSError, ValueError):
        cache = {}
    if cache.get(name, {}).get('key') == key:
        return cache[name]['solution']
    sol = solve_cpsat(pr)
    cache[name] = dict(key=key, solution=sol, problem=pr)
    CACHE.parent.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache, default=float))
    return sol


def solve_cpsat(pr, seconds=60.0):
    n = len(pr['u']) - 1
    m = cp_model.CpModel()
    y = {(i, j): m.NewBoolVar(f'y{i}_{j}') for i, j, _ in pr['ya']}
    z = {(i, j): m.NewBoolVar(f'z{i}_{j}') for i, j, _ in pr['za']}
    x = [m.NewBoolVar(f'x{k}') for k in range(n + 1)]
    b = [m.NewBoolVar(f'b{k}') for k in range(n + 1)]
    out_y = {k: [] for k in range(n + 1)}; in_y = {k: [] for k in range(n + 1)}
    for (i, j) in y:
        out_y[i].append(y[i, j]); in_y[j].append(y[i, j])
    out_z = {k: [] for k in range(n + 1)}; in_z = {k: [] for k in range(n + 1)}
    for (i, j) in z:
        out_z[i].append(z[i, j]); in_z[j].append(z[i, j])
    # H1: the former path runs from joint 0 to joint n
    m.Add(x[0] == 1); m.Add(x[n] == 1)
    m.Add(sum(out_y[0]) == 1); m.Add(sum(in_y[n]) == 1)
    for k in range(1, n):
        m.Add(sum(in_y[k]) == x[k]); m.Add(sum(out_y[k]) == x[k])
    # bearer path from joint 0 (B/C joint bearer) to the closing bearer
    endz = {}
    m.Add(b[0] == 1)
    for k in range(n + 1):
        if not pr['ok'][k]:
            m.Add(b[k] == 0)
        m.Add(b[k] <= x[k])                                          # H5
    if pr['end_gap'] is None:
        m.Add(b[n] == 1)
        m.Add(sum(in_z[n]) == 1)
        for k in range(1, n):
            m.Add(sum(in_z[k]) == b[k]); m.Add(sum(out_z[k]) == b[k])
        m.Add(sum(out_z[0]) == 1)
    else:
        for k in range(n + 1):
            c = end_cost_z(k, pr)
            if c is not None:
                endz[k] = (m.NewBoolVar(f'e{k}'), c)
        for k in range(n + 1):
            outs = out_z[k] + ([endz[k][0]] if k in endz else [])
            if k == 0:
                m.Add(sum(outs) == 1)
            else:
                m.Add(sum(in_z[k]) == b[k]); m.Add(sum(outs) == b[k])
    obj = [int(round(SCALE * arc_cost_y(j, g, n))) * y[i, j] for i, j, g in pr['ya']]
    obj += [int(round(SCALE * arc_cost_z(j, g))) * z[i, j] for i, j, g in pr['za']]
    obj += [int(round(SCALE * c)) * v for v, c in endz.values()]
    m.Minimize(sum(obj))
    s = cp_model.CpSolver()
    s.parameters.num_workers = 1                 # one worker + fixed seed: same input, same layout
    s.parameters.random_seed = 7
    s.parameters.linearization_level = 2         # full LP relaxation: proves the optimum on these sizes
    s.parameters.max_deterministic_time = seconds
    st = s.Solve(m)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), s.StatusName(st)
    formers = [k for k in range(n + 1) if s.Value(x[k])]
    bearers = [k for k in range(n + 1) if s.Value(b[k])]
    return dict(status=s.StatusName(st), cost=s.ObjectiveValue() / SCALE, bound=s.BestObjectiveBound() / SCALE,
                formers=[pr['u'][k] for k in formers], bearers=[pr['u'][k] for k in bearers],
                former_idx=formers, bearer_idx=bearers)


def cost_of(pr, formers, bearers):
    """Price a layout with the same goals (used by the cross-check)."""
    n = len(pr['u']) - 1
    c = 0.0
    for i, j in zip(formers, formers[1:]):
        c += arc_cost_y(j, pr['u'][j] - pr['u'][i], n)
    for i, j in zip(bearers, bearers[1:]):
        c += arc_cost_z(j, pr['ub'][j] - pr['ub'][i])
    if pr['end_gap'] is not None:
        c += end_cost_z(bearers[-1], pr)
    return c
