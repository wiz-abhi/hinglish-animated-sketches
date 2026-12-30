"""Mastering must not retime the anchored take, and unsafe values fail shut."""
import sys, tempfile, unittest, shutil, json, wave, array
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import studio_mix as mix
@unittest.skipUnless(shutil.which('ffmpeg'),'needs ffmpeg for real PCM validation')
class MasterTrim(unittest.TestCase):
 def test_real_free_digital_trim_measurement(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);s=p/'quiet.wav'
   with wave.open(str(s),'wb') as w:
    w.setparams((1,2,24000,0,'NONE','none')); raw=array.array('h',((1000 if i%100<50 else -1000) for i in range(24000)));raw.byteswap() if sys.byteorder=='big' else None;w.writeframes(raw.tobytes())
   original=mix.file_hash(s)
   def run(g,tag):
    m={'version':1,'dialogue':s.name,'dialogue_sha256':original,'stems':[],'master_gain_db':g};f=p/'m.json';f.write_text(json.dumps(m));return mix.execute(f,p/tag)
   a=run(0,'a');b=run(5.5,'b');self.assertEqual(mix.file_hash(s),original);self.assertEqual(b['mix']['master_gain_db'],5.5)
   self.assertEqual(a['master_mix']['frames'],b['master_mix']['frames']);self.assertAlmostEqual(b['master_mix']['true_peak_dbtp']-a['master_mix']['true_peak_dbtp'],5.5,delta=.16)
   for bad in (-13,13,float('inf'),'7'):
    with self.assertRaises(ValueError):run(bad,'reject')
