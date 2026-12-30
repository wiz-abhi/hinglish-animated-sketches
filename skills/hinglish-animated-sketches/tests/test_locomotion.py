"""Exercise actual draw geometry, not merely counters on the gait sampler."""
import math
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import sketch_render as sr
from renderer import puppets
from renderer.paper import W,H,Canvas

def stage(mode="walk", direction="right", scale=1., build="slim"):
    lo,hi=(.24,.76) if direction=="right" else (.76,.24)
    return ({"cast":{"A":{"build":build}}, "sets":{"shop":{"kind":"shop"}}},
            {"scene":"shop","start":0,"end":4,"actors":{"A":{"x":lo,"y":.84,"scale":scale,"face":direction,"gait":mode}},
             "keys":[{"at":.70,"actors":{"A":{"x":hi}}},{"at":1.,"actors":{"A":{"x":hi}}}],
             "camera":[.36,.63,1.45],"camera_to":[.65,.59,1.62]})

def grip_scene(scale=1., far=False):
    a,b=.32,.32+(.162*scale if not far else .54)
    return ({"cast":{"A":{},"B":{}},"props":{"parcel":{"kind":"book","size":52}}},
            {"start":0,"end":2,"actors":{"A":{"x":a,"scale":scale,"pose":"present"},
                                         "B":{"x":b,"scale":scale,"pose":"present","face":"left"}},
             "items":{"parcel":{"holder":"A","grip_mode":"locked"}},
             "keys":[{"at":.5,"actors":{"B":{"x":b,"pose":"present"}},"items":{"parcel":{"holder":"B"}}},{"at":1.,
                   "actors":{"B":{"pose":"guard","x":b+.05*scale}}}]})

class MotionTest(TestCase):
    def test_material_contacts_reconstructed_after_moving_camera(self):
        # Invert the current Canvas transform on actual heel/toe vertices from the
        # renderer call, independently of root path reconstruction. Verify stationary
        # support and airborne clearance; merely translating feet fails this test.
        real_poly=Canvas.poly
        for mode,face,sc,build in (("walk","right",1.,"slim"),("walk","left",.74,"round"),
                                  ("run","right",.82,"tall"),("run","left",1.15,"stocky")):
            p,shot=stage(mode,face,sc,build);last=[None,None];per_foot=[0,0];flights=0
            for frame in range(76):
                soles=[]
                def record(c,xy,col,*args,**kwargs):
                    if col=="#38333d":
                        screen=[c.p(pt) for pt in xy]
                        ground=shot["actors"]["A"]["y"]*H
                        heel,toe=screen[5],screen[4]
                        # Pixel-space nearest-neighbour + back-projection gives a true one-pixel allowance.
                        world=lambda v:(round(v[0])/c.sx+c.x0, round(v[1])/c.sy+c.y0)
                        soles.append((world(heel),world(toe),ground,1./min(c.sx,c.sy)))
                    return real_poly(c,xy,col,*args,**kwargs)
                with patch.object(Canvas,"poly",record):
                    sr.render_frame(p,shot,frame/24,320,180,0)
                self.assertEqual(len(soles),2)
                airborne=0
                for i,(heel,toe,floor,unit) in enumerate(soles):
                    active={n:pt for n,pt in enumerate((heel,toe)) if abs(pt[1]-floor)<.55*unit}
                    if not active:airborne+=1
                    if last[i]:
                        prior,old_unit=last[i]
                        common=set(prior)&set(active)
                        for n in common:
                            # A landing/liftoff can round onto the floor before/after
                            # true contact. Real stance anchors must settle for multiple
                            # frames; reject large creep even with raster quantisation.
                            self.assertLess(abs(active[n][0]-prior[n][0]),unit+old_unit+1.5)
                        per_foot[i]+=bool(common)
                    last[i]=(active,unit)
                flights+=airborne==2
            self.assertGreater(min(per_foot),24)
            if mode=="walk":self.assertEqual(flights,0)
            else:self.assertGreater(flights,0)
    def test_stop_pose_keys_and_wrong_way(self):
        p,s=stage();s["keys"].insert(0,{"at":.4,"actors":{"A":{"pose":"guard"}}})
        x=sr.actor_state(s,"A",.4)["x"]
        p,s2=stage();self.assertEqual(x,sr.actor_state(s2,"A",.4)["x"])
        for u in (.7,.72,.81,.99,1):
            a=sr.actor_state(s,"A",u);self.assertNotIn("_travel",a);self.assertEqual(a["x"],.76)
        s["actors"]["A"]["face"]="left"
        with self.assertRaisesRegex(ValueError,"facing"):sr.render_frame(p,s,0,160,90,0)
    def test_shoe_pivot_geometry_is_continuous_and_feet_do_not_clip(self):
        from renderer.locomotion import solve
        for mode in ("walk","run"):
            for D in (4.,57.,476.):
                old=None
                for i in range(1601):
                    d=D*i/1600
                    feet,*_=solve((mode,D,i/1600),1.,1.)
                    curr=[]
                    for side in (0,1):
                        foot=feet[side]
                        heel,toe=[foot.point(x,0) for x in (-10,18)]
                        self.assertLessEqual(max(heel[1],toe[1]),1e-8)
                        curr.append(tuple((d+x,y) for x,y in (heel,toe)))
                        if old:
                            for j in (0,1):self.assertLess(math.dist(curr[side][j],old[side][j]),2.4)
                    old=curr
    def test_actual_locked_grip_and_bad_reach(self):
        for sc in (.62,1.,1.25):
            p,s=grip_scene(sc); grip=[];hands={}
            original=sr.draw
            def record(c,design,state,r,t,seed,level):
                hands[state["face"] if "face" in state else "right"]=puppets.hand(r)
                return original(c,design,state,r,t,seed,level)
            with patch.object(sr,"draw",record),patch.object(sr,"draw_prop",lambda c,x,y,*args:grip.append((x,y))):
                for n in range(49):
                    sr.render_frame(p,s,n/24,240,135,0)
                    self.assertLess(math.dist(grip[-1],hands["right" if n<24 else "left"]),1e-9)
                    if n==24:self.assertLess(math.dist(hands["left"],hands["right"]),1e-9)
            self.assertLess(math.dist(grip[23],grip[24]),1.5)
        p,s=grip_scene(far=True)
        with self.assertRaisesRegex(ValueError,"out of reach"):sr.render_frame(p,s,.7,160,90,0)
