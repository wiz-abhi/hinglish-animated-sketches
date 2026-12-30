"""Original painted paper puppets. Skin, hair and costumes are coloured in UV space;
all brow, eye, mouth, limb and hand acting is driven by the ordinary stage rig.
Draw once per identity/view, then reuse the actor-local, grained RGBA painting.
No file reads, model downloads, records of particular actor IDs or frame noise.
"""
import math
import random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops
from .identity_art import EMOTE, curved, mouth
from .paper import tint

INK = '#302934'
CREAM = '#ffefcd'
EYE = '#fff6df'
VIEWS=('front','three-quarter','profile','rear')
# A face-local coordinate is a design unit, not a screen pixel. Left-facing
# actors transform this very same actor/art through the real rig mirror.
B=(-51,-57,49,43)
S=4

class Paint:
    def __init__(self):
        self.im=Image.new('RGBA',((B[2]-B[0])*S,(B[3]-B[1])*S))
        self.d=ImageDraw.Draw(self.im)
    def p(self,q):return ((q[0]-B[0])*S,(q[1]-B[1])*S)
    def shape(self,pts,fill,edge=INK,width=1.55):
        pts=[self.p(p) for p in curved(tuple(pts))]
        self.d.polygon(pts,fill=fill)
        if edge:self.d.line(pts+[pts[0]],fill=edge,width=max(1,round(width*S)),joint='curve')
    def mark(self,pts,col,width=1.3):
        self.d.line([self.p(q) for q in curved(tuple(pts),False)],fill=col,width=max(1,round(width*S)),joint='curve')
    def egg(self,x,y,rx,ry,col,edge=None,width=1.2):
        self.d.ellipse([self.p((x-rx,y-ry)),self.p((x+rx,y+ry))], fill=col,outline=edge,width=round(width*S))
    def grain(self):
        # Fine dry-brush tooth bound to a surface, never snow on a moving face.
        noise=grain().convert('RGB'); a=self.im.getchannel('A')
        rgb=ImageChops.add(self.im.convert('RGB'),noise,offset=-128)
        self.im=Image.merge('RGBA',(*rgb.split(),a))
        return self.im

@lru_cache(1)
def grain():
    rng=random.Random(81016);w=(B[2]-B[0])*S;h=(B[3]-B[1])*S
    return Image.frombytes('L',(w,h),bytes(max(0,min(255,round(128+rng.gauss(0,3.4)))) for _ in range(w*h)))

