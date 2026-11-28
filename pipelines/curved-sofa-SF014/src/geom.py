"""Small 2D geometry helpers: curves, dog-bones, and arc fitting for CNC output.

CNC contours go out as LWPOLYLINEs with true arcs (bulges): a densely sampled
outline is fitted with straight segments and circular arcs inside a tolerance,
so the router follows smooth arcs instead of thousands of tiny facets.
"""
import math
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union

FIT_TOL = 0.03          # mm, max distance of the fitted contour from the true curve
MIN_ARC_R = 2.5         # mm, below the 6 mm cutter radius an arc is replaced by the true corner


def bezier(p0, p1, p2, p3, n=80):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


def resample(pts, step=1.0):
    """Points along a polyline at most `step` apart (keeps the vertices)."""
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        n = max(1, int(math.ceil(L / step)))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    return out


def dogbone_slot(x0, y0, x1, y1, closed_end, r):
    """Rectangle slot plus dog-bones in the two corners of the closed end.
    closed_end: 'x0' | 'x1' | 'y0' | 'y1'. The cutter (radius r) can then clear
    the corners, so the mating 18 mm part seats fully."""
    g = box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
    xa, xb, ya, yb = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
    d = r / math.sqrt(2)
    if closed_end == 'x1':
        cs = [(xb - d, ya + d), (xb - d, yb - d)]
    elif closed_end == 'x0':
        cs = [(xa + d, ya + d), (xa + d, yb - d)]
    elif closed_end == 'y1':
        cs = [(xa + d, yb - d), (xb - d, yb - d)]
    else:
        cs = [(xa + d, ya + d), (xb - d, ya + d)]
    return unary_union([g] + [Point(c).buffer(r, 64) for c in cs])


def _circle3(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def _line_ok(pts, i, j, tol):
    (x0, y0), (x1, y1) = pts[i], pts[j]
    L = math.hypot(x1 - x0, y1 - y0)
    if L < 1e-9:
        return False
    for k in range(i + 1, j):
        x, y = pts[k]
        if abs((x1 - x0) * (y0 - y) - (x0 - x) * (y1 - y0)) / L > tol:
            return False
    return True


def _arc_ok(pts, i, j, tol):
    if j - i < 2:
        return None
    m = (i + j) // 2
    c = _circle3(pts[i], pts[m], pts[j])
    if c is None:
        return None
    (ux, uy), R = c
    if R > 1e5 or R < MIN_ARC_R:
        return None          # an arc tighter than the cutter cannot be machined; keep the corner
    for k in range(i + 1, j):
        a1 = math.atan2(pts[k][1] - pts[k - 1][1], pts[k][0] - pts[k - 1][0])
        a2 = math.atan2(pts[k + 1][1] - pts[k][1], pts[k + 1][0] - pts[k][0])
        if abs((a2 - a1 + math.pi) % (2 * math.pi) - math.pi) > math.radians(20):
            return None      # never smooth an arc across a sharp corner
    for k in range(i + 1, j):
        if abs(math.hypot(pts[k][0] - ux, pts[k][1] - uy) - R) > tol:
            return None
    # mid-chord check (samples are 1 mm apart, so the chord sagitta is negligible)
    for k in range(i, j):
        mx, my = (pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2
        if abs(math.hypot(mx - ux, my - uy) - R) > tol + (math.dist(pts[k], pts[k + 1]) ** 2) / (8 * R) + 1e-6 or math.dist(pts[k], pts[k + 1]) > 2.0:
            return None
    # signed sweep -> bulge
    a0 = math.atan2(pts[i][1] - uy, pts[i][0] - ux)
    am = math.atan2(pts[m][1] - uy, pts[m][0] - ux)
    a1 = math.atan2(pts[j][1] - uy, pts[j][0] - ux)
    def norm(a):
        return a % (2 * math.pi)
    sweep_ccw = norm(a1 - a0)
    mid_ccw = norm(am - a0)
    if mid_ccw <= sweep_ccw:
        sweep = sweep_ccw
    else:
        sweep = -(2 * math.pi - sweep_ccw)
    if abs(sweep) > math.pi * 0.98:
        return None
    return math.tan(sweep / 4)


def fit_arcs(pts, tol=FIT_TOL, closed=True, step=1.0):
    """Fit a contour with lines and arcs. The contour is first resampled every
    `step` mm, so every point of the result stays within `tol` of the true
    outline (an arc can never bow across a long straight edge).
    Returns [(x, y, bulge), ...] for an LWPOLYLINE."""
    pts = list(pts)
    if closed and math.dist(pts[0], pts[-1]) < 1e-9:
        pts = pts[:-1]
    if closed:
        def turn(k):
            a, b, c = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
            v1 = (b[0] - a[0], b[1] - a[1])
            v2 = (c[0] - b[0], c[1] - b[1])
            n1, n2 = math.hypot(*v1), math.hypot(*v2)
            if n1 < 1e-9 or n2 < 1e-9:
                return 0
            return math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2))))
        k0 = max(range(len(pts)), key=turn)
        pts = pts[k0:] + pts[:k0]
        pts = pts + [pts[0]]
    pts = resample(pts, step)
    # drop duplicate points
    clean = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, clean[-1]) > 1e-7:
            clean.append(p)
    pts = clean
    n = len(pts)

    def fits(i, j):
        if _line_ok(pts, i, j, tol):
            return 0.0
        return _arc_ok(pts, i, j, tol)

    out = []
    i = 0
    while i < n - 1:
        good_j, good_b = i + 1, 0.0
        # grow exponentially, then bisect between the last fit and the first miss
        span = 2
        bad = None
        while i + span < n:
            b = fits(i, i + span)
            if b is None:
                bad = i + span
                break
            good_j, good_b = i + span, b
            span *= 2
        if bad is None and good_j < n - 1:
            b = fits(i, n - 1)
            if b is not None:
                good_j, good_b = n - 1, b
            else:
                bad = n - 1
        if bad is not None:
            lo, hi = good_j, bad
            while hi - lo > 1:
                mid = (lo + hi) // 2
                b = fits(i, mid)
                if b is None:
                    hi = mid
                else:
                    lo, good_b = mid, b
            good_j = lo
            if good_j == i + 1:
                good_b = 0.0
            else:
                good_b = fits(i, good_j) or 0.0
        out.append((pts[i][0], pts[i][1], good_b))
        i = good_j
    return out


def ring_coords(geom):
    """Exterior + interior rings of a (multi)polygon as point lists."""
    polys = [geom] if isinstance(geom, Polygon) else list(geom.geoms)
    out = []
    for p in polys:
        out.append(list(p.exterior.coords))
        for h in p.interiors:
            out.append(list(h.coords))
    return out


def transform(geom_pts, ox=0.0, oy=0.0, rot_deg=0.0, mirror=False):
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    out = []
    for x, y in geom_pts:
        if mirror:
            x = -x
        out.append((ox + x * c - y * s, oy + x * s + y * c))
    return out
