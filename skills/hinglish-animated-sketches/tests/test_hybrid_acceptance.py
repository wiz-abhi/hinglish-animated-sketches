"""Independent end-to-end drawing-contract acceptance for keyed arms.

Exercise actual renderer callbacks, both art paths, alternate facing/hand,
material contact/release, repaint, anchor parity and cut continuity. Geometry
of known targets is explicit; not a perceptual/anatomical quality grade.
"""
import copy
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from renderer import hand_art, performance, puppets
from renderer.identity_art import CUT
from sketch_render import index_color, render_frame
import sketch_render

CAST=json.loads((ROOT/'examples/ink-workshop/cast.json').read_text(encoding='utf8'))

def exercise(face, side, art='gouache'):
    actor='adult' if art=='gouache' else 'kid'
    design=copy.deepcopy(CAST[actor]);design['art_style']=art
    state={'x':.5,'y':.88,'face':face,'pose':'rest'}
    r=puppets.rig(state,design,0.,index_color(actor)%997,0.)
    p=r['P']
    shoulder=(r['bw']*(21 if side=='near' else -20)*CUT[design['identity']['frame']][0],-170)
    # deliberately crosses the shoulder; still the same anatomical hand.
    idle=p((shoulder[0]-16,-133))
    reach=p((shoulder[0]+32,-148))
    release=p((shoulder[0]+46,-143))
    # Exact contact established independently below using actual art call.
    width=CUT[design['identity']['frame']][2]
    scale=(1.42*min(1.08,width) if art=='gouache' else
           1.15*(1.11 if design['identity']['age']=='child' else 1.)*
           min(1.13,width*(1.07 if design['identity']['age']=='child' else 1.)))
    def material(wrist,angle,roll):
        local=hand_art.contact_offset(1,0,1,roll,angle,side,scale)
        return (wrist[0]+local[0]*r['sign']*r['base'],wrist[1]+local[1]*r['base']*r['bh'])
    a=material(reach,0,1)
    b=material(release,-30,-.5)
    score={'start':0.,'end':2.,'pieces':{
        'badge':{'anchor':[[0,*a],[.25,*a],[.75,*b],[1,*b]],
                 'sockets':{'edge':[[0,0.,0.]]} }},
      'actors':{actor:{'arms':{
          side:{'wrist':[[0,*idle],[.25,*reach],[.75,*release],[1,*idle]],
          'angle':[[0,0],[.25,0],[.75,-30],[1,0]],'closure':[[0,.25],[.25,1],[.75,1],[1,.25]],
          'point':[[0,0],[1,0]],'pinch':[[0,0],[.25,1],[.75,1],[1,0]],
          'roll':[[0,1],[.25,1],[.75,-.5],[1,1]]}},
         'contacts':{side:[{'piece':'badge','socket':'edge','during':[.25,.75],'grasp':True}]},
         'front_arms':{side:[[.25,.75]]}}}}
    shot={'id':'acceptance','start':0.,'end':2.,'scene':'room','actors':{actor:state},
          'items':{'badge':{'x':.5,'y':.5}},'camera':[.5,.58,1.7],
          'performance':'badge-try'}
    pr={'cast':{actor:design},'props':{'badge':{'kind':'card','size':25,'color':'#438956'}},
          'sets':{'room':{'kind':'room'}},'performances':{'badge-try':score},
          '_project_dir':str(ROOT)}
    return pr,shot,actor,score,a,b

