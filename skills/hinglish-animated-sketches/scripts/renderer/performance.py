"""Sparse acting/prop score on ONE master clock, reusable across cuts.

All coordinates are 1000 x 562.5 stage units, never screen pixels. Props have
continuous anchor tracks and discrete artwork states. Named material contacts
use two sides of the same geometry, not interpolation between successive owners.
A shot opts in with performance=id. Old shots are unchanged.
"""
from math import isfinite, hypot, sin, cos, pi
from .paper import smooth
from .puppets import position_hand, hand
from .arm_motion import validate_arm, drive_arm, sample_curve, grip_wrist, grip_offset

def sample(track,u,steps=False):
    """A key is [phase,value...] or [phase,variant] for step tracks."""
    if not track: raise ValueError("empty acting track")
    last=None
    for key in track:
        if len(key)<2 or not isfinite(key[0]) or not 0<=key[0]<=1 or (last is not None and key[0]<=last[0]):raise ValueError("invalid or unordered performance key")
        if last is not None and len(key)!=len(last):raise ValueError("inconsistent acting track dimension")
        if not steps and not all(isinstance(v,(float,int)) and isfinite(v) for v in key[1:]):raise ValueError("acting coordinates must be finite")
        last=key
    if u<=track[0][0]:return tuple(track[0][1:])
    for a,b in zip(track,track[1:]):
        if u<b[0]:
            f=0. if steps else smooth((u-a[0])/(b[0]-a[0]))
            return tuple(a[1:]) if steps else tuple(x+(y-x)*f for x,y in zip(a[1:],b[1:]))
    return tuple(track[-1][1:])

def phase(data,t):
    start,end=data['start'],data['end']
    if not (isfinite(start) and isfinite(end) and end>start):raise ValueError("bad performance clock")
    v=min(1.,max(0.,(t-start)/(end-start)))
    if "clock" in data:v=retime_phase(v,[tuple(row) for row in data["clock"]])
    return v

def anchor(data,ident,u):
    piece=data['pieces'][ident]
    xy=sample(piece['anchor'],u)
    if len(xy)!=2:raise ValueError("anchor needs x,y")
    return xy

def socket(data,ident,name,u):
    piece=data['pieces'][ident]
    origin=anchor(data,ident,u)
    off=sample(piece['sockets'][name],u)
    if len(off)!=2:raise ValueError("socket needs x,y")
    return tuple(a+b for a,b in zip(origin,off))

def validate_score(data):
    """Lint transitions *before* rendering. An impossible possession is an error."""
    phase(data,data['start'])
    for ident,p in data['pieces'].items():
        anchor(data,ident,.5)
        if 'variant' in p:sample(p['variant'],.5,True)
        if 'visible' in p:sample(p['visible'],.5,True)
        for name in p.get('sockets',{}):socket(data,ident,name,.5)
    for actor,perf in data['actors'].items():
        for side,arm in perf.get('arms',{}).items():
            if side not in ('near','far'):raise ValueError('bad authored hand name')
            validate_arm(arm)
            if side in perf and 'wrist' in arm:raise ValueError('duplicate wrist tracks: '+actor+'.'+side)
        for track in ('body','head','near','far'):
            if track in perf:sample(perf[track],.5)
        for side,groups in perf.get('contacts',{}).items():
            if side not in ('near','far'):raise ValueError("bad hand name")
            prior=-1.
            for g in groups:
                a,b=g['during']
                if not(0<=a<b<=1 and prior<=a):raise ValueError("overlapping or invalid hand ownership")
                prior=b
                if g.get('grasp') and side not in perf.get('arms',{}):
                    raise ValueError('material grasp must have an authored anatomical hand')
                for at in (a,b):
                    target=socket(data,g['piece'],g['socket'],at)
                    # A discontinuity at seize/release hides a hand teleport: require
                    # that the free hand already lies at its socket at either boundary.
                    wristtrack=perf.get('arms',{}).get(side,{}).get('wrist')
                    free=sample_curve(wristtrack,at) if wristtrack else sample(perf[side],at) if side in perf else None
                    if free is not None and not g.get('grasp') and at not in (0.,1.) and hypot(*(x-y for x,y in zip(target,free)))>1.5:
                        raise ValueError(f"{actor}.{side} misses {g['piece']}.{g['socket']} at {at:.4f}")
    return True

