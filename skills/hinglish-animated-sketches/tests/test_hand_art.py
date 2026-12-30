import unittest,sys
from pathlib import Path
from PIL import Image,ImageChops
from math import hypot
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from renderer import hand_art as hand
from renderer.paper import Canvas

class TestHandArt(unittest.TestCase):
    def test_contact_pinches_exact(self):
        for side in ('near','far'):
            for roll in (-1,0,1):
                for scale in (.8,1.42,2):
                    for angle in (-270,-45,0,90,180,290):
                        ofs=hand.contact_offset(1,0,1,roll,angle,side,scale)
                        self.assertAlmostEqual(hypot(*ofs),13.8*scale)
        pair=hand.landmarks(1,0,1,1,0,'near',1)
        self.assertEqual(pair['contact'],(13.8,0.0))
        self.assertEqual(pair['digits'][0][-1],(13.8,-1.9))
        self.assertEqual(pair['digits'][-1][-1],(13.8,1.9))
    def test_chirality_angle_wrap_and_breakdowns(self):
        a=hand.landmarks(.3,0,.2,1,180,'near',1.2)
        b=hand.landmarks(.3,0,.2,1,-180,'near',1.2)
        for a,b in zip(sum(a['digits'],()),sum(b['digits'],())):
            self.assertLess(hypot(a[0]-b[0],a[1]-b[1]),1e-8)
        a,b=[hand.landmarks(.2,0,.2,1,0,k,1)['digits'] for k in ('near','far')]
        for a,b in zip(sum(a,()),sum(b,())):
            self.assertAlmostEqual(a[0],b[0]);self.assertAlmostEqual(a[1],-b[1])
        prev=None
        for f in range(121):
            u=f/120
            lm=hand.landmarks(u,0,u,1-2*u,40+30*u,'near',1.2)
            points=sum(lm['digits'],())
            if prev:
                self.assertLess(max(hypot(x-a,y-b) for (x,y),(a,b) in zip(points,prev)),1)
            prev=points
            self.assertEqual(lm['wrist'],(0.,0.))
    def test_render_palm_edge_back_are_distinct_and_attached(self):
        images=[]
        for roll in (1.,0.,-1.):
            im=Image.new('RGB',(160,160),'#dfcaad');c=Canvas(im,(-20,-20,20,20))
            r={'base':1.,'P':lambda x:x}
            hand.draw_hand(c,r,'near',(0.,0.),0.,.32,0.,.70,roll,'#b87a56',1)
            self.assertNotEqual(im.getpixel((80,80)),(223,202,173))
            images.append(im)
        for a,b in zip(images,images[1:]):
            self.assertIsNotNone(ImageChops.difference(a,b).getbbox())
        with self.assertRaises(ValueError):hand.contact_offset(.5,0.,2.,1.,0.,'near',1.)
if __name__=='__main__':unittest.main()
