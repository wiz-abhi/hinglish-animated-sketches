"""Portable, project-driven original 2-D sketch renderer.

Public entry point: render_frame(project, shot, time_s, width, height, audio_level).
Input times are on the uncut audio master. No network or synthesized audio, no
project-specific imports, no dependence on the caller's current directory.
"""
from __future__ import annotations

import bisect
import math
from functools import lru_cache
from pathlib import Path, PureWindowsPath
from PIL import Image, ImageOps
from renderer.paper import Canvas, W, H, INK, draw_plate, lerp, smooth
from renderer.puppets import rig, hand, draw, position_hand
from renderer.props import draw_prop
from renderer.locomotion import apply_track
from renderer import performance

def number(value,label):
    out=float(value)
    if not math.isfinite(out):
        raise ValueError(label+" must be finite")
    return out

def camera(value):
    if not isinstance(value,(list,tuple)) or len(value)!=3:raise ValueError("camera must be [center_x, center_y, zoom]")
    x,y,z=(number(v,"camera") for v in value)
    if not (1<=z<=6): raise ValueError("camera zoom must be between 1 and 6")
    if not (0<=x<=1 and 0<=y<=1): raise ValueError("camera center must be normalized")
    return x,y,z

@lru_cache(maxsize=8)
def plate(draw_w,draw_h,kind,wall,floor,accent,path):
    if path:
        with Image.open(path) as im:
            if im.format!="PNG":raise ValueError("set background must be an original PNG")
            if im.width*im.height>32_000_000: raise ValueError("background exceeds 32 megapixels")
            return ImageOps.fit(im.convert("RGB"),(draw_w,draw_h),method=Image.Resampling.LANCZOS)
    return draw_plate(draw_w,draw_h,kind,wall,floor,accent)

@lru_cache(maxsize=16)
def resolve_asset(root,relative):
    base=Path(root).resolve()
    item=Path(relative)
    if item.is_absolute() or PureWindowsPath(relative).drive or ".." in item.parts or ".." in PureWindowsPath(relative).parts:raise ValueError("image asset must be project-relative")
    dest=(base/item).resolve()
    try: dest.relative_to(base)
    except ValueError: raise ValueError("set background points outside the project") from None
    if not dest.is_file():raise ValueError(f"missing set background: {relative}")
    return str(dest)

@lru_cache(maxsize=16)
def source_rgba(path):
    with Image.open(path) as im:
        if im.format!="PNG" or im.width*im.height>16_000_000:
            raise ValueError("custom prop must be PNG, at most 16 megapixels")
        return im.convert("RGBA")

def paste_custom_prop(cv,project,design,p,scale):
    if not project.get("_project_dir"):raise ValueError("project directory required for custom prop")
    src=source_rgba(resolve_asset(str(project["_project_dir"]),design["image"]))
    ww=max(1,round(number(design.get("size",52),"prop.size")*scale*cv.scale))
    hh=max(1,round(ww*src.height/src.width))
    if ww>8192 or hh>8192 or ww*hh>16_000_000:raise ValueError("custom prop is too large to display")
    grip=design.get("grip",[.5,.5])
    if not isinstance(grip,(list,tuple)) or len(grip)!=2 or not all(0<=number(k,"prop.grip")<=1 for k in grip):
        raise ValueError("custom prop grip must be normalized [x,y] on the artwork")
    layer=src.resize((ww,hh),Image.Resampling.LANCZOS)
    xx,yy=cv.p(p)
    cv.image.paste(layer,(round(xx-grip[0]*ww),round(yy-grip[1]*hh)),layer)

def index_color(k):
    return sum((a+1)*ord(c) for a,c in enumerate(k))

