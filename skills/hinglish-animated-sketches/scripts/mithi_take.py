"""Offline Mithi v1 Edge stock Hindi voice, with native model-duration events.

Requires optional packages and the explicitly prepared, pinned local model in
references/mithi-whole-take.md. No remote inference, sentence splitting, time
stretching or waveform concatenation. CLI tests the full performance as one
model input. G2P uses eSpeak only for phoneme labels, never for waveform audio.
"""
import argparse, ctypes as C, hashlib, json, os, re, sys, tempfile, types, wave, zipfile
from collections import deque
from pathlib import Path

FRONT_SHA = "31372ac7e714a9acc65cc2401cef6da96f0e8f8e78371bb41637c65e4479ef1b"
MODEL_REV = "7daa03162a35644293950c8db367d9690e9552ee"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clean_g2p_parts(parts):
    """Remove eSpeak language-switch annotations, retaining IPA and punctuation."""
    return re.sub(r"\([^)]*\)", "", " ".join(parts))


def prepare_text(model, text, cache):
    """One official piece() call, never the automatic multi-sentence web.process()."""
    from espeakng_loader import get_data_path, get_library_path
    pack = model / "front.zip"
    if digest(pack) != FRONT_SHA:
        raise ValueError("Mithi frontend archive version mismatch")
    with zipfile.ZipFile(pack) as archive:
        for info in archive.infolist():
            name=Path(info.filename)
            if name.is_absolute() or '..' in name.parts or name.parts[0] != "mithi_tts":
                raise ValueError("unexpected model frontend entry")
        archive.extractall(cache)
    sys.path.insert(0, str(cache))
    abi=C.CDLL(get_library_path())
    abi.espeak_Initialize.argtypes=[C.c_int,C.c_int,C.c_char_p,C.c_int]
    abi.espeak_SetVoiceByName.argtypes=[C.c_char_p]
    abi.espeak_TextToPhonemes.argtypes=[C.POINTER(C.c_void_p), C.c_int,C.c_int]
    abi.espeak_TextToPhonemes.restype=C.c_char_p
    if abi.espeak_Initialize(2,60,os.fsencode(Path(get_data_path()).parent),0x8000)<8000:
        raise ValueError("eSpeak G2P data unavailable")
    def g2p(token,lang):
        if abi.espeak_SetVoiceByName(lang.encode("ascii")):
            raise ValueError("unknown G2P language")
        raw=C.create_string_buffer(token.encode("utf8"))
        p=C.c_void_p(C.addressof(raw));out=[]
        while p.value:
            old=p.value
            phonemes=abi.espeak_TextToPhonemes(C.byref(p),1,0x82 | ord("^") << 8)
            if phonemes:out.append(phonemes.decode().strip())
            if p.value == old:raise ValueError("G2P made no progress")
        return clean_g2p_parts(out)
    bridge=types.ModuleType("mithi_js");bridge.phonemize=g2p
    sys.modules["mithi_js"]=bridge
    from mithi_tts import web, frontend
    try:
        from mithi_tts.misaki import espeak
        frontend._g2p["hi"] = espeak.EspeakG2P(language="hi")
        # Distinct English G2P, using the upstream local fallback rather than
        # a dictionary download. Phonetic spelling remains useful for names.
        en = espeak.EspeakFallback(british=False)
        frontend._g2p["en"] = lambda token: en(types.SimpleNamespace(text=token))
        web.init(str(model)); p=web.piece(text,"hi")
    finally:
        abi.espeak_Terminate()
    if p["n_groups"] != len(p["words"]):
        raise ValueError("word/phone grouping failed; refusing untimed speech")
    if len(p["bert_ids"])>512 or len(p["ids"])>1500:
        raise ValueError("single-context limit exceeded; shorten text or use an authorized long take")
    return p,{v:k for k,v in frontend.VOCAB.items()}


