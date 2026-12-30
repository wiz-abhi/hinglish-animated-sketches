#!/usr/bin/env python3
"""Generate an 8-frame private evidence strip from a rendered constant-rate video.

Usage: inspect_beat.py output.mp4 12.38 evidence/contact.png [--step 1] [--crop x:y:w:h]
Exports only the source frames explicitly requested. Never bundle reference strips with a released skill/film.
"""

import argparse, json, subprocess, sys, math
from pathlib import Path
from fractions import Fraction


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("second", type=float)
    p.add_argument("output", type=Path)
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--crop")
    a = p.parse_args()
    if a.output.exists() or a.output.with_suffix(".json").exists():
        p.error("Choose a new output filename; existing evidence is not overwritten")
    if not math.isfinite(a.second) or a.second < 0 or not 1 <= a.step <= 12:
        p.error("Need nonnegative start time and step 1..12")
    j = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,r_frame_rate,avg_frame_rate,nb_frames",
                "-of",
                "json",
                str(a.video),
            ]
        )
    )["streams"][0]
    fps = Fraction(j["avg_frame_rate"])
    if fps != Fraction(j["r_frame_rate"]) or not j.get("nb_frames") or fps <= 0:
        p.error("Use a constant-frame-rate export with a known frame count")
    first = round(a.second * float(fps))
    indices = [first + i * a.step for i in range(8)]
    if indices[-1] >= int(j["nb_frames"]):
        p.error("Select an earlier start; eight complete frames are required")
    filters = ["select='" + "+".join(f"eq(n,{n})" for n in indices) + "'"]
    if a.crop:
        try:
            x, y, w, h = map(int, a.crop.split(":"))
        except ValueError:
            p.error("Crop is x:y:w:h")
        if min(x, y) < 0 or min(w, h) < 2 or x + w > j["width"] or y + h > j["height"]:
            p.error("Crop outside image")
        filters.append(f"crop={w}:{h}:{x}:{y}")
    filters += ["scale=320:-2", "tile=4x2:nb_frames=8:padding=2:margin=2:color=gray"]
    a.output.parent.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(a.video),
            "-an",
            "-vf",
            ",".join(filters),
            "-frames:v",
            "1",
            "-threads",
            "1",
            str(a.output),
        ],
        check=True,
    )
    meta = {
        "source": a.video.name,
        "fps": str(fps),
        "zero_based_frames": indices,
        "timestamps_s": [round(n / float(fps), 4) for n in indices],
        "crop": a.crop,
        "note": "Private, row-major. Full playback and the adjacent shots are still required.",
    }
    a.output.with_suffix(".json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
