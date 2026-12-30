"""Shot-independent authored hand performance and projected arm IK.

A hand socket is its wrist joint, never a prop centre. Palm chirality is the
anatomical near/far choice; crossing a shoulder changes neither that nor roll.
Angles are authored unwrapped actor-local degrees; 0 points forward (+x) and
90 downward (+y). Pose keys are on the performance's master clock.
"""
from math import hypot, isfinite, sqrt, radians, degrees, atan2
from .paper import smooth

SHAPE_LIMITS={'closure':(0,1),'point':(0,1),'pinch':(0,1),'roll':(-1,1)}
DEFAULTS={'closure':.28,'point':0.,'pinch':0.,'roll':1.}
FIELDS={'angle':1,'wrist':2,'elbow':2,**{k:1 for k in SHAPE_LIMITS}}

def validate_arm(spec):
    if set(spec)-set(FIELDS):
        raise ValueError('unknown arm channel '+str(set(spec)-set(FIELDS)))
    if 'angle' not in spec:
        raise ValueError('authored arm requires explicit unwrapped angle keys')
    for name,keys in spec.items():
        if not keys or keys[0][0]!=0 or keys[-1][0]!=1:
            raise ValueError(f'arm {name} keys must span 0..1')
        prev=-1
        for row in keys:
            if len(row)!=FIELDS[name]+1 or any(not isinstance(x,(int,float)) or not isfinite(x) for x in row):
                raise ValueError(f'invalid arm {name} key')
            if not prev<row[0]<=1:raise ValueError(f'unordered arm {name} key')
            prev=row[0]
            if name in SHAPE_LIMITS and not SHAPE_LIMITS[name][0]<=row[1]<=SHAPE_LIMITS[name][1]:
                raise ValueError(f'arm {name} out of range')
        if name=='angle' and any(abs(b[1]-a[1])>180 for a,b in zip(keys,keys[1:])):
            raise ValueError('angle jump >180 degrees; unwrap rotation or add breakdown')
    return True

def sample_curve(keys,u):
    """Monotone cubic (local PCHIP-like slopes), C1 at authored breakdowns.

    Unlike restarting ease-in/out at all keys, continued motion has a
    nonzero tangent. Reversals and explicit equal-value holds have zero
    tangent. Exact key positions and hold endpoints stay unmodified.
    """
    if u<=keys[0][0]:return tuple(keys[0][1:])
    if u>=keys[-1][0]:return tuple(keys[-1][1:])
    i=next(i for i in range(len(keys)-1) if u<=keys[i+1][0])
    a,b=keys[i],keys[i+1];dt=b[0]-a[0];v=(u-a[0])/dt
    result=[]
    for j in range(1,len(a)):
        def slope(k):
            if k==0 or k==len(keys)-1:return 0.
            prev,mid,nxt=keys[k-1:k+2]
            h0=mid[0]-prev[0];h1=nxt[0]-mid[0]
            l=(mid[j]-prev[j])/h0;r=(nxt[j]-mid[j])/h1
            if not l*r>0:return 0.
            w1=2*h1+h0;w2=h1+2*h0
            return (w1+w2)/(w1/l+w2/r)
        y=((2*v**3-3*v*v+1)*a[j]+(v**3-2*v*v+v)*dt*slope(i)
          +(-2*v**3+3*v*v)*b[j]+(v**3-v*v)*dt*slope(i+1))
        result.append(max(min(a[j],b[j]),min(max(a[j],b[j]),y)))
    return tuple(result)

def drive_arm(r,side,spec,u):
    """Sample the hand pose only, returning optional explicit world wrist."""
    frame={k:sample_curve(spec[k],u)[0] if k in spec else d for k,d in DEFAULTS.items()}
    frame['angle_deg']=sample_curve(spec['angle'],u)[0]
    frame['pole']=sample_curve(spec['elbow'],u) if 'elbow' in spec else None
    r.setdefault('_arm_frames',{})[side]=frame
    return sample_curve(spec['wrist'],u) if 'wrist' in spec else None

def arm_joint(r,s,side,shoulder,wrist,legacy):
    """One solver shared by actual arm art and foreground occlusion repaint.

    An elbow pole is a continuous projection of a 3D-like bend onto the
    stage, not an abrupt mirrored branch. At the degenerate fully folded
    target the explicit pole holds an elbow offset and the falloff avoids
    the divide-by-zero arbitrary side snap. Authors should not cross this
    singular pose without a breakdown; visible shortened lengths represent
    foreshortening rather than artificially longer bones.
    """
    f=r.get('_arm_frames',{}).get(side)
    if f is None:return legacy
    # All geometry in actor-local x,y. bh anisotropy belongs to r.P, not IK.
    dx=wrist[0]-shoulder[0];dy=wrist[1]-shoulder[1];d=hypot(dx,dy)
    pole=f['pole'] or ((11 if side=='near' else -14),40.)
    plen=hypot(*pole) or 1.
    px,py=pole[0]/plen,pole[1]/plen
    if d>1e-6:
        nx,ny=-dy/d,dx/d
        # Projection attenuates through edge-on arm poses. A full crossing
        # changes depth continuously; the elbow remains on the wrist chord.
        h=sqrt(max(0.,43.**2-(d*.5)**2))
        dot=px*nx+py*ny
        bend=max(-1.,min(1.,dot*1.35))
        a,b=dx*.5+nx*h*bend,dy*.5+ny*h*bend
    else:a,b=0.,0.
    mix=smooth(d/13.)
    j=(shoulder[0]+a*mix+px*43*(1-mix),
       shoulder[1]+b*mix+py*43*(1-mix))
    f['elbow']=j
    return j

def grip_offset(r,side):
    """Stage-space offset of the currently drawn grip landmark from wrist."""
    from .hand_art import contact_offset
    scale=r.get('hand_scale')
    if scale is None:raise ValueError('anatomical grip requires a native identity hand')
    f=r['_arm_frames'][side]
    dx,dy=contact_offset(f['closure'],f['point'],f['pinch'],f['roll'],f['angle_deg'],side,scale)
    return dx*r['base']*r['sign'],dy*r['base']*r['bh']

def grip_wrist(r,side,target):
    dx,dy=grip_offset(r,side)
    return target[0]-dx,target[1]-dy

def grip_world(r,side,wrist,scale):
    """Pinch landmark on the actual hand art, evaluated in world stage units."""
    from .hand_art import contact_offset
    f=r['_arm_frames'][side]
    dx,dy=contact_offset(f['closure'],f['point'],f['pinch'],f['roll'],f['angle_deg'],side,scale)
    return r['P']((wrist[0]+dx,wrist[1]+dy))
