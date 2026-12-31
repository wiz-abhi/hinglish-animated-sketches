"""Offline mixer: nonmusical owned stems; real time placement/duck/remux measurement."""
import array, hashlib, json, math, random, shutil, subprocess, sys, tempfile, unittest, wave
from pathlib import Path
S=Path(__file__).resolve().parents[1]/"scripts";sys.path.insert(0,str(S))
from unittest.mock import patch
from studio_mix import execute, file_hash, streamhash

def mk(path,kind):
    rng=random.Random(137)
    with wave.open(str(path),'wb') as w:
        w.setparams((2,2,16000,0,'NONE','none'))
        out=array.array('h')
        for i in range(32000):
            # Separate channels isolate the FX for an objective duck measurement.
            rv=(9000 if (i//8)%2 else -9000) if kind=='voice' and .65<=i/16000<1.4 else 0
            lv=rng.randrange(-5500,5500) if kind=='fx' else 0
            out.extend((lv,rv))
        if sys.byteorder!="little":out.byteswap()
        w.writeframes(out.tobytes())
def left_mean(wav,t):
    with wave.open(str(wav),'rb') as w:
        w.setpos(int(w.getframerate()*t));b=w.readframes(int(.1*w.getframerate()))
    return sum(abs(int.from_bytes(b[k:k+3],"little",signed=True)) for k in range(0,len(b),6))/(len(b)/6)
class PayloadReceipt(unittest.TestCase):
    def test_hashes_only_copied_payload_and_cleans_temp_output(self):
        packet_bytes=b"\x00\x00\x01\xffencoded_video_packet\x00"
        for data in (packet_bytes,None,b""):
            outputs=[]
            def quiet_launcher(*args):
                dst=Path(args[-1]);outputs.append(dst)
                self.assertNotEqual(str(dst),"-")
                self.assertEqual(args[-7:-1],("-map","0:v:0","-c:v","copy","-f","data"))
                if data is not None:dst.write_bytes(data)
                return b"",b""
            with self.subTest(data=data),patch("studio_mix.ff",side_effect=quiet_launcher):
                if data:
                    self.assertEqual(streamhash("in.mp4"),hashlib.sha256(data).hexdigest())
                else:
                    with self.assertRaisesRegex(ValueError,"no encoded video payload"):streamhash("in.mp4")
                self.assertFalse(outputs[0].exists())
                self.assertFalse(outputs[0].parent.exists())

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg+FFprobe required')
class StudioMix(unittest.TestCase):
    def setUp(self):
        q=tempfile.TemporaryDirectory();self.addCleanup(q.cleanup);self.dir=Path(q.name)
        self.wav=self.dir/'v.wav';self.fx=self.dir/'f.wav';mk(self.wav,'voice');mk(self.fx,'fx')
        self.m=self.dir/'mix.json';self.d={"version":1,"dialogue":"v.wav","dialogue_sha256":file_hash(self.wav),"stems":[dict(file="f.wav",sha256=file_hash(self.fx),kind="ambience",at=0,gain_db=-3,rights="Original generated diagnostic noise")]}
    def save(self):self.m.write_text(json.dumps(self.d))
    def test_real_pcm_ducking_duration_and_output_safety(self):
        self.save();o=self.dir/'delivery';r=execute(self.m,o);mp=o/'mix.wav'
        self.assertEqual(r['master_mix']['frames'],96000);self.assertLessEqual(r['master_mix']['true_peak_dbtp'],-1)
        self.assertIsInstance(r['master_mix']['integrated_lufs'],float);self.assertFalse(r['human_listening_approved'])
        self.assertLess(left_mean(mp,1.15),left_mean(mp,.25)*.72)
        self.assertEqual(file_hash(self.wav),self.d['dialogue_sha256'])
        with self.assertRaisesRegex(ValueError,"already exists"):execute(self.m,o)
    def test_reject_stale_and_unattributed_or_overrun(self):
        for k,v,msg in [('sha256','x'*64,'stale stem'),('rights','','origin'),('kind','music','only nonmusical'),('at',.5,'extends beyond'),('gain_db',20,'gain')]:
            old=self.d['stems'][0][k];self.d['stems'][0][k]=v;self.save()
            with self.subTest(k=k),self.assertRaisesRegex(ValueError,msg):execute(self.m,self.dir/'bad')
            self.assertFalse((self.dir/'bad').exists());self.d['stems'][0][k]=old
        self.d["dialogue_sha256"]="a"*64;self.save()
        with self.assertRaisesRegex(ValueError,"stale dialogue"):execute(self.m,self.dir/'bad')
    def test_video_payload_preserved_and_aac_analyzed(self):
        self.save();p=self.dir/'p.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=blue:s=96x64:r=24:d=2','-c:v','mpeg4',str(p)],check=True)
        r=execute(self.m,self.dir/'d',p)
        self.assertEqual(r['video']['source_sha256'],file_hash(p));self.assertEqual(len(r['video']['video_payload_sha256']),64)
        raw=self.dir/'payload.bin'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(p),'-map','0:v:0','-c:v','copy','-f','data',str(raw)],check=True)
        self.assertGreater(raw.stat().st_size,0)
        self.assertEqual(r['video']['video_payload_sha256'],file_hash(raw))
        mixed=self.dir/'d'/'mixed.mp4'
        self.assertNotEqual(file_hash(p),file_hash(mixed))
        self.assertEqual(streamhash(p),streamhash(mixed))
        changed=self.dir/'changed.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-f','lavfi','-i','color=c=red:s=96x64:r=24:d=2','-c:v','mpeg4',str(changed)],check=True)
        self.assertNotEqual(streamhash(changed),streamhash(p))
        self.assertIsInstance(r['video']['true_peak_dbtp'],float)
    def test_no_foley_lane(self):
        self.d['stems']=[];self.save();r=execute(self.m,self.dir/'out');self.assertEqual(r['stems'],[])
if __name__=='__main__':unittest.main()
