"""Portable authoring exercise: state and actual close-range render smoke."""
import hashlib, math, subprocess, sys, tempfile, unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from sketch import load_project
from sketch_render import render_frame,actor_state,index_color
from renderer import performance,puppets
from renderer.identity_art import CUT

class HalfBiscuit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.dest=Path(cls.temp.name)/'new-half'
        subprocess.run([sys.executable,str(ROOT/'examples/half-a-biscuit/build.py'),str(cls.dest)],check=True,cwd=cls.temp.name)
        _,cls.p,_,_,cls.shots,_,_=load_project(str(cls.dest),strict=True)
        cls.score=cls.p['performances']['half-action']
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_locked_story_and_material_instants(self):
        p=self.p;self.assertEqual(p['audio_mode'],'silent');self.assertEqual(p['duration'],15);self.assertEqual(len(self.shots),4)
        pieces=self.score['pieces']
        state=lambda piece,t: performance.place(self.score,piece,t,p['props'][piece])[0]
        self.assertTrue(state('whole',3.24));self.assertFalse(state('whole',3.25))
        self.assertTrue(state('big',3.25));self.assertTrue(state('tiny',3.25))
        self.assertTrue(state('big',8.9));self.assertFalse(state('big',9.15));self.assertTrue(state('tiny',14.9))
        for actor,perf in self.score['actors'].items():
            self.assertEqual(set(perf['arms']),{'near','far'})
            for groups in perf['contacts'].values():
                self.assertTrue(all(g.get('grasp') for g in groups))
        give=self.score['actors']['owner']['contacts']['near'][1]['during']
        take=self.score['actors']['friend']['contacts']['near'][0]['during']
        self.assertLess(take[0],give[1])
        take_back=self.score['actors']['owner']['contacts']['near'][2]['during']
        self.assertLess(take_back[0],take[1])

    def test_actual_grips_and_frames(self):
        p=self.p;stage=dict(p,_project_dir=str(self.dest));digests=set()
        from renderer.arm_motion import grip_wrist
        for t in (1.5,3.29,5.1,7.6,8.4,8.9,11.8,14.9):
            sh=next(s for s in self.shots if s['start']<=t<s['end'])
            im=render_frame(stage,sh,t,512,288,0)
            self.assertEqual(im.size,(512,288));digests.add(hashlib.sha256(im.tobytes()).digest())
            for name,a in self.score['actors'].items():
                s=actor_state(sh,name,(t-sh['start'])/(sh['end']-sh['start']))
                r=puppets.rig(s,p['cast'][name],t,index_color(name)%997,0.)
                performance.drive(self.score,name,s,r,t)
                for side,contacts in a['contacts'].items():
                    for g in contacts:
                        u=t/15
                        if g['during'][0]<=u<=g['during'][1]:
                            target=performance.socket(self.score,g['piece'],g['socket'],u)
                            self.assertLess(math.dist(puppets.hand(r,side),grip_wrist(r,side,target)),1e-6)
        self.assertEqual(len(digests),8)
if __name__=='__main__':unittest.main()