def base_head(p,view,jaw,cut,skin,hair,accent,accessory,age):
    """Four separately drawn silhouettes, with a single exterior nose only in profile."""
    sh,ln,el=p.shape,p.mark,p.egg
    shadow=tint(skin,'#90445c',.33); mid=tint(skin,'#ffc58c',.16); light=tint(skin,'#ffe3ad',.35)
    hairlit=tint(hair,'#bf9990',.31); hairedge=tint(hair,'#0e2132',.38); hairgleam=tint(hair,'#efd2a6',.47)
    broad=jaw in ('square','round'); point=jaw in ('heart','angular')
    chin=24 if broad else 14 if point else 17
    if cut in ('braid','bun'):
        if cut=='bun':
            bx=-26 if view=='profile' else -24 if view=='three-quarter' else -3 if view=='rear' else -18
            sh([(bx-8,-34),(bx-1,-43),(bx+9,-43),(bx+16,-37),(bx+16,-28),(bx+10,-20),(bx,-18),(bx-10,-24)],hair)
            ln([(bx-5,-30),(bx,-37),(bx+7,-37),(bx+10,-32)],hairlit,2)
            ln([(bx-8,-27),(bx,-23),(bx+9,-25)],hairedge,1.5)
            ln([(bx-9,-28),(bx,-25),(bx+9,-27)],accent,1.2)
        else:
            bx=-23 if view!='rear' else 1
            for i in range(4):sh([(bx-2+(-1)**i*3,6+i*6),(bx+6,7+i*6),(bx+7,14+i*6),(bx+2,18+i*6),(bx-5,14+i*6),(bx-6,10+i*6)],hair)
            ln([(bx-3,33),(bx,34),(bx+5,32)],accent,2.5)
    faces={
      'front':[(-24,-25),(-10,-33),(11,-31),(24,-23),(27,-11),(27,3),(25,14),(chin,24),(6,31),(-4,31),(-chin,24),(-25,16),(-28,3),(-28,-11)],
      'three-quarter':[(-27,-20),(-11,-32),(10,-32),(24,-22),(27,-8),(27,1),(27,11),(23,19),(chin,25),(8,31),(-1,30),(-14,24),(-24,14),(-28,1)],
      'profile':[(-23,-23),(-9,-32),(8,-31),(20,-23),(23,-12),(23,-4),(28,1),(34,6),(32,10),(26,11),(26,16),(24,22),(chin,28),(9,30),(-4,24),(-17,18),(-24,8),(-26,-7)],
      'rear':[(-23,-24),(-4,-32),(14,-29),(25,-17),(26,0),(20,18),(9,24),(-6,26),(-20,19),(-26,3)]}
    if view=='profile':
        # Different *structural* bridge, tip and lower lip on each native side view.
        faces['profile'][4:10]={'round':[(22,-12),(23,-3),(27,1),(34,5),(33,9),(27,11)],
              'square':[(25,-13),(25,-6),(29,-1),(37,8),(33,10),(27,11)],
              'long':[(22,-12),(24,-5),(29,0),(37,6),(34,9),(27,10)]}.get(jaw,
                 [(22,-12),(22,-2),(25,2),(31,3),(32,7),(26,10)])
    sh(faces[view],skin)
    if view!='rear':
        sh([(-22,-8),(-17,-13),(-12,-10),(-11,3),(-5,12),(4,19),(10,22),(min(chin-3,13),23),(7,27),(0,27),(-12,20),(-21,12)],shadow,None)
        sh([(-7,5),(-1,3),(4,3.8),(5,6.5),(1,9),(-5,10),(-9,8)],mid,None)
        ln([(-6,6),(-2,5.2),(1,5.5)],light,1.2)
        if accessory=='glasses':
            # Reflected fill below eye, not a second high-contrast profile line.
            ln([(-14.5,5.5),(-13,9),(-10.7,11.2)],tint(skin,'#ffdc9f',.52),1.25)
    earx={'front':-26,'three-quarter':-21,'profile':-15,'rear':-23}[view]
    if view=='front':el(26,2,4.5,7.1,skin,INK,1.5)
    if view=='rear':el(23,3,5,7.5,skin,INK)
    sh([(earx+2,-3),(earx-2,-5),(earx-6,-3),(earx-6.5,2),(earx-3,8),(earx+.5,9),(earx+3,6)],skin)
    ln([(earx-4,.7),(earx-2,-.4),(earx,.6),(earx-1.4,3.4),(earx,4.7)],shadow,1.2)
    if accessory=='studs':
        el(earx+.1,8.3,2.2,2.4,'#f1bc52',INK,.9);el(earx-.4,7.8,.6,.5,CREAM)
    if accessory=='hearing-aid':ln([(earx-4,4),(earx-6,1),(earx-5,-4),(earx,-5)],accent,2.2)
    # Swept paper cutouts vs a crown of curls vs bun/braid: different outlines,
    # not a stack of dark circles or an identical scallop silhouette.
    rear=view=='rear'
    if cut=='bald':
        sh([(-26,0),(-27,-13),(-22,-18),(-19,-16),(-21,-9),(-19,0),(-23,4)],hair)
        ln([(-11,-23),(-4,-27),(5,-27)],light,2.1)
        if rear:ln([(-20,10),(-10,13),(2,14),(18,10),(22,5)],hair,4)
    elif rear:
        if cut in ('quiff','crop'):
            crest=[(-25,-18),(-28,-29),(-17,-28),(-15,-38),(-8,-35),(5,-44),(12,-44),(9,-37),(23,-41),(28,-38),(20,-30),(28,-27),(19,-17)]
            if cut=='crop':crest=[(x,(y+17)*.72-17) for x,y in crest]
            sh(crest,hair)
        if cut=='coils':
            for x,y,rx,ry in [(-22,-7,8,8),(-26,-18,7,8),(-19,-27,8,9),(-10,-32,8,9),(1,-34,9,9),(13,-32,8,9),(23,-27,8,8),(27,-17,7,8),(24,-7,8,7)]:
                el(x,y,rx,ry,hair,INK)
        sh([(-26,-2),(-27,-18),(-19,-29),(-6,-35),(11,-34),(23,-26),(29,-12),(27,2),(22,10),(17,12),(15,18),(3,17),(-7,22),(-11,18),(-17,20),(-18,13),(-25,8)],hair)
        for x in (-14,-3,8,17):
            ln([(x-6,-23),(x-2,-14),(x+2,-5),(x+1,6)],hairlit,1.35)
        if cut=='coils':
            for x,y in [(-23,-19),(-13,-29),(1,-30),(11,-27),(23,-20),(-10,-16),(3,-12),(-17,-1)]:
                ln([(x-3,y+2),(x-3,y-.8),(x-1,y-2.5),(x+1.7,y-2.1)],hairlit,1.2)
        if cut=='bun':
            sh([(-10,-2),(-3,-9),(9,-8),(16,-2),(17,7),(10,12),(1,14),(-10,9)],hair,hairedge)
            ln([(-5,5),(-3,-1),(4,-3),(10,0),(9,6),(3,9)],hairlit,1.7)
    elif cut in ('bun','braid','part'):
        sh([(-26,5),(-31,-5),(-31,-17),(-26,-28),(-17,-34),(-5,-37),(9,-34),(21,-28),(28,-18),(26,-13),(20,-14),(14,-17),(8,-23),(2,-18),(-8,-12),(-18,-9),(-20,-3),(-21,4),(-24,7)],hair)
        sh([(-28,-15),(-22,-26),(-9,-32),(3,-32),(-3,-28),(-13,-24),(-22,-18)],hairlit,None)
        for a in (0,5):ln([(-25,-11-a),(-18,-17-a),(-6,-21-a),(3,-26-a)],hairedge,1)
        ln([(-16,-27),(-9,-30),(-2,-31)],hairgleam,.85)
        ln([(8,-30),(15,-26),(23,-20)],hairlit,1.1)
    elif cut in ('quiff','crop'):
        crest=[(-27,3),(-33,-4),(-30,-12),(-34,-20),(-27,-21),(-29,-29),(-19,-28),(-17,-39),(-7,-35),(4,-44),(11,-45),(9,-38),(23,-42),(29,-39),(22,-32),(34,-31),(35,-27),(28,-21),(14,-18),(6,-16),(2,-19),(-6,-14),(-14,-13),(-18,-5),(-20,3)]
        if cut=='crop':crest=[(x,(y+15)*.68-15 if y<-15 else y) for x,y in crest]
        sh(crest,hair)
        sh([(-24,-21),(-13,-27),(0,-32),(13,-36),(16,-35),(5,-29),(-8,-23),(-17,-20)],hairlit,None)
        ln([(-29,-9),(-22,-16),(-12,-18)],hairedge,2);ln([(-7,-27),(1,-31),(9,-34)],hairgleam,1)
        ln([(10,-22),(19,-26),(28,-27)],hairlit,1.4)
    else:
        sh([(-26,4),(-32,-1),(-32,-9),(-36,-14),(-34,-21),(-29,-24),(-29,-31),(-21,-34),(-15,-33),(-12,-39),(-4,-39),(0,-36),(7,-42),(13,-39),(16,-36),(24,-37),(29,-31),(28,-27),(34,-22),(32,-16),(25,-11),(18,-14),(13,-10),(5,-13),(-1,-10),(-9,-13),(-17,-9),(-22,-1)],hair)
        for x,y in [(-26,-19),(-16,-29),(-5,-32),(7,-31),(20,-28),(23,-19),(-15,-18),(1,-22)]:
            ln([(x-3,y+2),(x-2,y-1.5),(x+1,y-2.8),(x+3,y-1.8)],hairlit,1.3)
    if not rear and age=='elder':
        ln([(-21,-16),(-16,-20),(-12,-22)],'#c7b7a6',1.6)
        ln([(-17,-19),(-12,-23),(-8,-24)],'#d7cabc',1)
    return p.grain()

