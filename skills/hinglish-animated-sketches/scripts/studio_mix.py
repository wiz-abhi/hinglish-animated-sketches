#!/usr/bin/env python3
"""Local dialogue + original/licensed nonmusical stems, measured after encoding."""
import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
from sketch_audio import file_hash, inspect_wav

RATE=48000
MAX_SECONDS=600
def need(ok,message):
    if not ok:raise ValueError(message)

def number(v,name,lo,hi):
    need(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,"bad "+name)
    return float(v)
def local(folder,name):
    need(isinstance(name,str) and name and not Path(name).is_absolute(),"expected a relative local WAV")
    p=(folder/name).resolve()
    need(p.is_relative_to(folder) and p.is_file(),"source missing or outside mix folder")
    return p
def command(args):
    try:
        r=subprocess.run(args,capture_output=True,stdin=subprocess.DEVNULL,timeout=360)
    except subprocess.TimeoutExpired as e:raise ValueError("media tool timed out") from e
    need(r.returncode==0,"media tool error: "+r.stderr.decode(errors="replace")[-1000:])
    return r.stdout,r.stderr
def ff(*args):
    return command(["ffmpeg","-nostdin","-hide_banner","-loglevel","error","-n",*map(str,args)])
def safein(p):return ["-protocol_whitelist","file,pipe","-i",str(p)]
def meter(p):
    # input_* values measure the untouched source, not loudnorm's discarded output.
    _,err=command(["ffmpeg","-nostdin","-hide_banner","-nostats",*safein(p),"-map","0:a:0","-af","loudnorm=print_format=json","-f","null","-"])
    text=err.decode(errors="replace"); start=text.rfind("{"); end=text.rfind("}")
    need(start>=0 and end>start,"missing EBU R128 measurement")
    d=json.loads(text[start:end+1])
    def val(k):
        x=float(d[k]);return x if math.isfinite(x) else None
    return {"integrated_lufs":val("input_i"),"true_peak_dbtp":val("input_tp")}
def streamhash(p):
    # A Windows ffmpeg launcher may not forward muxed bytes on stdout. Let
    # FFmpeg write the tiny receipt itself. Stream copy hashes *encoded*
    # packet payloads, not decoded frames or container metadata.
    with tempfile.TemporaryDirectory(prefix="sketch-streamhash-") as tmp:
        receipt=Path(tmp)/"video.hash"
        ff(*safein(p),"-map","0:v:0","-c:v","copy","-f","streamhash","-hash","SHA256",receipt)
        need(receipt.is_file(),"no video payload stream hash")
        match=re.fullmatch(rb"0,\s*v,\s*SHA256=([0-9a-f]{64})",receipt.read_bytes().strip(),re.I)
        need(match is not None,"invalid video payload stream hash")
        return match.group(1).decode("ascii").lower()
def readable(meta):
    return {k:meta[k] for k in ("sha256","duration","sample_rate","frames","channels")}
def audio_input(ix,meta):
    base=f"[{ix}:a:0]aresample={RATE},"
    if meta['channels']==1:base+="pan=stereo|c0=c0|c1=c0,"
    return base+"aformat=sample_fmts=fltp:channel_layouts=stereo"
