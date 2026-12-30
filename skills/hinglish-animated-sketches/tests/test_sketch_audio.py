"""No network or optional speech services. Python -m unittest discover -s tests."""
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

SCRIPTS=Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(SCRIPTS))
import sketch_audio as au


def wav(path, widths=2, tracks=1, seq=None, hz=8000):
    seq = seq if seq is not None else [3000]*8000
    data = bytearray()
    for sample in seq:
        channels=sample if isinstance(sample, tuple) else (sample,)*tracks
        for v in channels:
            data.extend((v+128).to_bytes(1,"little") if widths==1 else v.to_bytes(widths,"little",signed=True))
    with wave.open(str(path),"wb") as f:
        f.setparams((tracks,widths,hz,0,"NONE","PCM")); f.writeframes(data)


class AudioCase(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="voice path (safe) ")
        self.d=Path(self.temp.name)
        self.s=self.d/"script.txt";self.s.write_text("यह मेरी कहानी है।",encoding="utf-8")
        self.w=self.d/"voice.wav";wav(self.w)
        self.cues={"schema_version":1,"timing_source":"manual-listen","shots":[{"id":"s1","start":0,"end":1}],
                   "speech":[{"speaker":"narrator","start":.1,"end":.7,"text":"यह मेरी कहानी है।"}]}

    def tearDown(self):
        self.temp.cleanup()

    def cli(self,*args):
        return subprocess.run([sys.executable,"-I",str(SCRIPTS/"sketch_audio.py"),*(str(x) for x in args)],
                              cwd=self.d,capture_output=True,text=True,check=False)

    def bind(self,doc):
        (self.d/"raw.json").write_text(json.dumps(doc),encoding="utf-8")
        return self.cli("lock","--audio",self.w,"--script",self.s,"--cues","raw.json","--out","result.json","--confirm-reviewed")

    def test_inspect_hash_and_rms_all_widths(self):
        for n in (1,2,3,4):
            v=1<<(8*n-2)
            wav(self.w,n,2,[(v,-v)]*1600)
            info=au.inspect_wav(self.w)
            self.assertEqual((info["duration"],info["channels"],info["sample_width"],info["frames"]),(.2,2,n,1600))
            self.assertEqual(info["sha256"],hashlib.sha256(self.w.read_bytes()).hexdigest())
            self.assertAlmostEqual(info["rms"],.5)
            self.assertAlmostEqual(info["peak"],.5)

    def test_envelope_stereo_no_phase_cancellation_and_fractional_last_frame(self):
        wav(self.w,2,2,[(16384,-16384)]*320+[(0,0)]*321)
        self.assertEqual(au.rms_envelope(self.w,25),[.5,0,0])
        with self.assertRaises(au.AudioError): au.rms_envelope(self.w,True)

    def test_fail_on_empty_float_and_truncated_waveform(self):
        for raw in (b"",b"garbage"):
            self.w.write_bytes(raw);self.assertEqual(self.cli("inspect",self.w).returncode,2)
        wav(self.w);data=self.w.read_bytes()
        self.w.write_bytes(data[:-1])
        with self.assertRaises(au.AudioError): au.inspect_wav(self.w)
        self.w.write_bytes(data[:20]+bytes([3,0])+data[22:]) # WAVE_FORMAT_IEEE_FLOAT, not PCM
        with self.assertRaises(au.AudioError): au.inspect_wav(self.w)

    def test_byo_byte_identical_no_overwrite(self):
        args=("narrate","--script",self.s,"--input-wav",self.w,"--out","out.wav")
        cp=self.cli(*args);self.assertEqual(cp.returncode,0,cp.stderr)
        self.assertEqual((self.d/"out.wav").read_bytes(),self.w.read_bytes())
        self.assertEqual(json.loads(cp.stdout)["adapter_invocations"],0)
        self.assertEqual(self.cli(*args).returncode,2)

    def test_byo_silent_rejected(self):
        wav(self.w,seq=[0]*8000)
        self.assertTrue(au.inspect_wav(self.w)["digital_silence"])
        self.assertEqual(self.cli("narrate","--script",self.s,"--input-wav",self.w,"--out","out.wav").returncode,2)
        self.assertFalse((self.d/"out.wav").exists())

    def test_lock_binds_actual_bytes_without_inventing_speech(self):
        self.cues["speech"]=[]
        cp=self.bind(self.cues);self.assertEqual(cp.returncode,0,cp.stderr)
        result=json.loads((self.d/"result.json").read_text())
        self.assertEqual(result["speech"],[])
        self.assertEqual(result["audio_sha256"],au.file_hash(self.w))
        self.assertEqual(result["script_sha256"],au.file_hash(self.s))

    def test_lock_rejects_estimates_stale_holes_and_overlaps(self):
        from copy import deepcopy
        mutations=[
            lambda d:d.update(timing_source="estimate"),lambda d:d.update(audio_sha256="old"),
            lambda d:d.update(script_sha256="old"),lambda d:d["shots"][0].update(start=.15),
            lambda d:d["shots"][0].update(end=.95),lambda d:d["shots"][0].update(start=False),
            lambda d:d["speech"].append(dict(d["speech"][0])),lambda d:d["speech"][0].update(start=float("nan")),
            lambda d:d.update(schema_version=True)]
        for change in mutations:
            d=deepcopy(self.cues);change(d)
            with self.subTest(d=d):
                self.assertEqual(self.bind(d).returncode,2)
                self.assertFalse((self.d/"result.json").exists())

    def test_sarvam_requires_optin_entire_text_and_no_redirect(self):
        with patch.object(au.http.client,"HTTPSConnection",side_effect=AssertionError("unexpected network")):
            with self.assertRaisesRegex(au.AudioError,"paid"): au._sarvam("hello","shubh",self.w,False)
            with self.assertRaisesRegex(au.AudioError,"2,500"): au._sarvam("x"*2501,"shubh",self.w,True)
            with patch.dict(os.environ,{},clear=True):
                with self.assertRaisesRegex(au.AudioError,"SARVAM_API_KEY"): au._sarvam("hello","shubh",self.w,True)
        with patch.dict(os.environ,{"SARVAM_API_KEY":"DUMMY_NOT_A_KEY"}),patch.object(au.http.client,"HTTPSConnection") as hc:
            conn=hc.return_value;resp=conn.getresponse.return_value;resp.status=302
            with self.assertRaisesRegex(au.AudioError,"302"): au._sarvam("hello","shubh",self.w,True)
            hc.assert_called_once_with("api.sarvam.ai",timeout=60);conn.request.assert_called_once()
            resp.read.assert_not_called()

    def test_sarvam_one_request_one_waveform_and_no_segment_stitching(self):
        with patch.dict(os.environ,{"SARVAM_API_KEY":"DUMMY_NOT_A_KEY"}),patch.object(au.http.client,"HTTPSConnection") as hc:
            conn=hc.return_value;resp=conn.getresponse.return_value;resp.status=200
            enc=base64.b64encode(self.w.read_bytes()).decode()
            resp.read.return_value=json.dumps({"audios":[enc]}).encode()
            out=self.d/"paid-mock.wav";t=self.s.read_text(encoding="utf-8")
            au._sarvam(t,"shubh",out,True)
            self.assertEqual(out.read_bytes(),self.w.read_bytes())
            self.assertEqual(json.loads(conn.request.call_args.kwargs["body"])["text"],t)
            resp.read.return_value=json.dumps({"audios":[enc,enc]}).encode()
            with self.assertRaisesRegex(au.AudioError,"concatenate"): au._sarvam(t,"shubh",self.d/"bad.wav",True)
            self.assertFalse((self.d/"bad.wav").exists())

    def test_sarvam_no_secret_or_body_in_error(self):
        with patch.dict(os.environ,{"SARVAM_API_KEY":"private-dummy-key"}),patch.object(au.http.client,"HTTPSConnection") as hc:
            conn=hc.return_value;resp=conn.getresponse.return_value;resp.status=401
            with self.assertRaises(au.AudioError) as got: au._sarvam("private words","shubh",self.w,True)
            self.assertNotIn("private",str(got.exception));resp.read.assert_not_called()

    def test_flite_rejects_non_hindi_voice_and_voice_injection(self):
        for voice in ("slt","slt;anything","../../not_a_voice"):
            cp=self.cli("narrate","--engine","flite","--voice",voice,"--script",self.s,"--out","out.wav")
            self.assertEqual(cp.returncode,2);self.assertFalse((self.d/"out.wav").exists())

    def test_optional_flite_entire_script_offline(self):
        if not shutil.which("ffmpeg"): self.skipTest("no FFmpeg")
        ok=subprocess.run(["ffmpeg","-hide_banner","-filters"],capture_output=True,text=True)
        if " flite " not in ok.stdout: self.skipTest("FFmpeg has no libflite")
        self.s.write_text("The bag was light, until my arm disagreed.",encoding="utf-8")
        cp=self.cli("narrate","--engine","flite","--script",self.s,"--out","out.wav")
        self.assertEqual(cp.returncode,0,cp.stderr);info=json.loads(cp.stdout)
        self.assertEqual(info["app_splices"],0);self.assertGreater(info["waveform"]["duration"],1)