def selection(project,shot):
    k=shot.get('performance')
    return project['performances'][k] if k is not None else None

def drive(data,actor,s,r,t):
    if data is None or actor not in data['actors']:return
    u=phase(data,t); p=data['actors'][actor]
    if p.get('round_arms'):r['round_arms']=True
    if 'pivot' in p:
        apply_pivot(p['pivot'],r,s,u)
    if 'body' in p:
        # Pinned ankles; pelvis compresses, shoulder advances, head lags independently.
        lean,sink=sample(p['body'],u);r['lean']+=lean;r['crouch']+=sink
        fn=r['upper'];r['upper']=lambda xy: (fn(xy)[0]+lean,fn(xy)[1]+sink)
        r['head']=(r['head'][0]+lean*1.20,r['head'][1]+sink)
    if 'seat_legs' in p: r['seat_legs']=sample(p['seat_legs'],u)[0]
    if 'head' in p:
        v=sample(p['head'],u);r['head']=tuple(a+b for a,b in zip(r['head'],v))
    for side in ('near','far'):
        if side+'_form' in p:s[side+'_hand']=sample(p[side+'_form'],u,True)[0]
        active=any(lo<=u<=hi for lo,hi in p.get(side+'_active',[[0,1]]))
        target=sample(p[side],u) if side in p and active else None
        if side in p.get('arms',{}):
            authored=drive_arm(r,side,p['arms'][side],u)
            if authored is not None and active:target=authored
        for g in p.get('contacts',{}).get(side,[]):
            if g['during'][0]<=u<=g['during'][1]:
                target=socket(data,g['piece'],g['socket'],u)
                if g.get('grasp'):target=grip_wrist(r,side,target)
        if target is not None:position_hand(r,side,target)
    if 'look' in p:s['look']=sample(p['look'],u,True)[0]
    if 'mood' in p:s['mood']=sample(p['mood'],u,True)[0]

def place(data,ident,t,design):
    if data is None or ident not in data['pieces']:return None
    p=data['pieces'][ident];u=phase(data,t)
    visible=bool(sample(p['visible'],u,True)[0]) if 'visible' in p else True
    if 'variant' in p:
        name=sample(p['variant'],u,True)[0]
        if name not in design.get('variants',{}):raise ValueError(f'unknown artwork {ident}/{name}')
        design={**design,'image':design['variants'][name]}
    return visible,anchor(data,ident,u),design

