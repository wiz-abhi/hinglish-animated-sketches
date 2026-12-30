"""Opt-in series identity art. All drawings are original procedural geometry.

The frontal nose is interior; the profile nose is the face outline. No second
nose is drawn on either. A back view has no face; a profile has one eye.
"""
from __future__ import annotations

import math
from functools import lru_cache
from .paper import INK, tint

AGES = ("child", "teen", "adult", "elder")
JAWS = ("round", "angular", "long", "square", "heart")
HAIR = ("quiff", "braid", "coils", "crop", "bun", "part", "bald")
CLOTHES = ("jacket", "kurta", "dungarees", "shirt", "sweater", "sari")
FRAMES = ("compact", "lanky", "broad", "pear", "balanced")
VIEWS = ("front", "three-quarter", "profile", "rear")
ACCESSORIES = ("none", "glasses", "studs", "moustache", "hearing-aid")
WIDTHS = {"compact": .91, "lanky": .78, "broad": 1.29, "pear": 1.15, "balanced": 1.}
PARAMS = {"round":(1.02,.91,.89), "angular":(.92,1.05,.88), "long":(.85,1.12,.74),
          "square":(1.06,.97,1.07), "heart":(1.02,.99,.58)}

def validate_identity(p):
    if not isinstance(p,dict) or type(p.get("schema")) is not int or p["schema"] != 1:
        raise ValueError("identity.schema must be 1")
    for k,choices in (("age",AGES),("jaw",JAWS),("haircut",HAIR),("outfit",CLOTHES),
                      ("frame",FRAMES),("accessory",ACCESSORIES)):
        if p.get(k) not in choices: raise ValueError("identity."+k+" must be one of "+", ".join(choices))
    if type(p.get("height_cm")) not in (float,int) or not 85 <= p["height_cm"] <= 215:
        raise ValueError("identity.height_cm must be in 85..215")
    return p

def proportions(design):
    p=validate_identity(design["identity"])
    return p["height_cm"]/166., WIDTHS[p["frame"]]

# A single legible silhouette at normal shot distance; smooth local closed
# contours rather than random jitter or regenerated per-frame texture.
@lru_cache(maxsize=750)
def curved(pts,closed=True):
    if len(pts)<3:return pts
    n=len(pts);out=[]
    for i in range(n if closed else n-1):
        a=pts[(i-1)%n if closed else max(0,i-1)];b=pts[i];c=pts[(i+1)%n];d=pts[(i+2)%n if closed else min(n-1,i+2)]
        for j in range(5):
            t=j/5;t2=t*t;t3=t2*t
            out.append(tuple(.5*((2*b[k])+(-a[k]+c[k])*t+(2*a[k]-5*b[k]+4*c[k]-d[k])*t2+(-a[k]+3*b[k]-3*c[k]+d[k])*t3) for k in (0,1)))
    if not closed:out.append(pts[-1])
    return tuple(out)

# mood: eyelid openness, brow offset, inward brow angle, corner-up smile, horizontal pupil.
# Distinct landmarks shared between views, not cosmetic recolouring.
EMOTE={
 "neutral":(1,0,0,0,0),"smug":(.52,-1,-1,2,1),"confident":(.76,0,-1,1.8,1),
 "confused":(.83,-2,-1.8,-.8,-.5),"suspicious":(.43,1,2,.3,-1.4),
 "panic":(1.49,-3.6,-1.9,-3,0),"alarm":(1.38,-3,-1.2,-2,0),
 "embarrassed":(.5,.3,-2,-1.6,-1.4),"forced-polite":(.7,-1,1,2.8,.6),
 "relief":(.35,-1.6,-.4,1.7,0),"annoyed":(.63,1,2.4,-1.7,.4),
 "angry":(.63,1.4,3.1,-2.6,1),"sad":(.58,1,-2.6,-2.1,-.7),
 "pleased":(.67,-.8,-.6,2.6,0),"happy":(.77,-1,-.4,3,0),
 "guilty":(.59,1,-1.9,-1.1,-1.7),"surprised":(1.42,-3.2,0,-.6,0),
 "tired":(.38,1.1,-1.2,-.8,-.5),"deadpan":(.52,.9,0,-.2,.6)
}

