#!/usr/bin/env python3
"""Compile a host-directed story against a real, uncut performance. No online calls."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import sketch


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def word(x):
    return isinstance(x, str) and bool(x.strip())


def sid(x, where):
    return sketch.id_(x, where)


def obj(x, where):
    return sketch.object_(x, where)


def rows(doc, key):
    value = doc.get(key)
    check(isinstance(value, list) and 0 < len(value) <= 5000, key + ": nonempty list required (max 5000)")
    seen = set()
    for i, row in enumerate(value):
        obj(row, f"{key}[{i}]")
        k = sid(row.get("id"), key + " id")
        check(k not in seen, f"{key}: duplicate id {k}")
        seen.add(k)
    return value


def read(p):
    return sketch.read_json(Path(p))


def asjson(d):
    return (json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(data)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def get_brief(topic=None, source=None):
    if source is not None:
        text = source.decode("utf-8-sig")
        check(word(text), "source: supply a nonempty UTF-8 file")
    else:
        check(word(topic), "topic: supply a nonempty prompt")
    text = topic or ""
    duration = None
    # Parse explicit numeric durations only; ambiguity is left visible to the host.
    def number(s):
        return float("".join(str(int(c)) if c.isdecimal() else c for c in s))
    unit = r"(minutes?|mins?|seconds?|secs?|मिनट|सेकंड|सेकेंड)"
    matches = list(re.finditer(r"(?<![\w.])([0-9०-९]+(?:\.[0-9०-९]+)?)\s*[- ]*\s*" + unit + r"(?!\w)", text, re.I))
    if len(matches) == 1:
        m = matches[0]
        if not re.search(r"[0-9०-९]\s*[-–/]\s*$", text[:m.start()]):
            duration = number(m[1]) * (60 if m[2].lower().startswith(("min", "मिनट")) else 1)
    if duration is not None and (duration <= 0 or duration > 3600):
        duration = None
    aspect = [a for a in ("16:9", "9:16", "1:1") if a in text]
    return {
        "format": "story-brief/1", "mode": "use-supplied-script" if source is not None else "generate-original",
        "user_prompt": topic, "original_sha256": digest(source) if source is not None else None,
        "duration_seconds": duration, "aspect_ratio": aspect[0] if len(aspect) == 1 else None,
        "defaults_if_unspecified": {"duration_seconds": 60, "aspect_ratio": "16:9", "language": "conversational Hindi/Hinglish"},
        "host_job": "You are the writer/director. Develop the film now; this command has made no story, audio or shots.",
        "pitches": "Try materially different wants and endings. Select one causal situation that changes what another person does. No forced scene inventory.",
        "writer_output": "Create a story-v1 plan as in references/studio-story.md; preserve supplied words using --source.",
        "review": "Cold reader gets only the spoken page; have them predict the ending before the reveal, then identify the choice and consequence. Save an actual observation. Never label a structural pass a comedy pass.",
        "sequence": ["compare premise directions", "write / preserve the spoken page", "cold read and revise", "lock whole take", "anchor the picture to the actual performance", "review audio-only, muted and normally"],
    }


def plan_rows(p):
    obj(p, "plan")
    check(p.get("format") == "story-v1", "expected format: story-v1")
    sid(p.get("id"), "story id")
    check(word(p.get("title")) and word(p.get("premise")), "story title and premise required")
    cast, locs = obj(p.get("cast"), "cast"), obj(p.get("locations"), "locations")
    check(cast and locs, "provide cast and locations, rather than defaulting to one universal room")
    for who, spec in cast.items():
        sid(who, "cast ID")
        check(who != "voiceover", "cast id 'voiceover' is reserved for off-screen narration")
        obj(spec, who)
        check(word(spec.get("want")), f"{who}: identify a concrete want (off-screen narrator uses reserved voiceover instead)")
        obj(spec.get("design"), who + ".design")
    for loc, spec in locs.items():
        sid(loc, "location ID")
        obj(spec, loc)
        obj(spec.get("set"), loc + ".set")
        for who, st in obj(spec.get("actors", {}), loc + ".actors").items():
            check(who in cast, f"{loc}: unknown actor {who}")
            obj(st, "blocking")
            check(all(sketch.finite(st.get(k)) for k in ("x", "y")), f"{loc}/{who}: explicit floor x/y required")
        obj(spec.get("items", {}), loc + ".items")
    t, b, s = (rows(p, k) for k in ("turns", "beats", "shots"))
    for x in t:
        check(x.get("speaker") in (*cast, "voiceover") and word(x.get("text")), f"{x['id']}: define speaker and spoken text")
    seen = set()
    for x in b:
        check(all(word(x.get(k)) for k in ("expectation", "choice", "consequence")), f"{x['id']}: expectation, choice and consequence required")
        if x.get("after") is not None:
            check(x["after"] in seen, f"{x['id']}: predecessor must be an earlier beat")
        seen.add(x["id"])
    for x in s:
        check(x.get("beat") in seen and x.get("location") in locs and word(x.get("purpose")), f"{x['id']}: link an existing beat and location, plus a picture purpose")
    check({x["beat"] for x in s} == seen, "every authored beat needs at least one shot")
    return t, b, s


def spoken(p, source=None):
    turns, _, _ = plan_rows(p)
    plain = "\n".join(t["text"] for t in turns) + "\n"
    if source is None:
        check("source_sha256" not in p and "nonspoken" not in p and not any("source" in t for t in turns), "this plan references supplied text; pass --source original.txt")
        return plain.encode("utf-8")
    src = source.decode("utf-8-sig")
    check(p.get("source_sha256") == digest(source), "source file changed or plan lacks its exact source_sha256")
    if not any("source" in t for t in turns) and not p.get("nonspoken"):
        check(plain.split() == src.split(), "supplied words differ (including punctuation). Preserve them or mark explicitly nonspoken source spans.")
        return source
    ranges = []
    def span(v):
        check(isinstance(v, list) and len(v) == 2 and all(type(n) is int for n in v) and 0 <= v[0] < v[1] <= len(src), "bad source span: use [start,end] Unicode character offsets")
        return tuple(v)
    last = 0
    for t in turns:
        a, z = span(t.get("source"))
        check(a >= last and src[a:z] == t["text"], f"{t['id']}: source order/words changed")
        ranges.append((a, z)); last = z
    for omitted in p.get("nonspoken", []):
        obj(omitted, "nonspoken span")
        check(omitted.get("kind") in ("speaker-label", "direction") and word(omitted.get("reason")),
              "only explicit speaker labels and directions may be excluded")
        ranges.append(span(omitted.get("source")))
    end = 0
    for a, z in sorted(ranges):
        check(a >= end and not src[end:a].strip(), "overlap or undeclared omitted text in supplied script")
        end = z
    check(not src[end:].strip(), "undeclared omitted text after final supplied turn")
    return plain.encode("utf-8")


def native_timing(plan, script_raw, audio_info, markers, receipt):
    """Map native real word/clause events to authored turns; fail if mapping is ambiguous."""
    text=script_raw.decode("utf-8-sig")
    check(receipt.get("engine")=="espeak-native" and receipt.get("adapter_invocations")==1 and receipt.get("app_splices")==0 and
          receipt.get("input_text_sha256")==digest(text.encode("utf-8")) and receipt.get("waveform",{}).get("sha256")==audio_info["sha256"],
          "native narration receipt must match exact spoken words and WAV (no fabricated timing)")
    check(markers.get("source")=="espeak-native-events" and markers.get("audio_sha256")==audio_info["sha256"],"native marker export/WAV mismatch")
    turns=plan_rows(plan)[0]
    # Do not remap byte or word estimates to syllables. eSpeak positions are Unicode code points.
    ranges=[]; pos=0
    for t in turns:
        words=t["text"].strip()
        start=text.find(words,pos)
        check(start>=pos and not text[pos:start].strip(), "turn text is noncontiguous in the performed script: use reviewed manual marks")
        ranges.append((start,start+len(words)))
        pos=start+len(words)
    check(not text[pos:].strip(),"performed text outside authored turns")
    ev=markers.get("events")
    check(isinstance(ev,list) and ev,"actual native events required")
    words=[e for e in ev if e.get("type")=="word"]
    ends=[e for e in ev if e.get("type")=="clause-end"]
    all_starts=[];all_ends=[]
    for (a,z),turn in zip(ranges,turns):
        ww=[e for e in words if isinstance(e.get("char_1based"),int) and a <= e["char_1based"]-1 < z]
        check(ww, f"{turn['id']}: no measured word onsets; use reviewed marks")
        onset=ww[0]["ms"]/1000.
        latest=ww[-1]["ms"]/1000.
        all_starts.append(onset)
        all_ends.append(latest)
    timed=[]
    for i,t in enumerate(turns):
        right=all_starts[i+1] if i+1<len(turns) else float(audio_info["duration"])
        candidates=[e["ms"]/1000. for e in ends if all_ends[i] < e["ms"]/1000. <=right]
        # Without a native end after the last word an end would be guessed.
        check(candidates and all_starts[i] < right, f"{t['id']}: native clause end missing before next turn; supply reviewed turn times")
        timed.append({"id":t["id"],"start":all_starts[i],"end":min(candidates)})
    return dict(audio_sha256=audio_info["sha256"],script_sha256=digest(script_raw),
                timing_source="synthesis-markers",turns=timed,events={})


def review_state(plan, script_raw, receipt=None):
    """Report observations, never infer amusement, misreading, or approval."""
    turns,beats,shots=plan_rows(plan)
    now=digest(script_raw)
    if receipt is None:
        return {"script_sha256":now,"state":"UNVERIFIED","reason":"No cold read or listener feedback supplied."}
    obj(receipt,"review")
    check(receipt.get("script_sha256")==now,"review belongs to a different spoken draft")
    check(receipt.get("reviewer_type") in ("independent-reader","creator","self"),"label reviewer type")
    for key in ("prediction_before_reveal","retold_consequence","specific_observation"):
        check(word(receipt.get(key)),f"review lacks {key}; do not invent the observation")
    result=receipt.get("decision")
    check(result in ("revise","retain","inconclusive"),"record actual reviewer decision")
    if result=="revise":
        check(word(receipt.get("next_change")),"revision requested; record the specific change")
    return {"script_sha256":now,"state":result.upper(),"reviewer_type":receipt["reviewer_type"],
            "observation":receipt["specific_observation"],"speech_and_final_film_quality":"UNVERIFIED",
            "note":"This binds a recorded writing observation to its draft; it cannot verify who made the observation, whether it is true, or audience laughter."}


def stamp(mark, times):
    check(isinstance(mark, str) and mark in times, f"unknown measured cut/action anchor {mark!r}")
    return times[mark]


def patch(state, changes, kind):
    changes = obj(changes, kind + " patch")
    for ident, update in changes.items():
        check(ident in state, f"{kind} patch refers to unstaged {ident}")
        dest = state[ident]
        obj(update, ident)
        if kind == "items":
            check(not ("holder" in update and ("x" in update or "y" in update)), "choose hand or world position, not both")
            if "holder" in update:
                dest.pop("x", None); dest.pop("y", None)
            elif "x" in update or "y" in update:
                dest.pop("holder", None)
        dest.update(copy.deepcopy(update))


def frame_for(shot, actors, items):
    frame = shot.get("frame", "wide")
    check(frame in ("wide", "group", "two", "medium", "reaction", "close", "insert"), "unknown frame type: " + str(frame))
    explicit = shot.get("camera")
    if "camera" in shot:
        check(isinstance(explicit, list), "explicit camera must be [cx,cy,zoom]")
        # An explicit crop overrides geometry, not the identity/visibility of its subject.
    if frame in ("wide", "group"):
        return explicit if explicit is not None else [.5, .5, 1.0]
    if frame == "two":
        people = shot.get("focus")
        check(isinstance(people, list) and len(people) == 2 and people[0] != people[1] and all(isinstance(a,str) and a in actors and actors[a].get("visible",True) for a in people),
              "two-shot needs two distinct on-stage identities in focus")
        x1, x2 = (actors[k]["x"] for k in people)
        # Leave space for both bodies; avoid a 2-shot that crops the listener.
        return explicit if explicit is not None else [(x1+x2)/2, .56, max(1.0, min(1.55, .94/(abs(x1-x2)+.22)))]
    f = shot.get("focus")
    if frame == "insert":
        check(isinstance(f, str) and f in items, "insert needs a staged prop focus")
        it = items[f]
        check(it.get("visible",True), "insert cannot focus a hidden prop")
        if explicit is not None: return explicit
        if it.get("holder"):
            # Exact palm geometry depends on the current rig; require the director's chosen center.
            raise ValueError("handheld insert needs explicit camera [cx,cy,zoom] verified against the grip")
        check("x" in it and "y" in it, "insert prop needs world position")
        return [it["x"], it["y"], 2.2]
    check(isinstance(f, str) and f in actors and actors[f].get("visible",True), "character/reaction framing needs visible staged focus distinct from voice assignment")
    a = actors[f]
    z = {"medium":1.55, "reaction":1.95, "close":2.25}[frame]
    return explicit if explicit is not None else [a["x"], max(0,min(1,a["y"]-.34*a.get("scale",1.0))), z]


def assemble(p, marks, info, raw):
    turns, beats, shots = plan_rows(p)
    check(marks.get("audio_sha256") == info["sha256"] and marks.get("script_sha256") == digest(raw), "timing is not locked to this exact audio and script")
    check(marks.get("timing_source") in ("manual-listen", "aligner-reviewed", "synthesis-markers"), "provide measured timing; estimates cannot drive the performance compiler")
    dur = float(info["duration"])
    times, speech = {"start":0.0, "end":dur}, []
    marks_turns = rows(marks, "turns")
    check([x['id'] for x in turns] == [x['id'] for x in marks_turns], "timed turn IDs must match every spoken turn in order")
    last = 0.0
    for t, m in zip(turns, marks_turns):
        a,z = sketch.bounded_range(m,dur,t["id"])
        check(a >= last, "overlapping turns require separate timestamped stems; this single-voice-focus compiler does not fake cross-talk")
        times.update({f"{t['id']}.start":a, f"{t['id']}.end":z})
        speech.append(dict(start=a,end=z,speaker=t["speaker"],text=t["text"]))
        last=z
    for k,v in obj(marks.get("events",{}),"events").items():
        sid(k, "event id")
        check(sketch.finite(v) and 0 <= v <= dur, "event outside take")
        times["event:"+k] = v
    starts = [stamp(s.get("at"), times) for s in shots]+[dur]
    check(starts[0] == 0 and all(a<b for a,b in zip(starts,starts[1:])), "cuts must begin at zero, increase and precede end of take")
    p_defaults = {"width":1280,"height":720,"fps":24}
    p_defaults.update({k:p[k] for k in ("width","height","fps") if k in p})
    project = dict(schema_version=1,id=p["id"],title=p["title"],script="script.txt",audio="narration.wav",cues="cues.json",
                   cast={k:v["design"] for k,v in p["cast"].items()},sets={k:v["set"] for k,v in p["locations"].items()},
                   props=p.get("props",{}),shots=[],**p_defaults)
    states = {k:(copy.deepcopy(v.get("actors",{})),copy.deepcopy(v.get("items",{}))) for k,v in p["locations"].items()}
    cues = dict(schema_version=1,audio_sha256=info["sha256"],script_sha256=digest(raw),timing_source=marks["timing_source"],shots=[],speech=speech)
    for s, a, z in zip(shots, starts, starts[1:]):
        actors, items = states[s["location"]]
        patch(actors,s.get("actors",{}),"actors"); patch(items,s.get("items",{}),"items")
        out = dict(id=s["id"],scene=s["location"],actors=copy.deepcopy(actors),items=copy.deepcopy(items),keys=[],
                   camera=frame_for(s,actors,items))
        if "camera_to" in s: out["camera_to"]=s["camera_to"]
        prev = a
        for action in s.get("actions",[]):
            t = stamp(action.get("at"),times)
            check(prev < t < z, f"{s['id']}: acting events must increase strictly inside their shot")
            key = {"at":(t-a)/(z-a)}
            for name, st in (("actors",actors),("items",items)):
                if name in action:
                    key[name]=copy.deepcopy(action[name]); patch(st,action[name],name)
            check(len(key)>1, "acting event lacks actor/prop state")
            out["keys"].append(key); prev=t
        project["shots"].append(out)
        cues["shots"].append(dict(id=s["id"],start=a,end=z))
    sketch.media_config(project)
    sketch.validate_art(project)
    return project,cues


def compile_plan(path, audio, timing, out, source=None):
    path,out=Path(path),Path(out)
    p=read(path); marks=read(timing)
    raw_source=Path(source).read_bytes() if source else None
    raw=spoken(p,raw_source)
    info=sketch.wav_info(Path(audio))
    check(not info["digital_silence"], "spoken compiler needs a real non-silent take")
    proj,cues=assemble(p,marks,info,raw)
    check(not out.exists() and not out.is_symlink(), "destination exists; choose a new project version")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent,prefix=".story-") as temp:
        tmp=Path(temp)/"project";tmp.mkdir()
        write(tmp/"project.json",asjson(proj));write(tmp/"cues.json",asjson(cues));write(tmp/"script.txt",raw)
        write(tmp/"story-plan.json",asjson(p));write(tmp/"measured-timing.json",asjson(marks))
        if raw_source is not None: write(tmp/"source-original.txt",raw_source)
        shutil.copyfile(audio,tmp/"narration.wav")
        for designs, key in ((proj["sets"],"background"),(proj["sets"],"foreground"),(proj["props"],"image")):
            for v in designs.values():
                if key not in v: continue
                rel=v[key]; origin=sketch.member(path.parent.resolve(),rel)
                target=sketch.member(tmp.resolve(),rel)
                check(origin.is_file() and origin.suffix.lower()==".png" and target.suffix.lower()==".png","custom art requires project-relative original PNG files")
                if not target.exists():
                    target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(origin,target)
        sketch.load_project(tmp,strict=True)
        # Reserve destination exclusively, then move verified files without following existing contents.
        out.mkdir()
        for f in tmp.iterdir(): f.rename(out/f.name)
    return len(proj["shots"]),len(cues["speech"])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("brief",help="make a host writing brief, not a fake generated story");g=b.add_mutually_exclusive_group(required=True);g.add_argument("--topic");g.add_argument("--script",type=Path);b.add_argument("--out",required=True)
    for name in ("script","compile","time-native","review"):
        c=sub.add_parser(name);c.add_argument("plan",type=Path);c.add_argument("--out",required=True,type=Path);c.add_argument("--source",type=Path)
        if name in ("compile","time-native"): c.add_argument("--audio",required=True,type=Path)
        if name=="compile": c.add_argument("--timing",required=True,type=Path)
        if name=="time-native":
            c.add_argument("--markers",required=True,type=Path);c.add_argument("--receipt",required=True,type=Path)
        if name=="review": c.add_argument("--feedback",type=Path)
    a=parser.parse_args(argv)
    try:
        if a.cmd=="brief":
            write(a.out,asjson(get_brief(a.topic,a.script.read_bytes() if a.script else None)))
            print("Wrote the writer's brief. A writing agent or human still authors the story-v1 plan.")
        elif a.cmd=="script":
            write(a.out,spoken(read(a.plan),a.source.read_bytes() if a.source else None))
            print("Wrote spoken text for one complete performance. No audio generated.")
        elif a.cmd in ("time-native","review"):
            plan=read(a.plan)
            raw=spoken(plan,a.source.read_bytes() if a.source else None)
            if a.cmd=="time-native":
                result=native_timing(plan,raw,sketch.wav_info(a.audio),read(a.markers),read(a.receipt))
            else:
                result=review_state(plan,raw,read(a.feedback) if a.feedback else None)
            write(a.out,asjson(result))
        else:
            n,m=compile_plan(a.plan,a.audio,a.timing,a.out,a.source)
            print(f"Compiled {n} directed shots, {m} measured spoken turns; editable strict-checked project: {a.out}. No artistic score implied.")
        return 0
    except (OSError,RuntimeError,ValueError,KeyError,TypeError) as exc:
        print(f"story: {exc}",file=sys.stderr);return 2


if __name__=="__main__": raise SystemExit(main())
