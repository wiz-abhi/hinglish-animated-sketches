#!/usr/bin/env python3
"""Check renderer-emitted anchor/visibility declarations for a selected action.
No visual inference: use actual post-transform renderer coordinates and object
masks (or manually annotated decoded frames). --example prints a runnable demo.
"""

import argparse, json, math, sys
from collections import defaultdict


def num(x):
    return type(x) in (int, float) and math.isfinite(x)


def pt(x):
    return isinstance(x, list) and len(x) == 2 and all(num(n) for n in x)


def dist(a, b):
    return math.dist(a, b)


def validstr(x):
    return isinstance(x, str) and bool(x.strip())


def example():
    frames = []
    for i in range(12):
        x = 100 + 2 * i
        frames.append(
            {
                "frame": i,
                "shot": "s1",
                "anchors": {
                    "foot": [40, 120],
                    "hip": [52 + i, 88],
                    "hand": [x, 72],
                    "rim": [x, 72],
                },
                "visibility": {"basket": {"visible_pixels": 140, "solo_pixels": 160}},
            }
        )
    return {
        "unit": "stabilized_px",
        "fps": 24,
        "evidence_source": "synthetic fixture, not a real film",
        "frames": frames,
        "checks": [
            {
                "id": "plant",
                "type": "plant",
                "shot": "s1",
                "start": 0,
                "end": 11,
                "anchor": "foot",
                "max_drift": 2,
            },
            {
                "id": "grip",
                "type": "grip",
                "shot": "s1",
                "start": 0,
                "end": 11,
                "hand": "hand",
                "prop": "rim",
                "max_gap": 4,
                "max_drift": 2,
            },
            {
                "id": "turn",
                "type": "path",
                "shot": "s1",
                "start": 0,
                "end": 11,
                "anchor": "hip",
                "max_step": 5,
            },
            {
                "id": "owner",
                "type": "visible",
                "shot": "s1",
                "start": 0,
                "end": 11,
                "prop": "basket",
                "min_fraction": 0.65,
                "max_hidden_frames": 1,
            },
        ],
    }