def mouth(fline,fshape, x,y, z, emotion, skin, scale=1):
    """One stroke for closures; open forms have ink contour and inner tongue/teeth."""
    smile=emotion
    def ln(pts,col,w=1):fline([(x+px*scale,y+py*scale) for px,py in pts],col,w*scale)
    def sh(pts,col,edge=INK):fshape([(x+px*scale,y+py*scale) for px,py in pts],col,edge,.9*scale)
    if z in ("closed","rest"):
        ln([(-6,-smile*.45),(-2,.25),(2,.45),(6,-smile)],INK,1.65)
        if z=="closed":ln([(-1,1.65),(1.5,1.85),(3,1.42)],tint(skin,"#854153",.3),.7)
        return
    halfw,depth={"narrow":(7.5,2.4),"teeth":(6.4,2.),"round":(3.4,6.),"open":(6.1,7.4),"neutral":(5.,2.6)}.get(z,(5.,2.6))
    sh([(-halfw,0),(-halfw*.42,-depth*.36),(halfw*.52,-depth*.36),(halfw,-smile*.46),(halfw*.51,depth*.64),(0,depth*.84),(-halfw*.55,depth*.65)],"#633b43")
    if z in ("teeth","narrow","open"):
        ln([(-halfw*.62,.25),(-.1,-depth*.04),(halfw*.60,-smile*.15)],"#fff2d6",1.25)
    if depth>=6:ln([(-halfw*.23,depth*.57),(halfw*.16,depth*.56),(halfw*.36,depth*.46)],"#bd716d",1)

