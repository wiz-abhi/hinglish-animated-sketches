#!/usr/bin/env python3
"""Private evaluation ledger: arithmetic and evidence existence, not an automated taste judge."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys

WEIGHTS={"writing":15,"voice":12,"character_design":8,"series_consistency":7,"physical_acting":12,
         "face_lip_sync":7,"world_art":7,"cinematography":6,"sound_design":4,"automation":8,
         "first_run":5,"reliability_editing":4,"time_cost":3,"documentation":2}
ESSENTIAL={"writing","voice","character_design","series_consistency","physical_acting","face_lip_sync",
           "world_art","cinematography","sound_design"}
GATES=("clean_install","original_video","distinct_characters","multiple_environments","natural_voice",
       "stable_gait","object_interaction","character_continuity","face_mouth_placement","av_sync",
       "editable_export","selective_revision","no_private_inputs","no_credentials","no_critical_render_failure")
BENCHMARKS=tuple("ABCDEFGHIJKLM")
MODES={"audio_only","video_muted","normal_playback","frame_step","read","automated_test","resource_measure"}
STATUS={"pass","partial","fail","unverified"}

def require(value, why):
    if not value: raise ValueError(why)

def template():
    return {"schema":"studio-review/1","revision":"","reviewer":"","scope":"",
        "evidence":{},"categories":{k:{"score":None,"reason":"","evidence":[]} for k in WEIGHTS},
        "gates":{k:{"status":"unverified","evidence":[]} for k in GATES},
        "benchmarks":{k:{"status":"unverified","evidence":[]} for k in BENCHMARKS}}

def evaluate(doc, root):
    require(isinstance(doc,dict) and doc.get("schema")=="studio-review/1","unsupported scorecard")
    for key in ("revision","reviewer","scope"):
        require(isinstance(doc.get(key),str) and doc[key].strip(),f"set {key} to the real revision, reviewer and evaluation scope")
    evidence=doc.get("evidence")
    require(isinstance(evidence,dict),"evidence must be keyed records")
    root=Path(root).resolve()
    for key, record in evidence.items():
        require(isinstance(record,dict),f"invalid evidence {key}")
        require(record.get("mode") in MODES,f"{key}: choose a real review mode")
        require(isinstance(record.get("observed"),str) and record["observed"].strip(),f"{key}: record actual observation/limitations")
        src=record.get("path")
        require(isinstance(src,str) and bool(src.strip()),f"{key}: local supporting file path required")
        rel=Path(src)
        require(not rel.is_absolute() and not rel.drive and ".." not in rel.parts,f"{key}: path must be inside private review folder")
        p=(root/rel).resolve()
        require(p.is_relative_to(root) and p.is_file() and p.stat().st_size>0,f"{key}: evidence file missing, empty, or outside folder")
    def refs(row, label):
        require(isinstance(row,dict),f"{label}: expected object")
        ids=row.get("evidence")
        require(isinstance(ids,list) and all(isinstance(i,str) and i in evidence for i in ids),f"{label}: unknown or invalid evidence IDs")
        return {evidence[i]["mode"] for i in ids}
    def exact_values(key, required):
        value=doc.get(key)
        require(isinstance(value,dict) and set(value)==set(required),f"{key}: use the complete template keys without extras")
        return value
    categories=exact_values("categories",WEIGHTS)
    scores={}
    weight,points=0,0.0
    for cat,row in categories.items():
        modes=refs(row,cat)
        score=row.get("score")
        if score is None:continue
        require(type(score) in (int,float) and math.isfinite(score) and 0<=score<=10,f"{cat}: grade must be 0–10 or null")
        require(modes and isinstance(row.get("reason"),str) and row["reason"].strip(),f"{cat}: grade needs evidence and a reason")
        if cat in {"voice","sound_design"}:
            require("audio_only" in modes or "normal_playback" in modes,f"{cat}: real listening evidence required; transcript, ratings or signal metrics alone cannot grade audible quality")
        scores[cat]=score;weight+=WEIGHTS[cat];points+=WEIGHTS[cat]*score/10
    def statuses(index, keys):
        rows=exact_values(index,keys)
        result={}
        for k,row in rows.items():
            modes=refs(row,k); state=row.get("status")
            require(state in STATUS,f"{k}: unknown evaluation status")
            if state!="unverified":require(modes,f"{k}: evidence required for reported status")
            if state=="pass" and k in ("natural_voice","G"):require("audio_only" in modes or "normal_playback" in modes,f"{k}: no real listening evidence")
            result[k]=state
        return result
    gates=statuses("gates",GATES); bench=statuses("benchmarks",BENCHMARKS)
    issues=[]
    if points < 85:issues.append("fewer than 85 evidenced weighted points")
    if weight < 90:issues.append("under 90% of category weight graded")
    low=sorted(k for k in ESSENTIAL if scores.get(k,-1)<7)
    if low:issues.append("creative categories ungraded or below 7: "+", ".join(low))
    missing=[k for k,s in gates.items() if s!="pass"]
    if missing:issues.append("required gates not passed: "+", ".join(missing))
    if gates["clean_install"]=="pass":
        er=doc["gates"]["clean_install"]["evidence"]
        if not any(evidence[k].get("independent") is True for k in er):
            issues.append("clean-install evidence is not marked independently reviewed")
    return {"revision":doc["revision"],"weighted_points_demonstrated":round(points,3),
        "assessed_weight_percent":weight,"unverified_weight_percent":100-weight,
        "ungraded_best_case_ceiling":round(points+100-weight,3),
        "measured_fraction_percent":round(points*100/weight,3) if weight else None,
        "complete_overall_score":round(points,3) if weight==100 else None,
        "ungraded":sorted(set(WEIGHTS)-set(scores)),"benchmark_status":bench,"gate_status":gates,
        "reported_minimum_gates_met":not issues,"exceptions":issues,
        "caution":"Arithmetic on reviewer-supplied observations. A file's existence does not prove the review truthful; never replace listening or viewing with this result."}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest="cmd",required=True)
    t=subs.add_parser("template",help="create a private, blank review with ALL categories ungraded")
    t.add_argument("out",type=Path)
    s=subs.add_parser("score",help="validate evidence and show demonstrated points / ungraded weight")
    s.add_argument("review",type=Path)
    a=p.parse_args(argv)
    try:
        if a.cmd=="template":
            a.out.parent.mkdir(parents=True,exist_ok=True)
            with a.out.open("x",encoding="utf8") as f:json.dump(template(),f,ensure_ascii=False,indent=2)
        else:
            result=evaluate(json.loads(a.review.read_text(encoding="utf-8-sig")),a.review.parent)
            print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,TypeError) as e:print("review:",e,file=sys.stderr);return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