def foreground_arms(canvas,data,people,cast,t):
    """Redraw only the SAME articulated arm during polygon-over-prop occlusions.
    No second wrist/palm is invented. Reach/socket geometry remains in world space.
    Supported native identities use their original contour and skin/costume.
    """
    if not data:return
    from .identity_art import CUT, articulated_arm
    from .gouache import arm as gouache_arm
    from .puppets import arm_geometry, elbow
    u=phase(data,t)
    for actor,p in data['actors'].items():
        if actor not in people:continue
        s,r,_,_=people[actor];design=cast[actor];identity=design.get('identity')
        if not identity:continue
        for which,intervals in p.get('front_arms',{}).items():
            if not any(a<=u<=b for a,b in intervals):continue
            if which not in ('near','far'):raise ValueError("invalid occlusion limb")
            near=which=='near'; up=r['upper']
            shoulder=up((r['bw']*(21 if near else -20)*CUT[identity['frame']][0],-170))
            wrist=up(r[which]);j=arm_geometry(r,s,which,shoulder,wrist,design) if which in r.get('_arm_frames',{}) else elbow(shoulder,wrist,43,1 if near else -1)
            fn=gouache_arm if design.get('art_style')=='gouache' else articulated_arm
            # Only the distal forearm and actual palm cross the object's edge.
            # Redrawing the sleeve/shoulder over a near foreground lid makes a
            # disconnected floating rectangular patch; preserve its original depth.
            from PIL import Image, ImageDraw
            from .paper import Canvas
            wpos=r['P'](wrist);epos=r['P'](j);frac=float(p.get('front_depth',.32))
            if not .10<=frac<=1:raise ValueError('front_depth out of range')
            mid=(wpos[0]+(epos[0]-wpos[0])*frac,wpos[1]+(epos[1]-wpos[1])*frac)
            wx,wy=canvas.p(wpos);mx,my=canvas.p(mid);rad=round((34 if which in r.get('_arm_frames',{}) else 22)*r['base']*canvas.scale)+2
            x0=int(min(wx,mx))-rad;y0=int(min(wy,my))-rad;x1=int(max(wx,mx))+rad+1;y1=int(max(wy,my))+rad+1
            if x1<=0 or y1<=0 or x0>=canvas.image.width or y0>=canvas.image.height:continue
            x0=max(x0,0);y0=max(y0,0);x1=min(x1,canvas.image.width);y1=min(y1,canvas.image.height)
            tile=canvas.image.crop((x0,y0,x1,y1))
            scene=(canvas.x0+x0/canvas.sx,canvas.y0+y0/canvas.sy,canvas.x0+x1/canvas.sx,canvas.y0+y1/canvas.sy)
            tmp=Canvas(tile,scene);fn(tmp,design,s,r,which,near,shoulder,j,wrist)
            mask=Image.new('L',tile.size);md=ImageDraw.Draw(mask)
            wx-=x0;wy-=y0;mx-=x0;my-=y0
            # Palm mask surrounds the unchanged native art (including fingertips).
            if which in r.get('_arm_frames',{}):
                # Do not reveal an arbitrary ball of shoulder/sleeve where a
                # hand crosses a foreground prop. Composite only distal forearm
                # from the SAME solved arm, and redraw real hand contours.
                palm=5*r['base']*canvas.scale
                md.ellipse((wx-palm,wy-palm,wx+palm,wy+palm),fill=255)
                md.line((wx,wy,mx,my),fill=255,width=max(1,round(10*r['base']*canvas.scale)))
                canvas.image.paste(tile,(x0,y0),mask)
                from .hand_art import draw_hand
                from .paper import tint
                f=r['_arm_frames'][which]
                skin=design['skin'] if near else tint(design['skin'],'#64424c',.15) if design.get('art_style')=='gouache' else tint(design['skin'],'#51404b',.16)
                draw_hand(canvas,r,which,wrist,f['angle_deg'],f['closure'],f['point'],f['pinch'],f['roll'],skin,r['hand_scale'])
            else:
                palm=18*r['base']*canvas.scale
                md.ellipse((wx-palm,wy-palm,wx+palm,wy+palm),fill=255)
                md.line((wx,wy,mx,my),fill=255,width=max(1,round(13*r['base']*canvas.scale)))
                canvas.image.paste(tile,(x0,y0),mask)

def retime_phase(u,mapping):
    """Author phase -> measured audio phase (piecewise linear). No frame retiming."""
    if not mapping:return u
    if mapping[0]!=(0.,0.) or mapping[-1]!=(1.,1.) or any(b[0]<=a[0] or b[1]<=a[1] for a,b in zip(mapping,mapping[1:])):
        raise ValueError("audio retime map must monotonically span 0..1")
    for (x,y),(xx,yy) in zip(mapping,mapping[1:]):
        if x<=u<=xx:return y+(yy-y)*(u-x)/(xx-x)
    raise ValueError("phase outside retime map")

def retime_score(score,mapping):
    """Map all channels, contact ownership AND occlusion windows together.
    Each authored track is sampled by an inverse master clock, not retimed
    key-by-key: interpolants remain identical even across nonuniform tempo.
    """
    retime_phase(0.,mapping)
    from copy import deepcopy
    out=deepcopy(score);out['clock']=[[y,x] for x,y in mapping]
    return out

