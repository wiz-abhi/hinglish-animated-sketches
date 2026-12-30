"""Articulated anatomical hands: direct actual public renderer integration."""
import copy,json,math,sys,unittest
from pathlib import Path
from PIL import ImageChops
SK=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SK/'scripts'))
from renderer import arm_motion as m, performance as perf
from renderer.hand_art import landmarks
from renderer.puppets import rig,hand,arm_geometry
from renderer.identity_art import CUT
from sketch_render import render_frame,actor_state

class AuthoredHands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cast=json.loads((SK/'examples/ink-workshop/cast.json').read_text())
    def make(self,face='right'):
        sign=1 if face=='right' else -1
        x=lambda v:500+sign*v
        shot={'id':'test','start':0.,'end':4.,'scene':'room','actors':{'kid':{'x':.5,'y':.88,'scale':1.,'face':face,'view':'three-quarter','pose':'rest'}},
              'items':{'puri':{'x':.5,'y':.6}},'performance':'grasp','camera':[.5,.59,2.]}
        arm={'angle':[[0,-90],[.2,-30],[.4,0],[.6,-80],[.8,15],[1,80]],
             'closure':[[0,.25],[.15,0],[.25,1],[.7,1],[.85,0],[1,.25]],
             'pinch':[[0,0],[.25,1],[.7,1],[.85,0],[1,0]],
             'roll':[[0,1],[.2,1],[.6,-.5],[1,1]],
             'elbow':[[0,25,30],[.4,0,43],[.6,-25,20],[1,25,30]]}
        # Material point rather than wrist. Independent torso breathing can't
        # slide actual drawn pad off the material point.
        p={'start':0,'end':4,'pieces':{'puri':{'anchor':[[0,x(72),365],[.25,x(72),365],[.5,x(70),330],[.7,x(12),331],[1,x(12),331]],
                'sockets':{'rim':[[0,-sign*13,0]]}}},
            'actors':{'kid':{'arms':{'near':arm},'contacts':{'near':[{'during':[.25,.7],'piece':'puri','socket':'rim','grasp':True}]},
                                 'front_arms':{'near':[[.25,.7]]}}}}
        # Build exact free-wrist endpoints using the same art contact reported
        # by the API; deliberately hold actual nonzero path through shoulder.
        r=rig(shot['actors']['kid'],self.cast['kid'],0,0,0)
        k=[]
        for u,xx,yy in [(0,14,352),(.13,-8,349),(.25,0,0),(.7,0,0),(.86,-13,367),(1,12,365)]:
            if u in (.25,.7):
                m.drive_arm(r,'near',arm,u);xx,yy=m.grip_wrist(r,'near',perf.socket(p,'puri','rim',u))
            else:xx=x(xx)
            k.append([u,xx,yy])
        arm['wrist']=k
        pr={'cast':self.cast,'props':{'puri':{'image':'art/puri.png','size':30}},'sets':{'room':{}},'performances':{'grasp':p},'_project_dir':str(SK/'examples/physical-workshop')}
        return pr,shot,p
    def test_smooth_authored_breakdown_does_not_stop_or_overshoot(self):
        keys=[[0,0],[.3,10],[.6,20],[1,20]];e=1e-5
        v=(m.sample_curve(keys,.3+e)[0]-m.sample_curve(keys,.3-e)[0])/(2*e)
        self.assertGreater(v,10)
        self.assertEqual(m.sample_curve(keys,.7),(20.,))
        self.assertLess(max(m.sample_curve(keys,i/100)[0] for i in range(101)),20.001)
    def test_actual_mirrored_grasp_and_cut(self):
        for face in ('right','left'):
            pr,shot,p=self.make(face);perf.validate_project(pr,[shot],Path(pr['_project_dir']))
            for i in range(24,68):
                t=i/24.;u=perf.phase(p,t);s=actor_state(shot,'kid',u);r=rig(s,self.cast['kid'],t,0,0)
                perf.drive(p,'kid',s,r,t)
                wrist=hand(r,'near');delta=m.grip_offset(r,'near')
                actual=tuple(a+b for a,b in zip(wrist,delta))
                self.assertLess(math.dist(actual,perf.socket(p,'puri','rim',u)),1e-7)
            a=render_frame(pr,shot,1.5,480,270,0.)
            b=render_frame(pr,{**shot,'start':1.,'end':2.},1.5,480,270,0.)
            self.assertEqual(a.tobytes(),b.tobytes())
            old=copy.deepcopy(pr);del old['performances']['grasp']['actors']['kid']['arms'];old['performances']['grasp']['actors']['kid']['contacts']['near'][0].pop('grasp')
            self.assertIsNotNone(ImageChops.difference(a,render_frame(old,shot,1.5,480,270,0.)).getbbox())
    def test_no_flip_at_shoulder_and_exact_near_far(self):
        for side in ('near','far'):
            r=rig({'face':'right'},self.cast['kid'],0.,0,0);m.drive_arm(r,side,{'angle':[[0,-20],[1,-20]],'closure':[[0,1],[1,1]],'pinch':[[0,1],[1,1]]},.2)
            pts=[arm_geometry(r,{},side,(0,0),(x,36),self.cast['kid']) for x in (-.001,0,.001)]
            self.assertLess(math.dist(pts[0],pts[-1]),.02)
            offset=landmarks(1,0,1,1,-20,side,1)['contact']
            self.assertGreater(offset[0],0)
    def test_optional_round_join_keeps_true_wrist_and_cut(self):
        pr,shot,p=self.make()
        old=render_frame(pr,shot,1.35,480,270,0.)
        p['actors']['kid']['round_arms']=True
        perf.validate_project(pr,[shot],Path(pr['_project_dir']))
        new=render_frame(pr,shot,1.35,480,270,0.)
        self.assertIsNotNone(ImageChops.difference(old,new).getbbox())
        self.assertEqual(new.tobytes(),render_frame(pr,shot,1.35,480,270,0.).tobytes())
        t=1.35;u=perf.phase(p,t);state=actor_state(shot,'kid',u)
        r=rig(state,self.cast['kid'],t,0,0);perf.drive(p,'kid',state,r,t)
        want=perf.socket(p,'puri','rim',u);w=hand(r,'near');delta=m.grip_offset(r,'near')
        self.assertLess(math.dist(tuple(x+y for x,y in zip(w,delta)),want),1e-8)
        p['actors']['kid']['round_arms']=False
        self.assertEqual(old.tobytes(),render_frame(pr,shot,t,480,270,0.).tobytes())
        p['actors']['kid']['round_arms']='yes'
        with self.assertRaisesRegex(ValueError,'must be boolean'):
            perf.validate_project(pr,[shot],Path(pr['_project_dir']))
    def test_validator_flags_material_release_and_angle(self):
        pr,shot,p=self.make()
        p['actors']['kid']['arms']['near']['wrist'][2][1]+=12
        with self.assertRaisesRegex(ValueError,'discontinuity'):perf.validate_project(pr,[shot],Path(pr['_project_dir']))
        pr,shot,p=self.make()
        p['actors']['kid']['arms']['near']['angle'][1][1]+=370
        with self.assertRaisesRegex(ValueError,'angle jump'):perf.validate_score(p)
    def test_validator_flags_free_key_out_of_reach(self):
        pr,shot,p=self.make();p['actors']['kid']['arms']['near']['wrist'][1][1]=900
        with self.assertRaisesRegex(ValueError,'out of reach'):perf.validate_project(pr,[shot],Path(pr['_project_dir']))
if __name__=='__main__':unittest.main()