def execute(manifest,outdir,video=None):
    need(shutil.which("ffmpeg") is not None,"FFmpeg (with loudnorm, sidechaincompress, alimiter) is required")
    manifest=Path(manifest).resolve();root=manifest.parent;outdir=Path(outdir)
    need(manifest.stat().st_size<=128*1024,"oversized mix manifest")
    d=json.loads(manifest.read_text(encoding="utf-8"))
    need(type(d) is dict and type(d.get("version")) is int and d["version"]==1,"expected mix version 1")
    need(not (set(d)-{"version","dialogue","dialogue_sha256","stems","master_gain_db"}),"unexpected mix manifest key")
    need(not outdir.exists() and not outdir.is_symlink(),"output directory already exists; do not overwrite")
    need(outdir.parent.is_dir(),"output directory parent does not exist")
    gain=number(d.get("master_gain_db",0),"master trim dB",-12,12)
    master_gain_db=gain
    dlg=local(root,d["dialogue"]);di=inspect_wav(dlg)
    need(di["sha256"]==d["dialogue_sha256"],"stale dialogue WAV hash")
    need(0<di["duration"]<=MAX_SECONDS,"dialogue must be 0–600 seconds")
    ss=d.get("stems",[]);need(isinstance(ss,list) and len(ss)<=16,"max 16 local nonmusical stems")
    inputs=safein(dlg);elems=[]; stems=[]; receipts=[]
    for i,s in enumerate(ss,1):
        need(isinstance(s,dict) and not set(s)-{"kind","file","sha256","at","gain_db","rights"},"invalid stem keys")
        need(s.get("kind") in ("foley","ambience"),"only nonmusical foley or ambience accepted")
        rights=s.get("rights");need(isinstance(rights,str) and len(rights.strip())>=8 and len(rights)<=300,"supply stem origin and original ownership or license")
        p=local(root,s["file"]);info=inspect_wav(p)
        need(info["sha256"]==s["sha256"],"stale stem WAV hash")
        at=number(s["at"],"stem onset",0,di["duration"]); gain=number(s["gain_db"],"stem gain dB",-72,0)
        need(at+info['duration']<=di['duration']+0.5/RATE,"stem extends beyond dialogue; trim or move it explicitly")
        inputs+=safein(p); n=round(at*RATE)
        elems.append(audio_input(i,info)+f",volume={gain:.5f}dB,adelay={n}S:all=1[a{i}]")
        stems.append(f"[a{i}]");receipts.append(dict(file=s["file"],kind=s['kind'],rights=rights,at=at,at_mix_sample=n,gain_db=gain,**readable(info)))
    end=round(di['frames']*RATE/di['sample_rate'])
    if stems:
        elems.insert(0,audio_input(0,di)+",asplit=2[voice][detector]")
        elems+=["".join(stems)+f"amix=inputs={len(stems)}:duration=longest:normalize=0,apad,atrim=end_sample={end}[fx]",
                "[fx][detector]sidechaincompress=threshold=0.025:ratio=6:attack=12:release=180:knee=2[ducked]",
                "[voice][ducked]amix=inputs=2:duration=first:normalize=0[bus]"]
    else:elems.insert(0,audio_input(0,di)+"[bus]")
    elems.append(f"[bus]volume={master_gain_db:.5f}dB,alimiter=limit=0.82:attack=5:release=70:level=0:latency=1,apad,atrim=end_sample={end}[mix]")
    receipt={"version":1,"dialogue":dict(file=d["dialogue"],**readable(di)),"stems":receipts,
             "mix":{"rate":RATE,"channels":2,"detector":"dialogue RMS sidechain (creative choice, not transcript VAD)","limiter_ceiling_linear":0.82,"master_gain_db":master_gain_db,
                    "duck":{"threshold_linear":0.025,"ratio":6,"attack_ms":12,"release_ms":180},"loudness":"measured, not normalized to a target"},
             "human_listening_approved":False,"video":None}
    if video:
        video=Path(video).resolve();need(video.is_file() and video.suffix.lower()==".mp4","optional video must be a local MP4")
        need(shutil.which("ffprobe"),"FFprobe required to verify video duration")
        v,_=command(["ffprobe","-v","error","-protocol_whitelist","file,pipe","-select_streams","v:0","-show_entries","stream=duration,avg_frame_rate","-of","json",str(video)])
        v=json.loads(v)["streams"];need(v,"input has no video");vd=float(v[0]["duration"])
        # At most one frame of tolerance for the speech extending past the picture.
        rate=v[0].get("avg_frame_rate","0/0").split("/"); fps=float(rate[0])/max(1,float(rate[-1]))
        need(math.isfinite(vd) and di['duration']<=vd+1/max(fps,1) and vd<=MAX_SECONDS+1,"picture too short for dialogue or exceeds 10 minutes")
    # Render into unpublished sibling dir; an error leaves no deliverable.
    with tempfile.TemporaryDirectory(prefix=".studio-mix-",dir=outdir.parent) as tmp:
        w=Path(tmp);wav=w/"mix.wav"
        ff(*inputs,"-filter_complex",";".join(elems),"-map","[mix]","-ar",RATE,"-c:a","pcm_s24le",wav)
        result=inspect_wav(wav);need(result['frames']==end,"unexpected mix duration")
        receipt["master_mix"]=dict(**readable(result),**meter(wav))
        if video:
            name=w/"mixed.mp4"; before=streamhash(video)
            ff(*safein(video),*safein(wav),"-map","0:v:0","-map","1:a:0","-map","0:s?","-map_metadata","-1","-c:v","copy","-c:s","copy","-c:a","aac","-b:a","192k","-movflags","+faststart",name)
            after=streamhash(name);need(before==after,"video data changed during remux")
            ff(*safein(name),"-map","0:v:0","-map","0:a:0","-f","null","-")
            receipt["video"]={"file":"mixed.mp4","video_payload_sha256":after,"source_sha256":file_hash(video),"output_sha256":file_hash(name),**meter(name)}
        for r in (receipt["master_mix"],receipt.get("video")):
            if r:
                need(r['true_peak_dbtp'] is not None and r['true_peak_dbtp']<=-1,"output true peak exceeds -1 dBTP or signal is silent; reduce gain")
                r["loudness_note"]="too short/quiet for gated integrated loudness" if r["integrated_lufs"] is None else "EBU R128 integrated; true peak in dBTP"
        (w/"mix-receipt.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
        # Atomic claim, never silently replace a concurrently created folder.
        outdir.mkdir();files=sorted(w.iterdir())
        for p in files:p.rename(outdir/p.name)
    return receipt
def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("manifest",type=Path);ap.add_argument("--out-dir",required=True,type=Path);ap.add_argument("--video",type=Path)
    a=ap.parse_args(argv)
    try:
        r=execute(a.manifest,a.out_dir,a.video)
        print(json.dumps({"files":sorted(p.name for p in a.out_dir.iterdir()),"LUFS_I":r["master_mix"]["integrated_lufs"],"dBTP":r["master_mix"]["true_peak_dbtp"],"listening_approved":False}))
        return 0
    except (OSError,KeyError,ValueError,TypeError,IndexError) as exc: print("mix:",exc,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
