from pathlib import Path
import sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from studio_scorecard import evaluate,template,main

class ReviewTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        (self.root/"proof.txt").write_text("observation")
        self.d=template();self.d.update(reviewer="independent",revision="abc",scope="unit fixture")
        self.d["evidence"]["ev"]=dict(path="proof.txt",mode="automated_test",observed="partial native test")
    def test_missing_is_not_a_passing_grade_or_a_zero(self):
        self.d["categories"]["reliability_editing"].update(score=5,evidence=["ev"],reason="5/10")
        r=evaluate(self.d,self.root)
        self.assertEqual((r["weighted_points_demonstrated"],r["assessed_weight_percent"]),(2,4))
        self.assertIsNone(r["complete_overall_score"]);self.assertFalse(r["reported_minimum_gates_met"])
    def test_voice_must_be_assessed_by_listening(self):
        self.d["categories"]["voice"].update(score=9,evidence=["ev"],reason="positive transcript")
        with self.assertRaisesRegex(ValueError,"listening"):evaluate(self.d,self.root)
        self.d["evidence"]["ev"]["mode"]="audio_only"
        self.assertEqual(evaluate(self.d,self.root)["assessed_weight_percent"],12)
    def test_gate_evidence_is_real_local_and_nonempty(self):
        self.d["gates"]["clean_install"].update(status="pass")
        with self.assertRaisesRegex(ValueError,"evidence required"):evaluate(self.d,self.root)
        self.d["gates"]["clean_install"]["evidence"]=["ev"]
        self.d["evidence"]["ev"]["path"]="../outside"
        with self.assertRaisesRegex(ValueError,"inside"):evaluate(self.d,self.root)
    def test_template_is_non_destructive(self):
        path=self.root/"review.json"
        self.assertEqual(main(["template",str(path)]),0)
        self.assertEqual(main(["template",str(path)]),2)
