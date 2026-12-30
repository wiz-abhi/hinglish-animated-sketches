"""Original compact structural test stories; fixtures do not test whether a viewer laughs."""
import array
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0,str(SCRIPTS))
import sketch
import studio_story as st


def household():
    return {
        "format":"story-v1","id":"last-roti","title":"गिनती","premise":"A child counts rotis to catch Dad breaking his diet.",
        "cast":{"kid":{"want":"prove the sweet is his","design":{"style":"crop","build":"slim"}},
                "papa":{"want":"hide a midnight snack","design":{"style":"curls","build":"stocky","glasses":True}}},
        "locations":{"kitchen":{"set":{"kind":"kitchen"},"actors":{"kid":{"x":.28,"y":.88,"face":"right"},"papa":{"x":.72,"y":.88,"face":"left"}},
                                "items":{"dabba":{"holder":"papa"}}}},
        "props":{"dabba":{"kind":"box"}},
        "turns":[{"id":"claim","speaker":"papa","text":"मैं रोटी नहीं गिनता।"},{"id":"caught","speaker":"kid","text":"तो आधी किसने की?"}],
        "beats":[{"id":"denial","expectation":"the father denies counting","choice":"he palms the tin instead of opening it","consequence":"the child sees two half-rotis"},
                 {"id":"reveal","after":"denial","expectation":"the child will ask for food","choice":"he asks about the half","consequence":"the father's hand freezes"}],
        "shots":[{"id":"setup","beat":"denial","location":"kitchen","frame":"two","focus":["kid","papa"],"at":"start","purpose":"include the tin while Papa equivocates",
                  "actions":[{"at":"event:peek","actors":{"kid":{"pose":"reach"}},"items":{"dabba":{"x":.5,"y":.6}}}]},
                 {"id":"reaction","beat":"reveal","location":"kitchen","frame":"reaction","focus":"papa","at":"caught.start","purpose":"stay on father while the child asks",
                  "actions":[{"at":"event:register","actors":{"papa":{"pose":"recoil","mood":"alarm"}}}]}]
    }


def street():
    return {"format":"story-v1","id":"platform","title":"Last seat","premise":"A tired passenger rehearses a line that a driver then uses on him.",
            "cast":{"rider":{"want":"get an empty seat","design":{"style":"sidepart","build":"tall"}},
                    "driver":{"want":"leave punctually","design":{"style":"bun"}}},
            "locations":{"rooftop":{"set":{"kind":"rooftop"},"actors":{"rider":{"x":.44,"y":.89}}},"street":{"set":{"kind":"street"},"actors":{"driver":{"x":.34,"y":.89},"rider":{"x":.7,"y":.86}}}},
            "turns":[{"id":"memory","speaker":"voiceover","text":"मैंने लाइन घर पर सीखी थी।"},{"id":"bus","speaker":"driver","text":"भैया सीट नहीं, गाड़ी खाली है।"}],
            "beats":[{"id":"before","expectation":"a rehearsed request will win","choice":"rider practises at home","consequence":"the driver has a better line"},
                     {"id":"after","after":"before","expectation":"rider will board","choice":"driver invites him to push","consequence":"his seat stays empty"}],
            "shots":[{"id":"looking","beat":"before","location":"rooftop","frame":"medium","focus":"rider","at":"start","purpose":"see rehearsal, hear narrator"},
                     {"id":"outside","beat":"after","location":"street","frame":"wide","at":"memory.end","purpose":"reveal both people in a genuinely different place"}]}


