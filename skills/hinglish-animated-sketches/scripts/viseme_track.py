#!/usr/bin/env python3
"""Validated phone intervals on the locked voice master; no acoustic model or network.

Input onsets from native synthesis, externally aligned IPA, or manual annotation are
not interchangeable. Unknown phonemes fail unless an artist explicitly maps them.
"""
import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unicodedata

HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
from sketch_audio import inspect_wav

SHAPES = ("rest","closed","teeth","narrow","round","open","neutral")
METHODS = ("provider-timing","forced-alignment","manual")
MAX_BYTES=8*1024*1024

def need(condition, message):
    if not condition:
        raise ValueError(message)

def bounded(file):
    with Path(file).open("rb") as f:
        data=f.read(MAX_BYTES+1)
    need(len(data)<=MAX_BYTES,"timing file too large (8 MiB max)")
    return data

def readj(file):
    return json.loads(bounded(file).decode("utf-8-sig"))

def phone_shape(ipa):
    need(isinstance(ipa,str) and 0<len(ipa)<=24,"expected one IPA phone or 'sil'")
    x="".join(c for c in unicodedata.normalize("NFD",ipa.strip().lower())
              if not unicodedata.combining(c) and c not in "ˈˌːˑʰʱʲʷ.")
    if x in ("sil","sp","pau"):return "rest"
    if x in ("p","b","m","ɱ"):return "closed" if x!="ɱ" else "teeth"
    if x in ("f","v","ʋ","s","z","ʃ","ʒ","ɕ","ʂ","ʐ","θ","ð","tʃ","dʒ","ts","dz"):return "teeth"
    if x in ("u","ʊ","o","ɔ","ɒ","w","y","ø","œ","ʉ","oi","ou","au","əu","aʊ","oʊ"):return "round"
    if x in ("i","ɪ","e","ɛ","j","ei","ai","aɪ","eɪ","ɨ"):return "narrow"
    if x in ("a","ɑ","ɐ","ʌ","æ"):return "open"
    if x in ("ə","ɜ","ɚ","ɝ","d","t","ɖ","ʈ","n","ɳ","ŋ","ɲ","k","g","ɡ","q","c","ɟ","l","ɭ","ɫ","r","ɽ","ɾ","ɹ","h","ɦ","x","ɣ","ʔ","ʝ","ç","ɻ"):return "neutral"
    raise ValueError(f"unsupported phone {ipa!r}: provide IPA or an explicit artist shape")

