"""Optional eSpeak NG whole-scene speech and native timing events (not forced alignment).

Uses only the public C ABI and the explicitly installed wheel's library location.
No downloads, voice imitation, external audio, SSML or per-line synthesis.
"""
import array
import ctypes as C
import os
from pathlib import Path
import sys
import wave


class EventID(C.Union):
    _fields_ = [("number", C.c_int), ("name", C.c_char_p), ("string", C.c_char*8)]


class Event(C.Structure):
    _fields_ = [("kind",C.c_int), ("uid",C.c_uint), ("position",C.c_int),
                ("length",C.c_int), ("ms",C.c_int), ("sample",C.c_int),
                ("user",C.c_void_p), ("id",EventID)]


def generate_native(text, output, voice="hi", include_phonemes=False):
    try:
        from espeakng_loader import get_library_path, get_data_path
    except ImportError as exc:
        raise ValueError("Optional native eSpeak adapter needs espeakng-loader==0.2.4 in this Python environment. Or import your own WAV.") from exc
    if len(text.encode("utf-8")) > 16000:
        raise ValueError("Diagnostic eSpeak adapter is limited to 16,000 UTF-8 bytes per take. No splitting.")
    lib = C.CDLL(get_library_path())
    callback_t = C.CFUNCTYPE(C.c_int,C.POINTER(C.c_short),C.c_int,C.POINTER(Event))
    def signature(name, result, *args):
        fn = getattr(lib,name)
        fn.restype, fn.argtypes = result,args
        return fn
    init = signature("espeak_Initialize", C.c_int,C.c_int,C.c_int,C.c_char_p,C.c_int)
    set_voice = signature("espeak_SetVoiceByName",C.c_int,C.c_char_p)
    set_callback = signature("espeak_SetSynthCallback",None,callback_t)
    synth = signature("espeak_Synth",C.c_int,C.c_char_p,C.c_size_t,C.c_uint,C.c_int,
                      C.c_uint,C.c_uint,C.POINTER(C.c_uint),C.c_void_p)
    close = signature("espeak_Terminate",C.c_int)
    # mode 2=synchronous retrieval; never opens an output device; 0x8000=no process exit on missing data.
    rate = init(2,60,os.fsencode(Path(get_data_path()).parent),0x8000 | (3 if include_phonemes else 0))
    if not 8000 <= rate <= 192000:
        raise ValueError("eSpeak NG failed to initialize its language data.")
    errors = []
    markers = []
    names = {1:"word",2:"sentence",5:"clause-end"}
    try:
        if set_voice(voice.encode("ascii")):
            raise ValueError("Stock voice not found in this eSpeak NG build.")
        with wave.open(str(output),"wb") as w:
            w.setparams((1,2,rate,0,"NONE","not compressed"))
            @callback_t
            def receive(pcm, count, ev):
                try:
                    if pcm and count:
                        buf = C.string_at(pcm,count*2)
                        if sys.byteorder != "little":
                            ar = array.array("h"); ar.frombytes(buf); ar.byteswap(); buf=ar.tobytes()
                        w.writeframesraw(buf)
                    i = 0
                    while ev and ev[i].kind:
                        e = ev[i]; i += 1
                        if e.kind == 7 and include_phonemes:
                            # Native IPA onsets on the actual synthesized timeline; no audio re-timing.
                            markers.append({"type":"phoneme", "ms":e.ms,
                                            "ipa":bytes(e.id.string).decode("utf-8"),
                                            "char_1based":e.position})
                        elif e.kind in names:
                            markers.append({"type":names[e.kind],"ms":e.ms,
                                            "char_1based":e.position,"length":e.length})
                    return 0
                except Exception as exc:  # never leak Python exceptions through a native callback
                    errors.append(exc)
                    return 1
            set_callback(receive)
            b = text.encode("utf-8")
            # flags: text is UTF-8, retain normal sentence-final pause; SSML is deliberately disabled.
            status = synth(b,len(b)+1,0,1,0,0x1001,None,None)
            if status or errors:
                raise ValueError("eSpeak NG failed to complete one uninterrupted output stream.")
    finally:
        close()
    return markers