def validate_project(project, timeline, root):
    """Preflight material ids, every alternative image, shot membership, timing
    and practical contact reach on the actual cast, not an ideal stick figure.
    Does not try to certify humor, screen occlusion, or silhouette acting.
    """
    if not project.get('performances') and not any('performance' in sh for sh in timeline):return
    from sketch_render import actor_state,index_color,resolve_asset,source_rgba
    from .identity_art import CUT,PALMS,EMOTE
    from .puppets import rig
    scores=project.get('performances',{})
    for name,data in scores.items():
        try:
            validate_score(data)
            for actor,p in data['actors'].items():
                if actor not in project['cast']:raise ValueError('unknown performer '+actor)
                if 'round_arms' in p and not isinstance(p['round_arms'],bool):
                    raise ValueError('round_arms must be boolean')
                if p.get('round_arms') and (not p.get('arms') or project['cast'][actor].get('art_style')!='gouache'):
                    raise ValueError('round_arms requires native gouache authored arms')
                if p.get('arms') and not project['cast'][actor].get('identity'):
                    raise ValueError('authored arms require native identity art for '+actor)
                for key,dim in (('near',2),('far',2),('body',2),('head',2)):
                    if key in p and len(sample(p[key],0))!=dim:raise ValueError(actor+'.'+key+' needs 2 values')
                for key,enum in (('near_form',PALMS),('far_form',PALMS),('mood',EMOTE)):
                    if key in p and any(len(row)!=2 or row[1] not in enum for row in p[key]):raise ValueError('unknown '+key+' in '+actor)
                for side,windows in p.get('front_arms',{}).items():
                    if side not in ('near','far') or any(not 0<=a<b<=1 for a,b in windows):raise ValueError('invalid front-arm interval in '+actor)
            for ident,piece in data['pieces'].items():
                if ident not in project['props']:raise ValueError('unknown prop '+ident)
                variants=project['props'][ident].get('variants',{})
                for which in piece.get('variant',[]):
                    label=which[1]
                    if label not in variants:raise ValueError('missing art variant '+ident+'/'+str(label))
                for value in set(variants.values()):source_rgba(resolve_asset(str(root),value))
        except (KeyError,ValueError,TypeError,IndexError) as exc:raise ValueError(f'performance {name}: {exc}') from exc
    for shot in timeline:
        ref=shot.get('performance')
        if ref is None:continue
        if ref not in scores:raise ValueError(f"{shot['id']}: missing performance {ref}")
        data=scores[ref];sa,sb=shot['start'],shot['end']
        if sa<data['start']-.001 or sb>data['end']+.001:raise ValueError('shot lies outside shared performance clock '+ref)
        absent=set(data['actors'])-set(shot.get('actors',{}));missing=set(data['pieces'])-set(shot.get('items',{}))
        if absent or missing:raise ValueError(f"{shot['id']}: unstaged material actors {sorted(absent)!r}, pieces {sorted(missing)!r}")
        # Sample rendered placement and each attach/detach key even when export fps skips it.
        times={sa+(sb-sa)*i/24 for i in range(25)}
        mapping=[(b,a) for a,b in data['clock']] if 'clock' in data else None
        for p in data['actors'].values():
            for a in p.get('arms',{}).values():
                for keys in a.values():
                    for u,*_ in keys:
                        at=data['start']+(data['end']-data['start'])*retime_phase(u,mapping)
                        if sa<=at<=sb:times.add(at)
            for groups in p.get('contacts',{}).values():
                for g in groups:
                    for u in g['during']:
                        at=data['start']+(data['end']-data['start'])*retime_phase(u,mapping)
                        if sa<=at<=sb:times.add(at)
        for t in times:
            u=phase(data,t)
            for actor,perf in data['actors'].items():
                design=project['cast'][actor]
                if actor not in shot['actors']:continue
                s=actor_state(shot,actor,(t-sa)/(sb-sa))
                r=rig(s,design,t,index_color(actor)%997,0.); drive(data,actor,s,r,t)
                for side in set(perf.get('contacts',{}))|set(perf.get('arms',{})):
                    groups=perf.get('contacts',{}).get(side,[])
                    active=[g for g in groups if g['during'][0]-1e-10<=u<=g['during'][1]+1e-10]
                    if not active and side not in perf.get('arms',{}):continue
                    for g in active:
                        if not g.get('grasp'):continue
                        wristtrack=perf.get('arms',{}).get(side,{}).get('wrist')
                        free=sample_curve(wristtrack,u) if wristtrack else sample(perf[side],u) if side in perf else None
                        target=grip_wrist(r,side,socket(data,g['piece'],g['socket'],u))
                        if min(abs(u-x) for x in g['during'])<1e-8 and u not in (0.,1.):
                            if free is None or hypot(free[0]-target[0],free[1]-target[1])>1.5:
                                raise ValueError(f'{shot["id"]} {actor}.{side}: material grip release/acquire discontinuity at {t:.3f}s')
                    bw=CUT[design['identity']['frame']][0] if design.get('identity') else 1.
                    shoulder=r['P'](r['upper']((r['bw']*(21 if side=='near' else -20)*bw,-170)))
                    wrist=hand(r,side);length=hypot((wrist[0]-shoulder[0])/r['base'],(wrist[1]-shoulder[1])/(r['bh']*r['base']))
                    if length>88.:raise ValueError(f"{shot['id']} {actor}.{side}: grip out of reach at {t:.3f}s ({length:.1f} units >88); change blocking or art sockets")