def draw_head(c,design,s,r,t,seed,level):
    p=design["identity"];age,jaw,haircut=p["age"],p["jaw"],p["haircut"]
    view=s.get("view","three-quarter")
    if view not in VIEWS: raise ValueError("actor.view must be front, three-quarter, profile or rear")
    skin=design.get("skin","#c78a66");hair=design.get("hair","#343044")
    hairlight=tint(hair,"#c5ad9c",.24); skinshade=tint(skin,"#794854",.34)
    hx,hy=r["head"]; w,h,j=PARAMS[jaw]; child=age=="child"
    fac=(1.42 if child else 1.16 if age=="teen" else 1.14 if age=="elder" else 1.08)
    # Socio-comic caricature: child has broader cranium, elder a softer low jaw.
    if child:w*=1.07;hy+=2
    if age=="elder":hy+=4
    w*=fac;h*=fac
    P=r["P"]; base=r["base"];ink=INK
    def point(x,y):return P((hx+x*w,hy+y*h))
    def sh(pts,col,edge=INK,lw=1.45):
        c.poly([point(x,y) for x,y in curved(tuple(pts))],col,edge,lw*base)
    def ln(pts,col=INK,lw=1.3):
        c.l([point(x,y) for x,y in curved(tuple(pts),False)],col,lw*base)
    def el(x,y,rx,ry,col,edge=None,lw=1):
        X,Y=point(x,y);c.el(X,Y,rx*base*w,ry*base*r["bh"]*h,col,edge,lw*base)
    def backhair():
        if haircut=="braid":
            for q in range(3):
                el(-18+(q%2)*1.8,15+q*8,6-q*.6,7,hair,ink,1.2)
                ln([(-20,12+q*8),(-18,15+q*8),(-16,17+q*8)],hairlight,.9)
            sh([(-20,36),(-15,35),(-14,38),(-18,39)],design.get("accent","#da9554"),ink,.8)
        if haircut=="bun":
            el(-23 if view!="rear" else -4,-18,12,10,hair,ink,1.45)
            ln([(-28,-19),(-24,-23),(-18,-23)],hairlight,1.2) if view!="rear" else None
    from .identity_plates import paint
    earx=-19 if view=="three-quarter" else -13 if view=="profile" else -23
    if not paint(c,design,view,point):
        if view!="rear":backhair()
        if view=="profile":
            profile=[(-21,-10),(-18,-23),(-8,-30),(6,-30),(16,-24),(21,-15),(20,-7),(23,-1),(29,3),(27,6),(21,7),(20.5,12),(21,16),(18,21),(15*j,27),(4*j,30),(-11*j,24),(-19,16)]
            sh(profile,skin)
            sh([(-18,-7),(-13,-9),(-12,8),(-7,17),(2,23),(13*j,25),(4*j,29),(-10*j,23),(-19,14)],skinshade,None)
        else:
            # Deliberately no nose in front/three-quarter silhouette.
            side=3 if view=="three-quarter" else 0
            sh([(-23,-9),(-22,-21),(-11,-29),(1,-31),(14,-27),(22,-18),(24,-7),(23,5),(20,16),
                (16*j+side,23),(4*j+side,30),(-5*j+side,29),(-18*j+side,22),(-24,9)],skin)
            if view!="rear":
                sh([(-23,-13),(-18,-14),(-17,0),(-15,11),(-9,19),(0,25),(10*j,27),
                   (4*j+side,29.5),(-5*j+side,28),(-17*j+side,21),(-23,9)],skinshade,None)
        if view=="rear":
            # Nape and ear lobes hold identity even without facial features.
            el(-22,4,4,7,skin,ink,1.15);el(22,4,4,7,skin,ink,1.15)
            if haircut!="bald":
                if haircut=="coils":
                    for x,y,rad in ((-23,-4,6),(-24,-15,7),(-19,-26,8),(-10,-31,9),(1,-33,9),(12,-31,8),(21,-23,8),(24,-12,7),(24,-3,5)):el(x,y,rad,rad*.94,hair,ink,1)
                if haircut=="quiff":
                    sh([(-19,-20),(-15,-31),(-4,-33),(7,-42),(12,-42),(10,-35),(23,-37),(27,-34),(17,-22)],hair)
                sh([(-24,4),(-25,-15),(-18,-29),(-4,-34),(12,-32),(23,-22),(26,-6),
                    (23,8),(16,12),(12,22),(0,20),(-11,23),(-15,13)],hair)
                for a in (-14,-1,11):
                    ln([(a-5,-23),(a,-16),(a+2,-4),(a,10)],hairlight,1)
                if haircut=="bun":
                    el(3,6,13,11,hair,ink,1.35);ln([(-5,8),(-4,2),(3,-1),(9,2)],hairlight,1.1)
                if haircut=="braid":
                    for q in range(4):
                        el((-1)**q*2.2,12+q*6,6.4-q*.85,6.2-q*.48,hair,ink,1.1)
                        ln([(-2,11+q*6),(0,13+q*6),(2,14+q*6)],hairlight,.86)
                    ln([(-3,32),(1,33),(4,32)],design.get("accent","#dc9455"),2.2)
            else:
                ln([(-22,-3),(-22,8),(-16,13)],hair,2.4);ln([(22,-3),(22,8),(16,13)],hair,2.4)
            return
        # Far ear only on the frontal view; profile has one ear.
        earx=-19 if view=="three-quarter" else -13 if view=="profile" else -23
        el(earx,4,5.4,7.1,skin,ink,1.2);ln([(earx-2,2),(earx+.7,1),(earx+2,4),(earx,6)],skinshade,1.1)
        if view=="front":el(23,4,4.1,6,skin,ink,1)
        if p["accessory"]=="studs":el(earx+1,9.2,2.4,2.4,"#f8cc73",ink,.7)
        if p["accessory"]=="hearing-aid":ln([(earx-4,4),(earx-5,0),(earx-3,-2),(earx+1,-2)],design.get("accent","#528078"),2.2)
        # Different hair masses and negative shapes, not a palette swap.
        if haircut=="coils":
            spots=[(-22,-11,7),(-23,-20,7.4),(-17,-27,8),(-10,-31,7.6),(-1,-33,8.3),(8,-31,7.7),(16,-27,7.1),(21,-21,6)]
            for x,y,rad in spots:el(x,y,rad,rad*.92,hair,ink,.95)
            for x,y,rad in spots[1:-1:2]:ln([(x-3,y),(x-3,y-2),(x,y-3),(x+2,y-2)],hairlight,1)
        elif haircut=="bald":
            sh([(-23,-11),(-21,-17),(-18,-18),(-16,-13),(-17,-1),(-20,1)],hair,ink,1)
            ln([(-12,-23),(-4,-26),(4,-26)],tint(skin,"#fff2bf",.44),1.9)
        else:
            mass={
             "quiff":[(-23,3),(-26,-12),(-23,-24),(-15,-31),(-7,-30),(3,-38),(12,-42),(11,-35),(24,-36),(28,-33),(24,-26),(15,-17),(6,-18),(-1,-14),(-10,-11),(-14,-2),(-17,5)],
             "crop":[(-23,1),(-24,-15),(-20,-26),(-9,-32),(4,-34),(15,-30),(23,-24),(24,-18),(14,-20),(10,-16),(3,-20),(-3,-16),(-12,-15),(-15,-2),(-18,4)],
             "part":[(-23,1),(-25,-15),(-19,-28),(-7,-34),(9,-34),(21,-28),(26,-20),(19,-15),(11,-16),(15,-21),(3,-18),(-8,-13),(-15,-3),(-17,5)],
             "braid":[(-23,7),(-26,-11),(-22,-25),(-11,-32),(1,-34),(12,-31),(23,-22),(25,-13),(16,-14),(7,-24),(2,-20),(-10,-12),(-16,-2),(-18,7)],
             "bun":[(-23,6),(-25,-12),(-20,-26),(-9,-31),(4,-34),(17,-29),(23,-21),(25,-14),(18,-17),(11,-23),(3,-18),(-8,-13),(-15,-4),(-17,6)]}[haircut]
            sh(mass,hair)
            ln([(-18,-18),(-14,-24),(-7,-27),(1,-29)],hairlight,1.55)
            if haircut=="quiff":ln([(0,-28),(7,-31),(13,-34)],hairlight,1.2)
        # Single lit cheek plane. It sits below the eye, never a second nose mark.
        cx=10 if view=="profile" else -5 if view=="three-quarter" else -12
        warm=tint(skin,"#ffbb83",.15);light=tint(skin,"#ffe6a8",.21)
        sh([(cx-5,6),(cx-1,4.3),(cx+4,5.4),(cx+3,9),(cx-2,11),(cx-5,9)],warm,None)
        if child:
            for xx,yy in ((cx-3,7),(cx+.6,6.5),(cx+2.7,8.1)):el(xx,yy,.6,.49,tint(skin,"#7e463d",.52))
        elif age=="elder":
            ln([(cx+4,11),(cx+1,15),(cx+1,17)],skinshade,.65)
        if haircut not in ("bald","coils"):
            ln([(-14,-20),(-7,-26),(1,-28),(5,-29)],hairlight,.67)
    if view=="rear":return
    emotion=s.get("mood","neutral")
    opening,by,bt,smile,gaze=EMOTE.get(emotion,EMOTE["neutral"])
    blink=s.get("blink",((t+seed*.137)%3.17)<.105)
    gx={"left":-1.5,"right":1.5,"up":0,"down":0}.get(s.get("look"),0)*r["sign"]
    gy={"up":-1.2,"down":1.4}.get(s.get("look"),0)
    if emotion=="embarrassed":gy+=.75
    eyes=((-9,-3,1.),(9,-3,1.)) if view=="front" else ((1,-3,1.),(15,-3,.73)) if view=="three-quarter" else ((14,-3,.92),)
    for i,(x,y,z) in enumerate(eyes):
        ow=(6.8 if child else 5.9)*z;oh=(5.5 if child else 4.1)*opening
        if blink:ln([(x-ow,y),(x,y+1),(x+ow,y)],ink,1.5)
        else:
            sh([(x-ow,y),(x-ow*.5,y-oh*.83),(x+ow*.25,y-oh),(x+ow,y),(x+ow*.35,y+oh*.75),(x-ow*.45,y+oh*.72)],"#fff4dd",ink,.9)
            px=x+max(-ow*.46,min(ow*.46,(gx+gaze)*z))
            py=y+max(-oh*.18,min(oh*.2,gy))
            el(px,py,min(2.14,z*2.22),min(oh*.73,3.6),tint(hair,"#66462e",.34))
            el(px+.12,py,min(1.03,z*1.14),min(oh*.56,2.68),ink)
            if oh>2.2:el(px-.51,py-.69,.52,.5,"#fff0d3")
            ln([(x-ow,y),(x-ow*.4,y-oh*.91),(x+ow*.29,y-oh),(x+ow,y)],ink,1.18)
        asym=(-2 if emotion in ("suspicious","confused","smug","forced-polite") and i==0 else 0)
        flip=1 if i==0 and view!="profile" else -1
        yy=y-7+by+asym
        ln([(x-ow,yy-bt*flip),(x-.5,yy-1.1),(x+ow*.85,yy+bt*flip)],hair,2.25 if age!="elder" else 2.8)
        if p["accessory"]=="glasses":
            el(x,y+.6,ow+2.3,5.4,None,ink,1.3)
        if age=="elder":ln([(x-ow*.35,y+oh+2),(x+ow*.21,y+oh+2.5),(x+ow*.75,y+oh+1.4)],skinshade,.9)
    if p["accessory"]=="glasses":
        if len(eyes)>1:ln([(eyes[0][0]+6,-3),(eyes[1][0]-6,-3)],ink,1.1)
        ln([(earx+2,-1),(eyes[0][0]-6,-3)],ink,1)
    if view=="front":ln([(-2,.2),(-3.5,5.5),(0,7),(3.7,5.9)],skinshade,1.3)
    if view=="three-quarter":ln([(9,-.3),(10.6,2.4),(12,5.2),(11.4,6.3),(8.6,7)],tint(skin,"#6f403b",.55),1.25)
    mx=0 if view=="front" else 7 if view=="three-quarter" else 17
    if emotion in ("guilty","embarrassed","panic"):
        cheek=tint(skin,"#d27776",.52)
        for dx in (-1,1):ln([(mx-12+dx*2,8),(mx-10.8+dx*2,11)],cheek,.95)
    if p["accessory"]=="moustache":
        sh([(mx-7,11),(mx-3,8.5),(mx,9.5),(mx+3,8),(mx+7,10),(mx+3,11.6),(mx,11),(mx-3,12)],hair,None)
    vis=s.get("_viseme")
    if vis is None:vis="open" if level>.11 else "neutral" if level>.008 else "rest"
    mouth(ln,sh,mx,15,vis,smile,skin,.70 if view=="profile" else .95)

