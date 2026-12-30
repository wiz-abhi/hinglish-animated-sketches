#!/usr/bin/env python3
"""Import or generate one whole-script narration. Nothing runs on import.

Core: Python stdlib, mono/stereo integer PCM WAVE, no network by default.
Never infer a speaker, transcript, viseme, or cut from loudness.
"""
import argparse
import array
import base64
import binascii
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

MAX_WAV_BYTES = 512 * 1024 * 1024
MAX_TEXT_BYTES = 128 * 1024
MAX_JSON_BYTES = 4 * 1024 * 1024
MAX_RESPONSE = 32 * 1024 * 1024


class AudioError(ValueError):
    """A diagnostic suitable to show to a creator."""


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _reader(path):
    path = Path(path)
    if not path.is_file() or not 0 < path.stat().st_size <= MAX_WAV_BYTES:
        raise AudioError("Provide a nonempty local narration WAV (max 512 MiB).")
    try:
        r = wave.open(str(path), "rb")
    except (EOFError, wave.Error) as exc:
        raise AudioError("Not a supported integer PCM WAV. Decode your own recording to pcm_s16le WAV first.") from exc
    if (r.getcomptype() != "NONE" or r.getnchannels() not in (1, 2)
            or r.getsampwidth() not in (1, 2, 3, 4) or not 8000 <= r.getframerate() <= 192000
            or r.getnframes() < 1 or r.getnframes() * r.getnchannels() * r.getsampwidth() > MAX_WAV_BYTES):
        r.close()
        raise AudioError("Expected nonempty mono/stereo integer PCM WAV, 8–192 kHz, 8/16/24/32-bit, max 512 MiB.")
    return r


def _values(raw, width):
    if width == 1:
        return [b - 128 for b in raw]
    if width == 3:
        return [int.from_bytes(raw[k:k + 3], "little", signed=True) for k in range(0, len(raw), 3)]
    a = array.array("h" if width == 2 else "i")
    if a.itemsize != width:  # uncommon platform with nonstandard C integer widths
        return [int.from_bytes(raw[k:k + width], "little", signed=True) for k in range(0, len(raw), width)]
    a.frombytes(raw)
    if sys.byteorder != "little":
        a.byteswap()
    return a


def _read(r, count):
    raw = r.readframes(count)
    if len(raw) != count * r.getnchannels() * r.getsampwidth():
        raise AudioError("Truncated or incomplete PCM samples; re-export the original master.")
    return _values(raw, r.getsampwidth())


def inspect_wav(path):
    """Measured duration in seconds; raw full-file SHA; PCM peak/RMS are not LUFS."""
    with _reader(path) as r:
        ch, width, hz, n, _, _ = r.getparams()
        scale = 1 << (8 * width - 1)
        peak = rails = squares = total = 0
        while total < n:
            k = min(n - total, 32768)
            v = _read(r, k)
            total += k
            peak = max(peak, -min(v), max(v))
            squares += sum(x*x for x in v)
            rails += v.count(-scale) + v.count(scale - 1)
    return dict(sample_rate=hz, channels=ch, sample_width=width, frames=n, duration=n/hz,
                sha256=file_hash(path), rms=math.sqrt(squares / (n*ch))/scale,
                peak=peak/scale, rail_samples=rails, digital_silence=(peak == 0))