class ActualDrawing(unittest.TestCase):
    def test_authored_palm_contacts_in_main_and_foreground_then_releases_mirrored(self):
        for direction,side,art in (('right','near','gouache'),('left','far','gouache'),
                                   ('right','far','ink'),('left','near','ink')):
            with self.subTest(direction=direction,side=side,art=art):
                project,shot,actor,score,a,b=exercise(direction,side,art)
                performance.validate_project(project,[shot],ROOT)
                for at in (.20,.5,.71,1.49,1.5,1.85):
                    hands=[];props=[]
                    native_hand=hand_art.draw_hand
                    native_prop=sketch_render.draw_prop
                    def observe_hand(c,r,s,w,angle_deg,closure,point,pinch,roll,skin,scale):
                        # Call the real production art and obtain its return
                        # contact offset. This fails if only a math-only path was
                        # implemented or a caller silently changes hand identity.
                        v=native_hand(c,r,s,w,angle_deg,closure,point,pinch,roll,skin,scale)
                        if s==side:
                            hands.append((r['P'](w),r['P']((w[0]+v[0],w[1]+v[1])),r['sign']))
                        return v
                    def observe_prop(c,x,y,d,tilt=0.,scale=1):
                        props.append((x,y))
                        return native_prop(c,x,y,d,tilt,scale)
                    with patch.object(hand_art,'draw_hand',side_effect=observe_hand),patch.object(sketch_render,'draw_prop',side_effect=observe_prop):
                        im=render_frame(project,shot,at,320,180,0.)
                        self.assertIsInstance(im,Image.Image)
                    self.assertEqual(len(props),1,'single material object')
                    self.assertGreaterEqual(len(hands),1,'must invoke new drawing, not legacy silhouette')
                    self.assertEqual(hands[0][2],1 if direction=='right' else -1)
                    if .5<=at<=1.5:
                        self.assertGreaterEqual(len(hands),2,'same articulated hand painted before and after object')
                        self.assertTrue(all(h==hands[0] for h in hands),'foreground repaint drift')
                        self.assertLess(math.dist(hands[0][1],props[0]),1e-7,'actual drawn pinch contact must coincide with object')
                    elif at>1.5:
                        self.assertEqual(len(hands),1,'released hand no longer repainted in front of object')
                        self.assertLess(math.dist(props[0],b),1e-7,'released object must persist')
                        self.assertGreater(math.dist(hands[0][1],b),3)
                    else:
                        self.assertLess(math.dist(props[0],a),1e-7)
                        self.assertGreater(math.dist(hands[0][1],a),3)

    def test_invalid_material_release_and_impossible_free_reach_are_rejected(self):
        project,shot,actor,score,_,_=exercise('right','near')
        perf=score['actors'][actor]['arms']['near']
        perf['wrist'][2][1]+=8
        with self.assertRaisesRegex(ValueError,'discontinuity'):
            performance.validate_project(project,[shot],ROOT)
        project,shot,actor,score,_,_=exercise('right','near')
        perf=score['actors'][actor]['arms']['near']
        # narrow free interval that falls between ordinary 25 preflight samples
        perf['wrist'].insert(1,[.003,900.,190.])
        with self.assertRaisesRegex(ValueError,'out of reach'):
            performance.validate_project(project,[shot],ROOT)

    def test_authored_hold_is_not_a_procedural_wave(self):
        project,shot,actor,score,_,_=exercise('right','near')
        spec=score['actors'][actor]
        # An actual world hold stays put through the normal breathing/head
        # micro-motion of the character. No added periodic gesture.
        wrist=spec['arms']['near']['wrist'][0][1:]
        spec['arms']['near']={'angle':[[0,95],[1,95]],
                              'wrist':[[0,*wrist],[1,*wrist]]}
        spec['contacts']={};spec['front_arms']={}
        hands=[]
        native=hand_art.draw_hand
        def observe(c,r,side,w,angle_deg,closure,point,pinch,roll,skin,scale):
            v=native(c,r,side,w,angle_deg,closure,point,pinch,roll,skin,scale)
            if side=='near':hands.append((r['P'](w),r['P']((w[0]+v[0],w[1]+v[1]))))
            return v
        with patch.object(hand_art,'draw_hand',side_effect=observe):
            for time in (0.,.29,.81,1.36,1.98):
                render_frame(project,shot,time,320,180,.7)
        self.assertEqual(len(hands),5)
        for w,v in hands:
            self.assertLess(math.dist(w,hands[0][0]),1e-9)
            self.assertLess(math.dist(v,hands[0][1]),1e-9)

    def test_cutdoes_not_reset_hand_and_object_clock(self):
        project,shot,_,_,_,_=exercise('right','near')
        t=.87
        left=render_frame(project,shot,t,320,180,0.)
        right=render_frame(project,{**shot,'id':'second','start':.75,'end':1.5},t,320,180,0.)
        self.assertEqual(left.tobytes(),right.tobytes())

    def test_pose_landmark_does_not_flip_when_wrist_crosses_shoulder(self):
        # With fixed hand art orientation, crossing the shoulder must not change
        # the relative thumb position. The near and far options have opposite
        # chirality; mirrored actor/world orientation is explicit.
        for direction,side in (('right','near'),('left','far')):
            p,shot,id,score,_,_=exercise(direction,side)
            row=score['actors'][id]['arms'][side]
            row['closure']=[[0,0],[1,0]];row['pinch']=[[0,0],[1,0]]
            row['roll']=[[0,1],[1,1]];row['angle']=[[0,0],[1,0]]
            row['wrist']=[[0,*row['wrist'][0][1:]],[1,*row['wrist'][1][1:]]]
            score['actors'][id]['contacts']={}
            previous=None
            for i in range(121):
                t=2*i/120;r=puppets.rig(shot['actors'][id],p['cast'][id],t,index_color(id)%997,0.)
                performance.drive(score,id,dict(shot['actors'][id]),r,t)
                f=r['_arm_frames'][side]
                d=hand_art.landmarks(f['closure'],f['point'],f['pinch'],f['roll'],f['angle_deg'],side,1.)
                rel=d['digits'][-1][-1]
                if previous is not None:self.assertEqual(rel,previous)
                previous=rel

if __name__=='__main__': unittest.main()