def wardrobe(c,design,s,r):
    """Wardrobe silhouette and seams, always beneath front arm and head."""
    p=design["identity"]; P,up,bw=r["P"],r["upper"],r["bw"];lean,cr=r["lean"],r["crouch"]
    shirt,accent=design.get("shirt","#447578"),design.get("accent","#e8b465")
    def xform(pt):
        x,y=cut_coords(p,*pt)
        # Match torso at the ribs, pelvis at the hem; avoid drifting below crouch.
        if y<=-143:return up((x*bw,y))
        f=min(1.,(y+143)/52.)
        return (x*bw+lean*(1-.75*f),y+cr)
    def sh(pts,col,edge=INK):c.poly([P(xform(q)) for q in curved(tuple(pts))],col,edge,1.5*r["base"])
    def ln(pts,col=INK,w=1.3):c.l([P(xform(q)) for q in curved(tuple(pts),False)],col,w*r["base"])
    outfit=p["outfit"]; shade=tint(shirt,INK,.25);lite=tint(shirt,"#fff2cc",.28)
    if s.get("view")=="rear":
        # Back panels obscure front collars/pockets. Distinct nape and yoke;
        # no pasted-on front lapels on the back of the actor.
        hem=-81 if outfit in ("kurta","sari") else -103
        sh([(-16,-177),(-9,-180),(7,-179),(18,-175),(24,-162),(23,-142),(25,hem),(0,hem+3),(-24,hem),(-24,-149),(-23,-164)],shirt)
        ln([(-16,-175),(-6,-173),(7,-172),(15,-175)],accent,2.1)
        ln([(-19,-161),(-2,-157),(18,-160)],shade,1.6)
        if outfit=="dungarees":
            sh([(-18,-177),(-11,-176),(0,-152),(11,-175),(18,-174),(7,-145),(18,-126),(23,hem),(-22,hem),(-18,-126),(-7,-145)],accent)
        elif outfit=="sari":
            sh([(-12,-177),(-20,-171),(8,-127),(17,hem),(26,hem),(19,-133)],accent)
        elif outfit=="sweater":
            for yy in (-151,-145):ln([(-21,yy),(0,yy+2),(21,yy-1)],accent,2.5)
        else:ln([(-3,-155),(-1,-142),(-1,-124)],lite,1)
        ln([(-22,hem+1),(0,hem+2),(23,hem)],shade,1.4)
        return
    if outfit in ("kurta","sari"):
        sh([(-21,-158),(18,-161),(23,-146),(25,-119),(29,-81),(18,-78),(1,-80),(-24,-79),(-30,-85),(-25,-121)],shirt)
        ln([(-24,-88),(-6,-86),(15,-87),(26,-90)],accent,2.4)
        if outfit=="sari":
            sh([(-22,-172),(-13,-178),(21,-144),(28,-108),(18,-96),(14,-128),(-7,-152)],accent)
            ln([(-20,-170),(-6,-151),(14,-133),(21,-110)],tint(accent,INK,.28),1.6)
        else:
            ln([(1,-175),(1,-160),(0,-150)],shade,1.7)
            for yy in (-170,-164,-158):ln([(1,yy),(2,yy)],accent,2)
    if outfit=="jacket":
        for side in (-1,1):
            sh([(side*14,-178),(side*25,-166),(side*24,-149),(side*25,-105),(side*8,-101),(side*5,-128),(side*7,-166)],shade)
            ln([(side*15,-174),(side*9,-158),(side*12,-153),(side*7,-141)],lite,2)
        ln([(-21,-118),(-14,-117),(-9,-119)],accent,1.6)
    if outfit=="dungarees":
        sh([(-20,-178),(-14,-179),(-8,-154),(9,-152),(15,-176),(21,-172),(15,-146),(20,-125),(24,-104),(-23,-104),(-17,-128),(-13,-149)],accent)
        ln([(-8,-143),(-6,-134),(1,-132),(7,-135),(8,-143)],tint(accent,INK,.4),1.6)
    if outfit=="sweater":
        for yy in (-150,-144):ln([(-20,yy),(-8,yy+3),(1,yy),(9,yy+2),(23,yy-1)],accent,2.8)
        ln([(-19,-107),(-2,-104),(19,-105)],shade,2.7)
    if outfit=="shirt":
        sh([(-13,-177),(-5,-169),(1,-172),(-2,-163),(-13,-171)],lite)
        ln([(0,-165),(2,-152),(4,-138),(4,-109)],shade,1.5)
        for yy in (-153,-140,-127,-114):ln([(3,yy),(4,yy)],accent,1.75)

