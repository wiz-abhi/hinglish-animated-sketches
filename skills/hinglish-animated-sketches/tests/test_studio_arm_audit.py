"""Independent diagnostic scope, circular wrap and contact/free grouping."""
import copy, math, sys, unittest
from pathlib import Path
SK=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SK/'scripts'))
from studio_arm_audit import projected_turn,report
from test_hybrid_acceptance import exercise

class ProjectedTurn(unittest.TestCase):
    def test_wrap_and_singular_geometry(self):
        self.assertAlmostEqual(projected_turn({'angle_deg':719},(0,0),(1,0)),1.)
        self.assertAlmostEqual(projected_turn({'angle_deg':180},(0,0),(1,0)),180.)
        self.assertIsNone(projected_turn({'angle_deg':0},(3,1),(3,1)))
    def test_report_is_read_only_and_counts_contacts(self):
        p,sh,_,_,_,_=exercise('left','far')
        p['fps']=24
        prior=copy.deepcopy(p)
        result=report(p,[sh],2.,0.)
        self.assertEqual(p,prior)
        self.assertEqual(result['total_authored_hand_frames'],48)
        channels={q['state']:q for q in result['channels']}
        self.assertEqual(channels['contact']['sampled_frames'],25)
        self.assertEqual(channels['free']['sampled_frames'],23)
        self.assertGreater(result['total_flags'],0)
        self.assertEqual(report(p,[sh],2.,180.)['total_flags'],0)
        with self.assertRaises(ValueError):report(p,[sh],2.,float('nan'))
    def test_legacy_no_authored_arms_is_not_a_pass(self):
        p,sh,actor,score,_,_=exercise('right','near')
        p['fps']=24;sh.pop('performance')
        result=report(p,[sh],2.)
        self.assertEqual(result['channels'],[])
        self.assertEqual(result['total_authored_hand_frames'],0)
        self.assertIn('not',result['scope'])
if __name__=='__main__':unittest.main()
