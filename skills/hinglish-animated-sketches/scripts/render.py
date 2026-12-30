"""Render original two-character scene JSON using supplied speech or local Piper."""

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import wave

import imageio_ffmpeg
import numpy as np
import skia
from body import STRIDE, body, bob, phone_overlay
from heads import head

ROOT = Path(__file__).resolve().parents[1]
FPS, RATE = 24, 48000
STEP = RATE // FPS
FF = imageio_ffmpeg.get_ffmpeg_exe()
CAST = {"meera": "priyamvada", "kabir": "pratham"}
MOODS = "normal annoyed smug shocked pleading smile angry panic suspicious".split()


def validate(rows, models):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty list of turns")
    for i, row in enumerate(rows, 1):
        if row.get("speaker") not in CAST or not row.get("text", "").strip():
            raise ValueError(f"Turn {i}: supply speaker (meera or kabir) and text")
        if not models and not row.get("audio"):
            raise ValueError(f"Turn {i}: missing audio file. Supply audio or --models")
        if models and row.get("audio"):
            raise ValueError("Remove --models to use existing audio")
        for key, allowed in {
            "mood": MOODS,
            "reaction": MOODS,
            "shot": ["wide", "speaker", "listener"],
            "gesture": "none point palm phone box money fist".split(),
            "motion": ["run", "walk"],
        }.items():
            if key in row and row[key] not in allowed:
                raise ValueError(f"Turn {i}: {key} must be one of {allowed}")
        if not 0 <= row.get("pause", 0.3) <= 10:
            raise ValueError(f"Turn {i}: pause must be between 0 and 10 seconds")
        if "motion" in row and row.get("shot", "wide") != "wide":
            raise ValueError("Use a wide shot for motion")
        if "motion" in row and row.get("gesture", "none") != "none":
            raise ValueError("Keep hands free in a movement turn")


def read_audio(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    result = subprocess.run(
        [
            FF,
            "-v",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(RATE),
            "-f",
            "s16le",
            "-",
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    samples = np.frombuffer(result.stdout, dtype="<i2").astype(float) / 32768
    if not samples.size or np.max(abs(samples)) < 0.001:
        raise ValueError(f"Silent recording: {path}")
    return samples


def stamp(n):
    ms = round(n * 1000 / RATE)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def prepare(rows, folder, tmp, models):
    if models:
        lines = [
            dict(row, voice=row.get("voice", CAST[row["speaker"]])) for row in rows
        ]
        src = tmp / "lines.json"
        src.write_text(json.dumps(lines, ensure_ascii=False), encoding="utf8")
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/hindi_take.py"),
                str(src),
                str(tmp),
                "--models",
                str(models),
            ],
            check=True,
        )
    chunks = []
    subs = []
    count = 0
    for i, row in enumerate(rows, 1):
        a = read_audio(tmp / f"{i:02}.wav" if models else folder / row["audio"])
        start = count
        count += len(a)
        caption = row.get("caption", row["text"]).strip()
        subs.append(f"{i}\n{stamp(start)} --> {stamp(count)}\n{caption}\n\n")
        row["begin"] = start // STEP
        gap = round(RATE * row.get("pause", 0.65 if i == len(rows) else 0.28))
        count += gap
        chunks.extend((a, np.zeros(gap)))
        row["end"] = count // STEP
        if row["end"] <= row["begin"]:
            raise ValueError("Turn shorter than one frame")
    pcm = np.pad(np.concatenate(chunks), (0, (-count) % STEP))
    rows[-1]["end"] = len(pcm) // STEP
    with wave.open(str(tmp / "audio.wav"), "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", "NONE"))
        w.writeframes((pcm * 32767).astype("<i2").tobytes())
    (tmp / "sub.srt").write_text("".join(subs), encoding="utf8")
    return np.sqrt(np.mean(pcm.reshape(-1, STEP) ** 2, axis=1))


def smooth(z):
    z = min(1, max(0, z))
    return z * z * (3 - 2 * z)


