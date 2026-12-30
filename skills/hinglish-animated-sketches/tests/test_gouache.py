"""Gouache drawings are original, reusable layer substitutions on the common rig."""
import copy,json,sys,unittest
from pathlib import Path
from PIL import Image, ImageChops
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from renderer import gouache,puppets
from renderer.paper import Canvas
from series_cast import make_series,series_cast
from ink_model_check import panel
class TestPaint(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brief=json.loads((ROOT/'examples/ink-workshop/brief.json').read_text())
        cls.bible=make_series(cls.brief);cls.cast=series_cast(cls.bible)
    def test_reproducible_portable_cast(self):
        self.assertEqual(self.cast,json.loads((ROOT/'examples/ink-workshop/cast.json').read_text()))
        q=copy.deepcopy(self.brief);q['characters'][0]['art_style']='fancy'
        with self.assertRaises(ValueError):make_series(q)
    def test_render_performance_changes_without_changed_identity(self):
        state={'mood':'smug','look':'left'};d=self.cast['kid']
        a=panel(d,state,100,90);b=panel(d,state,100,90)
        self.assertEqual(a.tobytes(),b.tobytes())
        c=panel(d,{'mood':'panic','look':'up'},100,90)
        self.assertIsNotNone(ImageChops.difference(a,c).getbbox())
    def test_rear_face_is_quiet_and_view_is_real(self):
        d=self.cast['adult']
        a=panel(d,{'view':'rear','mood':'panic','_viseme':'open'},160,150)
        b=panel(d,{'view':'rear','mood':'smug','_viseme':'closed'},160,150)
        self.assertEqual(a.tobytes(),b.tobytes())
        c=panel(d,{'view':'profile'},160,150)
        self.assertIsNotNone(ImageChops.difference(a,c).getbbox())
    def test_distinct_ink_silhouettes_and_new_ids(self):
        def hull(d):
            p=d['identity'];return gouache.head_art('rear',p['jaw'],p['haircut'],'#ad7d63','#322e34','#dcab6b','none','adult').getchannel('A').point(lambda x:255 if x>120 else 0)
        a,b,c=(hull(self.cast[n]) for n in ('adult','kid','aunt'))
        for x,y in ((a,b),(b,c),(a,c)):
            self.assertGreater(ImageChops.difference(x,y).histogram()[-1],500)
        # Changing an actor's ID is not used to pick a fixed cartoon puppet.
        d=copy.deepcopy(self.cast['aunt']);d['name']='Completely new actor'
        ref=panel(self.cast['aunt'],{'pose':'point'},120,120)
        self.assertEqual(ref.tobytes(),panel(d,{'pose':'point'},120,120).tobytes())
    def test_wrist_is_unchanged_when_painted(self):
        d=self.cast['aunt'];s={'pose':'guard','near_hand':'pinch','scale':1.1,'x':.4,'y':.8}
        r=puppets.rig(s,d,.25,2,0);puppets.position_hand(r,'near',(425,317));before=puppets.hand(r)
        c=Canvas(Image.new('RGB',(540,300),'#e1c69b'));puppets.draw(c,d,s,r,.25,2,0)
        self.assertEqual(before,puppets.hand(r));self.assertAlmostEqual(before[0],425)
        self.assertAlmostEqual(before[1],317)
        # Compact near-arm bend lives on the near side, never across sternum.
        j=gouache.arm_joint((25,-164),(10,-128),True,'guard')
        self.assertGreater(j[0],25);self.assertGreater(j[1],-160)
    def test_shadow_preserves_floor_detail_and_offstage_crop(self):
        floor=Image.new('RGB',(1000,560),'#ae896e');im=floor.copy()
        s={'pose':'rest','x':.5,'y':.8};r=puppets.rig(s,self.cast['adult'],0,1,0)
        c=Canvas(im);gouache.contact_shadow(c,r)
        self.assertIsNotNone(ImageChops.difference(floor,im).getbbox())
        x=round(r['world_x']);y=round(.8*im.height)
        self.assertGreater(im.getpixel((x,y))[0],115)
        c2=Canvas(Image.new('RGB',(170,100)),(300,10,340,35))
        puppets.draw(c2,self.cast['adult'],s,r,.5,1,0)
if __name__=='__main__':unittest.main()
