#!/usr/bin/env python3
"""Validate declared before/after prop states at a continuous-action cut.
Does not infer visual identity; inspect matching rendered frames and masks.
"""

import argparse, json, sys

FIELDS = {"model", "owner", "attachment", "state"}


def example():
    x = {
        "model": "asset001_v2",
        "owner": "actorA",
        "attachment": "grip-left",
        "state": "latched",
    }
    return {
        "cuts": [
            {
                "id": "cut01",
                "before_frame": 39,
                "after_frame": 40,
                "before": {"object7": dict(x)},
                "after": {"object7": dict(x)},
                "changes": [],
            }
        ]
    }


def verify(j):
    errors = []
    if not isinstance(j, dict) or not isinstance(j.get("cuts"), list) or not j["cuts"]:
        return ["Need nonempty cut declarations"]
    ids = set()
    for c in j["cuts"]:
        if not isinstance(c, dict):
            errors.append("Invalid cut")
            continue
        i = c.get("id")
        if not isinstance(i, str) or not i or i in ids:
            errors.append("Missing/duplicate cut id")
            continue
        ids.add(i)

        def flag(s):
            errors.append(f"{i}: {s}")

        a, b = c.get("before_frame"), c.get("after_frame")
        if type(a) != int or type(b) != int or a < 0 or b != a + 1:
            flag("Adjacent rendered frame indices required")
        left, right = c.get("before"), c.get("after")
        if (
            not isinstance(left, dict)
            or not isinstance(right, dict)
            or not left
            or not right
        ):
            flag("Need declared identity/state for both sides")
            continue
        valid = True
        for side in (left, right):
            for p, v in side.items():
                if (
                    not isinstance(p, str)
                    or not p
                    or not isinstance(v, dict)
                    or set(v) != FIELDS
                    or not all(isinstance(x, str) and x.strip() for x in v.values())
                ):
                    flag(
                        "Invalid prop/asset snapshot; all four fields required (use explicit none)"
                    )
                    valid = False
        if not valid:
            continue
        if set(left) != set(right):
            flag(
                "Object identity missing across adjacent cut; use explicit offscreen state"
            )
        changes = c.get("changes", [])
        allowed = {}
        if not isinstance(changes, list):
            flag("Invalid transition declarations")
            continue
        for q in changes:
            if not isinstance(q, dict):
                flag("Invalid transition")
                continue
            p, f = q.get("prop"), q.get("field")
            if (
                not isinstance(p, str)
                or p not in left
                or p not in right
                or f not in ("owner", "attachment", "state")
                or not isinstance(q.get("reason"), str)
                or not q["reason"].strip()
            ):
                flag(
                    "Invalid explicit changed state; model substitutions are not allowed"
                )
                continue
            k = (p, f)
            if k in allowed:
                flag("Duplicate change declaration")
            allowed[k] = q
        for p in set(left) & set(right):
            for f in FIELDS:
                if left[p][f] != right[p][f]:
                    if (p, f) not in allowed:
                        flag(
                            f"{p}.{f} changed without declared transition ({left[p][f]} -> {right[p][f]})"
                        )
                    elif (
                        allowed[(p, f)].get("from") != left[p][f]
                        or allowed[(p, f)].get("to") != right[p][f]
                    ):
                        flag(f"{p}.{f}: transition does not match exact states")
                elif (p, f) in allowed:
                    flag(f"{p}.{f}: declared transition did not occur")
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", nargs="?")
    p.add_argument("--example", action="store_true")
    a = p.parse_args()
    if a.example:
        print(json.dumps(example(), indent=2))
        return 0
    if not a.manifest:
        p.error("provide JSON or --example")
    try:
        with open(a.manifest) as f:
            e = verify(json.load(f))
    except (OSError, ValueError, TypeError, KeyError) as ex:
        e = [str(ex)]
    print(
        json.dumps(
            {
                "status": "FLAGGED" if e else "DECLARED_CUTS_OK",
                "errors": e,
                "scope": "Declared identity checks, not visible visual identity or creative approval.",
            },
            indent=2,
        )
    )
    return int(bool(e))


if __name__ == "__main__":
    sys.exit(main())