def states(shot,group,ident,u):
    """Sample CUMULATIVE state; time keys for unrelated objects never reset interpolation."""
    initial=dict(shot.get(group,{}).get(ident,{}))
    times=[0.];values=[initial]
    for k in shot.get("keys",[]):
        if ident not in k.get(group,{}):continue
        at=number(k["at"],"key.at")
        if not 0<=at<=1 or at<times[-1]:raise ValueError("shot keys must be ordered, with at in [0,1]")
        patch=k[group][ident]
        next_s=dict(values[-1])
        if group=="items":
            # A holder and a world location are mutually exclusive ways of gripping it.
            if "holder" in patch:
                next_s.pop("x",None);next_s.pop("y",None)
            elif "x" in patch or "y" in patch:next_s.pop("holder",None)
        next_s.update(patch)
        if at==times[-1]:values[-1]=next_s
        else:times.append(at);values.append(next_s)
    i=bisect.bisect_right(times,u)-1
    if i>=len(times)-1:return values[-1],values[-1],1.
    return values[i],values[i+1],smooth((u-times[i])/(times[i+1]-times[i]))

def actor_state(shot,key,u,default_x=.5):
    a,b,f=states(shot,"actors",key,u)
    s=dict(a)
    for prop,default in (("x",default_x),("y",.88),("scale",1.)):
        s[prop]=lerp(number(a.get(prop,default),prop),number(b.get(prop,default),prop),f)
    if s["scale"]<=0 or s["scale"]>5:raise ValueError("actor scale must be in (0,5]")
    s["_prev_pose"]=a.get("pose","rest");s["pose"]=b.get("pose","rest");s["_pose_blend"]=f
    apply_track(s,shot,key,u,default_x)
    return s

def coords(v,rigs):
    if v.get("holder"):
        key=v["holder"]
        if key not in rigs: raise ValueError(f"item refers to an absent holder: {key}")
        return hand(rigs[key],v.get("hand","near"))
    if "x" not in v or "y" not in v:raise ValueError("item needs a holder or x and y")
    return number(v["x"],"item.x")*W,number(v["y"],"item.y")*H