@lru_cache(128)
def head_art(view,jaw,cut,skin,hair,accent,accessory,age):
    return base_head(Paint(),view,jaw,cut,skin,hair,accent,accessory,age)

def paste(c,im,u,B):
    a=c.p(u(B[0],B[1]));b=c.p(u(B[2],B[3]));ax,ay=a;bx,by=b
    left,right=sorted((ax,bx));top,bottom=sorted((ay,by));cw,ch=c.image.size
    x0=max(0,math.floor(left));y0=max(0,math.floor(top));x1=min(cw,math.ceil(right));y1=min(ch,math.ceil(bottom))
    if x0>=x1 or y0>=y1:return
    # Inverse map so half-clipped close-ups and mirrored actors share exactly one UV texture.
    xs=(im.width/(bx-ax));ys=im.height/(by-ay)
    tr=(xs,0,(x0-ax)*xs,0,ys,(y0-ay)*ys)
    tile=im.transform((x1-x0,y1-y0),Image.Transform.AFFINE,tr,Image.Resampling.BILINEAR)
    c.image.paste(tile,(x0,y0),tile.getchannel('A'))

def head(c,d,s,r,t,seed,level):
    p=d['identity'];view=s.get('view','three-quarter')
    if view not in VIEWS:raise ValueError('unknown character view')
    skin,hair,accent=d['skin'],d['hair'],d['accent'];j=p['jaw'];frame=p['frame'];age=p['age']
    hx,hy=r['head'];hy+=4
    wide={'round':1.30,'angular':1.16,'square':1.22,'heart':1.22,'long':.99}[j]
    tall={'round':1.12,'angular':1.16,'square':1.09,'heart':1.13,'long':1.35}[j]
    big=1.24 if age=='child' else 1.12 if age=='teen' else 1.07
    wide*=big;tall*=big;P=r['P'];scale=r['base']*min(wide,tall)
    def u(x,y):return P((hx+x*wide,hy+y*tall))
    def ln(pts,col,width=1):c.l([u(x,y) for x,y in curved(tuple(pts),False)],col,width*scale)
    def sh(pts,col,edge=INK,width=1.4):
        c.poly([u(x,y) for x,y in curved(tuple(pts))],col,edge,width*scale)
    def el(x,y,w,h,col):
        a,b=u(x,y);c.el(a,b,w*wide*r['base'],h*tall*r['base']*r['bh'],col)
    paste(c,head_art(view,j,p['haircut'],skin,hair,accent,p['accessory'],age),u,B)
    if view=='rear':return
    mood=s.get('mood','neutral');op,by,tilt,smile,eg=EMOTE.get(mood,EMOTE['neutral'])
    # Avoid paired detached eyeballs: a shared line of action, individual far-eye foreshortening.
    eyes={'front':((-11,-4,1),(11,-4,1)),'three-quarter':((-4,-4,1),(16,-5,.78)),
          'profile':((16,-5,.83),)}[view]
    lid_style='heavy' if age=='elder' or frame in ('broad','pear') else 'round'
    skinshadow=tint(skin,'#813f51',.48); brow=tint(hair,'#372332',.10)
    target={'right':2.7,'left':-2.7,'down':0,'up':0}.get(s.get('look'),1.15)
    direction=target*r['sign']+eg*.4
    look_y={'up':-1.5,'down':1.7}.get(s.get('look'),.65 if mood=='embarrassed' else -.4)
    blink=s.get('blink',((t+seed*.137)%3.17)<.105)
    for i,(x,y,k) in enumerate(eyes):
        ow=(10.7 if lid_style=='round' else 9.1)*k
        oh=(8.8 if lid_style=='round' else 5.9)*max(.25,op)*(1.00 if i==0 else .96)
        # Asymmetry is motivated by the attitude rather than random oscillation.
        if mood in ('confused','suspicious','smug') and i==0:oh*=1.10
        if blink:
            ln([(x-ow,y),(x-ow*.33,y+1),(x+ow*.27,y+1.2),(x+ow,y-.45)],brow,1.65)
        else:
            sh([(x-ow,y+.6),(x-ow*.85,y-oh*.51),(x-ow*.42,y-oh*.95),(x+ow*.24,y-oh),(x+ow*.76,y-oh*.67),(x+ow,y-.3),(x+ow*.83,y+oh*.45),(x+ow*.37,y+oh*.78),(x-ow*.29,y+oh*.81),(x-ow*.74,y+oh*.56)],EYE,INK,1.05)
            px=x+max(-ow*.43,min(ow*.43,direction*k));py=y+max(-oh*.20,min(oh*.19,look_y))
            el(px,py,min(3.5,ow*.51),min(5.05,oh*.68),tint(hair,'#8e5a3d',.43))
            el(px+.1,py+.05,min(2.05,ow*.31),min(3.6,oh*.53),INK)
            if oh>2.5:el(px-.85,py-1.18,.78,.86,'#fffee5')
            ln([(x-ow-.4,y+.3),(x-ow*.62,y-oh*.79),(x+ow*.18,y-oh),(x+ow*.74,y-oh*.68),(x+ow+.25,y-.2)],brow,1.7)
            if lid_style=='heavy':ln([(x-ow*.51,y+oh+1.4),(x-.2,y+oh+1.6),(x+ow*.58,y+oh*.85)],skinshadow,.85)
        if p['accessory']=='glasses':
            xx,yy=u(x,y);c.el(xx,yy,(ow+2.1)*wide*r['base'],(6.5*k+1.6)*tall*r['base']*r['bh'],None,INK,1.35*r['base'])
        yb=y-max(5.7,oh)-2.8+by+(-1.6 if i==0 and mood in ('smug','suspicious','confused','forced-polite') else 0)
        sl=tilt*(1 if i==0 and view!='profile' else -1)
        sh([(x-ow,yb+.6-sl),(x-ow*.56,yb-1.0-sl*.5),(x-.7,yb-2.2),(x+ow*.70,yb-1.0+sl*.7),(x+ow,yb+sl),(x+.2,yb+.7),(x-ow*.63,yb+1.9-sl*.4)],brow,None)
    if p['accessory']=='glasses':
        if len(eyes)>1:ln([(eyes[0][0]+7,-4),(eyes[1][0]-5,-4)],INK,1.3)
        ln([(-19,-2),(eyes[0][0]-7,-4)],INK,1.1)
    # Only profile has a projected outline nose; front and 3/4 have internal noses.
    if view=='three-quarter':ln([(8,-.1),(8.9,3.6),(12,6),(11,7.5),(7.8,8.0)],skinshadow,1.28)
    if view=='front':ln([(-1,1),(-2.7,5.7),(-1,7.2),(2.5,7)],skinshadow,1.22)
    if view=='profile':ln([(26,8.5),(28.6,8.9)],skinshadow,.82)
    mx=0 if view=='front' else 8 if view=='three-quarter' else 17
    if p['accessory']=='moustache':
        sh([(mx-9,12),(mx-7,9),(mx-2,8),(mx+.7,9),(mx+4,8),(mx+9,11),(mx+7,12.5),(mx+1,11.2),(mx-5,12.5)],hair,None)
    if p['accessory']=='studs' and view!='profile':
        bx=9 if view=='three-quarter' else 0
        el(bx,-16,.95,1.4,'#a64249')
    if mood in ('embarrassed','guilty','panic'):
        x=0 if view=='three-quarter' else 11
        for k in (0,2.8):ln([(x+k,7.7),(x+k+1.2,11)],tint(skin,'#bb646c',.6),1)
    vis=s.get('_viseme') or ('open' if level>.11 else 'neutral' if level>.008 else 'rest')
    if vis=='rest' and mood in ('panic','alarm','surprised','confused'):
        # Silent acting, not a faked syllable. Air catches when the rule changes.
        squeeze=.69 if view=='profile' else 1
        if mood in ('panic','alarm'):
            sh([(mx-7*squeeze,16),(mx-3*squeeze,13),(mx+2*squeeze,13),(mx+6*squeeze,16),(mx+5*squeeze,19),(mx,20),(mx-5*squeeze,19)],'#653d42',INK,1.2)
            ln([(mx-4*squeeze,15.8),(mx,14.5),(mx+4*squeeze,15.3)],CREAM,1.2)
        else:
            ln([(mx-6*squeeze,17.8),(mx-2*squeeze,15.3),(mx+3*squeeze,16),(mx+5*squeeze,15.6)],INK,1.7)
    elif vis=='rest' and mood in ('happy','smug','pleased','relief','proud','confident','neutral'):
        smile={'happy':5,'smug':4.8,'pleased':4,'relief':3.2,'proud':3.5,'confident':3.7,'neutral':1.55}[mood]
        ln([(mx-6.6,16),(mx-2.5,17.5),(mx+2.7,17),(mx+7,17-smile)],INK,1.65)
    else:mouth(ln,sh,mx,16.1,vis,smile,skin,.89 if view=='profile' else 1.30)
    if vis=='rest' and mood in ('deadpan','suspicious','annoyed','embarrassed'):
        ln([(mx-2,20),(mx+.5,20.7),(mx+3,20.2)],skinshadow,.8)

