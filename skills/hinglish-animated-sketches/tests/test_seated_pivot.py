import math,sys,unittest,tempfile,importlib.util,json
from pathlib import Path
SK=Path(__file__).resolve().parents[1];sys.path.insert(0,str(SK/'scripts'))
from renderer.performance import apply_pivot,seated_knee,validate_project
from renderer.puppets import rig
from sketch import load_project
S=importlib.util.spec_from_file_location('seat_relay_builder',SK/'examples/seat-relay/build.py');builder=importlib.util.module_from_spec(S);S.loader.exec_module(builder)
class SeatedPivot(unittest.TestCase):
 def test_material_ankle_stays_and_other_boot_changes_sides(self):
  design=json.loads((SK/'examples/ink-workshop/cast.json').read_text())['kid']
  states=[];lifts=[]
  for i in range(60):
   s={'x':.48,'y':.88,'face':'right','scale':1.0};r=rig(s,design,i/60,0,0);apply_pivot({'during':[0,1],'from':'right'},r,s,i/60)
   q=r['P'](r['feet'][1].point(0,0));states.append(q)
   lifts.append(r['feet'][0].lift)
  self.assertLess(max(math.dist(q,states[0]) for q in states),1.e-8)
  self.assertGreater(max(lifts),9.)
 def test_seat_knee_keeps_segments_and_disables_cleanly(self):
  h=(-12.,-78.);a=(-23.,-10.);native=(-28.,-46.)
  self.assertEqual(seated_knee({'bh':1.,'seat_legs':0},h,a,native),native)
  k=seated_knee({'bh':1.,'seat_legs':1},h,a,native)
  self.assertAlmostEqual(math.dist(h,k),51.);self.assertAlmostEqual(math.dist(a,k),51.)
  self.assertGreater(k[0],h[0])
  with self.assertRaises(ValueError):seated_knee({'bh':1.,'seat_legs':1},h,(0,-210),native)
 def test_portable_project_meets_b_duration_and_strict_input_gate(self):
  with tempfile.TemporaryDirectory() as tmp:
   dst=Path(tmp)/'a different directory';builder.build(dst)
   _,p,_,info,shots,_,_=load_project(dst,strict=True)
   self.assertEqual(info['duration'],23.);self.assertEqual(len(shots),6);self.assertNotIn('audio',p)
if __name__=='__main__':unittest.main()