# Fabric cut, flesh and glove-like digits are shaped around the SAME rig sites
# used for contact/IK; no per-frame prop or foot teleportation.
CUT={"compact":(1.04,1.17,1.18),"lanky":(1.01,.86,.86),"broad":(1.37,.97,1.20),
     "pear":(.96,1.27,1.24),"balanced":(1.12,1.02,1.)}
HAND_FORMS=("open","pinch","grip","point","relaxed","stop")
PALMS={
 "open":[(-6,3),(-5,-.4),(-1,-2.7),(2,-7),(4.2,-8),(5.2,-6),(3.3,-2.6),(8,-2.8),(14,-4.9),(16,-4.1),(15,-2.4),(10.5,-.2),(14.9,-.7),(15.8,.5),(14,1.8),(9.1,3.2),(12.2,3.15),(12.3,4.4),(6.5,6.2),(.6,6.5)],
 "pinch":[(-5,3),(-4,-1),(-1,-4),(3,-6),(9,-6.2),(11,-4.6),(10,-3.8),(6,-4.6),(3.7,-3.7),(3.4,-1.2),(7.2,-.5),(10,-2.2),(10.8,-1.2),(8.2,1.8),(5,3),(5.1,4.4),(2.4,5.7),(-1,5.1)],
 "grip":[(-5.6,2.7),(-5.5,-2.4),(-3,-4.4),(-.3,-5.4),(1.6,-4.7),(4.1,-5.1),(6.1,-4.2),(7,-1.7),(6.5,2.1),(4.9,4.2),(1.7,4.9),(-1.4,4.8)],
 "point":[(-5.5,3),(-5.2,-1.8),(-2,-4),(3.8,-4),(8.2,-5.3),(16,-6),(17.4,-4.9),(16.9,-3.8),(7.7,-2.1),(9,-.6),(8.6,1),(7,1.6),(7.4,3.2),(5.5,4.3),(3.4,4.3),(2.1,5.5),(-1.6,5.1)],
 "relaxed":[(-5,2.6),(-4,-2.5),(-.4,-3.3),(3.4,-2),(8,-1.7),(10,.2),(10,1.8),(6,1.3),(10,3.9),(9.3,5.3),(5.5,4.3),(8,6.7),(6.7,7.6),(1.7,5.4),(-2.3,4.3)],
 "stop":[(-5,4),(-4,-1),(-6,-5),(-5,-7),(-2.2,-4.6),(-2.5,-11),(-1,-12.1),(.5,-10.7),(1,-5),(2,-12.5),(3.5,-13),(4.4,-11.5),(4.2,-5),(6,-10.4),(7.3,-10.5),(8,-8.9),(7,-3.4),(8.8,-5.7),(10,-5.3),(9.7,-3),(7,2),(4,5),(1,6)]}