def wardrobe(c,d,s,r):
    """Tailored upper garment silhouette and overlaps. Creases/cross-stitching
    move with their sewn fabric and the same pelvis/shoulder as the IK actor."""
    p=d['identity'];outfit=p['outfit'];bw=r['bw'];P=r['P'];base=r['base'];lean=r['lean'];cr=r['crouch']
    shirt=d['shirt'];accent=d['accent'];hem=-82 if outfit in ('kurta','sari') else -101
    shadow=tint(shirt,'#3f283b',.38);midtone=tint(shirt,'#63314b',.17);lit=tint(shirt,'#ffe4a7',.27)
    back=s.get('view')=='rear'
    pear=p['frame'] in ('pear','compact'); taper=1.16 if pear else 1 if p['frame']=='balanced' else .86
    def q(pt):
        x,y=pt;f=max(0,min(1,(-y-99)/71));return P((x*bw*(1+(taper-1)*(1-f))+lean*(.30+.70*f),y+cr))
    def sh(pts,col,edge=INK,lw=1.6):c.poly([q(x) for x in curved(tuple(pts))],col,edge,lw*base)
    def ln(pts,col,lw):c.l([q(x) for x in curved(tuple(pts),False)],col,lw*base)
    def egg(x,y,w,h,col,edge=None):a,b=q((x,y));c.el(a,b,w*base*bw,h*base*r['bh'],col,edge,1*base)
    # Neck beneath collar, subtly contrasting side plane.
    sh([(-9,-203),(8,-204),(8,-188),(13,-181),(4,-171),(-10,-176),(-13,-182),(-8,-190)],d['skin'])
    sh([(-8,-199),(8,-200),(8,-190),(1,-184),(-8,-186)],tint(d['skin'],'#83444f',.40),None)
    sh([(-14,-182),(-22,-178),(-30,-167),(-31,-155),(-26,-147),(-23,-126),(-29,hem-4),(-26,hem),(2,hem+4),(26,hem),(28,hem-4),(23,-129),(27,-153),(30,-165),(21,-175),(12,-180),(8,-176),(1,-173),(-6,-174)],shirt)
    # Broader hips and distinct taper are visible at phone size, not just in face charts.
    sh([(-25,-169),(-19,-161),(-19,-142),(-17,-129),(-20,hem-5),(-10,hem+1),(-25,hem-1),(-28,hem-4),(-23,-128),(-26,-146),(-29,-156)],shadow,None)
    sh([(16,-166),(21,-170),(24,-157),(19,-145),(20,-128),(24,hem-7),(19,hem-5),(15,-129)],midtone,None)
    ln([(-25,hem-3),(-9,hem-.5),(9,hem-1),(23,hem-4)],lit,2)
    ln([(-21,-143),(-16,-146),(-12,-151)],midtone,1.1)
    ln([(20,-125),(15,-123),(11,-119)],shadow,1)
    if outfit=='sari':
        a=accent;shade=tint(a,'#914359',.34)
        sh([(-17,-178),(-24,-173),(-22,-162),(-17,-151),(1,-135),(16,-112),(17,hem-4),(28,hem-2),(25,-118),(19,-138),(0,-160)],a)
        sh([(-19,-174),(-22,-170),(-12,-151),(9,-132),(21,-108),(20,hem-5),(25,hem-4),(22,-117),(13,-138),(-6,-158)],shade,None)
        ln([(-19,-175),(-10,-159),(10,-139),(20,-123),(24,-102)],tint(a,CREAM,.59),1.7)
        for i in range(5):
            x=-12+i*5.9;y=-162+i*6.8
            sh([(x-2,y),(x-.7,y-2),(x+1.5,y),(x+1,y+2.4)],shirt,None)
        # The neck ornament follows the collar rather than floating over the mouth.
        ln([(-9,-177),(-4,-171),(2,-169),(9,-173)],'#e9bf76',1.25)
        egg(2,-168,1.7,2.25,'#e8b85b',INK)
        for i in range(3):ln([(-13+i*7,-116),(-12+i*6,-100),(-16+i*6,hem-5)],shadow,1.1)
    elif outfit=='jacket':
        if back:
            ln([(-24,-160),(-6,-155),(12,-155),(24,-160)],lit,2)
            ln([(0,-155),(-1,-133),(0,hem-5)],shadow,1.2)
        else:
            sh([(-12,-178),(-4,-170),(2,-169),(8,-178),(13,-174),(12,-143),(7,hem),(1,hem+2),(-5,-143)],tint(shirt,CREAM,.67),INK,1)
            for i in range(5):ln([(-2,-154+7*i),(2,-153+7*i),(9,-154+7*i)],tint(shirt,'#fff1cb',.30),1.4)
            for k in (-1,1):
                sh([(k*14,-179),(k*22,-170),(k*16,-155),(k*13,-155),(k*16,-150),(k*7,-134),(k*7,-154)],midtone)
                ln([(k*18,-169),(k*12,-155),(k*14,-150),(k*9,-141)],lit,1.4)
                ln([(k*21,-122),(k*11,-117)],accent,2.3)
            egg(13,-157,2.4,2.0,accent,INK)
        # Lit denim edge and elbow patch separate a cool jacket from a cool wall.
        ln([(-20,-173),(-24,-170),(-27,-163)],tint(shirt,CREAM,.62),1.9)
        ln([(18,-169),(21,-164),(21,-159)],lit,1.6)
        ln([(-22,hem-5),(0,hem-3),(22,hem-6)],shadow,1.4)
    elif outfit=='sweater':
        for i in range(3):ln([(-23,-155+6*i),(-11,-150+6*i),(0,-154+6*i),(11,-150+6*i),(24,-153+6*i)],accent,2.4)
    elif outfit=='dungarees':
        sh([(-20,-176),(-13,-178),(-8,-151),(9,-151),(17,-177),(23,-173),(17,-142),(21,-127),(24,hem),(1,hem+2),(-25,hem),(-20,-125),(-15,-143)],accent)
        ln([(-8,-141),(-7,-132),(1,-129),(8,-132),(9,-141)],shadow,1.5)
        for x in (-12,13):egg(x,-151,1.8,1.8,lit,INK)
    elif outfit=='kurta':
        if back:ln([(-20,-164),(-3,-160),(21,-162)],lit,1.6)
        else:
            sh([(-12,-178),(-5,-176),(1,-172),(8,-178),(14,-176),(13,-167),(6,-160),(4,-146),(-1,-146),(-3,-160),(-11,-167)],shadow)
            ln([(-11,-175),(-4,-167),(1,-164),(1,-151)],accent,1.5)
            ln([(12,-174),(8,-168),(4,-165),(4,-151)],accent,1.35)
            for x in (-17,-13,15,19):
                for y in (-151,-141,-131):
                    ln([(x-1.3,y),(x,y-1.8),(x+1.6,y-.4)],tint(accent,CREAM,.13),.85)
            for yy in (-159,-154,-149):egg(2,yy,.7,1,accent)
        ln([(-24,hem-5),(-12,hem-3),(4,hem-2),(23,hem-6)],accent,1.6)
    elif back:ln([(-22,-162),(-3,-158),(20,-161)],lit,1.4)
    else:
        sh([(-13,-180),(-2,-173),(4,-173),(13,-180),(17,-173),(10,-164),(2,-170),(-6,-163),(-17,-172)],midtone)
        ln([(1,-170),(3,-155),(3,-135),(4,hem-5)],shadow,1.5)
        for yy in (-159,-144,-129,-114):egg(3,yy,1.2,1.2,accent)
        sh([(10,-150),(21,-151),(21,-140),(15,-137),(10,-140)],lit,None)
    # Block-print texture, sparse in the light and clustered in shadow; not screen noise.
    for k,(x,y) in enumerate([(-16,-136),(-18,-133),(-15,-130),(-15,-122),(-17,-117),(-14,-115),(17,-145),(18,-139),(19,-135)]):
        ln([(x,y),(x+1.6,y-1.9)],lit,.65 if k%2 else .85)

