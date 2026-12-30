#!/usr/bin/env python3
"""Validate a sketch shot plan without imposing a fixed editing rhythm."""

import argparse
import json
import math
from pathlib import Path


def valid_time(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def validate(plan, tol=0.025):
    if not isinstance(plan, dict):
        return ["plan must be a JSON object"]
    errors = []
    duration = plan.get("duration")
    if not valid_time(duration) or duration <= 0:
        errors.append("duration must be a positive finite number")
    if not nonblank(plan.get("title")):
        errors.append("title is required")
    if plan.get("timing") not in {"estimated", "measured"}:
        errors.append("timing must be estimated or measured")
    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        return errors + ["shots must be a nonempty list"]
    last_end = 0.0
    ids = set()
    for i, shot in enumerate(shots, 1):
        prefix = f"shot {i}"
        if not isinstance(shot, dict):
            errors.append(f"{prefix}: must be an object")
            continue
        sid = shot.get("id")
        if not nonblank(sid) or sid in ids:
            errors.append(f"{prefix}: unique nonempty ID required")
        else:
            ids.add(sid)
        for k in ("location", "framing", "action", "continuity"):
            if not nonblank(shot.get(k)):
                errors.append(f"{prefix}: missing {k}")
        start, end = shot.get("start"), shot.get("end")
        if not valid_time(start) or not valid_time(end) or start < 0 or end <= start:
            errors.append(f"{prefix}: invalid time range")
        else:
            if abs(start - last_end) > tol:
                errors.append(
                    f"{prefix}: {'overlap' if start < last_end else 'gap'} of {abs(start - last_end):.3f}s"
                )
            last_end = end
        cast = shot.get("cast")
        if not isinstance(cast, list) or any(not nonblank(c) for c in cast):
            errors.append(
                f"{prefix}: cast must be a list of character names (empty allowed)"
            )
            cast = []
        lines = shot.get("dialogue")
        if not isinstance(lines, list):
            errors.append(f"{prefix}: dialogue must be a list (empty allowed)")
        else:
            for j, line in enumerate(lines, 1):
                if (
                    not isinstance(line, dict)
                    or not nonblank(line.get("speaker"))
                    or not nonblank(line.get("text"))
                ):
                    errors.append(f"{prefix}, line {j}: speaker and text are required")
                elif line["speaker"] not in cast and line.get("offscreen") is not True:
                    errors.append(
                        f"{prefix}, line {j}: speaker absent from cast; mark offscreen if intentional"
                    )
    if valid_time(duration) and abs(last_end - duration) > tol:
        errors.append(f"last shot ends at {last_end:.3f}s, not {duration:.3f}s")
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    args = p.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"Cannot read shot plan: {exc}")
        return 2
    errors = validate(plan)
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Valid: {len(plan['shots'])} shots, {plan['duration']}s ({plan['timing']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