class TestStory(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.audio=self.root/"full.wav"
        # Timing compiler fixture only; a stepped waveform is NOT a voice audition.
        with wave.open(str(self.audio),"wb") as w:
            w.setparams((1,2,8000,0,"NONE","")); w.writeframes(array.array("h",[800,-800]*10000).tobytes())
        self.info=sketch.wav_info(self.audio)

    def marks(self,p,raw):
        return {"audio_sha256":self.info["sha256"],"script_sha256":st.digest(raw),"timing_source":"manual-listen",
                "turns":[{"id":t["id"],"start":a,"end":z} for t,a,z in zip(p["turns"],(.12,1.36),(.99,2.1))],
                "events":{"peek":.56,"register":1.7}}

    def fixture(self,p):
        raw=st.spoken(p); marks=self.marks(p,raw)
        pl=self.root/(p["id"]+".json");pl.write_bytes(st.asjson(p))
        m=self.root/(p["id"]+"-timing.json");m.write_bytes(st.asjson(marks))
        return pl,m

    def test_independent_projects_and_branch_camera(self):
        for p in [household(),street()]:
            pl,m=self.fixture(p);out=self.root/(p["id"]+" project")
            res=subprocess.run([sys.executable,"-I",str(SCRIPTS/"studio_story.py"),"compile",str(pl),"--audio",str(self.audio),"--timing",str(m),"--out",str(out)],cwd=self.root,capture_output=True,text=True)
            self.assertEqual(res.returncode,0,res.stderr)
            _,project,_,_,shots,speech,_=sketch.load_project(out,strict=True)
            self.assertEqual((out/"narration.wav").read_bytes(),self.audio.read_bytes())
            self.assertEqual((out/"script.txt").read_bytes(),st.spoken(p))
            if p["id"]=="last-roti":
                self.assertEqual(shots[1]["start"],1.36)
                self.assertEqual(shots[1]["items"]["dabba"],{"x":.5,"y":.6})
                self.assertEqual(shots[1]["actors"]["kid"]["pose"],"reach")
                self.assertEqual(shots[1]["camera"][0],.72) # listener, NOT speaking kid
                self.assertEqual(speech[-1]["speaker"],"kid")
                self.assertAlmostEqual(shots[0]["keys"][0]["at"],.56/1.36)
            else:
                self.assertEqual(shots[1]["start"],.99)
                self.assertEqual([x["scene"] for x in shots],["rooftop","street"])
                self.assertEqual(speech[0]["speaker"],"voiceover")
                self.assertEqual(set(project["cast"]),{"rider","driver"})

    def test_source_intact_without_labels(self):
        p=household();raw=("  "+p["turns"][0]["text"]+"\r\n"+p["turns"][1]["text"]+"  \r\n").encode("utf-8-sig")
        p["source_sha256"]=st.digest(raw)
        self.assertEqual(st.spoken(p,raw),raw)
        p["turns"][1]["text"]="बदल गया।"
        with self.assertRaisesRegex(ValueError,"words differ"):st.spoken(p,raw)

    def test_labels_and_brackets_are_explicit(self):
        p=household();a,b=(t["text"] for t in p["turns"])
        supplied=f"पापा: {a}\r\nबच्चा: [रुककर] {b}"
        raw=supplied.encode("utf-8-sig"); p["source_sha256"]=st.digest(raw)
        for t in p["turns"]:
            start=supplied.index(t["text"]); t["source"]=[start,start+len(t["text"])]
        p["nonspoken"]=[]
        for text,kind in (("पापा:","speaker-label"),("बच्चा:","speaker-label"),("[रुककर]","direction")):
            a1=supplied.index(text);p["nonspoken"].append({"source":[a1,a1+len(text)],"kind":kind,"reason":"Written label/direction, not performed."})
        self.assertEqual(st.spoken(p,raw),f"{a}\n{b}\n".encode())
        p["nonspoken"].pop()
        with self.assertRaisesRegex(ValueError,"undeclared omitted"):st.spoken(p,raw)

    def test_hold_on_invented_marks_and_unknown_state(self):
        for problem in ("missing turn","estimate","stale WAV","stale script","backwards","unknown focus","offstage","disordered action","bad predecessor","explicit phantom focus","duplicate ID"):
            with self.subTest(problem=problem):
                p=household();raw=st.spoken(p);m=self.marks(p,raw)
                if problem=="missing turn":m["turns"].pop()
                elif problem=="estimate":m["timing_source"]="estimate"
                elif problem=="stale WAV":m["audio_sha256"]="bad"
                elif problem=="stale script":m["script_sha256"]="bad"
                elif problem=="backwards":m["turns"][1]["start"]=.4
                elif problem=="unknown focus":p["shots"][1]["focus"]="uncle"
                elif problem=="explicit phantom focus":p["shots"][1].update(camera=[.6,.5,2.4],focus="uncle")
                elif problem=="duplicate ID":p["shots"][1]["id"]=p["shots"][0]["id"]
                elif problem=="offstage":p["shots"][1]["actors"]={"uncle":{"x":.4}}
                elif problem=="disordered action":p["shots"][0]["actions"][0]["at"]="end"
                elif problem=="bad predecessor":p["beats"][0]["after"]="reveal"
                with self.assertRaises(ValueError):st.assemble(p,m,self.info,raw)

    def test_native_observed_not_estimated(self):
        p=household();raw=st.spoken(p);text=raw.decode()
        q={"source":"espeak-native-events","audio_sha256":self.info["sha256"],"events":[]}
        for idx,turn in enumerate(p["turns"]):
            start=text.index(turn["text"])+1
            q["events"].extend([{"type":"word","ms":idx*1300,"char_1based":start,"length":2},
                                {"type":"clause-end","ms":idx*1300+650,"char_1based":start+len(turn["text"])-1}])
        receipt={"engine":"espeak-native","adapter_invocations":1,"app_splices":0,"input_text_sha256":st.digest(raw),"waveform":self.info}
        out=st.native_timing(p,raw,self.info,q,receipt)
        self.assertEqual(out["turns"][-1],{"id":"caught","start":1.3,"end":1.95})
        q["events"].pop()
        with self.assertRaisesRegex(ValueError,"clause end missing"):st.native_timing(p,raw,self.info,q,receipt)
        receipt["input_text_sha256"]="wrong"
        with self.assertRaisesRegex(ValueError,"exact spoken words"):st.native_timing(p,raw,self.info,q,receipt)

    def test_review_not_grading_art_with_code(self):
        p=household();raw=st.spoken(p);self.assertEqual(st.review_state(p,raw)["state"],"UNVERIFIED")
        review={"script_sha256":st.digest(raw),"reviewer_type":"self","prediction_before_reveal":"the child asks for food","retold_consequence":"Papa counted the halves","specific_observation":"No visual proof of half pieces in this draft.","decision":"revise","next_change":"Show the tin before the question"}
        got=st.review_state(p,raw,review)
        self.assertEqual(got["state"],"REVISE");self.assertEqual(got["speech_and_final_film_quality"],"UNVERIFIED")
        with self.assertRaisesRegex(ValueError,"different spoken draft"):st.review_state(p,raw+b"!",review)

    def test_brief_duration_and_guardrails(self):
        self.assertEqual(st.get_brief("Make a ३-minute cartoon in 9:16")["duration_seconds"],180)
        self.assertEqual(st.get_brief("Make a 9:16 cartoon")["aspect_ratio"],"9:16")
        self.assertIsNone(st.get_brief("try 2–3 minutes")["duration_seconds"])
        self.assertIsNone(st.get_brief("2 minutes now, 3 minutes after review")["duration_seconds"])
        self.assertEqual(st.get_brief(source=b"keep this")["original_sha256"],st.digest(b"keep this"))
        self.assertNotIn("turns",st.get_brief("Make a video"))

    def test_custom_art_and_no_overwrite(self):
        from PIL import Image
        p=household(); art=self.root/"ink";art.mkdir();Image.new("RGB",(32,22),"#335988").save(art/"plate.png")
        Image.new("RGBA",(32,22),(28,32,42,80)).save(art/"edge.png")
        p["locations"]["kitchen"]["set"].update(background="ink/plate.png",foreground="ink/edge.png")
        pl,m=self.fixture(p); out=self.root/"export"
        st.compile_plan(pl,self.audio,m,out)
        self.assertEqual((out/"ink/plate.png").read_bytes(),(art/"plate.png").read_bytes())
        self.assertEqual((out/"ink/edge.png").read_bytes(),(art/"edge.png").read_bytes())
        with self.assertRaisesRegex(ValueError,"destination exists"):st.compile_plan(pl,self.audio,m,out)
        p["locations"]["kitchen"]["set"]["background"]="../x.png"
        pl,m=self.fixture(p)
        with self.assertRaisesRegex(ValueError,"unsafe project path"):st.compile_plan(pl,self.audio,m,self.root/"bad-art")

if __name__=="__main__":unittest.main()
