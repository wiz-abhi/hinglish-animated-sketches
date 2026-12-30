"""Original five-digit wrist-anchored hand art. All poses share one landmark
graph; continuous closures and roll never use image cross-fades or change the
wrist socket. Motion callers own the actual rig and contact trajectory."""
from math import hypot, radians, cos, sin, isfinite
from .paper import tint
from .identity_art import curved
INK='#302933'
# index / middle / ring / little / opposing thumb: base, two bends, tip
OPEN=(
 ((7.4,-5.4),(13.4,-6.3),(16.9,-7.7),(20.0,-8.2)),
 ((8.6,-2.1),(15.5,-2.2),(19.0,-2.6),(22.0,-2.4)),
 ((8.0,1.5),(14.1,1.5),(17.0,2.5),(19.4,3.1)),
 ((6.9,4.9),(11.9,5.7),(14.5,7.0),(16.5,7.8)),
 ((1.8,4.4),(4.2,8.9),(8.3,10.4),(11.9,10.6)),
)
CLOSED=(
 ((7.4,-5.4),(12.1,-6.0),(13.2,-3.9),(10.2,-2.1)),
 ((8.6,-2.1),(13.4,-2.1),(13.3,.15),(10.6,.4)),
 ((8.0,1.5),(12.1,1.4),(12.4,3.6),(9.8,3.9)),
 ((6.9,4.9),(10.9,4.8),(10.9,6.0),(8.7,6.1)),
 ((1.8,4.4),(4.2,7.8),(8.0,6.6),(10.6,2.8)),
)
PINCH=(
 # Opposing pads bracket (13.8,0); remaining digits curl for negative space.
 ((7.4,-5.4),(11.6,-7.4),(15.2,-5.3),(13.8,-1.9)),
 ((8.6,-2.1),(13.0,-2.1),(13.1,.2),(10.6,1.4)),
 ((8.0,1.5),(12.2,1.4),(11.8,4.0),(9.1,3.9)),
 ((6.9,4.9),(10.3,4.7),(10.6,6.6),(8.0,6.4)),
 ((1.8,4.4),(6.3,7.5),(11.9,5.0),(13.8,1.9)),
)
POINT=(((7.4,-5.4),(13.4,-5.8),(18.2,-6.0),(23.2,-6.0)),CLOSED[1],CLOSED[2],CLOSED[3],((1.8,4.4),(4.6,7.8),(8.4,6.2),(11.0,2.8)))
RADII=((2.15,1.95,1.55,1.62),(2.25,1.95,1.65,1.7),(2.08,1.8,1.5,1.55),(1.8,1.5,1.25,1.4),(2.9,2.65,2.00,1.85))
PALM=((-4,-3.6),(-1,-3.9),(1.1,-4.8),(4.1,-6.3),(7.9,-7.1),(9.5,-5.7),(10,-2.1),(9.5,1),(8.5,5.7),(6.4,7),(3.3,6.3),(0,4.1),(-4,3.6))
FORMS={'open':(0.,0.,0.),'relaxed':(.30,0.,0.),'grip':(1.,0.,0.),'pinch':(1.,0.,1.),'point':(1.,1.,0.),'stop':(0.,0.,0.)}
def lerp(a,b,t):return a+(b-a)*t
def dimensions(closure,point,pinch,roll):
    vals=(closure,point,pinch,roll)
    if not all(isinstance(v,(int,float)) and isfinite(v) for v in vals):raise ValueError('finite hand channels required')
    if not all(0<=v<=1 for v in vals[:3]) or not -1<=roll<=1:raise ValueError('hand channels out of range')
    return vals
def glyphs(closure,point,pinch,roll):
    dimensions(closure,point,pinch,roll)
    result=[]
    for ix in range(5):
        dig=[]
        for a,b,c,d in zip(OPEN[ix],CLOSED[ix],POINT[ix],PINCH[ix]):
            dig.append(tuple(lerp(lerp(lerp(x,y,closure),z,point),w,pinch) for x,y,z,w in zip(a,b,c,d)))
        result.append(tuple(dig))
    return tuple(result)
def chirality(side):
    if side in ('near',1):return 1
    if side in ('far',-1):return -1
    raise ValueError('hand side must be near or far')
def transform(wrist,angle_deg,side,roll,scale):
    if not isinstance(angle_deg,(int,float)) or not isfinite(angle_deg) or not isinstance(scale,(int,float)) or not isfinite(scale) or not .15<=scale<=5:raise ValueError('invalid hand transform')
    hand=chirality(side);a=radians(angle_deg);co,si=cos(a),sin(a)
    def fn(x,y):
        u=x*scale;v=y*scale*hand*roll
        return wrist[0]+u*co-v*si,wrist[1]+u*si+v*co
    return fn
def contact_offset(closure,point,pinch,roll,angle_deg,side,scale):
    """Midpoint of terminal thumb/index pads. Full pinch: 13.8 distal units."""
    ds=glyphs(closure,point,pinch,roll)
    a,b=ds[0][-1],ds[-1][-1];fn=transform((0,0),angle_deg,side,roll,scale)
    return fn((a[0]+b[0])/2,(a[1]+b[1])/2)