def tapered(c,r,pts,radii,fill):
    """Closed stroke with independent shoulder/elbow/wrist/thigh radii."""
    def normal(a,b):
        dx=b[0]-a[0];dy=b[1]-a[1]; length=math.hypot(dx,dy) or 1;return (-dy/length,dx/length)
    normals=[normal(a,b) for a,b in zip(pts,pts[1:])]
    pos=[];neg=[]
    for i,((x,y),rr) in enumerate(zip(pts,radii)):
        a=normals[max(0,i-1)];b=normals[min(i,len(normals)-1)]
        nx,ny=a[0]+b[0],a[1]+b[1];length=math.hypot(nx,ny)
        if length<.2:nx,ny=a
        else:nx,ny=nx/length,ny/length
        pos.append((x+nx*rr,y+ny*rr));neg.append((x-nx*rr,y-ny*rr))
    points=pos+list(reversed(neg))
    c.poly([r["P"](p) for p in points],fill,INK,1.65*r["base"])

def cut_coords(p,x,y):
    shoulder,hip,_=CUT[p["frame"]]
    f=max(0,min(1,(-y-96)/79.))
    mult=hip*(1-f)+shoulder*f
    # Slightly higher waist for children, deeper dropped waist for pear build.
    if p["age"]=="child" and -158<y<-96:y+=4.8*math.sin(math.pi*(-y-96)/62)
    return x*mult,y

