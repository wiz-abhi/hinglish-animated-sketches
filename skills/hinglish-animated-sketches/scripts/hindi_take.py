"""Generate one complete Hindi dialogue turn per CPU inference, without audio splicing."""

import argparse
import hashlib
import json
import wave
from pathlib import Path
import numpy as np
from piper_tts import PiperVoice, SynthesisConfig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dialogue", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--models", type=Path, required=True)
    args = parser.parse_args()
    script = json.loads(args.dialogue.read_text(encoding="utf-8-sig"))
    args.output.mkdir(parents=True, exist_ok=True)
    voices = {}
    takes = []
    for index, line in enumerate(script, 1):
        name = line["voice"]
        if name not in ("pratham", "priyamvada", "rohan"):
            raise ValueError(f"Unknown voice {name}")
        if name not in voices:
            voices[name] = PiperVoice.load(args.models / f"hi_IN-{name}-medium.onnx")
        voice = voices[name]
        words = line["text"].strip()
        parts = [p for p in voice.phonemize(words) if p]
        phones = []
        for part in parts:
            if phones and phones[-1] != " ":
                phones.append(" ")
            phones.extend(part)
        if not phones:
            raise ValueError(f"Empty line {index}")
        speed = float(line.get("speed", 1))
        if not (0.5 <= speed <= 2):
            raise ValueError("Check speed setting")
        config = SynthesisConfig(
            length_scale=1 / speed, noise_scale=0.5, noise_w_scale=0.33
        )
        raw = voice.phoneme_ids_to_audio(voice.phonemes_to_ids(phones), config)
        peak = np.abs(raw).max()
        if not np.isfinite(peak) or peak < 1e-6:
            raise ValueError(f"Bad audio for line {index}")
        pcm = np.rint(raw * (0.8 / peak) * 32767).astype("<i2")
        path = args.output / f"{index:02d}.wav"
        rate = voice.config.sample_rate
        with wave.open(str(path), "wb") as out:
            out.setparams((1, 2, rate, 0, "NONE", "NONE"))
            out.writeframes(pcm.tobytes())
        takes.append(
            dict(
                line,
                file=path.name,
                sample_rate=rate,
                frames=len(pcm),
                seconds=len(pcm) / rate,
                phonemes="".join(phones),
                text_chunks=len(parts),
                inferences=1,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
        )
        print(path, round(len(pcm) / rate, 2), flush=True)
    (args.output / "takes.json").write_text(
        json.dumps(takes, ensure_ascii=False, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