def dress_skirt(c,d,r):
    """Sari's weight hangs from the pelvis; hem responds to the articulated feet
    only enough to show the stepping ankle. Sits in front of trousers, behind arms."""
    if d['identity']['outfit']!='sari':return
    P=r['P'];cr=r['crouch'];lean=r['lean'];bw=r['bw'];base=r['base'];col=d['shirt'];acc=d['accent']
    left,right=-21,25
    if r['feet']:
        left=min(-19,r['feet'][0].point(0,-8)[0]*.82)
        right=max(18,r['feet'][1].point(0,-8)[0]*.82)
    hem=-17+min(cr*.16,4)
    def pts(a):return [P(z) for z in curved(tuple(a))]
    def sh(a,fill,edge=INK,lw=1.6):c.poly(pts(a),fill,edge,lw*base)
    def ln(a,fill,lw):c.l([P(z) for z in curved(tuple(a),False)],fill,lw*base)
    x=lean*.3
    sh([(x-24*bw,-118+cr),(x+23*bw,-118+cr),(x+28*bw,-92+cr),(right+5,-57+cr*.4),(right+11,hem-1),(right-2,hem+2),(3,hem),(left+3,hem+4),(left-9,hem+1),(left-5,-50+cr*.35),(x-26*bw,-85+cr)],col)
    sh([(x-17*bw,-106+cr),(x-9,-91+cr),(x-8,-67+cr*.6),(left+2,hem+1),(left-7,hem),(left-2,-50)],tint(col,'#482d46',.34),None)
    sh([(x+4,-104+cr),(x+12,-95+cr),(right-6,-66+cr*.45),(right+2,hem),(right-3,hem+1),(x+4,-57)],tint(col,'#4d3246',.23),None)
    for k in (0,1,2):
        ln([(x-9+k*6,-89+cr),(x-10+k*6,-69+cr*.6),(left+9+k*6,hem-4)],tint(col,'#e7a399',.28),1.1)
    ln([(left-7,hem-3),(left+3,hem-.5),(1,hem-4),(right-3,hem-1),(right+8,hem-5)],acc,2.8)

