"""Public shot-cache contract tests. No network or external speech engine."""
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from unittest import mock

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from studio_cache import encode_cached, encode_piece, shot_key

FF = shutil.which("ffmpeg")
FP = shutil.which("ffprobe")


class EncoderShutdownTests(unittest.TestCase):
    def test_frame_error_closes_input_before_waiting_and_preserves_original(self):
        proc = mock.Mock()
        proc.stdin.closed = False
        error = ValueError("interrupted render")
        with tempfile.TemporaryDirectory() as td, mock.patch("studio_cache.subprocess.Popen", return_value=proc):
            root = Path(td)
            with self.assertRaises(ValueError) as caught:
                encode_piece("ffmpeg", root/"part.mp4", 8, 8, 24, 0, 1, {}, mock.Mock(side_effect=error), root/"log")
        self.assertIs(caught.exception, error)
        self.assertEqual(proc.mock_calls, [mock.call.stdin.close(), mock.call.wait(timeout=10)])

    def test_encoder_ignoring_eof_is_stopped_without_masking_interrupt(self):
        proc = mock.Mock(pid=42)
        proc.stdin.closed = False
        error = KeyboardInterrupt()
        timeout = subprocess.TimeoutExpired("ffmpeg", 1)
        proc.wait.side_effect = [timeout, timeout, 0]
        with (tempfile.TemporaryDirectory() as td,
              mock.patch("studio_cache.subprocess.Popen", return_value=proc),
              mock.patch("studio_cache.subprocess.run") as run):
            root = Path(td)
            with self.assertRaises(KeyboardInterrupt) as caught:
                encode_piece("ffmpeg", root/"part.mp4", 8, 8, 24, 0, 1, {}, mock.Mock(side_effect=error), root/"log")
        self.assertIs(caught.exception, error)
        if sys.platform == "win32":
            self.assertEqual(run.call_args.args[0], ["taskkill", "/PID", "42", "/T", "/F"])
        else:
            proc.terminate.assert_called_once_with()
        proc.kill.assert_called_once_with()
        self.assertTrue(all(call.kwargs["timeout"] > 0 for call in proc.wait.call_args_list))


