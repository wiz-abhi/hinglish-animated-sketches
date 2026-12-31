"""Optional original RGBA base-art, aligned to the existing head/face rig."""
from __future__ import annotations
import math
from functools import lru_cache
from pathlib import Path,PurePosixPath,PureWindowsPath
from PIL import Image,ImageOps

ANGLES=("front","three-quarter","profile","rear")

def validate_specs(specs):
    if not isinstance(specs,dict) or not specs or set(specs)-set(ANGLES):raise ValueError("face_plates must map valid views to original PNG art")
    for view,v in specs.items():
        if not isinstance(v,dict) or set(v)!={"image","bounds"}:raise ValueError("face plate requires image and bounds")
        name=v["image"]; b=v["bounds"]
        if (not isinstance(name,str) or not name or "\\" in name or PureWindowsPath(name).anchor or ".." in PurePosixPath(name).parts or PurePosixPath(name).suffix.lower()!=".png"):
            raise ValueError("face plate must be a relative PNG inside project")
        if not isinstance(b,(list,tuple)) or len(b)!=4 or any(type(n) not in (float,int) or not math.isfinite(n) or abs(n)>100 for n in b) or not(b[0]<b[2] and b[1]<b[3]):
            raise ValueError("face plate bounds require 4 finite, increasing head-local coordinates in -100..100")

def source(root,name):
    if not root:raise ValueError("face plates require a project asset root")
    root=Path(root).resolve();p=(root/name).resolve()
    if not p.is_relative_to(root) or not p.is_file():raise ValueError("face plate missing or outside project: "+name)
    stat=p.stat();return _load(str(p),stat.st_mtime_ns,stat.st_ctime_ns,stat.st_size)

@lru_cache(8)
def _load(p,mtime,ctime,size):
    with Image.open(p) as im:
        if im.format!="PNG" or im.width*im.height>4_000_000 or min(im.size)<2:raise ValueError("face plate must be a PNG of 2..4,000,000 pixels")
        if ("A" not in im.getbands()) and "transparency" not in im.info:raise ValueError("face plate must have an alpha channel")
        rgba=im.convert("RGBA")
        alpha=rgba.getchannel("A")
        if alpha.getextrema()[0]>=255 or alpha.getextrema()[1]<=0:raise ValueError("face plate must have visible paint and transparency")
        return rgba

def paint(c,design,view,point):
    specs=design.get("face_plates")
    if specs is None:return False
    validate_specs(specs)
    if view not in specs:return False
    spec=specs[view];left,top,right,bottom=spec["bounds"]
    src=source(design.get("_asset_root"),spec["image"])
    ax,ay=c.p(point(left,top));bx,by=c.p(point(right,bottom))
    if bx<ax:src=ImageOps.mirror(src);ax,bx=bx,ax
    if by<ay:src=ImageOps.flip(src);ay,by=by,ay
    # Clip before resampling: even very close cameras may show only a corner.
    if bx<=ax or by<=ay:return True
    x0=max(0,math.floor(ax));x1=min(c.image.width,math.ceil(bx));y0=max(0,math.floor(ay));y1=min(c.image.height,math.ceil(by))
    if x0>=x1 or y0>=y1:return True
    reg=((x0-ax)*src.width/(bx-ax),(y0-ay)*src.height/(by-ay),(x1-ax)*src.width/(bx-ax),(y1-ay)*src.height/(by-ay))
    tile=src.transform((x1-x0,y1-y0),Image.Transform.EXTENT,reg,Image.Resampling.BICUBIC)
    c.image.paste(tile,(x0,y0),tile.getchannel("A"));return True