def rms_envelope(path, fps):
    """Linear RMS (0..1) for consecutive video-frame windows; pooled stereo power."""
    if not isinstance(fps, int) or isinstance(fps, bool) or not 1 <= fps <= 120:
        raise AudioError("Use an integer frame rate from 1 to 120 fps.")
    env = []
    with _reader(path) as r:
        ch, width, hz, n, _, _ = r.getparams()
        scale = 1 << (8*width-1)
        start = 0
        for frame in range((n * fps + hz - 1) // hz):
            end = min(n, (frame+1)*hz//fps)
            v = _read(r, end-start)
            env.append(math.sqrt(sum(x*x for x in v)/((end-start)*ch))/scale)
            start = end
    return env


def _small_text(path, limit):
    with Path(path).open("rb") as f:
        raw = f.read(limit + 1)
    if not raw or len(raw) > limit:
        raise AudioError("Empty or oversized text file.")
    result = raw.decode("utf-8-sig")
    if not result.strip() or "\0" in result:
        raise AudioError("Expected plain nonempty UTF-8 text.")
    return result


def _check_dest(path, suffix):
    if path.suffix.lower() != suffix or not path.parent.is_dir():
        raise AudioError(f"Choose a {suffix} output in an existing directory.")
    if path.exists() or path.is_symlink():
        raise AudioError("Output already exists; use a new filename to preserve the prior take.")


def _new_copy(src, dst):
    # Publish without replacing any prior master, even if another process races this one.
    try:
        os.link(src, dst)
    except FileExistsError:
        raise
    except OSError:  # filesystems that cannot hard-link
        with Path(src).open("rb") as inp, Path(dst).open("xb") as out:
            try:
                shutil.copyfileobj(inp, out)
            except BaseException:
                out.close()
                Path(dst).unlink()
                raise


def _local_cmd(args, cwd):
    try:
        cp = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=180, check=False)
    except subprocess.TimeoutExpired as exc:
        raise AudioError("Local voice timed out after 180 seconds; no take was installed.") from exc
    if cp.returncode:
        raise AudioError("Local voice failed; check the selected voice and engine installation. No take was installed.")


def _sarvam(text, voice, output, allow):
    if not allow:
        raise AudioError("Sarvam sends the whole script to a paid provider. Pass --allow-network-and-cost explicitly.")
    if not 1 <= len(text) <= 2500:
        raise AudioError("Sarvam needs 1–2,500 characters in ONE request; shorten the script or import a continuous WAV.")
    key = os.environ.get("SARVAM_API_KEY")
    if not key or not key.isascii() or any(ord(c) < 33 or ord(c) > 126 for c in key):
        raise AudioError("Set your own SARVAM_API_KEY in the runtime environment; never put it in the project.")
    body = json.dumps(dict(text=text, language_code="hi-IN", model="bulbul:v3", speaker=voice,
                           output_audio_codec="wav", speech_sample_rate=24000)).encode()
    conn = http.client.HTTPSConnection("api.sarvam.ai", timeout=60)
    try:
        # Fixed host/path, normal TLS verification, no automatic redirect or retry.
        conn.request("POST", "/text-to-speech", body=body, headers={
            "Content-Type": "application/json", "api-subscription-key": key})
        resp = conn.getresponse()
        if resp.status != 200:
            raise AudioError(f"Sarvam returned HTTP {resp.status}; no retry, key, response body or script logged.")
        payload = resp.read(MAX_RESPONSE + 1)
        if len(payload) > MAX_RESPONSE:
            raise AudioError("Sarvam response too large.")
        try:
            audio = json.loads(payload)["audios"]
            if not isinstance(audio, list) or len(audio) != 1 or not isinstance(audio[0], str):
                raise AudioError("Expected exactly one provider take; will not concatenate segments.")
            data = base64.b64decode(audio[0], validate=True)
        except (KeyError, TypeError, json.JSONDecodeError, UnicodeError, binascii.Error) as exc:
            raise AudioError("Malformed Sarvam audio response; no take was installed.") from exc
        output.write_bytes(data)
    except (OSError, http.client.HTTPException) as exc:
        raise AudioError("Could not complete the Sarvam request. Check your provider before retrying; no automatic retry.") from exc
    finally:
        conn.close()


def narrate(args):
    out = Path(args.out)
    _check_dest(out, ".wav")
    if args.markers_out is not None:
        _check_dest(args.markers_out, ".json")
        if args.engine != "espeak-native":
            raise AudioError("Native timing events are available only for --engine espeak-native.")
    markers = None
    text = _small_text(args.script, MAX_TEXT_BYTES)
    if args.engine != "byo" and args.input_wav:
        raise AudioError("--input-wav is for unmodified BYO recordings only.")
    if args.engine != "sarvam" and args.allow_network_and_cost:
        raise AudioError("--allow-network-and-cost applies only to Sarvam.")
    voice = args.voice
    if voice and not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", voice):
        raise AudioError("Use a stock voice identifier (letters/digits/hyphen/underscore).")
    with tempfile.TemporaryDirectory(prefix=".sketch-take-", dir=out.parent) as tmp:
        d = Path(tmp).resolve()
        take = d/"take.wav"
        if args.engine == "byo":
            if not args.input_wav or voice:
                raise AudioError("BYO: provide --input-wav ORIGINAL.wav; do not specify --voice.")
            source = Path(args.input_wav)
            if not source.is_file() or source.stat().st_size > MAX_WAV_BYTES:
                raise AudioError("Cannot import source WAV (missing or >512 MiB).")
            shutil.copyfile(source, take)
            note = "Imported byte-for-byte. One-take status and rights are supplied by the creator, not inferred."
        elif args.engine == "espeak-native":
            from sketch_espeak import generate_native
            voice = voice or "hi"
            markers = generate_native(text, take, voice)
            note = "One full-script native call. Formant diagnostic, not a natural production voice. Events are synth-native, not observed lips or human alignment."
        elif args.engine == "sarvam":
            voice = voice or "shubh"
            _sarvam(text, voice, take, args.allow_network_and_cost)
            note = "One request and one provider waveform; provider-internal synthesis boundaries are not independently known."
        else:
            # Static input filename under private temporary cwd avoids user-text/filter interpolation.
            (d/"whole-script.txt").write_bytes(text.encode("utf-8"))
            if args.engine == "espeak":
                engine = shutil.which("espeak-ng") or shutil.which("espeak")
                if not engine:
                    raise AudioError("No eSpeak NG/eSpeak command found. Install it yourself, choose Flite, or import a WAV.")
                voice = voice or "hi"
                cmd = [engine, "-b", "1", "-v", voice, "-f", "whole-script.txt", "-w", "take.wav"]
            else:
                engine = shutil.which("ffmpeg")
                if not engine:
                    raise AudioError("Flite requires FFmpeg compiled with libflite. Or import your own WAV.")
                voice = voice or "slt"
                if voice not in ("slt", "kal", "awb", "rms"):
                    raise AudioError("For Flite choose slt, kal, awb or rms (English diagnostic voices).")
                if re.search(r"[\u0900-\u097f]", text):
                    raise AudioError("Flite's bundled voices are English. For Hindi script, use eSpeak hi or BYO.")
                cmd = [engine, "-hide_banner", "-loglevel", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
                       f"flite=textfile=whole-script.txt:voice={voice}", "-c:a", "pcm_s16le", "take.wav"]
            _local_cmd(cmd, d)
            note = "One local invocation, entire script in, one WAV out, no app splices. Engine-internal phrasing is not certified; diagnostic voice only."
        info = inspect_wav(take)
        if info["digital_silence"]:
            raise AudioError("Master is digitally silent. Supply an actual narration take.")
        if args.markers_out:
            with args.markers_out.open("x", encoding="utf-8") as mf:
                json.dump({"audio_sha256":info["sha256"], "sample_rate":info["sample_rate"],
                           "source":"espeak-native-events", "events":markers}, mf, ensure_ascii=False, indent=2)
                mf.write("\n")
        _new_copy(take, out)
    return {"engine": args.engine, "voice": voice, "input_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            "adapter_invocations": int(args.engine != "byo"), "app_splices": 0, "waveform": info, "note": note}


def lock(audio, cues, output, confirm, script=None):
    """Bind already-authored timings to exact bytes, never manufacture alignment."""
    _check_dest(output, ".json")
    if not confirm:
        raise AudioError("Review the cues against this exact take, then add --confirm-reviewed.")
    info = inspect_wav(audio)
    if info["digital_silence"]:
        raise AudioError("Refusing to lock a digitally silent master.")
    doc = json.loads(_small_text(cues, MAX_JSON_BYTES))
    if not isinstance(doc, dict) or type(doc.get("schema_version")) is not int or doc.get("schema_version") != 1:
        raise AudioError("Expected cue schema_version 1.")
    if doc.get("timing_source") not in ("manual-listen", "aligner-reviewed", "synthesis-markers"):
        raise AudioError("Use manual-listen, aligner-reviewed or synthesis-markers, based on the actual review.")
    if doc.get("audio_sha256") not in (None, "", info["sha256"]):
        raise AudioError("These cues already belong to a different take. Retime/review; do not relabel them.")
    if script is not None:
        _small_text(script, MAX_TEXT_BYTES)
        digest = file_hash(script)
        if doc.get("script_sha256") not in (None, "", digest):
            raise AudioError("The supplied script differs from the existing exact-byte lock. Review the take first.")
        doc["script_sha256"] = digest
    for key in ("shots", "speech"):
        rows = doc.get(key)
        if not isinstance(rows, list) or (key == "shots" and not rows):
            raise AudioError("Expected a nonempty list of timed shots and a list of speech cues (possibly empty).")
        prev = 0.
        for row in rows:
            if not isinstance(row, dict):
                raise AudioError("Cue rows must be objects.")
            a, b = row.get("start"), row.get("end")
            if not all(type(t) in (int, float) and math.isfinite(t) for t in (a, b)):
                raise AudioError("Cue bounds must be finite seconds.")
            if not (0 <= a < b <= info["duration"] + 0.001) or a < prev - 1e-8:
                raise AudioError("Invalid/overlapping cue bounds; use ordered, nonoverlapping intervals inside the master.")
            if key == "shots" and abs(a-prev) > .001:
                raise AudioError("Shots must cover the master without gaps, starting at zero.")
            if key == "speech" and not all(isinstance(row.get(k), str) and row[k].strip() for k in ("speaker", "text")):
                raise AudioError("Speech needs an identified speaker and the spoken text.")
            if key == "shots" and not (isinstance(row.get("id"), str) and row["id"].strip()):
                raise AudioError("Each timed shot needs an id.")
            prev = b
        if key == "shots" and abs(prev-info["duration"]) > .001:
            raise AudioError("Last shot must end at the master duration (1 ms tolerance).")
    doc["audio_sha256"] = info["sha256"]
    with output.open("x", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
    return {"locked": info["sha256"], "duration": info["duration"],
            "note": "Hash binds these supplied timecodes. Use sketch.py check for complete project validation; audition remains human."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True, dest="action")
    i = sub.add_parser("inspect", help="measure a PCM WAV without modifying it")
    i.add_argument("wav", type=Path)
    n = sub.add_parser("narrate", help="import or generate one whole-script WAV; never overwrite")
    n.add_argument("--script", required=True, type=Path)
    n.add_argument("--out", required=True, type=Path)
    n.add_argument("--engine", choices=["byo", "espeak", "espeak-native", "flite", "sarvam"], default="byo")
    n.add_argument("--input-wav", type=Path)
    n.add_argument("--voice")
    n.add_argument("--markers-out", type=Path, help="optional new JSON of native eSpeak event positions")
    n.add_argument("--allow-network-and-cost", action="store_true")
    l = sub.add_parser("lock", help="hash-bind reviewed cue timings; not an aligner")
    l.add_argument("--audio", required=True, type=Path)
    l.add_argument("--script", type=Path, help="also lock the exact input script bytes for strict review")
    l.add_argument("--cues", required=True, type=Path)
    l.add_argument("--out", required=True, type=Path)
    l.add_argument("--confirm-reviewed", action="store_true")
    args = p.parse_args(argv)
    try:
        if args.action == "inspect":
            result = inspect_wav(args.wav)
        elif args.action == "lock":
            result = lock(args.audio, args.cues, args.out, args.confirm_reviewed, args.script)
        else:
            result = narrate(args)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (ValueError, EOFError, OSError, wave.Error) as exc:
        print(f"Audio error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