def render_frame(project,shot,time_s,width,height,audio_level):
    """Return a PIL RGB image. Time is absolute seconds; audio_level = linear RMS."""
    start,end=number(shot["start"],"shot.start"),number(shot["end"],"shot.end")
    if end<=start:raise ValueError("shot ends before/at start")
    if width<2 or height<2:raise ValueError("frame dimensions too small")
    t=number(time_s,"time_s")
    u=max(0,min(1,(t-start)/(end-start)))
    project_sets=project.get("sets",{})
    sid=shot.get("scene","room")
    if project_sets and sid not in project_sets:raise ValueError(f"undefined scene: {sid}")
    sets=project_sets.get(sid,{})
    path=""
    if sets.get("background"):
        if not project.get("_project_dir"):raise ValueError("project directory required to resolve set background")
        path=resolve_asset(str(project["_project_dir"]),sets["background"])
    a=camera(shot.get("camera",[.5,.5,1]))
    b=camera(shot.get("camera_to",a))
    cx,cy,z=(lerp(i,j,smooth(u)) for i,j in zip(a,b))
    # Preserve anatomy at non-widescreen sizes. A portrait frame crops the sides
    # rather than flattening people; portrait projects should compose accordingly.
    aspect=width/height
    if aspect<=W/H:h=H/z; w=h*aspect
    else:w=W/z;h=w/aspect
    x0=max(0.,min(W-w,cx*W-w/2));y0=max(0.,min(H-h,cy*H-h/2))
    box=(x0,y0,x0+w,y0+h)
    # At small raster sizes the full-stage artwork is supersampled once, not per frame.
    pw=max(960,min(2048,round(max(width,height*W/H))))
    ph=round(pw*H/W)
    bg=plate(pw,ph,sets.get("kind",sid),sets.get("wall","#e9d1a5"),sets.get("floor","#b69379"),sets.get("accent","#768b85"),path)
    # Supersample ink and thin limbs on small/normal outputs. This is spatial
    # antialiasing; it never invents in-between temporal frames or audio.
    render_scale=1.5 if width*height<=1280*720 else 1.
    raster=(round(width*render_scale),round(height*render_scale))
    im=bg.transform(raster,Image.Transform.EXTENT,
                    (x0*pw/W,y0*ph/H,(x0+w)*pw/W,(y0+h)*ph/H),Image.Resampling.BILINEAR)
    cv=Canvas(im,box); rigs={};people={}
    cast=project.get("cast",{})
    for i,ident in enumerate(shot.get("actors",{})):
        if ident not in cast:raise ValueError(f"undefined cast member: {ident}")
        s=actor_state(shot,ident,u,(i+1)/(1+len(shot["actors"])))
        if "_viseme" in shot: s["_viseme"]=shot["_viseme"] if shot.get("speaker")==ident else "rest"
        if not s.get("visible",True):continue
        seed=index_color(ident)%997
        level=max(0.,min(1.,number(audio_level,"audio_level"))) if shot.get("speaker")==ident else 0.
        rr=rig(s,cast[ident],t,seed,level)
        rigs[ident]=rr;people[ident]=(s,rr,seed,level)
    acting=performance.selection(project,shot)
    for ident,(s,rr,_,_) in people.items(): performance.drive(acting,ident,s,rr,t)
    art=project.get("props",{})
    # Constraint pass: a loaded tote cannot pass through its owner's floor.
    # During a close hand-off both wrists meet a common world-space contact.
    for ident,initial in shot.get("items",{}).items():
        if ident not in art:raise ValueError(f"undefined prop: {ident}")
        if acting and ident in acting["pieces"]:continue
        if "grip_mode" in initial and initial["grip_mode"]!="locked":
            raise ValueError("grip_mode must be locked or omitted")
        a,b,_=states(shot,"items",ident,u)
        if a.get("visible",True) and art[ident].get("kind")=="bag":
            for endpoint in (a,b):
                key=endpoint.get("holder");side=endpoint.get("hand","near")
                if key not in rigs:continue
                r=rigs[key];xx,yy=hand(r,side)
                bottom=r["world_y"]+1-float(art[ident].get("size",52))/52*68*float(endpoint.get("scale",1))
                if yy>bottom:position_hand(r,side,(xx,bottom))
        owner=initial.get("holder");side=initial.get("hand","near")
        prev_at=0.
        for kk in shot.get("keys",[]):
            patch=kk.get("items",{}).get(ident)
            if patch is None:continue
            if "grip_mode" in patch:raise ValueError("grip_mode belongs on the initial item, not a key")
            when=float(kk["at"]);other=patch.get("holder",owner);other_side=patch.get("hand",side)
            if ("x" in patch or "y" in patch) and "holder" not in patch:other=None
            locked=initial.get("grip_mode")=="locked"
            if locked and (owner is None or other is None):
                raise ValueError("locked grip expects a hand-held prop throughout this shot")
            if locked and owner==other and side!=other_side:
                raise ValueError("locked same-person hand switches require an authored transfer shot")
            if locked and owner!=other:
                # Validate at the authored handoff itself, even for exports that skip the
                # exact timestamp. This prevents a plausible terminal still hiding a teleport.
                partner=[]
                event_t=start+when*(end-start)
                for key,which in ((owner,side),(other,other_side)):
                    if key not in shot["actors"]:raise ValueError("locked handoff needs both actors")
                    order=list(shot["actors"]).index(key)
                    sample=actor_state(shot,key,when,(order+1)/(1+len(shot["actors"])))
                    if not sample.get("visible",True):raise ValueError("locked handoff needs visible hands")
                    rr=rig(sample,cast[key],event_t,index_color(key)%997,0.)
                    partner.append((rr,which,hand(rr,which)))
                origin,destination=partner
                # Small corrections seat a common grip; arm extension is not a substitute for blocking.
                if math.dist(origin[2],destination[2])>28*min(origin[0]["base"],destination[0]["base"]):
                    raise ValueError("locked handoff is out of reach: block the hands closer at the transfer key")
                gp=tuple((v+w)/2 for v,w in zip(origin[2],destination[2]))
                for rr,which,_ in partner:
                    sh=rr["P"](rr["upper"]((rr["bw"]*(-20 if which=="far" else 21),-170)))
                    if math.hypot((gp[0]-sh[0])/rr["base"],(gp[1]-sh[1])/(rr["base"]*rr["bh"]))>89:
                        raise ValueError("locked handoff overextends an arm: revise pose or staging")
            if owner in rigs and other in rigs and owner!=other:
                # If there is a preceding explicit hold, use it; never spend an
                # entire shot magnetizing the prop toward its eventual recipient.
                dwell=min((when-prev_at),.14/(end-start))
                first=when-dwell; easing=.14/(end-start)
                if first-easing<=u<=when+easing:
                    ahand=hand(rigs[owner],side);bhand=hand(rigs[other],other_side)
                    reach=(min(rigs[owner]["base"],rigs[other]["base"])*36 if locked else
                           max(rigs[owner]["base"],rigs[other]["base"])*155)
                    if math.dist(ahand,bhand)<=reach:
                        amount=smooth((u-first+easing)/easing) if u<first else smooth((when+easing-u)/easing) if u>when else 1.
                        grip=tuple((x+y)*.5 for x,y in zip(ahand,bhand))
                        position_hand(rigs[owner],side,grip,amount)
                        position_hand(rigs[other],other_side,grip,amount)
            owner,side,prev_at=other,other_side,when
    objects=[]
    for ident in shot.get("items",{}):
        if ident not in art:raise ValueError(f"undefined prop: {ident}")
        a,b,f=states(shot,"items",ident,u)
        if not a.get("visible",True):continue
        authored=performance.place(acting,ident,t,art[ident])
        if authored is not None:
            visible,pos,appearance=authored
            if visible: objects.append((a,pos,appearance,0.,number(a.get("scale",1),"item.scale")))
            continue
        p,q=coords(a,rigs),coords(b,rigs)
        # Locked props stay in a material hand at every frame. The ownership key,
        # not interpolation between the two hand positions, effects the transfer.
        if shot["items"][ident].get("grip_mode")=="locked":
            if not a.get("holder"):raise ValueError("locked grip needs a named holder")
            pos=p
        else:
            pos=tuple(lerp(i,j,f) for i,j in zip(p,q))
        tilt=lerp(number(a.get("tilt",0),"item.tilt"),number(b.get("tilt",0),"item.tilt"),f)
        scale=lerp(number(a.get("scale",1),"item.scale"),number(b.get("scale",1),"item.scale"),f)
        objects.append((a,pos,art[ident],tilt,scale))
    def paint(o):
        _,p,design,tilt,sc=o
        if design.get("image"):paste_custom_prop(cv,project,design,p,sc)
        else:draw_prop(cv,*p,design,tilt,sc)
    for o in objects:
        if o[0].get("layer")=="back":paint(o)
    for ident in sorted(people,key=lambda x:people[x][0]["y"]):
        s,rr,seed,level=people[ident]
        design=cast[ident]
        if "face_plates" in design:
            design={**design,"_asset_root":project.get("_project_dir")}
        draw(cv,design,s,rr,t,seed,level)
    for o in objects:
        if o[0].get("layer")!="back":paint(o)
    performance.foreground_arms(cv,acting,people,cast,t)
    if sets.get("foreground"):
        if not project.get("_project_dir"): raise ValueError("project directory required for foreground")
        fg=source_rgba(resolve_asset(str(project["_project_dir"]),sets["foreground"]))
        if abs(fg.width/fg.height-W/H)>.008: raise ValueError("set foreground must use the stage's 16:9 aspect ratio")
        overlay=fg.transform(raster,Image.Transform.EXTENT,(x0*fg.width/W,y0*fg.height/H,(x0+w)*fg.width/W,(y0+h)*fg.height/H),Image.Resampling.BILINEAR)
        im.paste(overlay,(0,0),overlay)
    return im.resize((width,height),Image.Resampling.LANCZOS) if render_scale!=1 else im
