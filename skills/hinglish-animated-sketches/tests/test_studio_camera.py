import copy
import sys
import tempfile
import unittest
from PIL import Image
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from studio_camera import plan_camera,safe_contains,viewport,FramingError,_snapshot
from sketch_render import render_frame

P={'cast':{'a':{'style':'bun'},'b':{'style':'crop','build':'tall'}},'props':{'ledger':{'kind':'book','size':67}},'fps':24}
def scene():
    return {'id':'counter','start':1.,'end':1.5,'actors':{'a':{'x':.35,'y':.88},'b':{'x':.65,'y':.9}},'items':{'ledger':{'x':.53,'y':.83}},'keys':[]}
class CameraTests(unittest.TestCase):
    def test_two_shot_vs_reaction_render(self):
        s=scene(); saved=copy.deepcopy(s)
        a=plan_camera(P,s,'two-shot');b=plan_camera(P,s,'reaction',['a'])
        self.assertTrue(a['safe'] and b['safe'])
        self.assertGreater(b['min_subject_fraction'],a['min_subject_fraction'])
        for res in a,b:
            self.assertTrue(safe_contains(viewport(res['patch']['camera'],16/9),res['target_box'],res['safe_fraction']))
            self.assertEqual(render_frame(P,dict(s,**res['patch']),1.2,320,180,0).size,(320,180))
        self.assertEqual(s,saved)
    def test_portrait_and_unreadable_wide(self):
        s=scene();res=plan_camera(P,s,'reaction',['a'],aspect=9/16)
        self.assertEqual(render_frame(P,dict(s,**res['patch']),1.2,180,320,0).size,(180,320))
        with self.assertRaises(FramingError):plan_camera(P,s,'wide',aspect=9/16)
    def test_counter_insert_is_deliberate_and_shows_entire_book(self):
        s=scene()
        for aspect in (16/9,9/16):
            v=plan_camera(P,s,'insert',props=['ledger'],aspect=aspect)
            self.assertTrue(safe_contains(v['viewport'],v['target_box'],v['safe_fraction']))
            # The editor may exclude either by height or by the left/right cut.
            x,y,r,d=v['viewport']
            for u in (0.,.5,1.):
                hs,_,_=_snapshot(P,s,u,(),('ledger',),'insert')
                for a,b,c,e in hs.values():
                    self.assertTrue(c<=x or a>=r or e<=y or b>=d)
    def test_rig_and_keys_move_result_not_just_zoom_preset(self):
        s=scene();a=plan_camera(P,s,'reaction',['a'])
        s['keys']=[{'at':.62,'actors':{'a':{'scale':1.25,'x':.4,'pose':'recoil'}}}]
        b=plan_camera(P,s,'reaction',['a']);self.assertNotEqual(a['patch'],b['patch']);self.assertGreater(b['samples'],12)
        s['actors']['a']['scale']=3
        with self.assertRaisesRegex(FramingError,'reblock|Reblock'):plan_camera(P,s,'reaction',['a'])
    def test_not_yet_visible_requires_a_cut(self):
        s=scene();s['keys']=[{'at':.7,'items':{'ledger':{'visible':False}}}]
        with self.assertRaisesRegex(FramingError,'hidden'):plan_camera(P,s,'insert',props=['ledger'])
    def test_asymmetric_painted_head_and_identity_scale(self):
        s=scene()
        with tempfile.TemporaryDirectory() as temp:
            im=Image.new('RGBA',(20,12),(0,0,0,0));im.paste((55,48,75,255),(1,1,19,11));im.save(Path(temp)/'head.png')
            d={'skin':'#aa7053','hair':'#382b3b','shirt':'#e8bb63','pants':'#28585c','accent':'#397e7b','identity':{'schema':1,'age':'child','height_cm':119,'jaw':'round','haircut':'coils','outfit':'dungarees','frame':'compact','accessory':'none'},
               'face_plates':{'three-quarter':{'image':'head.png','bounds':[-43,-45,38,35]}}}
            p={**P,'_project_dir':temp,'cast':{**P['cast'],'a':d}}
            result=plan_camera(p,s,'reaction',['a'],aspect=9/16)
            self.assertTrue(result['safe'])
            self.assertEqual(render_frame(p,dict(s,**result['patch']),1.1,180,320,0).size,(180,320))
    def test_unknown_subject_and_unstaged_handoff(self):
        s=scene()
        with self.assertRaises(FramingError):plan_camera(P,s,'reaction',['c'])
        s['items']['ledger']={'holder':'a'};s['keys']=[{'at':.5,'items':{'ledger':{'holder':'b'}}}]
        with self.assertRaisesRegex(FramingError,'handoff'):plan_camera(P,s,'insert',props=['ledger'])
if __name__=='__main__':unittest.main()
