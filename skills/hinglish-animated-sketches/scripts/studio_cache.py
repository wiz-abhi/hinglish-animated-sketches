"""Opt-in lossless-in-time shot reuse: render independent H.264 pieces then remux.
Only final per-shot *pictures* are cached. Source audio is always remuxed from
the supplied current master. No dependency on a network, cache or private media.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

CODEC = "shot-cache-v1:libx264:crf19:veryfast:yuv420p:bf0:st1"


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(ffmpeg):
    from PIL import __version__ as pillow_version
    root = Path(__file__).resolve().parent
    implementation = {str(x.relative_to(root)): digest(x) for x in sorted(root.rglob("*.py"))}
    version = subprocess.run([ffmpeg, "-version"], capture_output=True, check=True).stdout
    return [CODEC, pillow_version, sys.version_info[:2], hashlib.sha256(version).hexdigest(), implementation]


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def take_members(mapping, keys):
    return {key: mapping[key] for key in keys if key in mapping}


def asset_dependencies(root, designs):
    """Hash resolved file contents, not names, timestamps or project location."""
    result = {}
    for entry in designs:
        names = [entry.get(field) for field in ("image","background","foreground","sprite")]
        # An immutable identity can select among locally authored per-view PNGs.
        # Conservatively include all views of characters used in this shot.
        plates = entry.get("face_plates", {})
        if not isinstance(plates, dict) or not all(isinstance(v, dict) for v in plates.values()):
            raise ValueError("face_plates must map views to image definitions")
        names.extend(plate.get("image") for plate in plates.values())
        # Action clips can expose a different drawing without changing the prop ID.
        variants=entry.get("variants",{})
        if not isinstance(variants,dict) or not all(isinstance(v,str) for v in variants.values()):
            raise ValueError("prop variants must map state names to relative image paths")
        names.extend(variants.values())
        for name in names:
            if name is None or name in result:
                continue
            path = (root / name).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"missing or unsafe shot artwork: {name}")
            result[name] = digest(path)
    return result


def shot_key(project, shot, speech, levels, frame_start, frame_end, width, height, fp, extra):
    # Preserve map order: the renderer uses actor/prop insertion order for depth
    # ties, default positions and layering. Sorting JSON keys would give stale frames.
    cast = take_members(project.get("cast", {}), shot.get("actors", {}))
    props = take_members(project.get("props", {}), shot.get("items", {}))
    sets = take_members(project.get("sets", {}), (shot.get("scene"),))
    design = list(cast.values()) + list(props.values()) + list(sets.values())
    masks = [v for v in speech if v["start"] < shot["end"] and v["end"] > shot["start"]]
    frame_levels = hashlib.sha256()
    for i in range(frame_start, frame_end):
        frame_levels.update(struct.pack("!d", float(levels[i])))
    common = {k:v for k,v in project.items()
              if k not in ("id","title","shots","cast","sets","props","audio","script","cues","performances","_project_dir")
              and not k.startswith("_")}
    if "performance" in shot:
        ref=shot["performance"]
        performances=project.get("performances",{})
        if ref not in performances:
            raise ValueError(f"unresolved performance: {ref}")
        common["performance"] = performances[ref]
    assets = asset_dependencies(Path(project.get("_project_dir", ".")).resolve(), design)
    return hashlib.sha256(canonical([fp, common, width, height, frame_start, frame_end,
                                     shot, cast, props, sets, masks, frame_levels.hexdigest(),
                                     assets, extra])).hexdigest()


def valid_entry(video, receipt, key, frames):
    if not video.is_file() or video.is_symlink() or not receipt.is_file() or receipt.is_symlink():
        return False
    try:
        rec = json.loads(receipt.read_text("utf8"))
        return (isinstance(rec, dict) and rec.get("schema") == 1 and rec.get("key") == key
                and rec.get("frames") == frames and rec.get("bytes") == video.stat().st_size
                and rec.get("sha256") == digest(video))
    except (OSError, UnicodeError, ValueError):
        return False


def encode_piece(ff, dst, width, height, fps, begin, end, shot, frame_factory, log):
    cmd = [ff, "-nostdin", "-v", "error", "-f", "rawvideo", "-pixel_format", "rgb24",
           "-video_size", f"{width}x{height}", "-framerate", str(fps), "-i", "pipe:0",
           "-an", "-map_metadata", "-1", "-c:v", "libx264", "-threads", "1", "-preset",
           "veryfast", "-crf", "19", "-bf", "0", "-pix_fmt", "yuv420p", "-n", str(dst)]
    with log.open("wb") as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err)
        try:
            for i in range(begin, end):
                im = frame_factory(i, shot)
                if im.size != (width, height):
                    raise ValueError(f"renderer returned {im.size}, expected {(width,height)}")
                proc.stdin.write(im.convert("RGB").tobytes())
            proc.stdin.close()
            if proc.wait():
                raise ValueError(f"shot encoding failed: {log.read_text(errors='replace')[-1200:]}")
        except BaseException as original:
            try:
                stop_failed_encoder(proc)
            except (OSError, subprocess.SubprocessError) as cleanup_error:
                if hasattr(original, "add_note"):
                    original.add_note(f"encoder cleanup also failed: {cleanup_error}")
            raise


def stop_failed_encoder(proc):
    # Feed EOF to the *actual* encoder first. On Windows the Popen process
    # may be a launcher: killing it first can orphan FFmpeg with the temporary
    # MP4 open, masking the frame error during directory cleanup.
    if not proc.stdin.closed:
        try:
            proc.stdin.close()
        except OSError:
            pass  # the encoder may already have closed its pipe
    try:
        proc.wait(timeout=10)
        return
    except subprocess.TimeoutExpired:
        pass
    if os.name == "nt":
        # Stop both a stuck shim and its child, not every FFmpeg process.
        try:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=5, check=True)
        except (OSError, subprocess.SubprocessError):
            proc.terminate()  # direct-process fallback if taskkill is unavailable
    else:
        proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def concat_escape(path):
    # FFmpeg's ffconcat file parser, NOT a shell. A single-quoted literal can
    # contain backslashes; apostrophes require closing the literal and escaping.
    # CR/LF cannot be encoded safely in a one-line list directive.
    name = Path(path).as_posix()
    if "\n" in name or "\r" in name:
        raise ValueError("cache path cannot contain a newline")
    return "'" + name.replace("'", "'\\''") + "'"


def own_cache_dir(cache_dir):
    given = Path(cache_dir)
    if given.is_symlink():
        raise ValueError("choose a dedicated cache directory, not a symlink")
    cache = given.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    marker = cache / ".studio-shot-cache-v1"
    token = b"Disposable H.264 shot cache v1\n"
    if not marker.exists():
        if any(cache.iterdir()):
            raise ValueError("refusing nonempty directory without studio cache marker; choose a new cache folder")
        try:
            with marker.open("xb") as file: file.write(token)
        except FileExistsError:
            pass
    if marker.is_symlink() or not marker.is_file() or marker.stat().st_size != len(token) or marker.read_bytes() != token:
        raise ValueError("invalid or damaged studio cache marker; choose a new cache folder")
    return cache


def encode_cached(*, cache_dir, project, shots, speech, levels, width, height,
                  fps, duration, audio_path, tmp_output, ffmpeg, frame_factory, extra_inputs=None):
    """Build video(+optional one-track audio) at new tmp_output; return real statistics.
    frame_factory(i,shot) -> PIL.Image. Must be deterministic; include external
    renderer/model decisions affecting frames in extra_inputs, indexed by shot ID.
    Caller validates inputs and final mux and owns no-overwrite publication.
    Cached objects remain after failure. Remove only the chosen cache to reclaim disk.
    """
    cache = own_cache_dir(cache_dir)
    target = Path(tmp_output).resolve()
    if target.exists() or Path(tmp_output).is_symlink():
        raise ValueError("cached render requires a fresh temporary output path")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not shots or not (fps >= 1 and duration > 0):
        raise ValueError("cached render needs a nonempty frame timeline")
    n = math.ceil(duration * fps - 1e-8)
    if len(levels) < n:
        raise ValueError("audio envelope shorter than visual timeline")
    fp = fingerprint(ffmpeg)
    rows, hits, misses, drawn = [], 0, 0, 0
    paths = []
    with tempfile.TemporaryDirectory(prefix=".work-", dir=cache) as td:
        tmp = Path(td)
        next_begin = 0
        for q, shot in enumerate(shots):
            begin = next_begin
            end = (math.ceil(shots[q+1]["start"] * fps) if q+1 < len(shots) else n)
            if not begin < end <= n:
                raise ValueError(f"{shot['id']}: no displayable interval")
            key = shot_key(project, shot, speech, levels, begin, end, width, height, fp,
                           (extra_inputs or {}).get(shot["id"]))
            vid, receipt = cache / (key + ".mp4"), cache / (key + ".json")
            hit = valid_entry(vid, receipt, key, end-begin)
            if not hit:
                tmpvid, tmprec = tmp / f"{q}.mp4", tmp / f"{q}.json"
                encode_piece(ffmpeg, tmpvid, width, height, fps, begin, end, shot, frame_factory, tmp / "encode.log")
                rec = dict(schema=1,key=key,frames=end-begin,bytes=tmpvid.stat().st_size,sha256=digest(tmpvid))
                tmprec.write_text(json.dumps(rec), encoding="utf8")
                os.replace(tmpvid, vid)
                os.replace(tmprec, receipt)
                misses += 1
                drawn += end-begin
            else:
                hits += 1
            rows.append(dict(shot=shot["id"],start_frame=begin,frames=end-begin,key=key,reused=hit))
            paths.append((vid, end-begin))
            next_begin = end
        # Explicit durations align all cuts to the original global frame grid;
        # no independently resampled audio segments: one final AAC encode.
        manifest = tmp / "inputs.txt"
        manifest.write_text("ffconcat version 1.0\n" + "".join(
            f"file {concat_escape(p)}\nduration {frames/fps:.12f}\n" for p,frames in paths), encoding="utf8")
        cmd = [ffmpeg, "-nostdin", "-v", "error", "-f", "concat", "-safe", "0", "-protocol_whitelist",
               "file,pipe", "-i", str(manifest)]
        if audio_path is not None:
            cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "160k"]
        else:
            cmd += ["-map", "0:v:0", "-an"]
        cmd += ["-map_metadata", "-1", "-c:v", "copy", "-movflags", "+faststart", "-n", str(target)]
        completed = subprocess.run(cmd, capture_output=True)
        if completed.returncode:
            raise ValueError(f"cached shot assembly failed: {completed.stderr.decode(errors='replace')[-1200:]}")
    return dict(hits=hits, misses=misses, rendered_frames=drawn, total_frames=n,
                cache_bytes=sum(p.stat().st_size for p in set(v for v,_ in paths)),shots=rows)