def landmarks(closure,point,pinch,roll,angle_deg,side,scale):
    fn=transform((0,0),angle_deg,side,roll,scale)
    return {'wrist':(0.,0.),'digits':tuple(tuple(fn(*p) for p in row) for row in glyphs(closure,point,pinch,roll)), 'contact':contact_offset(closure,point,pinch,roll,angle_deg,side,scale)}
def draw_hand(c,r,side,wrist,angle_deg,closure,point,pinch,roll,skin,scale):
    """Actor-local hand angle in degrees, bounded curl channels, roll [-1,1].
    Same call for normal and foreground/contact passes; never edits the rig."""
    dimensions(closure,point,pinch,roll)
    ds=glyphs(closure,point,pinch,roll);P=r['P'];base=r['base'];hand=chirality(side)
    fn=transform(wrist,angle_deg,side,roll,scale)
    a=radians(angle_deg);co,si=cos(a),sin(a)
    width=(.76+.24*abs(roll))*scale
    lw=(.88 if abs(roll)>.35 else .79)*base
    shade=tint(skin,'#754655',.31);crease=tint(skin,'#694149',.62);lit=tint(skin,'#ffe6b4',.50)
    def q(pt):return P(fn(*pt))
    def line(pts,col=crease,w=1.):c.l([q(p) for p in pts],col,w*base)
    def pen(center,radii,fill):
        centers=[fn(*p) for p in center]
        def normal(a,b):
            dx=b[0]-a[0];dy=b[1]-a[1];L=hypot(dx,dy)
            return (-dy/L,dx/L) if L>1e-8 else (-si,co)
        normals=[normal(a,b) for a,b in zip(centers,centers[1:])]
        left=[];right=[]
        for j,(cx,cy) in enumerate(centers):
            aa,bb=normals[max(0,j-1)],normals[min(j,len(normals)-1)]
            nx,ny=aa[0]+bb[0],aa[1]+bb[1];ell=hypot(nx,ny)
            if ell<.22:nx,ny=bb
            else:nx,ny=nx/ell,ny/ell
            rad=radii[j]*width
            left.append((cx+nx*rad,cy+ny*rad));right.append((cx-nx*rad,cy-ny*rad))
        x,y=centers[-1];nx,ny=normals[-1];rad=radii[-1]*width;tx,ty=ny,-nx
        cap=[(x+(nx*.72+tx*.70)*rad,y+(ny*.72+ty*.70)*rad),(x+tx*rad,y+ty*rad),(x+(-nx*.72+tx*.70)*rad,y+(-ny*.72+ty*.70)*rad)]
        c.poly([P(pt) for pt in curved(tuple(left+cap+right[::-1]))],fill,INK,lw)
    if roll<0:pen(ds[-1],RADII[-1],shade)
    for k in (3,2,1,0):
        pen(ds[k],RADII[k],tint(skin,'#7c4c50',.08+(3-k)*.008))
    # Heel overlaps arm at fixed root. At edge view a nonzero projected depth
    # avoids its collapse to a line. Draw no seam over arm at the root.
    # The palm is a rounded volume. Its projected cross-section retains
    # depth even edge-on; only the articulated digit positions cross over.
    depth=(roll*roll+.33*(1-roll*roll))**.5
    def palmpt(x,y):
        u=x*scale;v=y*scale*hand*depth
        return P((wrist[0]+u*co-v*si,wrist[1]+u*si+v*co))
    c.poly([palmpt(*p) for p in curved(PALM)],skin,None)
    c.l([palmpt(*p) for p in curved(PALM[:5],False)],INK,lw)
    c.l([palmpt(*p) for p in curved(PALM[8:],False)],INK,lw)
    if roll>=0:pen(ds[-1],RADII[-1],skin)
    if roll>.38:
        line([(1.5,3.3),(3.5,1.2),(4.1,-.45)],crease,.86)
        line([(5,-4),(6.1,-2.4),(6.6,-.6)],shade,.75)
        line([(0,-2),(1.9,-2.8),(3.1,-2.5)],lit,1.1)
    elif roll<-.38:
        line([(1,-1),(4,-1.8),(6.2,-2.6)],lit,1.05)
        line([(5.5,1.3),(7.5,1.65)],shade,.75);line([(5.3,3),(7,3.15)],shade,.75)
    if abs(roll)>.4:
        for k in (0,1,2,3):
            b=ds[k][1];a0=ds[k][0]
            ax,ay=b[0]-a0[0],b[1]-a0[1];L=hypot(ax,ay) or 1
            nx,ny=-ay/L,ax/L;span=.78*RADII[k][1]
            line([(b[0]+nx*span,b[1]+ny*span),(b[0]-nx*span,b[1]-ny*span)],shade,.64)
    return contact_offset(closure,point,pinch,roll,angle_deg,side,scale)
