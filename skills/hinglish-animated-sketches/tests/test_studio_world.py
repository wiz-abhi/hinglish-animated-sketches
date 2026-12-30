"""Offline environment generation acceptance tests; no network or reference art."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from PIL import Image, ImageChops

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import studio_world as sw

class WorldTest(unittest.TestCase):
    def test_real_sets_and_maps(self):
        with tempfile.TemporaryDirectory() as work:
            paths=[]
            for kind in sw.DRAW:
                out=Path(work)/kind
                meta=sw.create_world(out,kind,seed=18)
                self.assertEqual(meta,json.loads((out/"world.json").read_text()))
                self.assertIn("floor_pickup",meta["anchors"])
                for x,y in list(meta["anchors"].values())+meta["stage"]["walkable_polygon"]:
                    self.assertTrue(0<=x<=1 and 0<=y<=1)
                with Image.open(out/"background.png") as bg, Image.open(out/"foreground.png") as fg, Image.open(out/"preview.png") as preview:
                    self.assertEqual(bg.size,sw.SIZE);self.assertEqual(fg.size,sw.SIZE)
                    self.assertEqual(bg.mode,"RGB");self.assertEqual(fg.mode,"RGBA")
                    self.assertEqual(fg.getchannel("A").getextrema(),(0,255))
                    self.assertNotEqual(bg.tobytes(),preview.tobytes())
                paths.append(hashlib.sha256((out/"background.png").read_bytes()).hexdigest())
                with self.assertRaises(FileExistsError): sw.create_world(out,kind,seed=99)
                self.assertEqual(paths[-1],hashlib.sha256((out/"background.png").read_bytes()).hexdigest())
            self.assertEqual(len(set(paths)),3)
    def test_actual_camera_occlusion(self):
        from sketch_render import render_frame
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"shop"
            sw.create_world(out,"stationery-shop",seed=18)
            project={"_project_dir":str(out),"cast":{"actor":{"skin":"#B8734B","hair":"#262D3A","shirt":"#E5AC4E","pants":"#344960","accent":"#88474F","style":"curls","build":"slim","glasses":False}},
                     "sets":{"shop":{"background":"background.png","foreground":"foreground.png"}}}
            flat={**project,"sets":{"shop":{"background":"background.png"}}}
            for cam in ([.5,.5,1],[.74,.68,2]):
                shot={"start":0,"end":1,"scene":"shop","camera":cam,"actors":{"actor":{"x":.84,"y":.92,"scale":1.4,"pose":"rest"}}}
                empty={**shot,"actors":{}}
                clean=render_frame(project,empty,.5,640,360,0)
                covered=render_frame(project,shot,.5,640,360,0)
                bare=render_frame(flat,empty,.5,640,360,0)
                exposed=render_frame(flat,shot,.5,640,360,0)
                actor=ImageChops.difference(exposed,bare)
                overlay=ImageChops.difference(clean,bare)
                occluded=ImageChops.difference(covered,clean)
                def pixels(im):
                    return im.get_flattened_data() if hasattr(im,"get_flattened_data") else im.getdata()
                hidden=visible=0
                for a,c,o in zip(pixels(actor),pixels(overlay),pixels(occluded)):
                    if max(a)>30 and max(c)>25 and max(o)<4:hidden+=1
                    if max(a)>30 and max(c)<3 and max(o)>30:visible+=1
                self.assertGreater(hidden,200)
                self.assertGreater(visible,200)
    def test_seed_and_lighting(self):
        a,fa,ma=sw.make_layers("stationery-shop",seed=2)
        b,fb,mb=sw.make_layers("stationery-shop",seed=2)
        c,fc,mc=sw.make_layers("stationery-shop",seed=3,lighting="dusk")
        self.assertEqual(a.tobytes(),b.tobytes())
        self.assertEqual(fa.tobytes(),fb.tobytes())
        self.assertEqual(ma,mb)
        self.assertNotEqual(a.tobytes(),c.tobytes())
        self.assertEqual(ma["anchors"],mc["anchors"])
        self.assertEqual(fa.getchannel("A").getextrema(),fc.getchannel("A").getextrema())
    def test_bad_input(self):
        for kind,seed,light in [("spaceship",1,"day"),("classroom",1,"invalid"),("classroom",False,"day")]:
            with self.assertRaises(ValueError): sw.make_layers(kind,seed,light)
if __name__=="__main__":unittest.main()