def bodice(c,design,r):
    p=design["identity"]; P,up=r["P"],r["upper"];bw=r["bw"];lean,cr=r["lean"],r["crouch"]
    shirt=design["shirt"];skin=design["skin"];accent=design["accent"];base=r["base"]
    def tr(pt):
        x,y=cut_coords(p,*pt);f=max(0,min(1,(-y-99)/69));return P((x*bw+lean*(.30+.70*f), y+cr))
    def sh(pts,col,edge=INK):c.poly([tr(q) for q in curved(tuple(pts))],col,edge,1.7*base)
    def ln(pts,col,w):c.l([tr(q) for q in curved(tuple(pts),False)],col,w*base)
    # Broad-shouldered vs pear silhouette, including curved side seams.
    sh([(-10,-179),(6,-181),(18,-174),(24,-169),(27,-158),(24,-149),(22,-133),(25,-109),(22,-99),(4,-96),(-14,-98),(-23,-101),(-25,-112),(-22,-132),(-25,-150),(-26,-162),(-22,-170)],shirt)
    sh([(-21,-164),(-15,-160),(-15,-135),(-11,-111),(-9,-101),(-20,-102),(-23,-113),(-21,-135)],tint(shirt,INK,.13),None)
    ln([(-21,-104),(-5,-101),(16,-102),(22,-104)],tint(shirt,INK,.33),1.1)
    nl=[(-7,-200),(8,-198),(10,-182),(14,-177),(8,-173),(2,-170),(-8,-176),(-10,-180)]
    c.poly([P(up(q)) for q in curved(tuple(nl))],skin,INK,1.55*base)
    c.poly([P(up(q)) for q in curved(((-7,-196),(7,-196),(8,-188),(4,-183),(-4,-185),(-7,-187)))],tint(skin,"#704455",.25),None)
    ln([(-13,-178),(-6,-173),(2,-171),(10,-174),(13,-177)],accent,1.6)