def shoes(c,d,r,shoe,side):
    """Shoe drawings share the original rolling foot transform and floor line."""
    outfit=d['identity']['outfit'];accent=d['accent'];skin=d['skin'];P=r['P'];base=r['base']
    def sh(a,col,edge=INK,w=1.5):c.poly([P(shoe(q)) for q in curved(tuple(a))],col,edge,w*base)
    def ln(a,col,w):c.l([P(shoe(q)) for q in curved(tuple(a),False)],col,w*base)
    if outfit in ('sari','kurta'):
        sh([(-8,-10),(3,-11),(7,-8),(15,-7),(19,-4),(19,-2),(6,-1),(-8,-2)],skin)
        sh([(-8,-3),(0,-3),(10,-3),(19,-4),(20,-3),(19,-.9),(2,0),(-8,-.5),(-10,-1.8)],'#51414b')
        ln([(-3,-8),(1,-8.5),(5,-5)],accent,3)
        ln([(6,-6.8),(9,-6.5),(12,-4.2)],d['shirt'],2.5)
    else:
        sh([(-9,-14),(-4,-15.5),(2,-14),(5,-11),(11,-9),(18,-7),(20,-5),(19,-2),(6,-1),(-9,-2)],tint(d['pants'],'#e5d5b4',.13))
        ln([(-8,-3),(1,-2.7),(15,-3),(20,-4.8)],'#e2d3b2',2.5)
        ln([(2,-11.9),(6,-12.2)],accent,1.8);ln([(5,-10),(9,-10.5)],accent,1.7)

