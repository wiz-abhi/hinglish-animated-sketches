#!/usr/bin/env python3
"""Local, silent playback triage. A pixel-change flag is a viewing cue, not a creative grade."""
from __future__ import annotations
import argparse
import json
import math
import shutil
import subprocess
import threading
from pathlib import Path
from PIL import Image, ImageChops

W, H = 160, 90


def differences(a, b, floor):
    """Share of pixels differing in luma by more than the inclusive noise floor."""
    hist = ImageChops.difference(a, b).histogram()
    return sum(hist[floor + 1:]) / (a.width * a.height)


def parse_roi(values):
    if len(values) != 4 or not all(math.isfinite(v) and 0 <= v <= 1 for v in values):
        raise ValueError("ROI must have four finite coordinates between 0 and 1.")
    left, top, right, bottom = values
    if left >= right or top >= bottom:
        raise ValueError("ROI must have positive area.")
    return (min(W-1, int(left * W)), min(H-1, int(top * H)), math.ceil(right * W), math.ceil(bottom * H))


def measure(frames, fps=8, min_hold=1.25, floor=8, fraction=.005, drift=.02, roi=(0, 0, 1, 1), compare=None):
    if not isinstance(fps, int) or not 1 <= fps <= 60 or not 0 < min_hold <= 3600:
        raise ValueError("Use 1–60 samples/sec and a positive hold ≤3600s.")
    if not isinstance(floor, int) or not 0 <= floor < 255 or not 0 <= fraction <= drift <= 1:
        raise ValueError("Invalid luma floor or changed-area limits.")
    box = parse_roi(roi)
    targets = []
    if compare is not None:
        if len(compare) != 2 or not all(math.isfinite(t) and t >= 0 for t in compare):
            raise ValueError("Comparison requires two finite non-negative times.")
        targets = [int(math.floor(t * fps + .5)) for t in compare]
    probes, flags, total = {}, [], 0
    prev = anchor = None
    start = 0

    def record(end):
        if (end-start)/fps >= min_hold:
            flags.append({"start_s":round(start/fps,3),"end_exclusive_s":round(end/fps,3),
                          "duration_s":round((end-start)/fps,3)})

    for index, frame in enumerate(frames):
        if frame.size != (W, H) or frame.mode != "L":
            raise ValueError("Expected 160x90 single-channel decoded samples.")
        current = frame.crop(box)
        if index in targets:
            probes[index] = current
        if prev is None:
            anchor = current
        elif differences(prev, current, floor) > fraction or differences(anchor, current, floor) > drift:
            record(index)
            start, anchor = index, current
        prev, total = current, index+1
    if not total:
        raise ValueError("No video samples decoded.")
    record(total)
    pair = None
    if targets:
        if any(t not in probes for t in targets):
            raise ValueError("One comparison time lies outside decoded samples.")
        pair = {"sampled_seconds":[t/fps for t in targets],
                "changed_area_fraction": round(differences(probes[targets[0]], probes[targets[1]],floor),6)}
    return {"schema":"playback-triage/1","samples":total,"sample_rate_hz":fps,"roi_xyxy_normalized":list(roi),
            "luma_floor":floor, "max_adjacent_changed_fraction":fraction,"max_anchor_changed_fraction":drift,
            "minimum_hold_seconds": min_hold, "low_change_intervals":flags,"comparison":pair,
            "limits":"No audio tested. A deliberate hold may be flagged; camera movement can conceal static acting. No verdict on lip sync, object identity, physical believability or comedy."}


def decode(file, fps):
    exe = shutil.which("ffmpeg")
    if not exe:
        raise ValueError("Install FFmpeg on PATH.")
    if not file.is_file():
        raise ValueError("Provide a local video file.")
    args = [exe,"-nostdin","-v","error","-threads","1","-i",str(file.resolve()),"-map","0:v:0",
            "-an","-filter_threads","1","-vf",f"fps={fps},scale={W}:{H}:flags=area,format=gray",
            "-c:v","rawvideo","-threads","1","-f","rawvideo","pipe:1"]
    # A streaming review must also work on a read-only media mount and with no temp space.
    # Drain stderr concurrently to prevent the decoder filling its pipe on damaged media.
    captured = bytearray()
    with subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
        def drain():
            with proc.stderr as stream:
                for block in iter(lambda: stream.read(8192), b""):
                    if len(captured)<700:
                        captured.extend(block[:700-len(captured)])
        reader=threading.Thread(target=drain,daemon=True)
        reader.start()
        try:
            while True:
                data = proc.stdout.read(W*H)
                if not data:
                    break
                if len(data) != W*H:
                    raise ValueError("Incomplete decoded video sample.")
                yield Image.frombytes("L", (W,H),data)
            if proc.wait():
                reader.join()
                raise ValueError("FFmpeg decode failed: "+captured.decode(errors="replace").strip())
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()
                proc.wait()
            reader.join()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video",type=Path); p.add_argument("--fps",type=int,default=8,choices=range(1,61),metavar="1..60")
    p.add_argument("--min-hold",type=float,default=1.25); p.add_argument("--roi",type=float,nargs=4,default=(0,0,1,1),metavar=("L","T","R","B"))
    p.add_argument("--compare",type=float,nargs=2,metavar=("BEFORE_S","AFTER_S"),
                   help="Measure local changed area at two nearest sample times in matched camera views.")
    try:
        args = p.parse_args()
        samples = decode(args.video,args.fps)
        try:
            result=measure(samples,args.fps,args.min_hold,roi=args.roi,compare=args.compare)
        finally:
            samples.close()
        print(json.dumps(result,indent=2))
    except (ValueError,OSError) as e:
        p.exit(2,str(e)+"\n")


if __name__=="__main__":
    main()