def synthesise(model, text, voice, seed, threads=2):
    import numpy as np
    import onnxruntime as ort
    with tempfile.TemporaryDirectory() as cache:
        p,lex=prepare_text(model,text,cache)
    print(f"one frontend call: {len(p['ids'])} phone tokens, {len(p['bert_ids'])} meaning tokens",flush=True)
    meta=json.loads((model/"mithi.json").read_text()); settings=meta["inference"]
    opt=ort.SessionOptions();opt.intra_op_num_threads=threads;opt.inter_op_num_threads=1
    opt.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    ort.disable_telemetry_events()
    sess={n:ort.InferenceSession(str(model/(n+".onnx")),opt,providers=["CPUExecutionProvider"])
          for n in ("bert","reader","writer_mem","writer_kv","decoder")}
    run=lambda name,**kw:sess[name].run(None,kw)
    I=lambda x:np.asarray(x,dtype=np.int64)
    F=lambda x:np.asarray(x,dtype=np.float32)
    ids=p["ids"]; N=len(ids); words=p["words"]; tw=I(p["tok_word"]); owner=I(p["owner"])
    hs=run("bert",pieces=I([p["bert_ids"]]))[0][0]
    wordvec=np.stack([hs[owner==j].mean(axis=0) if (owner==j).any() else np.zeros(768,dtype='f') for j in range(len(words))])
    H=run("reader",enc_ids=I([ids]),word_vec=F(wordvec[tw.clip(0)][None]),has_word=(tw[None]>=0),spk=I([meta["voices"].index(voice)]),lang=I([0]))[0]
    dk={}
    blob=(model/"depth.bin").read_bytes()
    for t in json.loads((model/"depth.json").read_text())["tensors"]:
        a=np.frombuffer(blob,dtype=t["dtype"],count=int(np.prod(t["shape"])),offset=t["offset"]).reshape(t["shape"])
        dk.setdefault(t["name"],{})[t["part"]]=a
    weights={k:(d["q"].astype('f')*d["s"][:,None] if 'q' in d else d["f"]) for k,d in dk.items()}
    M=meta; K=len(meta["names"]); gen=np.random.default_rng(seed)
    mk,mv=run("writer_mem",H=H); shape=list(mk.shape);shape[-2]=0;pk=pv=np.zeros(shape,'f')
    queue=deque(enumerate(ids));dec=[];orig=[];rows=[]; prevP=M["REF_P"]; prevE=M["REF_E"]
    while queue:
        i,t=queue.popleft(); orig.append(i);dec.append(t)
        h,pk,pv=run("writer_kv",hrow=H[:,i:i+1,:],dec_id=I([[t]]),prev=I([rows[-1] if rows else [0]*K]),first=F([not rows]),past_k=pk,past_v=pv,mem_k=mk,mem_v=mv)
        acc=h.reshape(-1).copy();row=[]
        for k in range(K):
            if 2<=k<=8 and not row[1]:
                a=M["PITCH_NONE"] if k>=4 else 0
            else:
                z=weights[f"w1_{k}"]@acc +weights[f"b1_{k}"]
                # tanh approximation to Gaussian error linear unit in the reference head.
                z=.5*z*(1+np.tanh(np.sqrt(2/np.pi)*(z+.044715*z**3)))
                logits=weights[f"w2_{k}"]@z.astype("f")+weights[f"b2_{k}"]
                temp=settings["voicing_temp"] if k in [1,2,3] else settings["writer_temp"]
                if temp:
                    probs=np.exp((logits.astype('d')-logits.max())/temp);c=int(gen.choice(len(probs),p=probs/probs.sum()))
                else:c=int(np.argmax(logits))
                if 4<=k<=8:a=min(max(0,(prevP if k==4 else row[-1])+c-M["D_P"]),M["N_ST"]-1)
                elif 9<=k<=11:a=min(max(0,(prevE if k==9 else row[-1])+c-M["D_E"]),M["N_E"]-1)
                else:a=c
            if k==12 and not (t in M["pause_ids"] and t!=M["breath_id"] and queue):a=0
            row.append(a);acc+=weights[f"emb_{k}"][a]
        rows.append(row)
        if row[1]:prevP=row[8]
        prevE=row[11]
        if row[12]:queue.appendleft((i,M["breath_id"]))
    dur=np.array([r[0] for r in rows]);dur[[0,-1]]=np.minimum(dur[[0,-1]],settings["edge_max"])
    T=int(dur.sum()); Nd=len(dec)
    f0=np.zeros(2*T,'f');en=np.zeros_like(f0);aln=np.zeros((1,Nd,T),'f');pos=0
    for j,(d,r) in enumerate(zip(dur,rows)):
        if not d:continue
        a=2*pos;b=2*(pos+d);aln[0,j,pos:pos+d]=1;pos+=d
        def ip(vals,n):return np.interp((np.arange(n)+.5)*len(vals)/n-.5,np.arange(len(vals)),vals)
        en[a:b]=ip(M["E_LO"]+M["E_STEP"]*F(r[9:12]),b-a)
        left=a+min(r[2],b-a); right=b-min(r[3],b-a)
        if M["PITCH_NONE"] not in r[4:9] and right>left:
            f0[left:right]=100*2**((ip(M["ST_LO"]+M["ST_STEP"]*F(r[4:9]),right-left)+settings["pitch_shift"])/12)
    style=json.loads((model/"voices.json").read_text())[voice][:128]
    print(f"one writer context, one decoder: {Nd} symbols, {T} duration frames",flush=True)
    audio=run("decoder",ids=I([dec]),aln=aln,f0=f0[None],en=en[None],style=F([style]))[0].ravel()
    if not len(audio) or not np.isfinite(audio).all():raise ValueError("decoder produced invalid audio")
    if len(audio)%T:raise ValueError("decoder returned non-integral samples per duration unit")
    stride=len(audio)//T
    events=[];pos=0
    for i,t,d in zip(orig,dec,dur):
        d=int(d)*stride
        if d:events.append({"start_sample":pos,"end_sample":pos+d,"ipa":lex.get(t,'sil'),"word_index":int(tw[i])})
        pos+=d
    return audio,events,words,meta["sample_rate"],T, len(ids),len(p["bert_ids"])


