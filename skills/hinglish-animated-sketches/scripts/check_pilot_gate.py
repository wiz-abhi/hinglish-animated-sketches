#!/usr/bin/env python3
"""Check a frozen one-minute review's arithmetic/evidence shape, not artistry.

Print a blank review template with --example. Review times are seconds from the
beginning of the exact rendered MP4; a human/independent reviewer supplies them.
"""

import argparse, hashlib, json, math, subprocess, sys
from pathlib import Path

WEIGHTS = {
    "design": 20,
    "acting": 20,
    "composition": 15,
    "environments": 10,
    "comedy": 15,
    "voice": 10,
    "lip_eyes": 5,
    "delivery": 5,
}
CRITICAL = {"acting", "composition", "comedy"}
PROOF = {
    "quiet_exchange",
    "contact",
    "consequence",
    "audible_landmarks",
    "reference_comparison",
    "cold_retell",
}


def finite(x):
    return type(x) in (float, int) and math.isfinite(x)


def named(x):
    return isinstance(x, str) and bool(x.strip())


def example():
    window = {"start": None, "end": None, "observation": ""}
    return {
        "sha256": "",
        "open_failures": [],
        "reviewers": [
            {
                "id": "",
                "independent": True,
                "heard_export": False,
                "watched_export": False,
                "no_spoilers_before_retell": False,
                "scores": dict.fromkeys(WEIGHTS, None),
                "evidence": {
                    "quiet_exchange": dict(window),
                    "contact": dict(window),
                    "consequence": dict(window),
                    "audible_landmarks": [dict(window) for _ in range(3)],
                    "reference_comparison": {
                        "source": "",
                        "source_time": None,
                        "export_time": None,
                        "observation": "",
                    },
                    "cold_retell": "",
                },
            }
            for _ in range(2)
        ],
    }


def verify(audit, actual_hash, duration, audio_duration):
    errors = []
    results = []
    missing = False
    n_cold = 0
    ids = set()

    def fail(s):
        errors.append(s)

    def timed(x, dur):
        return (
            isinstance(x, dict)
            and finite(x.get("start"))
            and finite(x.get("end"))
            and 0 <= x["start"] <= x["end"] <= dur + 0.001
            and named(x.get("observation"))
        )

    if not isinstance(audit, dict):
        return None, ["Review must be a JSON object"]
    if audit.get("sha256") != actual_hash:
        fail("Review hash differs from export")
    if not finite(duration) or abs(duration - 60) > 0.100001:
        fail(f"Video stream duration outside 60.0±0.1s: {duration}")
    if (
        not finite(audio_duration)
        or not finite(duration)
        or abs(audio_duration - duration) > 0.100001
    ):
        fail("Audio missing or stream duration differs by >0.1s")
    if not isinstance(audit.get("open_failures"), list) or audit["open_failures"]:
        fail("Missing failure declaration or unresolved hard failure")
    reviews = audit.get("reviewers")
    if not isinstance(reviews, list) or len(reviews) < 2:
        return None, errors + ["Need at least two independent reviewers"]
    for i, r in enumerate(reviews):
        tag = f"reviewer {i + 1}"
        if not isinstance(r, dict):
            fail(tag + ": invalid response")
            missing = True
            continue
        name = r.get("id")
        if not named(name) or name.strip().casefold() in ids:
            fail(tag + ": missing or duplicate reviewer")
        else:
            ids.add(name.strip().casefold())
        if (
            r.get("independent") is not True
            or r.get("heard_export") is not True
            or r.get("watched_export") is not True
        ):
            fail(tag + ": unverified independence, hearing or viewing")
        ev = r.get("evidence")
        if not isinstance(ev, dict) or not PROOF.issubset(ev):
            fail(tag + ": incomplete evidence")
        else:
            for k in ("quiet_exchange", "contact", "consequence"):
                if not timed(ev[k], duration):
                    fail(tag + ": invalid timestamp or missing observation for " + k)
            m = ev["audible_landmarks"]
            if (
                not isinstance(m, list)
                or len(m) < 3
                or not all(timed(z, duration) for z in m)
                or len({(z["start"], z["end"]) for z in m}) < 3
            ):
                fail(tag + ": need three distinct in-range audible landmarks")
            v = ev["reference_comparison"]
            if (
                not isinstance(v, dict)
                or not named(v.get("source"))
                or not finite(v.get("source_time"))
                or v["source_time"] < 0
                or not finite(v.get("export_time"))
                or not 0 <= v["export_time"] <= duration
                or not named(v.get("observation"))
            ):
                fail(tag + ": missing reference-relative observation")
            if r.get("no_spoilers_before_retell") is True and named(ev["cold_retell"]):
                n_cold += 1
        s = r.get("scores")
        if (
            not isinstance(s, dict)
            or set(s) != set(WEIGHTS)
            or not all(finite(v) and 0 <= v <= 10 for v in s.values())
        ):
            fail(tag + ": missing, invalid, or unobserved score")
            missing = True
            continue
        if any(s[k] < 8 for k in CRITICAL):
            fail(tag + ": critical dimension below 8")
        results.append(sum(WEIGHTS[k] * s[k] / 100 for k in WEIGHTS))
    if not n_cold:
        fail("No unspoiled mute retell")
    if not results or missing:
        return None, errors
    mean = sum(results) / len(results)
    if mean < 9 - 1e-9:
        fail("Mean independent judgement below 9")
    return mean, errors


def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def inspect(path):
    j = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,duration",
                "-of",
                "json",
                str(path),
            ],
            text=True,
        )
    )["streams"]

    def t(kind):
        streams = [s for s in j if s.get("codec_type") == kind]
        try:
            return float(streams[0]["duration"])
        except (IndexError, KeyError, TypeError, ValueError):
            return None

    return t("video"), t("audio")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--example", action="store_true")
    p.add_argument("video", nargs="?", type=Path)
    p.add_argument("review", nargs="?", type=Path)
    a = p.parse_args()
    if a.example:
        print(json.dumps(example(), indent=2, ensure_ascii=False))
        return 0
    if not a.video or not a.review:
        p.error("Pass video + review JSON, or --example")
    try:
        dur, adur = inspect(a.video)
        audit = json.loads(a.review.read_text())
        score, failures = verify(audit, sha(a.video), dur if finite(dur) else 0, adur)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as e:
        print(json.dumps({"gate": "BLOCKED", "reason": str(e)}))
        return 2
    print(
        json.dumps(
            {
                "gate": "BLOCKED" if failures else "EVIDENCE_COMPLETE",
                "weighted_review_mean": None if score is None else round(score, 4),
                "failures": failures,
                "scope": "Validates declarations and arithmetic only; inspect evidence before claiming 9+.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