def rounded_flesh(c,r,pts,radii,fill):
    """Optional cutout-contour variant for authored elbows.

    Union the true tapered segments with round joins, removing the old
    sharp averaged-normal wedge at a deep bend. Keep wrist radius and
    every bone/socket untouched. Local raster mask is already supersampled
    by the stage renderer; outline once, so no seams appear between bends.
    """
    from PIL import ImageFilter
    from .paper import INK as flesh_ink
    radii=[q*(1.18 if i in (1,2) else 1.05 if i==0 else 1) for i,q in enumerate(radii)]
    xy=[c.p(r['P'](p)) for p in pts]
    pix_r=[q*r['base']*c.scale for q in radii]
    margin=math.ceil(max(pix_r)+4*c.scale+3)
    x0=max(0,math.floor(min(x for x,y in xy)-margin));y0=max(0,math.floor(min(y for x,y in xy)-margin))
    x1=min(c.image.width,math.ceil(max(x for x,y in xy)+margin));y1=min(c.image.height,math.ceil(max(y for x,y in xy)+margin))
    if x1<=x0 or y1<=y0:return
    xy=[(x-x0,y-y0) for x,y in xy]
    mask=Image.new('L',(x1-x0,y1-y0));dr=ImageDraw.Draw(mask)
    for i,((x,y),(xx,yy)) in enumerate(zip(xy,xy[1:])):
        dx,dy=xx-x,yy-y;length=math.hypot(dx,dy) or 1.;nx,ny=-dy/length,dx/length
        a,b=pix_r[i:i+2]
        dr.polygon([(x+nx*a,y+ny*a),(xx+nx*b,yy+ny*b),(xx-nx*b,yy-ny*b),(x-nx*a,y-ny*a)],fill=255)
    for (x,y),q in zip(xy,pix_r):dr.ellipse((x-q,y-q,x+q,y+q),fill=255)
    line=max(1,round(.85*r['base']*c.scale))
    outline=mask.filter(ImageFilter.MaxFilter(2*line+1))
    c.image.paste(flesh_ink,(x0,y0,x1,y1),outline)
    c.image.paste(fill,(x0,y0,x1,y1),mask)


def arm(c,d,s,r,which,front,shoulder,j,wrist):
    """Flesh and clothing plus a separate exposure of the finger drawing, all
    anchored to r[which]. Shoulder-to-hand contours follow bone lengths and bends."""
    from .identity_art import PALMS,CUT,tapered
    frame=r.get("_arm_frames",{}).get(which)
    if frame is None:j=arm_joint(shoulder,wrist,front,s.get("pose","rest"))
    else:j=frame["elbow"]
    X=r['P'];base=r['base'];ident=d['identity'];outfit=ident['outfit']
    width=CUT[ident['frame']][2]
    skin=d['skin'] if front else tint(d['skin'],'#64424c',.15);shirt=d['shirt'] if front else tint(d['shirt'],'#382d42',.18)
    def mix(a,b,k):return (a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k)
    def l(a,col,thick):c.l([X(q) for q in a],col,thick*base)
    mid=mix(j,wrist,.38)
    flesh=rounded_flesh if r.get("round_arms") and which in r.get("_arm_frames",{}) else tapered
    flesh(c,r,(shoulder,j,mid,wrist),(7.7*width,5.7*width,5.8*width,3.6*width),skin)
    dx,dy=j[0]-shoulder[0],j[1]-shoulder[1];length=math.hypot(dx,dy) or 1;nx,ny=-dy/length,dx/length
    def transverse(pt,k):return (pt[0]+nx*k,pt[1]+ny*k)
    sleeve=.44 if outfit=='sari' else .55 if outfit=='kurta' else .67 if outfit=='jacket' else .55
    cuff=mix(shoulder,j,sleeve);g=7.45*width
    # Hand-drafted sleeve cap, soft biceps and a folded elliptical hem.
    vx,vy=dx/length,dy/length
    def sl(along,normal):
        return (shoulder[0]+vx*along+nx*normal,shoulder[1]+vy*along+ny*normal)
    h=sleeve*length
    outline=[sl(-3.9,-5.7*width),sl(-2.9,-8.3*width),sl(h*.27,-9.6*width),sl(h*.66,-g*1.05),
             sl(h-.8,-g*.96),sl(h+1.4,-g*.75),sl(h+2.1,g*.1),sl(h+1,g*.84),sl(h-1.1,g*.95),
             sl(h*.55,g*1.03),sl(h*.22,g*1.04),sl(-1.5,8*width),sl(-4.4,4.6*width),sl(-5.2,.5*width)]
    c.poly([X(z) for z in curved(tuple(outline))],shirt,INK,1.4*base)
    panel=[sl(h*.00,4.5*width),sl(h*.35,g*.65),sl(h*.87,g*.55),sl(h*.94,g*.86),sl(h*.57,g*.90),sl(h*.20,g*.90)]
    c.poly([X(z) for z in curved(tuple(panel))],tint(shirt,'#423048',.23),None,1)
    if outfit in ('jacket','kurta'):
        # Turned sleeve cuff; uses the same bone so wrist target never shifts.
        panel=[sl(h*.78,-g*.95),sl(h*.85,-g*.98),sl(h+1.1,-g*.85),sl(h+1.4,g*.84),sl(h*.83,g*.92),sl(h*.77,g*.77)]
        c.poly([X(z) for z in curved(tuple(panel))],tint(shirt,CREAM,.18),INK,1.0*base)

    l([transverse(mix(shoulder,cuff,.24),-5),transverse(mix(shoulder,cuff,.6),-6)],tint(shirt,'#fcd6a1',.36),1.3)
    l([transverse(mix(shoulder,cuff,.82),g*.72),transverse(cuff,-g*.85)],tint(shirt,INK,.31),1.0)
    l([transverse(cuff,-g*.89),transverse(cuff,+g*.89)],d['accent'],2 if outfit=='sari' else 1.4)
    # Bangles are normal to the forearm, not horizontal bracelets in screen space.
    fx,fy=wrist[0]-j[0],wrist[1]-j[1];L=math.hypot(fx,fy) or 1;fx,fy=-fy/L,fx/L
    def wristline(a,pig,thick):
        x,y=mix(j,wrist,a);l([(x-fx*3.1*width,y-fy*3.1*width),(x+fx*3.1*width,y+fy*3.1*width)],pig,thick)
    if ident['accessory']=='studs':
        wristline(.81,'#805344',3);wristline(.82,'#f9cb64',1.9);wristline(.89,d['accent'],2)
    elif outfit=='kurta':wristline(.85,tint(d['pants'],'#2c2631',.2),3)
    wristline(.29,tint(skin,'#824e4b',.34),.8)
    if frame is not None:
        from .hand_art import draw_hand
        draw_hand(c,r,which,wrist,frame['angle_deg'],frame['closure'],frame['point'],frame['pinch'],frame['roll'],skin,1.42*min(1.08,width))
        return
    form=s.get(which+'_hand') or {'offer':'open','present':'open','reach':'pinch','point':'point','heft':'grip','guard':'grip','proud':'grip','scoop':'pinch','scoop-far':'pinch','recoil':'stop','shrug':'open','think':'grip'}.get(s.get('pose'),'relaxed')
    if which=='far' and not s.get('far_hand') and s.get('pose') in ('point','offer','present','reach','think'):form='relaxed'
    if form not in PALMS:raise ValueError('unknown hand silhouette '+str(form))
    side=1 if wrist[0]>=shoulder[0] else -1
    angle=math.atan2(wrist[1]-j[1],max(1,abs(wrist[0]-j[0])))*.75 if form=='relaxed' else -.11 if form=='point' else 0
    co,si=math.cos(angle),math.sin(angle);mult=1.42*min(1.08,width)
    def u(q):
        a,b=q;return X((wrist[0]+side*(a*co-b*si)*mult,wrist[1]+(a*si+b*co)*mult))
    def line(pts,col,w):c.l([u(q) for q in curved(tuple(pts),False)],col,w*base)
    c.poly([u(q) for q in curved(tuple(PALMS[form]))],skin,INK,1.2*base)
    creases={'open':[[(-2,.7),(.8,2.3),(5.6,2)],[(6,0),(7.8,-.2)]],
      'relaxed':[[(-1.4,.6),(1.3,1.6),(3,1.7)],[(4.7,2.1),(7,2.9)]],
      'pinch':[[(.2,-2.7),(2.5,-1.9),(4,-1.1)],[(5,1.8),(7.3,1.4)]],
      'grip':[[(-3,-1.3),(-.4,-2.2),(4.4,-1.4),(5.2,0),(4.1,1.7),(1,1.2)],[(1,2.5),(3.8,3)]],
      'point':[[(-1,0),(2,.8),(4.5,1)],[(5,1.8),(6.3,2.4)]],
      'stop':[[(-2,-2),(-.8,1),(2.3,2)],[(1,-4),(3.8,-4.3)]]}
    for pts in creases[form]:line(pts,tint(skin,'#623b40',.7),.9)
    line([(-3.3,-1),(-1.9,-2.1),(-.9,-2.2)],tint(skin,CREAM,.48),1.15)


