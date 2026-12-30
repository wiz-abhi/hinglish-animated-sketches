#!/usr/bin/env python3
"""Portable, offline, audio-first sketch workshop. Run --help from any directory."""
from __future__ import annotations

import argparse
import bisect
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# Support Python invocation with -I (e.g. portability/QA) without depending on CWD.
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

class KitError(ValueError):
    pass

def need(condition, message):
    if not condition:
        raise KitError(message)

def finite(v):
    return type(v) in (int, float) and math.isfinite(v)

def member(root, name):
    need(isinstance(name, str) and bool(name.strip()), "expected a relative project filename")
    p = Path(name)
    need(not p.is_absolute() and ".." not in p.parts and p.drive == "", f"unsafe project path: {name}")
    resolved = (root / p).resolve()
    need(resolved.is_relative_to(root) and resolved != root, f"path outside project: {name}")
    return resolved

def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=lambda k: (_ for _ in ()).throw(KitError(f"{path.name}: invalid JSON number {k}")))
    except FileNotFoundError:
        raise KitError(f"missing {path.name}: see README for the audio-first setup steps") from None
    except (json.JSONDecodeError, UnicodeError) as exc:
        raise KitError(f"invalid UTF-8 JSON in {path.name}: {exc}") from None

def object_(x, where):
    need(isinstance(x, dict), f"{where} must be a JSON object")
    return x