def frames(rows, levels, bg):
    runners = {row["speaker"] for row in rows if row.get("motion") == "run"}
    locations = {
        "meera": 190 if "meera" in runners else 338,
        "kabir": 1090 if "kabir" in runners else 942,
    }
    for j, row in enumerate(rows):
        person = row["speaker"]
        shot = row.get(
            "shot",
            "wide"
            if "motion" in row
            else ["wide", "speaker", "listener", "wide"][j % 4],
        )
        focus = (
            person if shot == "speaker" else ("meera" if person == "kabir" else "kabir")
        )
        origin = locations[person]
        move = row.get("motion")
        facing = 1 if person == "meera" else -1
        distance = STRIDE.get(move, 0)
        if move and (origin - 640) * facing + distance > -90:
            raise ValueError(
                f"Turn {j + 1}: no room for another stride. Reset staging with a new scene."
            )
        duration = (row["end"] - row["begin"]) / FPS
        for n in range(row["begin"], row["end"]):
            t = (n - row["begin"]) / FPS
            p = t / max(0.01, min(duration - 1 / FPS, 1.32 if move == "walk" else 0.95))
            travel = distance * smooth((p - 0.1) / 0.79)
            settle = max(1 - smooth(p / 0.14), smooth((p - 0.86) / 0.14))
            locations[person] = origin + facing * travel
            surface = skia.Surface(1280, 720)
            c = surface.getCanvas()
            if shot != "wide":
                c.scale(1.9, 1.9)
                c.translate(min(0, max(-606, 337 - locations[focus])), -103)
            c.drawImageRect(
                bg,
                skia.Rect.MakeWH(1280, 720),
                skia.SamplingOptions(skia.FilterMode.kLinear),
            )
            for name, x in locations.items():
                mom = name == "meera"
                active = name == person
                mood = (
                    row.get("mood", "normal")
                    if active
                    else row.get("reaction", "normal")
                )
                pose = move if active and move else "stand"
                lift = bob(pose, travel) * (1 - settle) if pose != "stand" else 0
                c.drawOval(
                    skia.Rect.MakeXYWH(x - 95, 624, 190, 22),
                    skia.Paint(Color=0x44371835, AntiAlias=True),
                )
                c.save()
                c.translate(x, 251 - lift)
                c.scale(1 if mom else -1, 1)
                gesture = row.get("gesture", "none") if active else "none"
                hand = None
                if gesture == "phone":
                    hand = (-62, 20)
                elif gesture in ("box", "money"):
                    hand = (85, 130)
                elif gesture != "none":
                    hand = (
                        91,
                        151 - 46 * smooth(t / 0.3) + 16 * smooth((t - 0.5) / 0.3),
                    )
                body(
                    c, mom, pose, hand=hand, prop=gesture, travel=travel, settle=settle
                )
                opening = min(1, max(0, (levels[n] - 0.009) * 7)) if active else 0
                c.save()
                c.translate(0, 66)
                angle = (
                    -4 * math.sin(math.pi * min(t / 0.48, 1))
                    if active
                    else 6 * smooth((t - 0.24) / 0.28)
                )
                c.rotate(angle)
                c.translate(0, -66)
                head(c, mom, mood, opening, (n + (17 if mom else 0)) % 83 < 3, 1)
                c.restore()
                if gesture == "phone":
                    phone_overlay(c, mom, hand)
                c.restore()
            yield surface.makeImageSnapshot().toarray(
                colorType=skia.ColorType.kRGBA_8888_ColorType
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scene", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--models", type=Path)
    parser.add_argument("--background", type=Path, default=ROOT / "assets/hall.png")
    parser.add_argument(
        "--seconds", type=float, help="Reject a duration mismatch exceeding one frame"
    )
    args = parser.parse_args()
    rows = json.loads(args.scene.read_text(encoding="utf-8-sig"))
    validate(rows, args.models)
    out = args.output
    if out.suffix.lower() != ".mp4" or out.exists():
        parser.error("Choose a new .mp4 path")
    out.parent.mkdir(parents=True, exist_ok=True)
    bg = skia.Image.open(str(args.background))
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        tmp = Path(temp)
        levels = prepare(rows, args.scene.parent, tmp, args.models)
        print(f"{len(levels)} frames, {len(levels) / FPS:.3f} seconds", flush=True)
        if args.seconds is not None and abs(len(levels) - args.seconds * FPS) > 1:
            parser.error("Adjust dialogue or reaction holds and render again")
        target = tmp / "render.mp4"
        cmd = [
            FF,
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgba",
            "-s",
            "1280x720",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-i",
            str(tmp / "audio.wav"),
            "-i",
            str(tmp / "sub.srt"),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map",
            "2:s",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-c:s",
            "mov_text",
            "-disposition:s:0",
            "0",
            "-movflags",
            "+faststart",
            str(target),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            try:
                for pixels in frames(rows, levels, bg):
                    proc.stdin.write(pixels.tobytes())
            finally:
                proc.stdin.close()
        if proc.returncode:
            raise RuntimeError("FFmpeg encoding failed")
        target.rename(out)
    print(out.resolve())


if __name__ == "__main__":
    main()