def articulated_arm(c,design,s,r,which,front,shoulder,j,wrist):
    p=design["identity"];base=r["base"];P=r["P"];frame=p["frame"]
    thickness=CUT[frame][2]*(1.07 if p["age"]=="child" else 1.)
    skin=design["skin"] if front else tint(design["skin"],"#51404b",.16)
    shirt=tint(design["shirt"],INK,.025 if front else .13)
    def mix(a,b,f):return (a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)
    kn=3.1*thickness;mid=mix(j,wrist,.33)
    tapered(c,r,(shoulder,j,mid,wrist),(6.9*thickness,4.7*thickness,5.1*thickness,kn),skin)
    cuff=mix(shoulder,j,.58 if p["outfit"] in ("kurta","jacket","sweater") else .40)
    cuff_width=7.9*thickness;shoulder_width=8.7*thickness
    tapered(c,r,(shoulder,mix(shoulder,cuff,.45),cuff),(shoulder_width,shoulder_width*1.14,cuff_width),shirt)
    dx=j[0]-shoulder[0];dy=j[1]-shoulder[1];le=math.hypot(dx,dy) or 1;nx,ny=-dy/le,dx/le
    ca=mix(shoulder,cuff,.88)
    c.l([P((ca[0]+nx*cuff_width*.85,ca[1]+ny*cuff_width*.85)),P((ca[0]-nx*cuff_width*.85,ca[1]-ny*cuff_width*.85))],tint(shirt,"#f9d7ac",.31),1.3*base)
    # Authored hand intent overrides pose default. Rotate loose/lowered hands
    # with forearm; offered palms stay readable in world space. Wrist is still pivot.
    frame=r.get("_arm_frames",{}).get(which)
    if frame is not None:
        from .hand_art import draw_hand
        factor=1.15*(1.11 if p["age"]=="child" else 1.)*min(1.13,thickness)
        draw_hand(c,r,which,wrist,frame['angle_deg'],frame['closure'],frame['point'],frame['pinch'],frame['roll'],skin,factor)
        return
    form=s.get(which+"_hand") or {"offer":"open","present":"open","reach":"pinch","point":"point","heft":"grip","guard":"grip","proud":"grip","scoop":"pinch","scoop-far":"pinch","recoil":"stop","shrug":"open","think":"grip"}.get(s.get("pose"),"relaxed")
    if form not in PALMS:raise ValueError("unknown hand silhouette "+str(form))
    if which=="far" and not s.get("far_hand") and s.get("pose") in ("point","offer","present","reach","think"):form="relaxed"
    sx=1 if wrist[0]>=shoulder[0] else -1;angle=.24 if form=="relaxed" else -.10 if form=="point" else 0
    if form=="relaxed":angle=math.atan2(wrist[1]-j[1],max(1.,abs(wrist[0]-j[0])))*.8
    cos,sin=math.cos(angle),math.sin(angle);factor=1.15*(1.11 if p["age"]=="child" else 1.)*min(1.13,thickness)
    def Q(z):
        a,b=z; return P((wrist[0]+sx*(a*cos-b*sin)*factor,wrist[1]+(a*sin+b*cos)*factor))
    c.poly([Q(q) for q in curved(tuple(PALMS[form]))],skin,INK,1.35*base)
    crease={"open":[(-1,1),(2,2.4),(5,2.5)],"pinch":[(0,-2),(2,-1),(4,-1)],"grip":[(-2,-.8),(.3,-1.6),(4,-1.1),(5,.8),(3.2,1.7),(1,.8)],"point":[(1,0),(4,1),(6,1)],"relaxed":[(0,.4),(2,1),(5,1.5)],"stop":[(-1,-1),(1,1.3),(4,1)]}[form]
    c.l([Q(q) for q in curved(tuple(crease),False)],tint(skin,INK,.53),1.05*base)