def id_(v, where):
    need(isinstance(v,str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}",v),f"{where}: expected a stable ID (letters, numbers, _ or -)")
    return v

def dump(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")

def no_overwrite(path, reserved=()):
    need(path.resolve() not in reserved, f"refusing to replace a project input: {path.name}")
    need(not path.exists() and not path.is_symlink(), f"output already exists: {path}. Pick a new filename.")

def normalized_cast(project):
    cast=object_(project.get("cast"),"cast")
    need(cast,"cast needs at least one actor")
    for name,v in cast.items():
        id_(name,"cast id")
        object_(v,f"cast.{name}")
    return cast

def media_config(project):
    for k,lo,hi in (("width",160,3840),("height",120,3840),("fps",1,60)):
        v=project.get(k)
        need(type(v) is int and lo<=v<=hi, f"{k} must be an integer from {lo} to {hi}")
        if k!="fps": need(v%2==0, f"{k} must be even for yuv420p")

def project_base(folder):
    root=Path(folder).resolve()
    need(root.is_dir(),f"project directory missing: {root}")
    p=object_(read_json(member(root,"project.json")),"project")
    need(type(p.get("schema_version")) is int and p["schema_version"]==1,"unsupported project schema_version (expected 1)")
    id_(p.get("id"),"project id")
    need(isinstance(p.get("title"),str) and bool(p["title"].strip()),"project title required")
    media_config(p)
    normalized_cast(p)
    if "series_lock" in p:
        lock=object_(p["series_lock"],"series_lock"); id_(lock.get("id"),"series_lock.id")
        digest=hashlib.sha256(json.dumps(p["cast"],ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        need(lock.get("cast_sha256")==digest,"series cast lock mismatch: detach/re-attach intentionally changed design from approved series bible")
    shots=p.get("shots")
    need(isinstance(shots,list) and 1<=len(shots)<=2000,"shots must contain 1–2000 authored shots")
    ids=[]
    for s in shots:
        object_(s,"shot"); sid=id_(s.get("id"),"shot id"); ids.append(sid)
        need(isinstance(s.get("scene"),str) and bool(s["scene"].strip()),f"{sid}: scene id required")
    need(len(ids)==len(set(ids)),"duplicate shot id")
    mode=p.get("audio_mode","dialogue")
    need(mode in ("dialogue","silent"),"audio_mode must be dialogue or silent")
    if mode=="silent":
        need("audio" not in p and "visemes" not in p,"silent projects must not declare audio or visemes; omit both fields")
        need(finite(p.get("duration")) and 0<p["duration"]<=3600,"silent project needs duration in seconds (0 < duration <= 3600)")
    paths={k:member(root,p.get(k)) for k in (("script","cues") if mode=="silent" else ("script","audio","cues"))}
    need(len(set([*paths.values(),member(root,"project.json")]))==len(paths)+1,"project.json, script, audio and cues paths must be distinct")
    return root,p,paths

def validate_art(p):
    colors={"skin","shirt","pants","hair","accent","wall","floor","color"}
    sets=object_(p.get("sets",{}),"sets")
    props=object_(p.get("props",{}),"props")
    for group in (p["cast"],sets,props):
        for name, spec in group.items():
            id_(name,"asset id");object_(spec,name)
            for k in spec.keys() & colors:
                need(isinstance(spec[k],str) and re.fullmatch("#[a-fA-F0-9]{6}",spec[k]),f"{name}.{k}: expected #RRGGBB")
    for name,design in p["cast"].items():
        if "face_plates" in design: need("identity" in design,f"{name}: face plates require an identity rig")
        if "identity" in design:
            from renderer.identity_art import validate_identity
            validate_identity(design["identity"])
    def actors_items(state, sid, on_stage, staged_items, initial=False):
        ac=object_(state.get("actors",{}),sid+".actors")
        for name,spec in ac.items():
            need(name in on_stage,f"{sid}: undefined/offstage actor {name}");object_(spec,name)
            if "gait" in spec:
                need(initial and spec["gait"] in ("walk","run"),f"{sid}: gait must be walk or run on the initial actor")
            if "identity" in p["cast"][name]:
                from renderer.identity_art import VIEWS, EMOTE, HAND_FORMS
                for hkey in ("near_hand","far_hand"):
                    if hkey in spec: need(spec[hkey] in HAND_FORMS,f"{sid}: unknown {hkey} silhouette")
                if "view" in spec: need(spec["view"] in VIEWS,f"{sid}: unknown identity view")
                if "mood" in spec: need(spec["mood"] in EMOTE,f"{sid}: unsupported identity expression")
            for key in ("x","y","scale"):
                if key in spec:
                    need(finite(spec[key]),f"{sid}: {name}.{key} must be finite")
                    if key=="scale": need(.05<=spec[key]<=5,f"{sid}: actor scale not in 0.05..5")
                    else: need(-2<=spec[key]<=3,f"{sid}: actor position outside staging area")
        items=object_(state.get("items",{}),sid+".items")
        for name,spec in items.items():
            need(name in props and name in staged_items,f"{sid}: undefined/offstage prop {name}");object_(spec,name)
            if "grip_mode" in spec: need(initial and spec["grip_mode"]=="locked",f"{sid}: grip_mode=locked belongs on initial item")
            if initial: need("holder" in spec or ("x" in spec and "y" in spec),f"{sid}: prop {name} needs a holder or world-space x and y")
            holder=spec.get("holder")
            if holder is not None: need(isinstance(holder,str) and holder in on_stage,f"{sid}: holder {holder!r} not on stage")
            if "hand" in spec: need(spec["hand"] in ("near","far"),f"{sid}: hand must be near or far")
            for k in ("x","y"):
                if k in spec: need(finite(spec[k]) and -2<=spec[k]<=3,f"{sid}: invalid prop position")
    for s in p["shots"]:
        sid=s["id"]
        if sets: need(s["scene"] in sets,f"{sid}: undefined set {s['scene']}")
        base=object_(s.get("actors",{}),sid+".actors")
        items=object_(s.get("items",{}),sid+".items")
        need(all(name in p["cast"] for name in base),f"{sid}: undefined actor in shot")
        actors_items(s,sid,set(base),set(items),True)
        for key in ("camera","camera_to"):
            if key in s:
                cs=s[key];need(isinstance(cs,list) and len(cs)==3 and all(finite(v) for v in cs) and 0<=cs[0]<=1 and 0<=cs[1]<=1 and 1<=cs[2]<=5,f"{sid}: {key} must be [cx,cy,zoom], 1 <= zoom <= 5")
        keys=s.get("keys",[]);need(isinstance(keys,list),f"{sid}: keys must be a list")
        prev=-1.0
        for v in keys:
            object_(v,"acting key"); t=v.get("at")
            need(finite(t) and 0<=t<=1 and t>prev,f"{sid}: keys.at must increase strictly from 0..1")
            actors_items(v,sid,set(base),set(items));prev=t

def wav_info(path):
    need(path.is_file(),f"missing {path.name}; record the entire script as a single PCM WAV before timing pictures")
    from sketch_audio import inspect_wav
    return inspect_wav(path)

def bounded_range(obj, dur, where):
    a,b=obj.get("start"),obj.get("end")
    need(finite(a) and finite(b) and 0<=a<b and b<=dur+0.001, f"{where}: require 0 <= start < end <= audio duration ({dur:.6f}s)")
    return float(a),min(float(b),dur)

def load_project(folder, allow_estimated=False, strict=False):
    root,p,paths=project_base(folder)
    validate_art(p)
    p["_project_dir"]=str(root)
    for design in p["cast"].values():
        if "face_plates" in design:
            from renderer.identity_plates import validate_specs, source
            validate_specs(design["face_plates"])
            for art in design["face_plates"].values(): source(root,art["image"])
    # Check public art extension points before spending time on encoding.
    for group,key in (("sets","background"),("sets","foreground"),("props","image")):
        for name,spec in p.get(group,{}).items():
            if key in spec:
                image_path=member(root,spec[key])
                need(image_path.is_file(),f"missing {key} for {name}: {image_path.name}")
                from PIL import Image
                with Image.open(image_path) as image:
                    if key=="foreground": need(image.mode in ("RGBA","LA") or "transparency" in image.info,"set.foreground must be a PNG with alpha")
                    need(image.format=="PNG" and image.width*image.height<=(16_000_000 if key in ("image","foreground") else 32_000_000),
                         f"{name}: supply an original PNG no larger than 32 megapixels")
            if group=="props":
                if "size" in spec: need(finite(spec["size"]) and 1<=spec["size"]<=1000,f"{name}: size must be between 1 and 1000")
                if "grip" in spec:
                    g=spec["grip"]
                    need(isinstance(g,list) and len(g)==2 and all(finite(v) and 0<=v<=1 for v in g),f"{name}: grip must be [x,y] normalized to 0..1")
    need(paths["script"].is_file() and bool(paths["script"].read_text("utf-8-sig").strip()),"script.txt is missing or empty; write/confirm the script before making a take")
    silent=p.get("audio_mode")=="silent"
    info=({"duration":p["duration"],"digital_silence":False,"rail_samples":0,"intentional_silent":True}
          if silent else wav_info(paths["audio"]))
    dur=float(info["duration"])
    need(silent or not info["digital_silence"],"narration is digitally silent; provide the actual full-script performance")
    need(0<dur<=3600,"the portable renderer supports recordings up to 1 hour")
    cues=object_(read_json(paths["cues"]),"cues")
    need(type(cues.get("schema_version")) is int and cues["schema_version"]==1,"unsupported cue schema_version (expected 1)")
    if silent: need("audio_sha256" not in cues,"silent action cues must not claim a source audio hash")
    else: need(cues.get("audio_sha256")==info["sha256"],"audio lock mismatch: WAV bytes changed; re-listen and re-anchor cues before rendering")
    script_hash=hashlib.sha256(paths["script"].read_bytes()).hexdigest()
    if "script_sha256" in cues:
        need(cues["script_sha256"]==script_hash,"script lock mismatch: the words or encoding changed since this take was cued. Check the actual performance and re-lock; do not relabel.")
    elif strict: raise KitError("strict review requires cues.script_sha256 (exact script bytes used with the WAV)")
    else: print("Note: no script hash in cue sheet; check the take against script.txt.")
    src=cues.get("timing_source")
    measured=("manual-listen","aligner-reviewed","synthesis-markers")
    if silent: need(src=="silent-authored","silent projects need timing_source=silent-authored")
    else: need(src in measured or src=="estimate","unknown timing_source")
    need(src!="estimate" or allow_estimated,"estimated timing is WORKPRINT ONLY: review anchors or pass --allow-estimated")
    timings=cues.get("shots")
    need(isinstance(timings,list) and len(timings)==len(p["shots"]),"cue shots must match all authored shot IDs in order")
    last=0.0
    timeline=[]
    for shot,mark in zip(p["shots"],timings):
        object_(mark,"shot cue"); sid=shot["id"]
        need(mark.get("id")==sid, f"cue shot ID/order mismatch: expected {sid}")
        a,b=bounded_range(mark,dur,sid)
        need(abs(a-last)<=0.001,f"{sid}: gap or overlap at {a:.4f}s, expected {last:.4f}s")
        a=last
        # Each shot must own at least one actual delivery frame.
        need(math.ceil(b*p["fps"]-1e-8)>math.ceil(a*p["fps"]-1e-8),f"{sid}: no displayable frame at project fps")
        timeline.append(dict(shot,start=a,end=b));last=b
    need(abs(last-dur)<=0.001,"last shot must end at the actual WAV duration (within 1 ms)")
    timeline[-1]["end"]=dur
    from renderer.performance import validate_project as validate_acting
    validate_acting(p,timeline,root)
    speech=cues.get("speech",[]);need(isinstance(speech,list),"speech must be a list")
    captions=[];last=0.0
    for i, seg in enumerate(speech):
        object_(seg,"speech cue");a,b=bounded_range(seg,dur,f"speech {i+1}")
        need(a>=last,f"speech {i+1}: overlapping/unsorted speaker cues (one vocal focus at a time)")
        speaker=seg.get("speaker")
        need(isinstance(speaker,str) and (speaker in p["cast"] or speaker=="voiceover"),f"speech {i+1}: unknown speaker (use voiceover for off-screen)")
        txt=seg.get("text");need(isinstance(txt,str) and bool(txt.strip()),f"speech {i+1}: text required")
        captions.append(dict(start=a,end=b,speaker=speaker,text=txt.strip()));last=b
    if silent:
        need(not captions,"silent project cannot contain speech cues")
    elif strict:
        need(src!="estimate" and captions,"strict review requires measured shots and at least one measured speaker/voiceover span")
    if "visemes" in p:
        from viseme_track import load_track
        vf=member(root,p["visemes"])
        need(vf not in set(paths.values())|{member(root,"project.json")},"visemes path collides with another input")
        paths["visemes"]=vf
        p["_viseme_track"]=load_track(vf,info,set(p["cast"])|{"voiceover"},captions)
    return root,p,paths,info,timeline,captions,src

def scaffold(dest, script, topic, silent_duration=None):
    d=Path(dest)
    need(not d.exists(),"destination already exists; choose a new folder")
    if script:
        f=Path(script);need(f.is_file(),"supplied script file missing")
        raw=f.read_bytes();need(bool(raw.decode("utf-8-sig").strip()),"supplied script must be nonempty UTF-8 text")
    else: need(topic and topic.strip(),"topic cannot be empty")
    project={"schema_version":1,"id":"my-sketch","title":"My original sketch","width":1280,"height":720,"fps":24,"script":"script.txt","audio":"narration.wav","cues":"cues.json","cast":{"lead":{"shirt":"#39756B","skin":"#B76D4A","style":"sidepart"},"friend":{"shirt":"#D0804B","skin":"#99634E","style":"bun"}},"sets":{"counter":{"kind":"shop","wall":"#E7CFA1","floor":"#A47351","accent":"#788A66"}},"props":{"note":{"kind":"card","color":"#E9B94C","mark":"!"}},"shots":[{"id":"s1","scene":"counter","actors":{"lead":{"x":0.33,"y":0.88,"face":"right","pose":"guard"},"friend":{"x":0.67,"y":0.88,"face":"left","pose":"rest"}},"items":{"note":{"holder":"lead","hand":"near"}},"keys":[{"at":0.32,"actors":{"lead":{"pose":"offer"},"friend":{"pose":"reach"}}},{"at":0.56,"items":{"note":{"holder":"friend","hand":"near"}}},{"at":0.78,"actors":{"lead":{"pose":"recoil","mood":"alarm"},"friend":{"pose":"proud","mood":"pleased"}}}]}]}
    if silent_duration is not None:
        need(finite(silent_duration) and 0<silent_duration<=3600,"silent duration must be 0 < seconds <= 3600")
        need(bool(script),"for silent production supply --script with visual action beats, not a spoken script")
        project.pop("audio")
        project.update(audio_mode="silent",duration=silent_duration)
    d.mkdir(parents=True)
    dump(d/"project.json",project)
    if script: (d/"script.txt").write_bytes(raw)
    else:
        (d/"script.txt").write_text("",encoding="utf-8")
        (d/"SCRIPT-BRIEF.md").write_text(f"""# Write the original scene
Topic (a subject, not dialogue): {topic}

Act as the sketch writer; generate the scene now. Give one character an immediate private want, a tactic, and a cost. Pitch three genuinely different reversals, choose the clearest, then write one speakable Hindi/Hinglish performance that starts in the middle of the problem. Link ideas naturally; let a short interruption earn its place. A prop or second character should prove the turn on screen. Do not narrate visible furniture. End when the consequence lands. Use none of the reference films' lines, characters, art or voices.

Read it aloud at normal pace. Cut explanation after the laugh. Separate acting notes from words to be spoken. Save only the intended spoken words in script.txt, then hold for a continuous recording before timing anything. This brief is not the script. See the skill's writing and performance references for the cold-read tests.
""",encoding="utf-8")
    print(f"Created {d}. "+("Original script copied byte-for-byte." if script else "Give SCRIPT-BRIEF.md to the skill-enabled writer; it must write script.txt.")+" The counter handoff is a staging template, not a visualization of your script. Replace it before timing." + (" Author silent frames with cue-sheet --source silent-authored." if silent_duration is not None else " Record one continuous narration.wav."))

def print_check(data):
    _,p,_,info,shots,speech,src=data
    print(f"{p['title']}: {len(shots)} shot(s), {len(speech)} speech cue(s), {info['duration']:.3f}s {('silent' if info.get('intentional_silent') else 'WAV')}, {p['fps']} fps, timing={src}.")
    if info.get("intentional_silent"):
        print("Intentional silent storytelling: no audio stream, speech cues, fake WAV or lip movement.")
        return
    if not speech: print("Note: no measured speech cues: animation will have no driven mouths or captions; this is a voiceover/visual workprint.")
    if info["rail_samples"]:print(f"Note: {info['rail_samples']} sample(s) reached a PCM rail; audition for clipping. Source audio is not normalized automatically.")
    print("Timing hash and structure match. This is not an artistic or speech-accuracy judgement.")

def srt_text(speech):
    def clock(t):
        n=round(t*1000);h,n=divmod(n,3600000);m,n=divmod(n,60000);s,ms=divmod(n,1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    return "".join(f"{i}\n{clock(c['start'])} --> {clock(c['end'])}\n{c['text']}\n\n" for i,c in enumerate(speech,1))

def bin_(name):
    exe=shutil.which(name)
    need(exe, f"{name} is missing on PATH; see README")
    return exe

def doctor():
    problems=[]
    print(f"Python {sys.version.split()[0]}"+(" (OK)" if sys.version_info>=(3,10) else " (need 3.10 or newer)"))
    if sys.version_info<(3,10): problems.append("Python")
    dep=importlib.util.find_spec("PIL")
    if dep:
        from PIL import Image
        print("Pillow",Image.__version__)
        if not hasattr(Image,"Resampling"): problems.append("Pillow 9.1+")
    else: print("Pillow: missing");problems.append("Pillow")
    for exe in ("ffmpeg","ffprobe"):
        path=shutil.which(exe)
        if not path: print(f"{exe}: missing");problems.append(exe);continue
        out=subprocess.run([path,"-version"],text=True,capture_output=True,check=True)
        print(out.stdout.splitlines()[0])
    ff=shutil.which("ffmpeg")
    if ff:
        enc=subprocess.run([ff,"-hide_banner","-encoders"],capture_output=True,text=True,check=True).stdout
        for codec in ("libx264","aac"):
            if not re.search(r"^\s*\S{6}\s+"+codec+r"\s",enc,re.M): problems.append("FFmpeg encoder "+codec)
    need(not problems,"doctor: missing/unsupported: "+", ".join(problems))
    print("Core tools present. No account, network voice, publishing service or API key used.")

def build(args):
    data=load_project(args.project,args.allow_estimated,args.strict)
    root,p,paths,info,shots,speech,_=data;print_check(data)
    from sketch_audio import rms_envelope
    from sketch_render import render_frame
    requested=Path(args.out);need(not requested.is_symlink(),"output path cannot be a symbolic link");out=requested.resolve();need(out.suffix.lower()==".mp4","use an .mp4 output filename")
    reserved={*paths.values(),root/"project.json"};no_overwrite(out,reserved)
    if args.srt: need(not Path(args.srt).is_symlink(),"subtitle output path cannot be a symbolic link")
    side=Path(args.srt).resolve() if args.srt else None
    if side:
        need(speech,"no aligned speech cues for SRT")
        need(side.suffix.lower()==".srt" and side!=out,"use a separate .srt output filename")
        no_overwrite(side,reserved)
    if args.cache_dir:
        cp=Path(args.cache_dir)
        need(not cp.is_symlink(),"cache directory must not be a symbolic link")
        cp=cp.resolve()
        guard=reserved|{out}|({side} if side else set())
        for src in guard:
            need(not cp.is_relative_to(src) and not src.is_relative_to(cp),"cache cannot contain an input or output (or be nested under one)")
    ff=bin_("ffmpeg");fb=bin_("ffprobe")
    out.parent.mkdir(parents=True,exist_ok=True)
    if side: side.parent.mkdir(parents=True,exist_ok=True)
    w,h=p["width"],p["height"]
    if args.preview:
        scale=min(1.0,640/w,640/h);w=max(2,round(w*scale/2)*2);h=max(2,round(h*scale/2)*2)
    fps=p["fps"]; dur=float(info["duration"]); n=math.ceil(dur*fps-1e-8)
    silent=bool(info.get("intentional_silent"))
    levels=([0.]*n if silent else rms_envelope(paths["audio"],fps))
    need(len(levels)>=n,"audio envelope has fewer samples than video frames")
    starts=[x["start"] for x in shots];subs=[x["start"] for x in speech]
    track=p.pop("_viseme_track",None)
    def make_frame(i,shot):
        t=i/fps
        j=bisect.bisect_right(subs,t)-1
        speaking=speech[j]["speaker"] if j>=0 and t<speech[j]["end"] else ""
        state=dict(shot,speaker=speaking)
        if track is not None: state["_viseme"]=track.at_frame(i,fps,speaking)
        im=render_frame(p,state,t,w,h,float(levels[i]))
        need(im.size==(w,h),f"renderer returned {im.size}, expected {(w,h)}")
        return im.convert("RGB")
    with tempfile.TemporaryDirectory(prefix=".sketch-build-",dir=out.parent) as td:
        tmp=Path(td)/"render.mp4";log=Path(td)/"encode.log"
        if args.cache_dir:
            from studio_cache import encode_cached
            dependencies={}
            if track:
                for sh in shots:
                    fr=range(math.ceil(sh["start"]*fps-1e-8), math.ceil(sh["end"]*fps-1e-8))
                    masks=[]
                    for i in fr:
                        t=i/fps; j=bisect.bisect_right(subs,t)-1
                        who=speech[j]["speaker"] if j>=0 and t<speech[j]["end"] else ""
                        masks.append(track.at_frame(i,fps,who))
                    dependencies[sh["id"]]={"visemes":masks}
            cache_data=encode_cached(cache_dir=Path(args.cache_dir),project=p,shots=shots,
                speech=speech,levels=levels,width=w,height=h,fps=fps,duration=dur,
                audio_path=paths.get("audio"),tmp_output=tmp,ffmpeg=ff,
                frame_factory=make_frame,extra_inputs=dependencies)
            print("Scene cache:",json.dumps(cache_data,ensure_ascii=False))
        else:
            cmd=[ff,"-nostdin","-hide_banner","-loglevel","error","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{w}x{h}","-framerate",str(fps),"-i","pipe:0"]
            if not silent: cmd+=["-i",str(paths["audio"])]
            cmd+=["-map","0:v:0"]
            if not silent: cmd+=["-map","1:a:0"]
            cmd+=["-map_metadata","-1","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p"]
            if not silent: cmd+=["-c:a","aac","-b:a","160k"]
            cmd+=["-movflags","+faststart",str(tmp)]
            with log.open("wb") as err:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err)
                try:
                    for i in range(n):
                        t=i/fps;shot=shots[max(0,bisect.bisect_right(starts,t)-1)]
                        proc.stdin.write(make_frame(i,shot).tobytes())
                    proc.stdin.close();code=proc.wait()
                    need(code==0,f"ffmpeg encoder failed: {log.read_text(errors='replace')[-1200:]}")
                except BaseException as exc:
                    proc.kill();proc.wait()
                    if isinstance(exc,BrokenPipeError): raise KitError(f"ffmpeg stopped: {log.read_text(errors='replace')[-1200:]}") from None
                    raise
        probe=json.loads(subprocess.check_output([fb,"-v","error","-show_streams","-of","json",str(tmp)],text=True))["streams"]
        v=next((x for x in probe if x.get("codec_type")=="video"),{});a=next((x for x in probe if x.get("codec_type")=="audio"),{})
        need(v.get("codec_name")=="h264" and int(v.get("nb_frames",0))==n,"verification failed: expected H.264 and exact frame count")
        need(not a if silent else a.get("codec_name")=="aac","verification failed: unexpected/missing audio stream")
        if not silent: need(abs(float(a["duration"])-dur)<=max(.04,1024/info["sample_rate"]+.004),"encoded audio duration differs from WAV")
        subprocess.run([ff,"-nostdin","-v","error","-xerror","-i",str(tmp),"-map","0:v:0","-map","0:a:0?","-f","null","-"],check=True)
        no_overwrite(out,reserved)
        if side: no_overwrite(side,reserved)
        from sketch_audio import file_hash
        if not silent: need(file_hash(paths["audio"])==info["sha256"],"source audio changed while rendering; no output published")
        # Exclusive creation even if a parallel render chose the same output.
        try:
            try: os.link(tmp,out)
            except FileExistsError: raise
            except OSError:
                # FAT/network mounts may not implement hard links. Keep exclusive semantics.
                with out.open("xb") as dst,tmp.open("rb") as src: shutil.copyfileobj(src,dst)
        except FileExistsError: raise KitError(f"output appeared during render: {out}") from None
        if side:
            with side.open("x",encoding="utf-8") as f: f.write(srt_text(speech))
    print(f"Verified {out}: {w}x{h}, {n} frames at {fps} fps; full export decoded."+ (f" Captions: {side}" if side else ""))

def author_cues(args):
    root,p,paths=project_base(args.project);silent=p.get("audio_mode")=="silent"
    need((args.source=="silent-authored")==silent,"silent-authored is required exclusively for silent-mode projects")
    info={"duration":p["duration"]} if silent else wav_info(paths["audio"])
    need(not paths["cues"].exists(),"cues already exist; edit them after listening rather than overwriting")
    ids=[s["id"] for s in p["shots"]]; marks={ids[0]:0.0}
    for raw in args.at:
        sid,sep,v=raw.partition("=");need(sep=="=" and sid in ids and sid not in marks, f"unknown/duplicate --at {raw!r}")
        marks[sid]=float(v)
    need(set(marks)==set(ids),"provide a measured --at SHOT_ID=SECONDS for every shot after the first: "+", ".join(k for k in ids if k not in marks))
    times=[marks[i] for i in ids]+[float(info["duration"])]
    need(all(finite(a) and a<b for a,b in zip(times,times[1:])),"shot starts must increase and fit inside the real WAV")
    need(paths["script"].is_file() and bool(paths["script"].read_text("utf-8-sig").strip()),"a nonempty locked script is required")
    doc={"schema_version":1,"script_sha256":hashlib.sha256(paths["script"].read_bytes()).hexdigest(),"timing_source":args.source,"shots":[{"id":key,"start":times[i],"end":times[i+1]} for i,key in enumerate(ids)],"speech":[]}
    if not silent: doc["audio_sha256"]=info["sha256"]
    with paths["cues"].open("x",encoding="utf-8") as f: json.dump(doc,f,ensure_ascii=False,indent=2);f.write("\n")
    if silent: print("Created action-script-locked silent cues.");return
    print("Created WAV-locked cues.json. Add measured speech spans and acting before review. No mouth timing, captions or alignment were invented.")

def main(argv=None):
    # Pass all remaining arguments untouched; each workshop tool owns its parser.
    argv=list(sys.argv[1:] if argv is None else argv)
    extensions={"story":"studio_story","cast-sheet":"series_cast","voice-track":"viseme_track","world":"studio_world","mix":"studio_mix","camera":"studio_camera","scorecard":"studio_scorecard"}
    if argv and argv[0] in extensions:
        import importlib
        try: return importlib.import_module(extensions[argv[0]]).main(argv[1:])
        except ImportError as exc: print(f"sketch: {exc}",file=sys.stderr);return 2
    parser=argparse.ArgumentParser(description=__doc__);s=parser.add_subparsers(required=True,dest="cmd")
    for name,help_text in (("story","create a writer brief, compile or review an authored story"),("cast-sheet","create and inspect recurring cast designs"),("voice-track","lock and inspect phoneme timing"),("world","build an editable original background and staging layout"),("mix","mix authorized WAV effects or ambience against a locked dialogue master"),("camera","plan framing against actual live rig and prop bounds"),("scorecard","calculate observed rubric coverage without treating unknowns as passing")):
        s.add_parser(name,help=help_text)

    s.add_parser("doctor",help="check local rendering dependencies")
    init=s.add_parser("init",help="start from your script or a host-agent topic brief")
    init.add_argument("dest");e=init.add_mutually_exclusive_group(required=True);e.add_argument("--script");e.add_argument("--topic");init.add_argument("--silent-duration",type=float,metavar="SECONDS",help="intentional silent-only video with an authored visual action script; no WAV required")
    author=s.add_parser("cue-sheet",help="lock manually selected cuts to the real recording; does not guess speech")
    author.add_argument("project");author.add_argument("--at",action="append",default=[],metavar="SHOT=SEC")
    author.add_argument("--source",choices=("manual-listen","aligner-reviewed","synthesis-markers","estimate","silent-authored"),required=True)
    chk=s.add_parser("check",help="validate input WAV identity, authored shots and cue sheet");chk.add_argument("project");chk.add_argument("--allow-estimated",action="store_true");chk.add_argument("--strict",action="store_true",help="require exact script hash and measured speech; not a listening or visual judgement")
    r=s.add_parser("render",help="render H.264/AAC then decode both streams to EOF");r.add_argument("project");r.add_argument("--out",required=True);r.add_argument("--srt");r.add_argument("--preview",action="store_true");r.add_argument("--allow-estimated",action="store_true");r.add_argument("--strict",action="store_true",help="require the strict input gates before encoding")
    r.add_argument("--cache-dir",help="opt in to reusable per-shot video renders; use a project-local dedicated directory")
    a=parser.parse_args(argv)
    try:
        if a.cmd=="doctor":doctor()
        elif a.cmd=="init":scaffold(a.dest,a.script,a.topic,a.silent_duration)
        elif a.cmd=="cue-sheet":author_cues(a)
        elif a.cmd=="check": print_check(load_project(a.project,a.allow_estimated,a.strict))
        else:build(a)
    except (OSError,ValueError,ImportError,subprocess.SubprocessError,KeyError,TypeError) as exc:
        print(f"sketch: {exc}",file=sys.stderr);return 2
    return 0

if __name__=="__main__":
    raise SystemExit(main())