@lru_cache(1)
def shadow_paint():
    # Optical overprint: preserve floor colour/detail through it. Direction in
    # stage coordinates, not actor-facing coordinates (light doesn't mirror).
    w,h=208,48
    im=Image.new("RGBA",(w,h))
    rng=random.Random(9574);pix=[]
    for y in range(h):
        for x in range(w):
            X=(x-w*.50)/(w*.5);Y=(y-h*.48)/(h*.5)
            radius=(X+Y*.16)**2+Y*Y
            a=max(0,1-radius)**1.55
            pix.append((66,44,43,max(0,int(87*a)+rng.randrange(-2,3)) if a else 0))
    im.putdata(pix);return im

def contact_shadow(c,r):
    P=r['P'];base=r['base'];foot=r.get('feet');cx=r['world_x'];ground=r['world_y']
    def blob(x,y,rx,ry):
        def point(xx,yy):return (x+xx*rx,y+yy*ry)
        paste(c,shadow_paint(),point,(-1,-1,1,1))
    # A low cast penumbra connects two sole-sized contact patches.
    blob(cx+11*base,ground+2.6*base,47*base,7.3*base)
    for i,side in enumerate((-1,1)):
        xx,yy=P(foot[i].point(1,0)) if foot else P((23*side+1,0))
        lift=max(0,ground-yy)/max(base,1e-6)
        contact=max(0,1-lift/26)
        if contact:blob(xx+2*base,ground+1.4*base,(11+5*contact)*base,(1.3+1.6*contact)*base)

def arm_joint(shoulder,wrist,front,pose):
    """Artistic elbow pole, not hand placement. Pick the down/outside arc for
    a foreshortened folded arm. In particular a near-vertical guard must not
    fold the whole near sleeve horizontally across the sternum and hide flesh."""
    dx,dy=wrist[0]-shoulder[0],wrist[1]-shoulder[1];L=math.hypot(dx,dy)
    if L<1e-6:return (shoulder[0]+(19 if front else -19),shoulder[1]+27)
    side=1 if front else -1
    # Long reaching arm holds a soft joint below the horizontal line of action.
    # Wrist stays exactly on its rig socket (including world-space grip).
    if L>=74:
        h=max(0,1-min(1,(L-74)/22))*10
        return (shoulder[0]+dx*.49,shoulder[1]+dy*.49+h)
    # Three-point local drawing; abduct/curl the elbow on tight poses instead
    # of mirror-flipping the bend as a wrist crosses shoulder x.
    e=(shoulder[0]+dx*.31+side*(14 if front else 11),shoulder[1]+max(21,32+dy*.08))
    if dy<0:
        e=(shoulder[0]+dx*.28+side*17,shoulder[1]+max(12,24+.2*dy))
    mix=max(0,min(1,(L-51)/23));mix=mix*mix*(3-2*mix)
    long=(shoulder[0]+dx*.49,shoulder[1]+dy*.49+10)
    return (e[0]+(long[0]-e[0])*mix,e[1]+(long[1]-e[1])*mix)