def main():
    import numpy as np
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--model",type=Path,required=True);ap.add_argument("--script",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True);ap.add_argument("--voice",default="satvik");ap.add_argument("--seed",type=int,default=0);ap.add_argument("--threads",type=int,default=2)
    a=ap.parse_args();text=a.script.read_text(encoding="utf8").strip()
    from mithi_prepare import snapshot
    snapshot(a.model, verify=True)
    if not (1<=a.threads<=8):ap.error("threads must be 1..8")
    if a.output.exists() or a.output.with_suffix(".timing.json").exists():ap.error("output already exists")
    audio,events,words,rate,T,phones,semantic=synthesise(a.model,text,a.voice,a.seed,a.threads)
    # Stock decoder may exceed unity by a handful of transients. Preserve them
    # with a single constant recording gain before PCM quantization (never a limiter).
    # Some exported ONNX decoders emit a very large first-iSTFT-frame click.
    # Only correct it if the model explicitly labels the entire first 10 ms
    # silence and the overrange peak is anomalous versus the rest of the file.
    raw_peak=float(np.max(np.abs(audio)));fade=round(rate*.005);cut=2*fade
    startup_fixed=bool(events and events[0]["ipa"]=="sil" and events[0]["end_sample"]>=cut
                       and len(audio)>cut and np.max(np.abs(audio[:fade]))>2
                       and np.max(np.abs(audio[:fade]))>10*max(.001,np.max(np.abs(audio[cut:]))))
    if startup_fixed:
        audio=audio.copy();audio[:fade]=0;audio[fade:cut]*=np.linspace(0,1,fade)
    float_peak=float(np.max(np.abs(audio)))
    if float_peak<1e-8:raise ValueError("silent synthesis")
    pcm_gain=min(1.0,10**(-3/20)/float_peak)
    pcm=np.rint(audio*pcm_gain*32767).astype("<i2")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(a.output),"wb") as w:w.setparams((1,2,rate,len(pcm),"NONE","not compressed"));w.writeframes(pcm.tobytes())
    evidence={"model":"Oomni/mithi-v1-edge","revision":MODEL_REV,"voice":a.voice,"seed":a.seed,"script_sha256":digest(a.script),"wav_sha256":digest(a.output),
       "sample_rate":rate,"samples":len(pcm),"frontend_input_calls":1,"reader_calls":1,"writer_contexts":1,"decoder_calls":1,"waveform_splices":0,"time_stretch":False,
       "source_phoneme_tokens":phones,"semantic_tokens":semantic,"duration_frames":T,"duration_source":"model durations sent to acoustic decoder; not independent forced alignment",
       "normalized_words":words,"phones":events,"reviewed_by_listener":False,"startup_silence_repaired_samples":cut if startup_fixed else 0,"untrimmed_decoder_float_peak":raw_peak,"decoder_float_peak":float_peak,"whole_take_pcm_gain":pcm_gain,"pcm_ceiling_dbfs":-3,"pcm_clipped_samples":int(np.count_nonzero(np.abs(pcm.astype("int32"))>=32767))}
    a.output.with_suffix(".timing.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n")
    print(a.output,len(pcm)/rate,flush=True)
if __name__=="__main__":main()
