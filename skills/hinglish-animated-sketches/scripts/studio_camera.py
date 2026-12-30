"""Plan a static camera per edited shot from the drawing rig, not shot-name zoom presets.

Opt-in; never writes the project. E.g. python scripts/studio_camera.py PROJECT_DIR
--shot shoplistener --intent reaction --actor son --aspect 9:16. Output is a
camera/camera_to patch and diagnostic evidence, or an explicit blocking problem.
"""
from __future__ import annotations
import argparse
import json
import math
from types import SimpleNamespace
from pathlib import Path
from renderer.paper import W, H, lerp
from renderer.puppets import rig, draw, hand, position_hand
from renderer.props import draw_prop
from sketch_render import actor_state, states, coords, index_color, resolve_asset, source_rgba

class FramingError(ValueError):
    pass

def union(boxes):
    boxes=list(boxes)
    if not boxes: raise FramingError("no visible subjects in this shot")
    return min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)

class Ink:
    """Geometry-only drawing target; counts stroke extents, shadow, hair and clothing."""
    image=SimpleNamespace(width=0,height=0)  # no raster: record plate corners; its blitter clips the empty target
    def __init__(self): self.boxes=[]
    def p(self,xy):
        x,y=xy;self.boxes.append((x-1,y-1,x+1,y+1));return x,y
    def l(self,points,color,width=1):
        pts=list(points)
        if pts:
            x,y=zip(*pts); d=max(width/2,1)
            self.boxes.append((min(x)-d,min(y)-d,max(x)+d,max(y)+d))
    def poly(self,points,color,edge=None,width=1): self.l(points,color,width if edge else 1)
    def el(self,x,y,rx,ry,color,edge=None,width=1):
        d=max(width/2,1) if edge else 1
        self.boxes.append((x-rx-d,y-ry-d,x+rx+d,y+ry+d))
    def txt(self,x,y,text,size,color):
        self.boxes.append((x-size,y-size,x+max(1,len(text))*size,y+size))
    @property
    def box(self):return union(self.boxes)

def _head(design,s,r,t,seed):
    if 'identity' in design:
        from renderer.identity_art import draw_head
        out=Ink(); draw_head(out,design,s,r,t,seed,0);box=out.box
        # Loud syllables can displace the head by 1.1 local units.
        return box[0]-1,box[1]-1.2*r['base']*r['bh']-1,box[2]+1,box[3]+1
    # Legacy heads share this envelope, including curls and bun.
    hx,hy=r['head'];pts=[r['P']((hx+x,hy+y)) for x in (-48,36) for y in (-45,40)]
    return union((x-2,y-2,x+2,y+2) for x,y in pts)

def _snapshot(project,shot,u,actors,props,intent):
    t=lerp(shot['start'],shot['end'],u);allactors=shot.get('actors',{});rs={};ss={};heads={};bodies={};objects={}
    designs={}
    for i,k in enumerate(allactors):
        s=actor_state(shot,k,u,(i+1)/(len(allactors)+1))
        if not s.get('visible',True): continue
        d=project['cast'][k]
        if 'face_plates' in d:d={**d,'_asset_root':project.get('_project_dir')}
        designs[k]=d; seed=index_color(k)%997
        r=rig(s,d,t,seed,0);rs[k]=r;ss[k]=s
        heads[k]=_head(d,s,r,t,seed)
    for k,a0 in shot.get('items',{}).items():
        a,b,f=states(shot,'items',k,u)
        if not a.get('visible',True): continue
        d=project['props'][k]
        if d.get('kind')=='bag':
            for v in (a,b):
                key=v.get('holder')
                if key not in rs:continue
                r=rs[key];side=v.get('hand','near');x,y=hand(r,side)
                floor=r['world_y']+1-float(d.get('size',52))/52*68*float(v.get('scale',1))
                if y>floor:position_hand(r,side,(x,floor))
    for k in props:
        a,b,f=states(shot,'items',k,u)
        if not a.get('visible',True):continue
        initial=shot['items'][k]
        holders={initial.get('holder')}|{key['items'][k]['holder'] for key in shot.get('keys',[]) if 'holder' in key.get('items',{}).get(k,{})}
        if len(holders-{None})>1:
            raise FramingError(f"{k}: moving handoff constraints need a separately blocked insert; no exact auto-fit claimed")
        p,q=coords(a,rs),coords(b,rs); x,y=p if initial.get('grip_mode')=='locked' else tuple(lerp(v,w,f) for v,w in zip(p,q))
        tilt=lerp(a.get('tilt',0),b.get('tilt',0),f);scale=lerp(a.get('scale',1),b.get('scale',1),f)
        d=project['props'][k]
        if d.get('image'):
            im=source_rgba(resolve_asset(str(project['_project_dir']),d['image']))
            w=d.get('size',52)*scale;h=w*im.height/im.width;gx,gy=d.get('grip',[.5,.5])
            objects[k]=(x-gx*w,y-gy*h,x+(1-gx)*w,y+(1-gy)*h)
        else:
            ink=Ink();draw_prop(ink,x,y,d,tilt,scale);objects[k]=ink.box
    for k in actors:
        if k not in rs:continue
        if intent=='wide':
            ink=Ink();draw(ink,designs[k],ss[k],rs[k],t,index_color(k)%997,0); b=ink.box
            # Leave room for the renderer's short handoff constraint adjustments.
            b=(b[0]-2,b[1]-2,b[2]+2,b[3]+2)
        else:
            # Heads plus a shoulder/chest beat; lower body is deliberately outside a close frame.
            l,top,r,bot=heads[k];h=bot-top
            spread=.19 if intent=='reaction' else .32
            b=(l-spread*h,top,r+spread*h,bot+h*(.72 if intent=='reaction' else 1.35))
        bodies[k]=b
    return heads,bodies,objects