def seated_knee(r,hip,ankle,native):
    """For an opted-in seat, solve plant-to-hip through a forward-pointing knee.
    Soles and ankles are unchanged. If a seat puts either leg beyond reach,
    change the pelvis/seat rather than stretching the leg or translating a foot.
    """
    amount=r.get('seat_legs',0)
    if not 0<=amount<=1:raise ValueError('seat_legs must be in [0,1]')
    if not amount:return native
    from .puppets import elbow
    ratio=r['bh'];a=(hip[0]/ratio,hip[1]);b=(ankle[0]/ratio,ankle[1])
    if hypot(b[0]-a[0],b[1]-a[1])>102.001:raise ValueError('seat beyond planted leg reach')
    point=elbow(a,b,51,-1);target=(point[0]*ratio,point[1])
    return tuple(x+(y-x)*amount for x,y in zip(native,target))

class PivotFoot:
    """A planted ankle axis vs a separate swing foot in a flat-stage turn."""
    def __init__(self,sole,lift,forward,side):
        self.sole,self.lift,self.forward,self.side=sole,lift,forward,side
    def point(self,x,y):
        # A yawed 2-D exposure foreshortens the shoe; its outer edge still
        # has width as it passes through the facing-front drawing.
        breadth=.30*(1-abs(self.forward))*self.side
        return self.sole+self.forward*x+breadth*(-y), -self.lift+y

def apply_pivot(spec,r,s,u):
    lo,hi=spec['during'];direction=spec['from']
    if not (0<=lo<hi<=1 and direction in ('right','left')):raise ValueError('invalid planted pivot')
    if u<lo:return
    p=min(1.,(u-lo)/(hi-lo));q=smooth(p)
    base=r['base'];initial=1 if direction=='right' else -1
    # One material ankle stays down. The body travels a half-stance round it,
    # and the other boot plants on the opposite side before weight returns.
    ankle0=r['world_x']+initial*23*base
    world_x=r['world_x']+initial*46*base*q; world_y=r['world_y']
    sign=initial if p<.5 else -initial
    r.update(sign=sign,world_x=world_x)
    r['P']=lambda xy: (world_x+sign*base*xy[0],world_y+base*r['bh']*xy[1])
    s['face']='right' if sign>0 else 'left'
    if p<1:
        if .28<p<.72:s['view']='front'
        step=sin(pi*p)**2
        swing=ankle0+initial*base*(-46+92*q)
        yaw=cos(pi*q)*initial/sign
        r['feet']={1:PivotFoot((ankle0-world_x)/(base*sign),0,yaw,sign),
                   0:PivotFoot((swing-world_x)/(base*sign),9.5*step,yaw,-sign)}
        r['_pivot_ik']=step
