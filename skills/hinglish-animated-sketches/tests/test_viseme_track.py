"""Key-free phone time validation, closure priority, speaker routing, CLI and provenance."""
import copy, hashlib, json, os, sys, tempfile, unittest, wave
from pathlib import Path
from subprocess import run
S=Path(__file__).resolve().parents[1]/"scripts";sys.path.insert(0,str(S))
from viseme_track import Track, document, event_intervals, phone_shape, load_track

class Visemes(unittest.TestCase):
    def setUp(self):
        self.info={"frames":8000,"sample_rate":8000,"sha256":"a"*64}
        self.sp=[dict(start=0,end=.5,speaker="A"),dict(start=.5,end=.8,speaker="B")]
        self.ps=[dict(start_sample=64,end_sample=160,ipa="m",speaker="A"),dict(start_sample=160,end_sample=320,ipa="oː",speaker="A"),
                 dict(start_sample=4000,end_sample=4640,ipa="ˈiː",speaker="B")]
        self.d=document(self.info,"manual","artist supplied sample labels, test fixture",False,self.ps)
    def check(self,d=None):return Track(d or self.d,self.info,{"A","B","voiceover"},self.sp)
    def test_frame_boundaries_listener_and_gap(self):
        t=self.check();self.assertEqual(t.at_frame(0,25,"A"),"closed")
        self.assertEqual(t.at_frame(0,25,"B"),"rest");self.assertEqual(t.at_frame(1,25,"A"),"rest")
        self.assertEqual(t.at_frame(13,25,"B"),"narrow");self.assertEqual(t.at_frame(14,25,"B"),"narrow")
        self.assertEqual(t.at_frame(15,25,"B"),"rest");self.assertEqual(t.at_frame(25,25,"A"),"rest")
        self.assertEqual(t.at_frame(13,25,"voiceover"),"rest")
    def test_shape_mapping(self):
        for phone,shape in [('m','closed'),('bʱ','closed'),('pʰ','closed'),('ˈʊ̃','round'),('ɪ','narrow'),('s','teeth'),('aː','open'),('ɽ','neutral'),('sil','rest')]:
            self.assertEqual(phone_shape(phone),shape)
        with self.assertRaisesRegex(ValueError,"unsupported phone"):phone_shape("MISSING_PHONE")
        self.d["phones"][0].update(ipa="studio-custom-phone",shape="closed")
        self.assertEqual(self.check().at_frame(0,25,"A"),"closed")
    def test_lock_and_provenance(self):
        for key,value in [('audio_sha256','b'*64),('sample_rate',8000.0),('method','ASR'),('reviewed',1),('source','')]:
            d=copy.deepcopy(self.d);d[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):self.check(d)
    def test_fail_bad_samples_or_gaps_or_unsorted_or_substituted_speaker(self):
        for ix,tweak in [(0,dict(start_sample=True)),(0,dict(end_sample=64)),(1,dict(start_sample=140)),(0,dict(start_sample=-1)),(0,dict(end_sample=4001)),(2,dict(speaker='A')),(0,dict(speaker='C')),(0,dict(shape='scream'))]:
            d=copy.deepcopy(self.d);d['phones'][ix].update(tweak)
            with self.subTest(tweak=tweak),self.assertRaises(ValueError):self.check(d)
    def test_event_onset_duration_clipped_and_does_not_invent_words(self):
        ev=[dict(type="phoneme",ms=480,ipa="m"),dict(type="phoneme",ms=530,ipa=""),dict(type="phoneme",ms=580,ipa="p"),
            dict(type="phoneme",ms=580,ipa="o"),dict(type="phoneme",ms=610,ipa="")]
        with self.assertRaisesRegex(ValueError,"two speaker labels"):event_intervals(ev,self.info,self.sp)
        ev[1]["ms"]=500
        got=event_intervals(ev,self.info,self.sp)
        self.assertEqual([(e['start_sample'],e['end_sample'],e['ipa'],e['speaker']) for e in got],
        [(3840,4000,'m','A'),(4640,4880,'o','B')])
    def test_cli_import_external_labels_and_refuse_stale_hash(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);wav=root/'n.wav'
            with wave.open(str(wav),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','none'));w.writeframes(b'\x00\x01'*8000)
            sha=hashlib.sha256(wav.read_bytes()).hexdigest()
            cues=root/'c.json';cues.write_text(json.dumps(dict(audio_sha256=sha,speech=self.sp)))
            tsv=root/'phones.tsv';tsv.write_text('speaker\tstart_sample\tend_sample\tipa\nA\t0\t320\tm\n',encoding='utf-8')
            out=root/'v.json'
            base=[sys.executable,'-I',str(S/'viseme_track.py'),'import-tsv','--audio',str(wav),'--cues',str(cues),
                  '--source','labelled test fixture','--method','manual','--tsv',str(tsv),'--out',str(out),'--source-audio-sha256']
            a=run(base+['b'*64],capture_output=True);self.assertEqual(a.returncode,2);self.assertFalse(out.exists())
            a=run(base+[sha],capture_output=True);self.assertEqual(a.returncode,0,a.stderr)
            track=load_track(out,dict(self.info,sha256=sha),{'A','B'},self.sp)
            self.assertFalse(track.reviewed);self.assertEqual(track.at_frame(0,25,'A'),'closed')
            self.assertEqual(run(base+[sha],capture_output=True).returncode,2)
    def test_unknown_vs_overriding_opaque_provider_phones(self):
        self.d["phones"][0]['ipa']="AH0"
        with self.assertRaisesRegex(ValueError,"unsupported"):self.check()
        self.d['phones'][0]['shape']='open';self.assertEqual(self.check().count,3)

if __name__=="__main__":unittest.main()