def viewport(camera,aspect):
    cx,cy,z=camera;w=min(W,H*aspect)/z;h=w/aspect
    l=max(0,min(W-w,cx*W-w/2));t=max(0,min(H-h,cy*H-h/2))
    return (l,t,l+w,t+h)

def safe_contains(box,b,pad):
    l,t,r,d=box;px=(r-l)*pad;py=(d-t)*pad;eps=1.e-5
    return l+px-eps<=b[0] and t+py-eps<=b[1] and r-px+eps>=b[2] and d-py+eps>=b[3]

def plan_camera(project,shot,intent,actors=(),props=(),aspect=16/9,pad=.065,fps=None):
    """Actor/prop names are IDs. Returned fixed crop covers every sampled delivery frame."""
    if intent not in ('wide','two-shot','reaction','insert'):raise FramingError("unknown shot intent")
    if not math.isfinite(aspect) or not .25<=aspect<=4 or not 0<=pad<.25:raise FramingError("invalid aspect or safe margin")
    actors=tuple(dict.fromkeys(actors));props=tuple(dict.fromkeys(props))
    if intent in ('wide','two-shot') and not actors:actors=tuple(shot.get('actors',{}))
    if (intent=='two-shot' and len(actors)!=2) or (intent=='reaction' and len(actors)!=1) or (intent=='insert' and (not props or actors)):
        raise FramingError("two-shot needs two actors; reaction needs one actor; insert needs props and no actor targets")
    if set(actors)-shot.get('actors',{}).keys() or set(props)-shot.get('items',{}).keys():raise FramingError("subject is not staged in this shot")
    if set(actors)&set(props):raise FramingError("selected actor and prop IDs must be distinct")
    if intent=='wide':
        for k,v in shot.get('items',{}).items():
            holders={v.get('holder')}|{key['items'][k]['holder'] for key in shot.get('keys',[]) if 'holder' in key.get('items',{}).get(k,{})}
            if len(holders-{None})>1 and set(actors)&holders:
                raise FramingError("a multi-person transfer needs an authored full-body camera; no exact wrist fit claimed")
    if not actors and not props:raise FramingError("no subject IDs")
    rate=float(project.get('fps',24) if fps is None else fps);start=shot['start'];end=shot['end'];dur=end-start
    if not 1<=rate<=120 or not math.isfinite(dur) or dur<=0 or dur*rate>10000:raise FramingError("invalid timing or too many frames (>10000 per shot)")
    us={0.,1.}|{float(k['at']) for k in shot.get('keys',[])}
    us.update((i/rate-start)/dur for i in range(math.ceil(start*rate),math.ceil(end*rate)) if start<=i/rate<end)
    tracks={k:[] for k in actors+props}; heads={};sizes=[]
    for u in sorted(us):
        hs,bs,os=_snapshot(project,shot,u,actors,props,intent)
        for k,h in hs.items():heads.setdefault(k,[]).append(h)
        for k,b in {**bs,**os}.items():tracks[k].append(b)
        if any(k not in bs for k in actors) or any(k not in os for k in props):raise FramingError("a requested subject is hidden during the shot; split at the visibility change")
        sizes.extend((b[2]-b[0],b[3]-b[1]) for b in (os.values() if intent=='insert' else bs.values() if intent=='wide' else (hs[k] for k in actors)))
    target=union(b for v in tracks.values() for b in v);l,t,r,b=target
    desired={'wide':.72,'two-shot':.25,'reaction':.37,'insert':.46}[intent]
    minimum={'wide':.24,'two-shot':.10,'reaction':.20,'insert':.18}[intent]
    full_w=min(W,H*aspect);full_h=full_w/aspect
    def occ(s,w,h):return max(s[0]/w,s[1]/h) if intent=='insert' else s[1]/h
    unit=min(occ(s,full_w,full_h) for s in sizes)
    forbidden=[union(v) for k,v in heads.items() if k not in actors]
    # Scan near the preferred apparent subject size first. All tested solutions satisfy geometry.
    zmax=min(6.,(1-2*pad)*full_w/max(1e-8,r-l),(1-2*pad)*full_h/max(1e-8,b-t))
    if zmax<1-1e-8:raise FramingError(f"{intent}: subjects exceed safe area at aspect {aspect:.3f}; reblock or split shot")
    options=sorted({1.,zmax,max(1,min(zmax,desired/unit))}|{i/100 for i in range(100,int(zmax*100)+1)},key=lambda z:(abs(unit*z-desired),z))
    for z in options:
        if unit*z<minimum:continue
        w,h=full_w/z,full_h/z
        xmin=max(0,r-(1-pad)*w);xmax=min(W-w,l-pad*w);ymin=max(0,b-(1-pad)*h);ymax=min(H-h,t-pad*h)
        if xmin>xmax+1e-8 or ymin>ymax+1e-8:continue
        xpre=(l+r-w)/2;ypre=(t+b-h)/2
        if intent in ('reaction','two-shot'):ypre=t-.15*h
        xs=[xpre,xmin,xmax];ys=[ypre,ymin,ymax]
        for a,c,d,e in forbidden:
            xs.extend([d+1,a-w-1,a-2,d-w+2]);ys.extend([e+1,c-h-1,c-2,e-h+2])
        candidates=set((max(xmin,min(xmax,x)),max(ymin,min(ymax,y))) for x in xs for y in ys)
        for x,y in sorted(candidates,key=lambda p:((p[0]-xpre)**2+(p[1]-ypre)**2,p)):
            box=(x,y,x+w,y+h)
            # A non-subject face must be either fully in shot or entirely out.
            # Inserts purposely exclude faces; a counter can occupy the whole cut.
            def viable(head):
                a,c,d,e=head; overlaps=min(d,x+w)>max(a,x) and min(e,y+h)>max(c,y)
                return not overlaps or (intent!='insert' and safe_contains(box,head,.005))
            if not all(viable(k) for k in forbidden):continue
            cam=[(x+w/2)/W,(y+h/2)/H,z];actual=viewport(cam,aspect)
            if not safe_contains(actual,target,pad):continue
            return dict(shot=shot.get('id'),intent=intent,targets={'actors':list(actors),'props':list(props)},aspect=aspect,
                        patch={'camera':cam,'camera_to':cam.copy()},viewport=list(actual),safe_fraction=pad,
                        min_subject_fraction=round(unit*z,4),target_box=list(target),samples=len(us),safe=True)
    raise FramingError(f"{intent}: no safe, readable crop (subject off stage, too small, or collateral head crop). Reblock or split shot.")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path)
    p.add_argument('--shot',required=True);p.add_argument('--intent',required=True,choices=['wide','two-shot','reaction','insert'])
    p.add_argument('--actor',action='append',default=[]);p.add_argument('--prop',action='append',default=[])
    p.add_argument('--aspect',default='16:9');p.add_argument('--safe',type=float,default=.065)
    a=p.parse_args(argv)
    try:
        from sketch import load_project
        _,project,_,_,timeline,_,_=load_project(a.project)
        shot=next((s for s in timeline if s['id']==a.shot),None)
        if shot is None:raise FramingError("unknown shot: "+a.shot)
        n,d=a.aspect.split(':');ratio=float(n)/float(d)
        print(json.dumps(plan_camera(project,shot,a.intent,a.actor,a.prop,ratio,a.safe),indent=2));return 0
    except (ValueError,OSError,KeyError,ZeroDivisionError) as e:
        p.exit(2,f"Camera not applied: {e}\n")
if __name__=='__main__':raise SystemExit(main())
