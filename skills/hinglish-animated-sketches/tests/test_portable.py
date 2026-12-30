"""Black-box tests: only public CLIs, no cloud account, model weights, or network."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "chutney-ka-wazan"
CLI = ROOT / "scripts" / "sketch.py"
AUDIO = ROOT / "scripts" / "sketch_audio.py"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class ProjectFixture(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory(prefix="हिन्दी sketch qa ")
        self.addCleanup(td.cleanup)
        self.work = Path(td.name)
        self.env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
        self.env.pop("SARVAM_API_KEY", None)
        self.proj = self.work / "independent copy"
        shutil.copytree(SAMPLE, self.proj)
        self.config = self.read("project.json")
        self.cues_name = self.config["cues"]

    def read(self, name):
        return json.loads((self.proj / name).read_text(encoding="utf-8"))

    def write(self, name, value):
        (self.proj / name).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

    def call(self, *args, ok=True, program=CLI, env=None):
        p = subprocess.run([sys.executable, str(program), *map(str, args)], cwd=self.work,
                           env=self.env if env is None else env, encoding="utf-8",
                           errors="replace", capture_output=True, timeout=240)
        note = f"{p.args}: {p.stdout}\n{p.stderr}"
        if ok:
            self.assertEqual(0, p.returncode, note)
        else:
            self.assertNotEqual(0, p.returncode, note)
            self.assertNotIn("Traceback (most recent call last)", p.stderr, note)
        return p


class PublicWorkflow(ProjectFixture):
    def test_doctor_and_locked_sample(self):
        self.call("doctor")
        self.call("check", self.proj, "--strict")
        a = self.proj / self.config["audio"]
        self.assertEqual(self.read(self.cues_name)["audio_sha256"], digest(a))

    def test_doctor_without_media_tools_identifies_problem(self):
        env = dict(self.env, PATH=str(self.work))
        p = self.call("doctor", env=env, ok=False)
        self.assertIn("ffmpeg", (p.stderr + p.stdout).lower())

    def test_own_script_preserved_and_existing_project_protected(self):
        script = self.work / "मेरी script.txt"
        # CRLF and deliberate blank line should not be normalized on any OS.
        script.write_bytes("मैंने किसको बुलाया?\r\n\r\nजिसने जवाब दिया उसको!\r\n".encode())
        dest = self.work / "my project"
        self.call("init", dest, "--script", script)
        self.assertEqual(script.read_bytes(), (dest / "script.txt").read_bytes())
        self.call("init", dest, "--topic", "Replace a working project", ok=False)
        self.assertEqual(script.read_bytes(), (dest / "script.txt").read_bytes())

    def test_topic_is_an_authoring_brief_not_a_finished_performance(self):
        dest, subject = self.work / "new idea", "मिस हुई लिफ्ट"
        self.call("init", dest, "--topic", subject)
        texts = "\n".join(p.read_text(encoding="utf8") for p in dest.rglob("*")
                          if p.is_file() and p.suffix.lower() in (".txt", ".md", ".json"))
        self.assertIn(subject, texts)
        self.assertFalse((dest / "narration.wav").exists())
        self.call("check", dest, ok=False)

    def test_byo_take_round_trip_byte_identical(self):
        a = self.proj / self.config["audio"]
        new = self.work / "मेरी recording.wav"
        self.call("narrate", "--script", self.proj / self.config["script"],
                  "--input-wav", a, "--out", new, program=AUDIO)
        self.assertEqual(digest(new), digest(a))
        self.call("inspect", new, program=AUDIO)

    def test_changed_take_is_not_the_cue_master(self):
        a = self.proj / self.config["audio"]
        raw = bytearray(a.read_bytes())
        # Change one sample in the middle: same WAV container, format and duration.
        raw[len(raw)//2] ^= 1
        a.write_bytes(raw)
        self.call("check", self.proj, ok=False)

    def test_malformed_cues_rejected(self):
        for mode in ("gap", "overlap", "past_audio", "unknown_shot", "negative"):
            with self.subTest(mode=mode):
                cues = json.loads((SAMPLE / self.cues_name).read_text(encoding="utf8"))
                shots = cues["shots"]
                if mode == "gap":
                    shots[1]["start"] += 0.3
                elif mode == "overlap":
                    shots[1]["start"] -= 0.3
                elif mode == "past_audio":
                    shots[-1]["end"] += 2
                elif mode == "unknown_shot":
                    shots[0]["id"] = "not-authored"
                else:
                    shots[0]["start"] = -1
                self.write(self.cues_name, cues)
                self.call("check", self.proj, ok=False)

    def test_unknown_format_and_malformed_json_rejected(self):
        cfg = dict(self.config, schema_version=999)
        self.write("project.json", cfg)
        self.call("check", self.proj, ok=False)
        (self.proj / "project.json").write_text("[", encoding="utf-8")
        self.call("check", self.proj, ok=False)

    def test_estimated_anchors_not_accepted_for_normal_output(self):
        cues = self.read(self.cues_name)
        cues["timing_source"] = "estimate"
        self.write(self.cues_name, cues)
        self.call("check", self.proj, ok=False)
        self.call("check", self.proj, "--allow-estimated")
        target = self.work / "unreviewed.mp4"
        self.call("render", self.proj, "--out", target, ok=False)
        self.assertFalse(target.exists())

    def test_stale_script_rejected_even_without_strict(self):
        file = self.proj / self.config["script"]
        file.write_bytes(file.read_bytes() + "different".encode())
        self.call("check", self.proj, ok=False)

    def test_strict_requires_speech_and_script_lock(self):
        cues = self.read(self.cues_name)
        for missing in ("script_sha256","speech"):
            with self.subTest(missing=missing):
                modified = dict(cues)
                modified.pop(missing, None)
                self.write(self.cues_name, modified)
                self.call("check", self.proj, "--strict", ok=False)

    def test_speech_cue_cannot_name_unstaged_cast_id(self):
        cues = self.read(self.cues_name)
        cues["speech"][0]["speaker"] = "no-such-cast-id"
        self.write(self.cues_name, cues)
        self.call("check", self.proj, ok=False)

    def test_missing_art_and_missing_audio_rejected(self):
        a = self.proj / self.config["audio"]
        a.rename(self.work / "outside project.wav")
        self.call("check", self.proj, ok=False)
        (self.work / "outside project.wav").rename(a)
        sets = next(iter(self.config["sets"].values()))
        sets["background"] = "missing-new-set.png"
        self.write("project.json", self.config)
        self.call("check", self.proj, ok=False)

    def test_digital_silence_rejected(self):
        a = self.proj / self.config["audio"]
        with wave.open(str(a), "wb") as wav:
            wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000)
            wav.writeframes(bytes(16000*2))
        self.call("check", self.proj, ok=False)

    def test_paid_voice_requires_opt_in(self):
        dest=self.work / "not generated.wav"
        self.call("narrate", "--script", self.proj / self.config["script"], "--engine",
                  "sarvam", "--out", dest, program=AUDIO, ok=False)
        self.assertFalse(dest.exists())

    def test_existing_movie_is_not_clobbered(self):
        movie = self.work / "do not overwrite.mp4"
        movie.write_bytes(b"previous export")
        self.call("render", self.proj, "--out", movie, ok=False)
        self.assertEqual(b"previous export", movie.read_bytes())


class RealExport(ProjectFixture):
    """Opt-in CPU integration path, including real codec/decode checks."""

    @unittest.skipUnless(os.environ.get("SKETCH_RENDER_TEST") == "1",
                         "set SKETCH_RENDER_TEST=1 for a complete encoded sample")
    def test_decode_both_streams_and_check_audio_video(self):
        out = self.work / "proof clip.mp4"
        srt = self.work / "captions.srt"
        master = self.proj / self.config["audio"]
        before = digest(master)
        self.call("render", self.proj, "--out", out, "--srt", srt, "--preview")
        self.assertEqual(before, digest(master))
        media = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(out)]))
        video, = (s for s in media["streams"] if s["codec_type"] == "video")
        audio, = (s for s in media["streams"] if s["codec_type"] == "audio")
        self.assertEqual((video["codec_name"], video["width"], video["height"], video["pix_fmt"]),
                         ("h264", 640, 360, "yuv420p"))
        self.assertEqual(audio["codec_name"], "aac")
        self.assertEqual(Fraction(video["avg_frame_rate"]), self.config["fps"])
        with wave.open(str(master)) as wav:
            seconds = wav.getnframes() / wav.getframerate()
        self.assertAlmostEqual(float(video["duration"]), seconds, delta=1/self.config["fps"]+0.005)
        self.assertAlmostEqual(float(audio["duration"]), seconds, delta=0.06)
        self.assertGreater(len(srt.read_text(encoding="utf8").split("-->")), 1)
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(out),
                        "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], check=True, timeout=120)
        # Downsample for cheap repeatable checks: not a black/static card, non-silent audio.
        rgb = subprocess.check_output(["ffmpeg", "-nostdin", "-v", "error", "-i", str(out), "-an",
                 "-vf", "fps=2,scale=32:18", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
        stride=32*18*3
        self.assertGreater(len({rgb[i:i+stride] for i in range(0,len(rgb),stride)}), 5)
        self.assertGreater(len(set(rgb)), 60)
        import array
        decoded = subprocess.check_output(["ffmpeg","-nostdin","-v","error","-i",str(out),"-vn",
                                           "-ac","1","-ar","8000","-f","s16le","-"])
        samples=array.array("h", decoded)
        if sys.byteorder != "little":
            samples.byteswap()
        self.assertGreater(max(abs(s) for s in samples), 300)
        self.assertGreater(sum(abs(s)>100 for s in samples), len(samples)*0.01)