def verify(j):
    faults = []
    results = []

    def fail(msg):
        faults.append(msg)

    if (
        not isinstance(j, dict)
        or j.get("unit") != "stabilized_px"
        or not num(j.get("fps"))
        or j["fps"] <= 0
        or not validstr(j.get("evidence_source"))
    ):
        return [
            "Need stabilized_px, positive fps, actual evidence-source declaration"
        ], []
    if (
        not isinstance(j.get("frames"), list)
        or not j["frames"]
        or not isinstance(j.get("checks"), list)
        or not j["checks"]
    ):
        return ["Need sampled frames and declared check intervals"], []
    shots = defaultdict(dict)
    for f in j["frames"]:
        if (
            not isinstance(f, dict)
            or not validstr(f.get("shot"))
            or type(f.get("frame")) != int
            or f["frame"] < 0
        ):
            fail("Invalid frame metadata")
            continue
        n = f["frame"]
        s = f["shot"]
        if n in shots[s]:
            fail(f"Duplicate frame {s}:{n}")
        shots[s][n] = f
    ids = set()
    for c in j["checks"]:
        if (
            not isinstance(c, dict)
            or not validstr(c.get("id"))
            or c["id"] in ids
            or not validstr(c.get("shot"))
            or type(c.get("start")) != int
            or type(c.get("end")) != int
            or not 0 <= c["start"] < c["end"]
        ):
            fail("Invalid or duplicate check; minimum two consecutive frames")
            continue
        ident = c["id"]
        ids.add(ident)
        kind = c.get("type")
        s = c["shot"]

        def err(msg):
            fail(f"{ident}: {msg}")

        a, b = c["start"], c["end"]
        sampled = shots.get(s, {})
        if (b - a + 1) > len(sampled) or any(n not in sampled for n in range(a, b + 1)):
            err(
                "Missing frames inside interval (never interpolate through missing evidence)"
            )
            continue
        fs = [sampled[n] for n in range(a, b + 1)]

        def points(key):
            k = c.get(key)
            if not validstr(k):
                err(f"Missing anchor {key}")
                return None
            out = []
            for f in fs:
                d = f.get("anchors", {})
                p = d.get(k) if isinstance(d, dict) else None
                if not pt(p):
                    err(f"Missing/invalid anchor {k} at frame {f['frame']}")
                    return None
                out.append(p)
            return out

        def tolerance(key):
            v = c.get(key)
            if not num(v) or v < 0:
                err(f"Missing/invalid threshold {key}")
                return None
            return v

        if kind == "plant":
            p = points("anchor")
            limit = tolerance("max_drift")
            if p is None or limit is None:
                continue
            values = [dist(p[0], q) for q in p]
            v = max(values)
            if v > limit:
                err(
                    f"Planted anchor drift {v:.2f}px at frame {a + values.index(v)} > {limit}"
                )
            results.append({"id": ident, "max_drift_px": v})
        elif kind == "grip":
            h = points("hand")
            p = points("prop")
            gap = tolerance("max_gap")
            lim = tolerance("max_drift")
            if h is None or p is None or gap is None or lim is None:
                continue
            dv = [[x[0] - y[0], x[1] - y[1]] for x, y in zip(h, p)]
            gaps = [math.hypot(*v) for v in dv]
            d = [dist(dv[0], v) for v in dv]
            g = max(gaps)
            v = max(d)
            if g > gap:
                err(f"Hand/prop gap {g:.2f}px at frame {a + gaps.index(g)} > {gap}")
            if v > lim:
                err(f"Grip relative drift {v:.2f}px at frame {a + d.index(v)} > {lim}")
            results.append({"id": ident, "max_gap_px": g, "max_relative_drift_px": v})
        elif kind == "path":
            p = points("anchor")
            lim = tolerance("max_step")
            if p is None or lim is None:
                continue
            steps = [dist(x, y) for x, y in zip(p, p[1:])]
            v = max(steps)
            if v > lim:
                err(
                    f"Anchor step {v:.2f}px at frame {a + steps.index(v) + 1} > {lim}; inspect snap or justified smear"
                )
            results.append({"id": ident, "max_step_px": v})
        elif kind == "visible":
            prop = c.get("prop")
            low = c.get("min_fraction")
            allow = c.get("max_hidden_frames")
            if (
                not validstr(prop)
                or not num(low)
                or not 0 < low <= 1
                or type(allow) != int
                or not 0 <= allow < len(fs)
            ):
                err("Invalid prop visibility policy")
                continue
            fractions = []
            for f in fs:
                vd = f.get("visibility", {})
                v = vd.get(prop) if isinstance(vd, dict) else None
                if (
                    not isinstance(v, dict)
                    or type(v.get("visible_pixels")) != int
                    or type(v.get("solo_pixels")) != int
                    or not 0 <= v["visible_pixels"] <= v["solo_pixels"]
                    or v["solo_pixels"] <= 0
                ):
                    err(
                        f"Unknown visibility at frame {f['frame']}; need actual object mask totals"
                    )
                    break
                fractions.append(v["visible_pixels"] / v["solo_pixels"])
            if len(fractions) != len(fs):
                continue
            run = longest = 0
            first = None
            for n, r in enumerate(fractions):
                run = run + 1 if r < low else 0
                if run > longest:
                    longest = run
                    first = a + n - run + 1
            if longest > allow:
                err(
                    f"Object below {low:.0%} visibility for {longest} frames from {first}; max {allow}"
                )
            results.append(
                {
                    "id": ident,
                    "min_visible_fraction": min(fractions),
                    "longest_hidden_frames": longest,
                }
            )
        else:
            err(f"Unknown check type {kind}")
    return faults, results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", nargs="?")
    p.add_argument("--example", action="store_true")
    a = p.parse_args()
    if a.example:
        print(json.dumps(example(), indent=2))
        return 0
    if not a.manifest:
        p.error("provide manifest JSON or --example")
    try:
        with open(a.manifest) as f:
            j = json.load(f)
        errors, results = verify(j)
    except (OSError, ValueError, TypeError, KeyError) as e:
        errors = [str(e)]
        results = []
    print(
        json.dumps(
            {
                "status": "FLAGGED" if errors else "DECLARED_CHECKS_OK",
                "checks": results,
                "errors": errors,
                "scope": "Declaration/coordinate checks only; not visual truth, quality rating or approval.",
            },
            indent=2,
        )
    )
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
