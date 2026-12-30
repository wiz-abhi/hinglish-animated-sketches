"""Bodied contact, ownership, material/discrete states, continuity on the actual authored cast."""
import copy, importlib.util, json, math, sys, unittest
from pathlib import Path
SK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SK/'scripts'))
from renderer import performance as a
from renderer.puppets import rig,hand
from renderer.identity_art import CUT
from sketch_render import actor_state,render_frame
spec=importlib.util.spec_from_file_location('fixture',SK/'examples/physical-workshop/hero.py')
fixture=importlib.util.module_from_spec(spec);spec.loader.exec_module(fixture)
class Timing(unittest.TestCase):
 def setUp(self):
  self.s,self.defs,self.sh=fixture.hero(27.,38.,art="art");self.cast=json.loads((SK/'examples/ink-workshop/cast.json').read_text())
 def test_endpoint_and_held_frames(self):
  self.assertEqual(tuple(a.sample([[0,1],[.5,4],[.72,4],[1,9]],.65)),(4.,))
  self.assertEqual(a.sample([[0,'palm'],[.7,'closed']],.69999,True),('palm',))
  self.assertEqual(a.sample([[0,'palm'],[.7,'closed']],.7,True),('closed',))
  for keys in ([],[[.5,2],[.5,3]],[[.6,3],[.4,1]],[[0.,float('nan')]]):
   with self.assertRaises(ValueError):a.sample(keys,.5)
 def test_contact_sticks_on_all_264_frames_without_overreach(self):
  self.assertTrue(a.validate_score(self.s));hits=0;maxlen=0.
  for i in range(264):
   t=27+i/24;u=a.phase(self.s,t)
   for actor,perf in self.s['actors'].items():
    s=actor_state(self.sh,actor,u);r=rig(s,self.cast[actor],t,0,0)
    a.drive(self.s,actor,s,r,t)
    for side,contacts in perf['contacts'].items():
     for g in contacts:
      if g['during'][0]<=u<=g['during'][1]:
       wrist=hand(r,side);want=a.socket(self.s,g['piece'],g['socket'],u)
       self.assertLess(math.dist(wrist,want),1e-8)
       dx=(21 if side=='near' else -20)*r['bw']*CUT[self.cast[actor]['identity']['frame']][0]
       sh=r['P'](r['upper']((dx,-170)));le=math.hypot((wrist[0]-sh[0])/r['base'],(wrist[1]-sh[1])/(r['bh']*r['base']))
       maxlen=max(maxlen,le);hits+=1
  self.assertGreater(hits,650);self.assertLess(maxlen,86)
 def test_malformed_handoff_flagged_even_at_subframe(self):
  bad=copy.deepcopy(self.s);bad['actors']['adult']['near'][1][1]+=12
  with self.assertRaisesRegex(ValueError,'misses'):a.validate_score(bad)
 def test_clock_preserves_contacts_and_dirty_window_rejected(self):
  mapping=[(0.,0.),(.235,.52),(.50,.68),(.795,.87),(1.,1.)]
  retimed=a.retime_score(self.s,mapping)
  for authored,actual in mapping:
   t=27+11*actual
   self.assertAlmostEqual(a.phase(retimed,t),authored,places=7)
  with self.assertRaises(ValueError):a.retime_score(self.s,[(0.,0.),(.4,.8),(.6,.6),(1.,1.)])
 def test_fall_is_free_then_continuous_surface_ownership(self):
  puri=self.s['pieces']['loose-puri']
  self.assertEqual(self.s['actors']['adult']['contacts']['near'][0]['during'][1],.212)
  p0=a.anchor(self.s,'loose-puri',.212);p1=a.anchor(self.s,'loose-puri',.235)
  self.assertGreater(p1[1]-p0[1],14)
  self.assertTrue(a.sample(puri['visible'],.234999,True)[0]);self.assertFalse(a.sample(puri['visible'],.235,True)[0])
  self.assertEqual(a.sample(self.s['pieces']['lunchbox']['variant'],.235,True),('o1',))
  # Physical contact hand on actual left edge earlier; right-side deposit follows separately.
  self.assertLess(p1[0],a.anchor(self.s,'lunchbox',.235)[0]);self.assertGreater(a.anchor(self.s,'serving-spoon',.5)[0],a.anchor(self.s,'lunchbox',.5)[0])
  self.assertEqual(a.sample(self.s['pieces']['serving-spoon']['variant'],.53,True),('0',))
 def test_controller_ignores_shot_start_cut(self):
  pr={'cast':self.cast,'props':self.defs,'sets':{'corridor':{'kind':'room'}},'performances':{'tiffin':self.s},'_project_dir':str(SK/'examples/physical-workshop')}
  self.sh['camera']=[.51,.63,2.]
  second={**self.sh,'start':31.,'end':35.}
  # Same stage, same camera and same master time on two distinct shot boundaries -> same pixels.
  self.assertEqual(render_frame(pr,self.sh,32.,240,136,0.).tobytes(),render_frame(pr,second,32.,240,136,0.).tobytes())
 def test_project_preflight_flags_broken_cast_block_and_missing_art(self):
  p={'props':copy.deepcopy(self.defs),'cast':self.cast,'performances':{'tiffin':self.s}}
  sh={**self.sh,'id':'unit-hero'};root=SK/'examples/physical-workshop'
  a.validate_project(p,[sh],root)
  bad=copy.deepcopy(sh);bad['actors']['adult']['x']=.12
  with self.assertRaisesRegex(ValueError,'out of reach'):a.validate_project(p,[bad],root)
  bad=copy.deepcopy(sh);del bad['items']['lunchbox']
  with self.assertRaisesRegex(ValueError,'unstaged'):a.validate_project(p,[bad],root)
  p['props']['serving-spoon']['variants']['3']='../not-allowed.png'
  with self.assertRaisesRegex(ValueError,'project-relative'):a.validate_project(p,[sh],root)
 def test_new_assets_complete_no_user_paths(self):
  for d in self.defs.values():
   for rel in [d['image'],*d.get('variants',{}).values()]:
    self.assertFalse(Path(rel).is_absolute());self.assertTrue((SK/'examples/physical-workshop'/rel).is_file())
if __name__=="__main__":unittest.main()
