#!/usr/bin/env python3
"""Two-stage cold-read handoff. Share only the current page, never the answer key.
Local, file-only; no LLM, score or proof of blinded human attendance."""
import argparse, hashlib, json
from pathlib import Path

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def trim(x):
    if not isinstance(x,str) or not x.strip():
        raise ValueError("A nonempty observation is required (unknown is an honest answer)")
    return x.strip()

def save(path, s):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    with Path(path).open("x",encoding="utf-8",newline="\n") as f:
        f.write(s)

def dump(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n"

def split_source(raw, before):
    if not before.strip(): raise ValueError("Use a unique nonempty excerpt at the start of the reveal")
    s=raw.decode("utf-8-sig")
    if s.count(before)!=1: raise ValueError("Reveal anchor absent or ambiguous: use a longer exact excerpt")
    n=s.index(before)
    if not s[:n].strip():raise ValueError("Setup is empty: choose a later reveal")
    return s[:n],s[n:]

def setup(raw,anchor):
    a,_=split_source(raw,anchor)
    return "BLIND PAGE 1 / 2\n\n"+a.strip()+"\n\nStop here. In your own words: Who wants what? What do you expect them to do next, and which detail led you to that guess? Record the answer before reading page 2. This is not a memory quiz; 'unclear' is useful.\n"

def collect(raw,anchor,observer,prior,goal,prediction):
    head,_=split_source(raw,anchor)
    if prior not in ("no","yes","unknown"):raise ValueError("Set prior knowledge to no, yes, or unknown")
    return {"format":"cold-read/prediction-1","script_sha256":digest(raw),"setup_sha256":digest(head.encode("utf8")),
            "observer":trim(observer),"had_seen_ending":prior,"goal":trim(goal),"prediction":trim(prediction),
            "eligibility":"self-reported first exposure" if prior=="no" else "informed/unknown, not cold evidence"}

def reveal(raw,anchor,pred):
    head,tail=split_source(raw,anchor)
    if pred.get("format")!="cold-read/prediction-1" or pred.get("script_sha256")!=digest(raw) or pred.get("setup_sha256")!=digest(head.encode("utf8")):
        raise ValueError("Prediction does not match this draft and withholding point; do not reuse it after a rewrite")
    rebuilt=collect(raw,anchor,pred.get("observer"),pred.get("had_seen_ending"),pred.get("goal"),pred.get("prediction"))
    if rebuilt!=pred:raise ValueError("Incomplete or altered prediction schema")
    return ("BLIND PAGE 2 / 2\n\n"+tail.strip()+"\n\nWhat changed, and who caused it? Which earlier detail made that possible? Point out one place you lost the thread, or one sentence you'd cut. Did a particular moment amuse you? 'No' is useful.\n")

def compare(raw,pred,observer,retell,earlier,issue,response):
    if pred.get("format")!="cold-read/prediction-1" or pred.get("script_sha256")!=digest(raw) or pred.get("observer")!=trim(observer):raise ValueError("Compare only the same reader and exact draft")
    return {"format":"cold-read/result-1","script_sha256":digest(raw),"prediction":pred,"retold_consequence":trim(retell),"earlier_evidence":trim(earlier),
            "friction_or_removable_line":trim(issue),"response_to_comedy":trim(response),"scope":"Text only. Not evidence of speech quality, animation clarity, actual audience independence or a film score."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    for n in ("setup","predict","reveal","compare"):
        c=sub.add_parser(n);c.add_argument("--script",type=Path,required=True);c.add_argument("--out",type=Path,required=True)
        if n!="compare":c.add_argument("--before",required=True,help="Unique literal opening of the part to withhold. Do not show this invocation to the reviewer.")
        if n in ("predict","compare"):c.add_argument("--observer",required=True,help="A short reviewer alias, not personal details")
        if n in ("reveal","compare"):c.add_argument("--prediction",type=Path,required=True)
        if n=="predict":
            c.add_argument("--seen-ending",choices=("yes","no","unknown"),required=True);c.add_argument("--goal",required=True);c.add_argument("--expect",required=True)
        if n=="compare":
            c.add_argument("--retell",required=True);c.add_argument("--earlier-detail",required=True);c.add_argument("--friction",required=True);c.add_argument("--response",required=True)
    a=p.parse_args()
    try:
        raw=a.script.read_bytes()
        if a.cmd=="setup":s=setup(raw,a.before)
        elif a.cmd=="predict":s=dump(collect(raw,a.before,a.observer,a.seen_ending,a.goal,a.expect))
        else:
            pred=json.loads(a.prediction.read_text(encoding="utf-8-sig"))
            if not isinstance(pred,dict):raise ValueError("Prediction must be a JSON object")
            s=reveal(raw,a.before,pred) if a.cmd=="reveal" else dump(compare(raw,pred,a.observer,a.retell,a.earlier_detail,a.friction,a.response))
        save(a.out,s)
    except (OSError,ValueError,TypeError) as e:p.exit(2, f"Cold read not written: {e}\n")
if __name__=="__main__":main()