class Track:
    def __init__(self,doc,info,cast,speech):
        need(isinstance(doc,dict) and type(doc.get("version")) is int and doc["version"]==1,"expected viseme sidecar version 1")
        need(doc.get("audio_sha256")==info["sha256"],"viseme audio lock mismatch; re-time this actual master")
        self.rate=info["sample_rate"]; self.total=info["frames"]
        need(type(doc.get("sample_rate")) is int and doc["sample_rate"]==self.rate,"viseme sample rate mismatch")
        self.method=doc.get("method")
        need(self.method in METHODS,"viseme method must be provider-timing, forced-alignment or manual")
        need(isinstance(doc.get("source"),str) and 0<len(doc["source"].strip())<=200,"describe the phone timing source (tool/version or reviewer)")
        need(type(doc.get("reviewed")) is bool,"reviewed must explicitly describe a person's audio/visual review (true or false)")
        self.reviewed=doc["reviewed"]; self.source=doc["source"]
        self.by={}; self.starts={}; self.count=0
        allowed={}
        for s in speech:
            span=(round(s["start"]*self.rate), min(self.total,round(s["end"]*self.rate)))
            ranges=allowed.setdefault(s['speaker'],[])
            if ranges and ranges[-1][1]==span[0]:
                ranges[-1]=(ranges[-1][0],span[1])
            else:ranges.append(span)
        bounds={who:[v[0] for v in values] for who,values in allowed.items()}
        phones=doc.get("phones"); need(isinstance(phones,list) and 0<len(phones)<=100000,"expected 1..100000 phone intervals")
        for i,e in enumerate(phones):
            need(isinstance(e,dict),f"phone {i}: invalid object")
            a,b,who=e.get('start_sample'),e.get('end_sample'),e.get('speaker')
            need(type(a) is int and type(b) is int and 0<=a<b<=self.total,f"phone {i}: invalid half-open sample interval")
            need(isinstance(who,str) and who in cast and who in allowed,f"phone {i}: unknown or unscheduled speaker")
            k=bisect.bisect_right(bounds[who],a)-1
            need(k>=0 and b<=allowed[who][k][1],f"phone {i}: crosses its speaker's authorized speech span")
            ipa=e.get('ipa'); need(isinstance(ipa,str) and 0<len(ipa)<=24,f"phone {i}: missing IPA label")
            shape=e["shape"] if "shape" in e else phone_shape(ipa)
            need(shape in SHAPES,f"phone {i}: unknown mouth shape")
            rows=self.by.setdefault(who,[])
            need(not rows or a>=rows[-1][1],f"phone {i}: unsorted or overlapping phones for {who}")
            rows.append((a,b,shape));self.count+=1
        self.starts={who:[v[0] for v in values] for who,values in self.by.items()}

    def at_frame(self,i,fps,speaker):
        """Discrete exposure: best overlap; reserve >=1/4 frame for bilabial contact."""
        need(type(i) is int and i>=0 and type(fps) is int and 1<=fps<=120,"invalid video frame or fps")
        if not speaker or speaker=="voiceover" or speaker not in self.by:return "rest"
        rows=self.by[speaker]; a=i*self.rate; b=min((i+1)*self.rate,self.total*fps)
        if a>=b:return "rest"
        j=max(0,bisect.bisect_right(self.starts[speaker],a//fps)-1)
        hits={}; covered=0
        while j<len(rows) and rows[j][0]*fps<b:
            lo,hi,shape=rows[j]; amt=max(0,min(b,hi*fps)-max(a,lo*fps));j+=1
            if amt: hits[shape]=hits.get(shape,0)+amt;covered+=amt
        if hits.get("closed",0)*4>=b-a:return "closed"
        hits["rest"]=hits.get("rest",0)+(b-a-covered)
        return max(hits,key=hits.get)

def load_track(path,info,cast,speech): return Track(readj(path),info,cast,speech)

def cue_data(path,info):
    doc=readj(path); need(isinstance(doc,dict) and doc.get("audio_sha256")==info["sha256"],"speaker cue audio hash differs")
    rr=doc.get("speech"); need(isinstance(rr,list) and bool(rr),"at least one scheduled speaker span required")
    prev=0.
    for r in rr:
        need(isinstance(r,dict) and isinstance(r.get("speaker"),str) and bool(r["speaker"]),"missing speaker")
        a,b=r.get("start"),r.get("end");need(all(type(v) in (int,float) and math.isfinite(v) for v in (a,b))
            and 0<=prev<=a<b<=info['duration']+1e-7,"invalid speaker cue bounds");prev=b
    return rr

def document(info,method,source,reviewed,phones):
    return {"version":1,"audio_sha256":info["sha256"],"sample_rate":info["sample_rate"],
            "method":method,"source":source,"reviewed":reviewed,"phones":phones}

def event_intervals(events,info,speech):
    """Engine ms onsets are rounded onto source samples; silent gaps are not voiced."""
    rate=info["sample_rate"]; last=info["frames"]
    marks=[(max(0,min(last,(int(e["ms"])*rate+500)//1000)),e["ipa"] or "sil")
           for e in events if e["type"]=="phoneme"]
    need(marks and all(u[0]<=v[0] for u,v in zip(marks,marks[1:])),"missing or unordered native timings")
    spans=[(round(s['start']*rate),min(last,round(s['end']*rate)),s['speaker']) for s in speech]
    phones=[]; j=0
    for (a,ipa),(b,_) in zip(marks,marks[1:]+[(last,"sil")]):
        if b<=a or ipa=="sil":continue
        while j<len(spans) and spans[j][1]<=a:j+=1
        k=j; pieces=[]
        while k<len(spans) and spans[k][0]<b:
            lo,hi,who=spans[k];v=max(lo,a);w=min(hi,b)
            if w>v:pieces.append(dict(start_sample=v,end_sample=w,speaker=who,ipa=ipa))
            k+=1
        need(len({p['speaker'] for p in pieces})<=1,"one native phone crosses two speaker labels; verify cue boundaries against the locked take")
        phones.extend(pieces)
    return phones

def _dump_new(out,doc):
    txt=json.dumps(doc,ensure_ascii=False,indent=2,allow_nan=False)+"\n"
    with Path(out).open('x',encoding='utf-8') as f:f.write(txt)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    common=argparse.ArgumentParser(add_help=False)
    common.add_argument('--audio',required=True,type=Path)
    common.add_argument('--cues',required=True,type=Path)
    sub=p.add_subparsers(dest='cmd',required=True)
    s=sub.add_parser('native',parents=[common],help='re-synthesize diagnostic master once; original hash must match exactly')
    s.add_argument('--script',required=True,type=Path);s.add_argument('--voice',default='hi');s.add_argument('--out',required=True,type=Path)
    s=sub.add_parser('import-tsv',parents=[common],help='ingest existing timed IPA rows; does not run an acoustic aligner')
    s.add_argument('--tsv',required=True,type=Path);s.add_argument('--source-audio-sha256',required=True)
    s.add_argument('--method',required=True,choices=METHODS);s.add_argument('--source',required=True)
    s.add_argument('--reviewed',action='store_true',help='only after real review');s.add_argument('--out',required=True,type=Path)
    s=sub.add_parser('inspect',parents=[common]);s.add_argument('--track',required=True,type=Path);s.add_argument('--fps',type=int,default=24)
    args=p.parse_args(argv)
    try:
        info=inspect_wav(args.audio);speech=cue_data(args.cues,info);cast={s['speaker'] for s in speech}
        if args.cmd!="inspect":
            need(not args.out.exists() and not args.out.is_symlink(),"existing output will not be overwritten")
        if args.cmd=="native":
            from sketch_espeak import generate_native
            with tempfile.TemporaryDirectory(prefix='stock-hindi-timing-') as tmp:
                tmp=Path(tmp)/'native.wav'
                ev=generate_native(bounded(args.script).decode('utf-8-sig').strip(),tmp,args.voice,include_phonemes=True)
                need(inspect_wav(tmp)['sha256']==info['sha256'],"diagnostic re-synthesis differs from locked WAV; use original measured timings instead")
            doc=document(info,"provider-timing","eSpeak NG native IPA events (ms); not acoustic alignment",False,event_intervals(ev,info,speech))
        elif args.cmd=="import-tsv":
            need(args.source_audio_sha256==info['sha256'],"aligner's source WAV hash differs from master")
            rows=csv.DictReader(bounded(args.tsv).decode('utf-8-sig').splitlines(),delimiter='\t')
            need(rows.fieldnames in (['speaker','start_sample','end_sample','ipa'],['speaker','start_sample','end_sample','ipa','shape']),"TSV columns: speaker, start_sample, end_sample, ipa[, shape]")
            phones=[]
            for row in rows:
                need(None not in row and None not in row.values(),"malformed TSV row")
                item=dict(speaker=row['speaker'],start_sample=int(row['start_sample']),end_sample=int(row['end_sample']),ipa=row['ipa'])
                if row.get('shape'):item['shape']=row['shape']
                phones.append(item)
            doc=document(info,args.method,args.source,args.reviewed,phones)
        else:doc=readj(args.track)
        track=Track(doc,info,cast,speech)
        if args.cmd!="inspect": _dump_new(args.out,doc)
        result=dict(phones=track.count,method=track.method,reviewed=track.reviewed,source=track.source,audio_sha256=info['sha256'])
        if args.cmd=="inspect":
            fps=args.fps; need(1<=fps<=120,"fps out of range")
            counts={s:0 for s in SHAPES}; j=0
            for i in range((info['frames']*fps+track.rate-1)//track.rate):
                t=i/fps
                while j<len(speech) and t>=speech[j]['end']:j+=1
                who=speech[j]['speaker'] if j<len(speech) and t>=speech[j]['start'] else ''
                counts[track.at_frame(i,fps,who)]+=1
            result['onscreen_frames_by_shape']=counts
        print(json.dumps(result,ensure_ascii=False));return 0
    except (OSError,ValueError,KeyError,TypeError,UnicodeError) as exc:
        print(f"visemes: {exc}",file=sys.stderr);return 2

if __name__=="__main__":sys.exit(main())
