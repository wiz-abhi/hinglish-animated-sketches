import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

SCRIPT=Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0,str(SCRIPT))
from studio_playback_audit import measure, W, H


def fill(level=0):
    return Image.new("L",(W,H),level)


class PlaybackAudit(unittest.TestCase):
    def test_boundaries_and_end_hold(self):
        a,b=fill(),fill(255)
        report=measure([a]*8+[b]*5,fps=4,min_hold=1)
        self.assertEqual([(r["start_s"],r["end_exclusive_s"]) for r in report["low_change_intervals"]],[(0,2),(2,3.25)])
    def test_drift_not_reported_as_one_long_hold(self):
        frames=[]
        for n in range(30):
            f=fill()
            for x in range(n):
                f.paste(255,(x,0,x+1,H))
            frames.append(f)
        report=measure(frames,fps=8,min_hold=1,fraction=.01,drift=.03)
        self.assertEqual(report["low_change_intervals"],[])
    def test_noise_ignored_and_roi_ignores_unrelated_change(self):
        a,b=fill(),fill(4)
        b.paste(200,(W//2,0,W,H))
        self.assertEqual(measure([a,b]*6,4,roi=(0,0,.5,1),compare=(0,.25))["comparison"]["changed_area_fraction"],0)
        self.assertEqual(measure([a,b]*6,4,compare=(0,.25))["comparison"]["changed_area_fraction"],.5)
    def test_invalid_evidence(self):
        for args in [dict(compare=(0,100)),dict(roi=(1,0,1,1)),dict(compare=(-1,0)),dict(fps=0)]:
            with self.assertRaises(ValueError): measure([fill()],**args)
        with self.assertRaises(ValueError): measure([])
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg absent")
    def test_damaged_clip_returns_bounded_error_without_hanging(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"damaged.mp4"; f.write_bytes(b"not a video"*200)
            result=subprocess.run([sys.executable,str(SCRIPT/"studio_playback_audit.py"),str(f)],capture_output=True,text=True,timeout=15)
            self.assertEqual(result.returncode,2)
            self.assertIn("FFmpeg decode failed",result.stderr)
            self.assertLess(len(result.stderr),850)
    @unittest.skipUnless(shutil.which("ffmpeg"),"FFmpeg absent")
    def test_real_losslessly_encoded_exit(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"with space.mkv"
            subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i","color=white:size=160x90:rate=8:duration=2","-c:v","ffv1",str(f)],check=True)
            result=subprocess.run([sys.executable,str(SCRIPT/"studio_playback_audit.py"),str(f)],capture_output=True,text=True,check=True)
            self.assertEqual(json.loads(result.stdout)["low_change_intervals"],[{"start_s":0.0,"end_exclusive_s":2.0,"duration_s":2.0}])

if __name__=="__main__": unittest.main()
