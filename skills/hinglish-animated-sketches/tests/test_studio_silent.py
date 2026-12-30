import hashlib,json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(HERE/'scripts'))
import sketch

class SilentTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.root=Path(self.t.name);source=self.root/'source.txt';source.write_text('An empty fist opens. The marble is in the other hand.')
        self.scene=self.root/'scene';sketch.scaffold(self.scene,source,None,.7)
        p=json.loads((self.scene/'project.json').read_text());p.update(width=320,height=180,fps=12)
        p['shots']=p['shots'][:1];p['shots'][0]['keys']=[]
        self.p=p;self.c={'schema_version':1,'timing_source':'silent-authored','script_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'speech':[],'shots':[dict(id=p['shots'][0]['id'],start=0,end=.7)]}
        self.save()
    def save(self): 
        for k,v in [('project',self.p),('cues',self.c)]: (self.scene/(k+'.json')).write_text(json.dumps(v))
    def strict(self):return sketch.load_project(self.scene,strict=True)
    def test_stale_source_and_timing_mode(self):
        ok=self.strict();self.assertTrue(ok[3]['intentional_silent'])
        self.c['timing_source']='manual-listen';self.save()
        with self.assertRaisesRegex(ValueError,'silent-authored'):self.strict()
        self.c['timing_source']='silent-authored';self.c['script_sha256']='0'*64;self.save()
        with self.assertRaisesRegex(ValueError,'script lock'):self.strict()
    def test_never_sneak_fake_wav_or_dialogue_into_silent(self):
        self.p['audio']='empty.wav';self.save()
        with self.assertRaisesRegex(ValueError,'must not declare audio'):self.strict()
        del self.p['audio'];self.c['audio_sha256']='0'*64;self.save()
        with self.assertRaisesRegex(ValueError,'source audio hash'):self.strict()
        del self.c['audio_sha256'];self.c['speech']=[dict(speaker='lead',text='what',start=0,end=.3)];self.save()
        with self.assertRaisesRegex(ValueError,'cannot contain speech'):self.strict()
    def test_cast_lock_enforced_across_project_read(self):
        digest=hashlib.sha256(json.dumps(self.p["cast"],ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
        self.p["series_lock"]={"id":"two-friends","cast_sha256":digest};self.save();self.strict()
        self.p["cast"]["lead"]["shirt"]="#929292";self.save()
        with self.assertRaisesRegex(ValueError,"series cast lock mismatch"):self.strict()
    def test_foreground_requires_alpha(self):
        Image.new('RGB',(320,180)).save(self.scene/'fg.png');self.p['sets']['counter']['foreground']='fg.png';self.save()
        with self.assertRaisesRegex(ValueError,'alpha'):self.strict()
        Image.new('RGBA',(320,180),(12,23,34,122)).save(self.scene/'fg.png');self.strict()
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'needs FFmpeg')
    def test_real_video_only_no_fake_waveform(self):
        dest=self.root/'only.mp4'
        self.assertEqual(sketch.main(['render',str(self.scene),'--out',str(dest),'--strict']),0)
        q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(dest)]))['streams']
        self.assertEqual([(a['codec_name'],int(a['nb_frames'])) for a in q],[('h264',9)])
        self.assertFalse(list(self.scene.glob('*.wav')))
    def test_silent_no_subs_and_cache_directory_must_not_contain_output(self):
        dest=self.root/'only.mp4'
        self.assertEqual(sketch.main(['render',str(self.scene),'--out',str(dest),'--srt',str(self.root/'no.srt')]),2)
        self.assertEqual(sketch.main(['render',str(self.scene),'--out',str(dest),'--cache-dir',str(self.root)]),2)
        self.assertFalse(dest.exists())
if __name__=='__main__':unittest.main()