@unittest.skipUnless(FF and FP, "requires FFmpeg/ffprobe")
class ShotCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="कला O'Brien ")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cache = self.root / "cache"
        self.shots = [{"id":"a","scene":"kitchen","actors":{"actor":{}},"items":{},"start":0.,"end":.371},
                      {"id":"b","scene":"yard","actors":{"other":{}},"items":{},"start":.371,"end":.91}]
        self.project = {"fps":24,"cast":{"actor":{"shirt":"red"},"other":{"shirt":"green"}},
                        "_project_dir":str(self.root),"props":{},"sets":{"kitchen":{},"yard":{}}}
        self.speech=[{"start":.02,"end":.2,"speaker":"actor","text":"test"}]
        self.audio = self.root/"take.wav"
        with wave.open(str(self.audio),"wb") as f:
            f.setparams((1,2,16000,0,"NONE","not compressed"))
            f.writeframes(b"\xff\x01"*14560)
        self.count=[]
        self.levels=[.1]*22
        self.n=0

    def run_cache(self, *, audio=True, fail=None, extra=None):
        def draw(i,s):
            self.count.append(i)
            if fail == i: raise ValueError("interrupt test")
            design=self.project["cast"][next(iter(s["actors"]))]["shirt"]
            im=Image.new("RGB",(160,120),design)
            im.putpixel((i,2),(255,255,255))
            return im
        self.n += 1
        target=self.root/f"result-{self.n}.mp4"
        result=encode_cached(cache_dir=self.cache,project=self.project,shots=self.shots,
            speech=self.speech,levels=self.levels,width=160,height=120,fps=24,duration=.91,
            audio_path=self.audio if audio else None,tmp_output=target,ffmpeg=FF,frame_factory=draw,
            extra_inputs=extra)
        subprocess.run([FF,"-nostdin","-v","error","-xerror","-i",str(target),"-map","0",
                        "-f","null","-"],check=True)
        return target,result

    def test_revision_skips_other_shot_and_matches_cold_frames(self):
        path,one=self.run_cache()
        self.assertEqual((one["misses"],one["hits"],one["rendered_frames"]),(2,0,22))
        self.count.clear()
        _,warm=self.run_cache()
        self.assertEqual((warm["hits"],self.count),(2,[]))
        self.project["cast"]["actor"]["shirt"]="orange"
        path,edit=self.run_cache()
        self.assertEqual((edit["hits"],edit["rendered_frames"],self.count),(1,9,list(range(9))))
        probe=json.loads(subprocess.check_output([FP,"-v","error","-select_streams","v","-show_frames","-of","json",str(path)]))
        pts=[float(f["best_effort_timestamp_time"]) for f in probe["frames"]]
        self.assertEqual(len(pts),22)
        self.assertTrue(all(abs(t-i/24)<.0001 for i,t in enumerate(pts)),pts)
        self.cache=self.root/"new-cache"
        cold,_=self.run_cache()
        def frames(p):
            return subprocess.check_output([FF,"-nostdin","-v","error","-i",str(p),"-map","0:v:0",
                                            "-f","rawvideo","-pix_fmt","rgb24","-"])
        self.assertEqual(frames(path),frames(cold))

    def test_corrupt_segment_recovered_and_audio_optional(self):
        _,r=self.run_cache(audio=False)
        (self.cache/(r["shots"][1]["key"]+".mp4")).write_bytes(b"broken")
        p,r=self.run_cache(audio=False)
        self.assertEqual((r["hits"],r["rendered_frames"]),(1,13))
        streams=json.loads(subprocess.check_output([FP,"-v","error","-show_streams","-of","json",str(p)]))
        self.assertEqual([v["codec_type"] for v in streams["streams"]],["video"])

    def test_face_plate_bytes_only_invalidate_participating_actor(self):
        f = self.root / "face.png"
        Image.new("RGBA",(30,30),"green").save(f)
        self.project["cast"]["actor"]["face_plates"] = {
            "three-quarter":{"image":"face.png","bounds":[-40,-48,40,34]}}
        _,r = self.run_cache()
        Image.new("RGBA",(30,30),"orange").save(f)
        _,r = self.run_cache()
        self.assertEqual([row["reused"] for row in r["shots"]],[False,True])
        f.unlink()
        with self.assertRaisesRegex(ValueError,"missing or unsafe"):
            self.run_cache()

    def test_restart_preserves_completed_shot_and_no_partial_export(self):
        with self.assertRaisesRegex(ValueError,"interrupt"):
            self.run_cache(fail=12)
        self.assertFalse((self.root/"result-1.mp4").exists())
        self.assertEqual(list(self.cache.glob(".work-*")), [])
        self.assertEqual(len(list(self.cache.glob("*.mp4"))), 1)
        self.assertEqual(len(list(self.cache.glob("*.json"))), 1)
        self.count.clear()
        _,r=self.run_cache()
        self.assertEqual(r["hits"],1)
        self.assertEqual(self.count,list(range(9,22)))

    def test_nonempty_unmanaged_cache_does_not_overwrite_user_files(self):
        self.cache.mkdir()
        keeper=self.cache/"keep.txt"
        keeper.write_text("mine",encoding="utf8")
        with self.assertRaisesRegex(ValueError,"nonempty directory"):
            self.run_cache()
        self.assertEqual(keeper.read_text(encoding="utf8"),"mine")
        self.assertEqual({p.name for p in self.cache.iterdir()},{"keep.txt"})

    def test_per_shot_speech_envelope_external_metadata_and_asset_bytes(self):
        # Imported external decisions must be part of the shot-specific key.
        _,r=self.run_cache(extra={"a":{"shape":"BMP"}})
        self.levels[-1]=0
        _,r=self.run_cache(extra={"a":{"shape":"BMP"}})
        self.assertEqual([row["reused"] for row in r["shots"]],[True,False])
        self.speech[0]["speaker"]="voiceover"
        _,r=self.run_cache(extra={"a":{"shape":"O"}})
        self.assertEqual([row["reused"] for row in r["shots"]],[False,True])
        path=self.root/"art.png"
        Image.new("RGB",(10,10),"green").save(path)
        self.project["sets"]["yard"]["foreground"]="art.png"
        _,r=self.run_cache()
        Image.new("RGB",(10,10),"blue").save(path)
        _,r=self.run_cache()
        self.assertEqual([row["reused"] for row in r["shots"]],[True,False])


if __name__=="__main__":
    unittest.main()
