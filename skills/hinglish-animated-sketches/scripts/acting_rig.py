"""World-space stage constraints for cartoon acting. No layout, assets, or timings baked in."""

import math, bisect


def add(a, b):
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def mul(a, k):
    return tuple(x * k for x in a)


def mix(a, b, k):
    return add(mul(a, 1 - k), mul(b, k))


def norm(a):
    return math.hypot(*a)


def unit(a):
    r = norm(a)
    return mul(a, 1 / r) if r > 1e-8 else (0, 1)


def perp(a):
    return -a[1], a[0]


def rot(a, d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return (c * a[0] - s * a[1], s * a[0] + c * a[1])


def local(o, p, a=0, sx=1, sy=1):
    return add(o, rot((p[0] * sx, p[1] * sy), a))


def track(t, keys):
    """Time-keyed numeric channels, smoothstep with exact holds. Put breakdown keys on arcs."""
    n = bisect.bisect_right([k[0] for k in keys], t) - 1
    if n < 0:
        return tuple(keys[0][1:])
    if n >= len(keys) - 1:
        return tuple(keys[-1][1:])
    a, b = keys[n], keys[n + 1]
    v = (t - a[0]) / (b[0] - a[0])
    v = v * v * (3 - 2 * v)
    return mix(a[1:], b[1:], v)


def ik(a, b, l1, l2, side):
    """Analytic elbow/knee; preserves world-space contact. Artist may opt into cartoon stretch."""
    axis = sub(b, a)
    d = max(1e-4, norm(axis))
    u = unit(axis)
    stretch = max(1, d / (l1 + l2))
    l1 *= stretch
    l2 *= stretch
    proj = min(l1, max(-l1, (l1 * l1 - l2 * l2 + d * d) / (2 * d)))
    height = math.sqrt(max(0, l1 * l1 - proj * proj))
    return add(a, add(mul(u, proj), mul(perp(u), side * height)))


def ribbon(a, j, b, r1, r2, r3):
    """Continuous volume contour around an articulated chain, not two rigid cylinders."""
    p, q = perp(unit(sub(j, a))), perp(unit(sub(b, j)))
    m = unit(add(p, q))
    return [
        add(a, mul(p, r1)),
        add(mix(a, j, 0.5), mul(p, (r1 + r2) * 0.52)),
        add(j, mul(m, r2)),
        add(mix(j, b, 0.5), mul(q, (r2 + r3) * 0.49)),
        add(b, mul(q, r3)),
        sub(b, mul(q, r3)),
        sub(mix(j, b, 0.5), mul(q, (r2 + r3) * 0.55)),
        sub(j, mul(m, r2)),
        sub(mix(a, j, 0.5), mul(p, (r1 + r2) * 0.5)),
        sub(a, mul(p, r1)),
    ]


def curve(points, closed=True, steps=5):
    """Cardinal spline for ink lines/silhouettes; distinct topology allowed at keyed extremes."""
    out = []
    n = len(points)
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = [
            points[k % n if closed else min(n - 1, max(0, k))]
            for k in (i - 1, i, i + 1, i + 2)
        ]
        for j in range(steps):
            t = j / steps
            tt = t * t
            ttt = tt * t
            out.append(
                tuple(
                    0.5
                    * (
                        (2 * b)
                        + (-a + c) * t
                        + (2 * a - 5 * b + 4 * c - d) * tt
                        + (-a + 3 * b - 3 * c + d) * ttt
                    )
                    for a, b, c, d in zip(p0, p1, p2, p3)
                )
            )
    return out + ([out[0]] if closed else [points[-1]])
