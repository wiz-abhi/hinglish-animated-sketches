"""Proof that design state reaches pixels in the portable production path."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
from PIL import Image,ImageChops
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from series_cast import attach,make_series,series_cast,render_sheet,portrait_tile,main
from renderer import puppets,identity_art as art
from renderer.paper import Canvas
from sketch_render import render_frame

def brief():return {"series_id":"demo","characters":[{"id":"rain","name":"Rain","description":"Impatient ticket collector","age":"teen","jaw":"heart","haircut":"braid","outfit":"jacket","frame":"lanky","accessory":"studs","height_cm":159},{"id":"mohan","name":"Mohan","description":"Patient bus patrolman","age":"elder","jaw":"square","haircut":"bald","outfit":"kurta","frame":"broad","accessory":"glasses","height_cm":180,"relationships":{"rain":"neighbor"}}]}

def tile(d,vis,level,mood="neutral",view="three-quarter"):
    im=Image.new("RGB",(260,220),"#e7d9b9");s={"x":.5,"y":.9,"look":"right","_viseme":vis,"mood":mood,"view":view,"blink":False}
    r=puppets.rig(s,d,.6,42,0.);x,y=r["P"](r["head"]);cv=Canvas(im,(x-66,y-50,x+64,y+60))
    puppets.draw(cv,d,s,r,.6,42,level);return im

class Cast(unittest.TestCase):
 def setUp(self):self.doc=make_series(brief());self.d=series_cast(self.doc)["rain"]
 def test_stable_export_actor_order(self):
    b=brief();b["characters"].reverse();self.assertEqual(series_cast(self.doc),series_cast(make_series(b)))
    v=series_cast(self.doc);v["rain"]["identity"]["jaw"]="square";self.assertEqual(series_cast(self.doc)["rain"]["identity"]["jaw"],"heart")
 def test_invalid_fields_rejected(self):
    for k,v in (("height_cm",True),("age","literal"),("haircut","missing"),("shirrt","#ffffff"),("skin","red"),("relationships",{"unknown":"someone"}),("id","a/b")):
        b=brief();b["characters"][0][k]=v
        with self.assertRaises(ValueError):make_series(b)
    b=brief();b["characters"][1]["id"]="rain"
    with self.assertRaises(ValueError):make_series(b)
 def test_view_pixels_and_emotional_readability(self):
    views={v:portrait_tile(self.d,v,"neutral").tobytes() for v in art.VIEWS}
    self.assertEqual(len(set(views.values())),len(art.VIEWS))
    a=portrait_tile(self.d,"three-quarter","neutral");b=portrait_tile(self.d,"three-quarter","suspicious");box=ImageChops.difference(a,b).getbbox()
    self.assertIsNotNone(box);self.assertGreater(box[2]-box[0],34)
    for d in (self.d,{k:v for k,v in self.d.items() if k!="identity"}):
        self.assertEqual(tile(d,"closed",.9).tobytes(),tile(d,"closed",0).tobytes())
        ids={tile(d,v,.4).tobytes() for v in ("closed","teeth","narrow","open","round","neutral","rest")}
        self.assertEqual(len(ids),7)
 def test_profile_eye_and_rear_no_face(self):
    class Probe:
        def __init__(self):self.fills=[]
        def poly(self,p,col,*args):self.fills.append(col)
        def el(self,x,y,rx,ry,col,*args):self.fills.append(col)
        def l(self,*args):pass
    for view,n in (("front",2),("three-quarter",2),("profile",1),("rear",0)):
        s={"view":view,"blink":False};r=puppets.rig(s,self.d,.6,42,0);p=Probe();art.draw_head(p,self.d,s,r,.6,42,0)
        self.assertEqual(p.fills.count("#fff4dd"),n)
 def test_height_and_costume_not_recolor(self):
    b=brief()
    for who in b["characters"]:who.update({k:"#946f68" for k in ("skin","hair","shirt","accent","pants")})
    aa,bb=series_cast(make_series(b)).values();self.assertNotEqual(aa["identity"],bb["identity"])
    imgs=[portrait_tile(d,"three-quarter","neutral",full=True) for d in (aa,bb)]
    self.assertNotEqual(imgs[0].convert("L").tobytes(),imgs[1].convert("L").tobytes())
    for d in (aa,bb):
        r=puppets.rig({"x":.5,"y":.9},d,.8,1,0);self.assertAlmostEqual(r["base"],d["identity"]["height_cm"]/166)
 def test_hand_silhouettes_surround_same_contact(self):
    place={"x":.5,"y":.9,"pose":"offer"}; d=self.d
    def paint(which):
        s={**place,"near_hand":which};r=puppets.rig(s,d,.7,5,0);x,y=puppets.hand(r);im=Image.new("RGB",(150,120),"#eeeeee");cv=Canvas(im,(x-22,y-18,x+23,y+18))
        puppets.draw(cv,d,s,r,.7,5,0)
        self.assertGreater(len(im.getcolors(512)),2)
        return im.tobytes(),(x,y)
    tiles=[paint(t) for t in art.HAND_FORMS];self.assertEqual(len({t[0] for t in tiles}),len(art.HAND_FORMS));self.assertEqual(len({t[1] for t in tiles}),1)
 def test_custom_plate_preserves_acting_and_does_not_fall_through(self):
    from renderer.identity_plates import source
    from PIL import ImageDraw
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);im=Image.new("RGBA",(96,96));ImageDraw.Draw(im).ellipse((8,8,88,88),fill="#76b1d7");im.save(root/"paint.png")
        b=brief();b["characters"][0]["face_plates"]={"three-quarter":{"image":"paint.png","bounds":[-40,-45,40,35]}};d=series_cast(make_series(b))["rain"]
        p={"_project_dir":str(root),"cast":{"rain":d}}
        def frame(view="three-quarter",mood="neutral",facing="right"):
            s={"start":0,"end":1,"actors":{"rain":{"x":.5,"y":.9,"face":facing,"view":view,"mood":mood}},"camera":[.5,.52,4.]};return render_frame(p,s,.62,320,180,0)
        a=frame();self.assertGreater(sum(n for n,rgb in a.getcolors(320*180) if rgb==(118,177,215)),100)
        self.assertNotEqual(a.tobytes(),frame(mood="panic").tobytes());self.assertNotEqual(a.tobytes(),frame(facing="left").tobytes())
        self.assertEqual(sum(n for n,rgb in frame("profile").getcolors(320*180) if rgb==(118,177,215)),0)
        Image.new("RGB",(22,22),"blue").save(root/"opaque.png")
        with self.assertRaisesRegex(ValueError,"alpha"):source(root,"opaque.png")
        with self.assertRaisesRegex(ValueError,"missing"):source(root,"nope.png")
 def test_plate_paths_are_portable(self):
    from renderer.identity_plates import validate_specs
    def check(name):validate_specs({"front":{"image":name,"bounds":[-2,-2,2,2]}})
    check("art/subdir/paint.png")
    for name in ("../paint.png","art/../paint.png","/tmp/foo.png","C:/foo.png","C:foo.png",
                 "//server/share/art.png",r"art\paint.png","art/a.jpg"):
        with self.subTest(name=name),self.assertRaises(ValueError):check(name)
 def test_plate_symlink_cannot_leave_project(self):
    from renderer.identity_plates import source
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)/"project";root.mkdir()
        outside=Path(folder)/"outside.png";im=Image.new("RGBA",(4,4));im.putpixel((1,1),(0,0,0,255));im.save(outside)
        link=root/"linked.png"
        try:link.symlink_to(outside)
        except NotImplementedError:self.skipTest("symlinks unavailable")
        except OSError as exc:
            if getattr(exc,"winerror",None)==1314:self.skipTest("Windows symlink privilege unavailable")
            raise
        with self.assertRaisesRegex(ValueError,"outside project"):source(root,"linked.png")
 def test_attach_reuses_design_hash_and_refuses_unknown_actor(self):
    project={"shots":[{"actors":{"rain":{}}}],"cast":{}}
    a=attach(self.doc,project);self.assertFalse(project["cast"]);self.assertEqual(a["cast"]["rain"],self.d)
    self.assertEqual(a["series_lock"],attach(self.doc,{"shots":[{"actors":{"mohan":{}}}]})["series_lock"])
    with self.assertRaisesRegex(ValueError,"missing"):attach(self.doc,{"shots":[{"actors":{},"keys":[{"actors":{"other":{}}}]}]})
 def test_real_renderer_uses_view(self):
    def frame(v):return render_frame({"cast":{"rain":self.d}},{"actors":{"rain":{"x":.5,"y":.9,"view":v}},"camera":[.5,.52,4],"start":0,"end":1},.6,320,180,0).tobytes()
    self.assertNotEqual(frame("profile"),frame("front"));self.assertEqual(frame("profile"),frame("profile"))
 def test_bible_sheet_export_cli_and_no_clobber(self):
    with tempfile.TemporaryDirectory() as folder:
        p=Path(folder);source=p/"brief.json";dest=p/"series.json";sheet=p/"sheet.png";out=p/"cast.json";source.write_text(json.dumps(brief()))
        self.assertEqual(main(["make",str(source),"--out",str(dest)]),0);digest=hashlib.sha256(dest.read_bytes()).digest()
        self.assertEqual(main(["make",str(source),"--out",str(dest)]),2);self.assertEqual(hashlib.sha256(dest.read_bytes()).digest(),digest)
        self.assertEqual(main(["sheet",str(dest),"--out",str(sheet)]),0)
        with Image.open(sheet) as op:self.assertEqual(op.size,(910,449))
        self.assertEqual(main(["export",str(dest),"--out",str(out)]),0);self.assertEqual(json.loads(out.read_text()),series_cast(self.doc))

if __name__=="__main__":unittest.main()
