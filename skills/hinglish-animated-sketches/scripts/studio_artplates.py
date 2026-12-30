"""Prepare original authored environment art for camera-registered 2D scenes.

Import an original or authorized painted master with explicit crop, staging
anchors, and named occlusion polygons. The generated foreground copies pixels
from the master, so it MUST be transformed with the identical camera. It is
not a separate parallax layer or an automatically segmented room.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

W, H = 1280, 720
MAX_SOURCE_PIXELS = 32_000_000

def _n(v, label):
    if isinstance(v, bool) or not isinstance(v, (float,int)) or not math.isfinite(v) or not 0 <= v <= 1:
        raise ValueError(f"{label} must be finite normalized coordinate in [0,1]")
    return float(v)

def point(v, label):
    if not isinstance(v,list) or len(v)!=2:
        raise ValueError(f"{label} must be [x,y]")
    return [_n(v[0],label),_n(v[1],label)]

def polygon(v,label):
    if not isinstance(v,list) or not 3<=len(v)<=128:
        raise ValueError(f"{label} must have 3–128 vertices")
    pts=[point(p,label) for p in v]
    area=abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(pts,pts[1:]+pts[:1])))*.5
    if area<.00003: raise ValueError(f"{label} has negligible area")
    return pts

def normalize_layout(layout):
    if not isinstance(layout,dict): raise ValueError("layout must be a JSON object")
    kind=layout.get("name")
    if not isinstance(kind,str) or not kind.strip(): raise ValueError("layout name required")
    provenance=layout.get("provenance")
    if not isinstance(provenance,dict) or provenance.get("source") not in ("original-authored","original-generated","user-authorized"):
        raise ValueError("Declare original-authored, original-generated or user-authorized provenance")
    if not isinstance(provenance.get("description"),str) or not provenance["description"].strip():
        raise ValueError("Provide an actual provenance description (declaration not proof of rights)")
    walk=polygon(layout.get("walkable_polygon"),"walkable_polygon")
    anchors=layout.get("anchors")
    if not isinstance(anchors,dict) or not anchors:raise ValueError("named staging anchors required")
    anchors={k:point(v,f"anchor {k}") for k,v in anchors.items()}
    cameras={}
    for k,v in layout.get("cameras",{}).items():
        if not isinstance(v,list) or len(v)!=3: raise ValueError(f"camera {k} must be [center_x,center_y,zoom]")
        xy=point(v[:2],f"camera {k}")
        z=v[2]
        if isinstance(z,bool) or not isinstance(z,(float,int)) or not math.isfinite(z) or not 1<=z<=6:raise ValueError(f"camera {k} zoom outside [1,6]")
        cameras[k]=xy+[float(z)]
    polygons={}
    for k,v in layout.get("occlusion_polygons",{}).items():
        polygons[k]=polygon(v,f"occluder {k}")
    if len(polygons)>24:raise ValueError("too many occluders")
    crop=layout.get("crop",[0,0,1,1])
    if not isinstance(crop,list) or len(crop)!=4:raise ValueError("crop must be [left,top,right,bottom]")
    crop=[_n(v,"crop") for v in crop]
    if crop[0]>=crop[2] or crop[1]>=crop[3]:raise ValueError("crop is empty or reversed")
    return dict(version=1,name=kind,provenance=provenance,walkable_polygon=walk,
                anchors=anchors,cameras=cameras,occlusion_polygons=polygons,
                crop=crop,notes="All anchors, polygons and cameras refer to the cropped finished stage.")

def _source(path):
    with Image.open(path) as src:
        if src.width*src.height>MAX_SOURCE_PIXELS:raise ValueError("source artwork exceeds 32 megapixels")
        if src.format not in ("PNG","JPEG","WEBP"):raise ValueError("source artwork must be PNG, JPEG or WebP")
        src.load()
        if src.mode in ("RGBA","LA") and src.getchannel("A").getextrema()[0]<255:raise ValueError("master stage must be fully opaque")
        return src.convert("RGB")

def prepare_plate(source,layout):
    l=normalize_layout(layout)
    rgb=_source(source)
    x0,y0,x1,y1=l["crop"]
    box=(round(rgb.width*x0),round(rgb.height*y0),round(rgb.width*x1),round(rgb.height*y1))
    if box[2]<=box[0] or box[3]<=box[1]:raise ValueError("crop collapses at source resolution")
    crop=rgb.crop(box)
    if abs(crop.width/crop.height-16/9)>.012:raise ValueError("crop must be 16:9 to avoid distorted environment geometry")
    bg=crop.resize((W,H),Image.Resampling.LANCZOS)
    mask=Image.new("L",(W*2,H*2))
    md=ImageDraw.Draw(mask)
    for pts in l["occlusion_polygons"].values():
        md.polygon([(round(x*mask.width),round(y*mask.height)) for x,y in pts],fill=255)
    mask=mask.resize((W,H),Image.Resampling.LANCZOS)
    fg=bg.convert("RGBA")
    fg.putalpha(mask)
    # Full frame overlay with no actor must match background exactly in pixel
    # color; alpha edge must be kept for camera-coherent occlusion.
    l["source_sha256"]=hashlib.sha256(Path(source).read_bytes()).hexdigest()
    l["source_dimensions"]=[rgb.width,rgb.height]
    l["stage_dimensions"]=[W,H]
    l["foreground_mode"]="registered-master-matte"
    l["layers"]={"background":"background.png","foreground":"foreground.png"}
    l["limits"]=["foreground duplicates clipped regions of master; camera registration mandatory", "authored staging map, not automatic floor/prop recognition", "declare and verify asset rights independently"]
    return bg,fg,l

def create_plate(source,layout,dest):
    dest=Path(dest)
    if dest.exists() or dest.is_symlink():raise FileExistsError(f"plate destination already exists: {dest}")
    bg,fg,l=prepare_plate(source,layout)
    dest.parent.mkdir(parents=True,exist_ok=True)
    # Build staging files before an atomic publication to a new folder.
    with TemporaryDirectory(dir=dest.parent,prefix=".studio-artplates-") as tmp:
        tmp=Path(tmp)
        bg.save(tmp/"background.png",optimize=True)
        fg.save(tmp/"foreground.png",optimize=True)
        (tmp/"world.json").write_text(json.dumps(l,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
        # Editing aid: show anchor and occlusion overlay without changing art.
        guide=bg.convert("RGBA"); layer=Image.new("RGBA",guide.size); d=ImageDraw.Draw(layer)
        d.polygon([(x*W,y*H) for x,y in l["walkable_polygon"]],fill=(37,170,230,36),outline=(25,147,183,220),width=3)
        for pts in l["occlusion_polygons"].values():
            d.polygon([(x*W,y*H) for x,y in pts],fill=(232,101,35,50),outline=(232,101,35,210),width=3)
        for key,(x,y) in l["anchors"].items():
            p=(x*W,y*H);d.ellipse((p[0]-6,p[1]-6,p[0]+6,p[1]+6),fill=(255,245,211,255),outline=(30,28,31,255),width=2)
            d.text((p[0]+8,p[1]-4),key,fill=(255,245,211,255),stroke_fill=(30,28,31,255),stroke_width=2)
        Image.alpha_composite(guide,layer).convert("RGB").save(tmp/"layout-preview.png",optimize=True)
        dest.mkdir(exist_ok=False)
        for p in tmp.iterdir():shutil.move(str(p),str(dest/p.name))
    return l

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("layout",type=Path)
    p.add_argument("destination",type=Path)
    a=p.parse_args(argv)
    try: create_plate(a.source,json.loads(a.layout.read_text(encoding="utf-8")),a.destination)
    except (ValueError,TypeError,AttributeError,OSError) as e:p.exit(2,f"artplates: {e}\n")
    print(f"Registered art plate created: {a.destination}")
if __name__=="__main__":main()
