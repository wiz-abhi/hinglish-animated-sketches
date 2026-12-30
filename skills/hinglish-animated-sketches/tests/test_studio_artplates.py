import tempfile,sys,unittest,json,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from studio_artplates import prepare_plate,create_plate

class ArtplateTests(unittest.TestCase):
    def setUp(self):
        self.layout={"name":"original scene","provenance":{"source":"original-authored","description":"test-owned shapes"},
                     "walkable_polygon":[[.2,.7],[.8,.7],[.8,.95],[.2,.95]],
                     "anchors":{"counter":[.7,.8]},
                     "occlusion_polygons":{"counter":[[.65,.7],[.9,.7],[.9,.95],[.65,.95]]},
                     "cameras":{"wide":[.5,.5,1],"insert":[.75,.75,2]}}
    def test_registered_pixels_and_alpha(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"original.png"
            im=Image.new("RGB",(640,360),"#b0cfb3")
            ImageDraw.Draw(im).rectangle((416,252,576,342),fill="#855d37")
            im.save(p)
            bg,fg,meta=prepare_plate(p,self.layout)
            self.assertEqual(bg.size,(1280,720))
            self.assertEqual(fg.getpixel((930,560))[3],255)
            self.assertEqual(fg.getpixel((10,10))[3],0)
            self.assertIsNone(ImageChops.difference(Image.alpha_composite(bg.convert("RGBA"),fg).convert("RGB"),bg).getbbox())
            self.assertEqual(meta["source_sha256"],hashlib.sha256(p.read_bytes()).hexdigest())
            out=Path(d)/"registered"
            create_plate(p,self.layout,out)
            self.assertEqual(json.loads((out/"world.json").read_text())["foreground_mode"],"registered-master-matte")
            self.assertTrue((out/"layout-preview.png").is_file())
            with self.assertRaises(FileExistsError):create_plate(p,self.layout,out)
    def test_explicit_crop_and_bad_input(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"master.png"
            Image.new("RGB",(800,600),"#aa5544").save(p)
            with self.assertRaisesRegex(ValueError,"16:9"):prepare_plate(p,self.layout)
            bg,*_=prepare_plate(p,{**self.layout,"crop":[0,.125,1,.875]})
            self.assertEqual(bg.size,(1280,720))
            for broken in [{"anchors":{"counter":[1.2,.8]}},{"occlusion_polygons":{"x":[[.5,.5],[.5,.5],[.5,.5]]}},{"provenance":{"source":"unknown"}}]:
                with self.assertRaises(ValueError):prepare_plate(p,{**self.layout,**broken})
    def test_no_silent_transparency(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"transparent.png";Image.new("RGBA",(640,360),(0,0,0,0)).save(p)
            with self.assertRaises(ValueError):prepare_plate(p,self.layout)
if __name__=="__main__":unittest.main()
