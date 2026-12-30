"""Original pose-driven two-joint ink puppets, drawn in stage space (not shot space)."""
import math
from .paper import INK, W, H, lerp, tint
from .locomotion import solve as solve_gait

# Position of the near hand/far hand; translate chest and head to shift weight.
POSES={  # near wrist, far wrist, lean, crouch
 "scoop":((78,-74),(-34,-124),25,19), "scoop-far":((-34,-124),(78,-74),25,19),
 "sag":((45,-76),(-55,-103),12,33), "heft":((23,-106),(3,-106),9,20),
 "rest":((32,-101),(-30,-99),0,0), "offer":((105,-145),(-27,-105),8,2),
 "reach":((105,-145),(-41,-111),10,5), "guard":((16,-134),(-3,-141),-6,4),
 "point":((96,-174),(-34,-109),9,1), "think":((14,-195),(-5,-132),-3,1),
 "recoil":((48,-143),(17,-169),-15,13), "shrug":((58,-164),(-55,-158),0,5),
 "present":((77,-147),(-44,-155),4,0), "proud":((32,-137),(-30,-140),-4,0)
}
BUILDS={"slim":(.86,1.),"stocky":(1.17,.95),"tall":(.94,1.12),"round":(1.13,.92)}
def between(a,b,u):
    return tuple(lerp(x,y,u) for x,y in zip(a,b))
def elbow(a,b,l,k=1):
    dx,dy=b[0]-a[0],b[1]-a[1]
    dist=math.hypot(dx,dy)
    if dist<.001:return (a[0]+l,a[1])
    h=math.sqrt(max(0,l*l-(dist*.5)**2))
    return ((a[0]+b[0])*.5-dy/dist*h*k,(a[1]+b[1])*.5+dx/dist*h*k)
def pose_data(s):
    pose=POSES.get(s.get("pose","rest"),POSES["rest"])
    prev=POSES.get(s.get("_prev_pose",s.get("pose","rest")),pose)
    u=s.get("_pose_blend",1)
    return [between(prev[0],pose[0],u),between(prev[1],pose[1],u),lerp(prev[2],pose[2],u),lerp(prev[3],pose[3],u)]
def rig(s,design,t,seed,level):
    near,far,lean,crouch=pose_data(s)
    base=float(s.get("scale",1))
    bw,bh=BUILDS.get(design.get("build","slim"),BUILDS["slim"])
    if design.get("identity") is not None:
        from .identity_art import proportions
        stature,frame_width=proportions(design)
        base*=stature
        bw*=frame_width*(.78 if s.get("view")=="profile" else 1.)
    feet=None
    if "_travel" in s:
        feet,compression,tilt,swing=solve_gait(s["_travel"],base,bh)
        lean+=tilt; crouch+=compression
        if s.get("pose","rest")=="rest" and s.get("_prev_pose","rest")=="rest":
            near=(near[0]+swing,near[1]-abs(swing)*.18)
            far=(far[0]-swing,far[1]-abs(swing)*.18)
    sign=-1 if s.get("face","right")=="left" else 1
    x=float(s.get("x",.5))*W;y=float(s.get("y",.9))*H
    def P(xy):
        return (x+xy[0]*base*sign, y+xy[1]*base*bh)
    breath=math.sin(t*2.3+seed)*1.2
    nod=-min(1.,level*7)*1.1
    def upper(xy):
        a,b=xy
        return (a+lean,b+crouch+breath)
    hand_scale=None
    if design.get('identity') is not None:
        from .identity_art import CUT
        width=CUT[design['identity']['frame']][2]
        if design.get('art_style')=='gouache':hand_scale=1.42*min(1.08,width)
        else:hand_scale=1.15*(1.11 if design['identity']['age']=='child' else 1.)*min(1.13,width*(1.07 if design['identity']['age']=='child' else 1.))
    return dict(P=P,base=base,bw=bw,sign=sign,near=near,far=far,lean=lean,crouch=crouch,hand_scale=hand_scale,
                world_x=x, world_y=y, bh=bh, feet=feet, upper=upper,head=(lean*1.28+2,-220+crouch+breath+nod))
def hand(r,side="near"):
    return r["P"](r["upper"](r["near"] if side!="far" else r["far"]))
def position_hand(r,side,world,weight=1.):
    """Set a world-space contact target; elbow solves against the corrected wrist."""
    side="far" if side=="far" else "near"
    p=r["P"](r["upper"]((0,0)))
    local=((world[0]-p[0])/(r["base"]*r["sign"]),
           (world[1]-p[1])/(r["base"]*r["bh"]))
    r[side]=between(r[side],local,weight)

def arm_geometry(r,s,side,shoulder,wrist,design):
    """Same joint in main pass and foreground repaint, including legacy art."""
    from .arm_motion import arm_joint as authored_joint
    j=elbow(shoulder,wrist,43,1 if side=='near' else -1)
    if side in r.get('_arm_frames',{}):
        return authored_joint(r,s,side,shoulder,wrist,j)
    if design.get('identity') is not None and design.get('art_style')=='gouache':
        from .gouache import arm_joint
        return arm_joint(shoulder,wrist,side=='near',s.get('pose','rest'))
    return j

def draw(c,design,s,r,t,seed,level):
    P,up,base,bw=r["P"],r["upper"],r["base"],r["bw"]
    shirt=design.get("shirt","#407f84");skin=design.get("skin","#be825f")
    hair=design.get("hair","#392f39");pants=design.get("pants","#354454");accent=design.get("accent","#f3bc69")
    sign=r["sign"]; mood=s.get("mood","neutral")
    def polygon(pts,col,edge=INK,lw=2):
        c.poly([P(p) for p in pts],col,edge,lw*base)
    def line(pts,col=INK,w=2): c.l([P(p) for p in pts],col,w*base)
    def ell(x,y,rx,ry,col,edge=None,w=2):
        X,Y=P((x,y));c.el(X,Y,rx*base,ry*base,col,edge,w*base)
    def tube(coords,col,th):
        line(coords,INK,th+3);line(coords,col,th)
    lean,cr=r["lean"],r["crouch"]
    foot_y=P((0,0))[1];foot_x=P((0,0))[0]
    # Localized contact shadow and flat shoe soles stay put when torso moves.
    if design.get("art_style")=="gouache" and design.get("identity"):
        from . import gouache
        gouache.contact_shadow(c,r)
    else:c.el(foot_x,foot_y+2*base,47*base,6*base,"#826e68")
    for side in (-1,1):
        hip=(bw*15*side,-102+cr);knee=(20*side+(5 if side>0 else -5)-cr*.55,-51+cr*.4)
        ankle=(23*side,-10)
        foot=r["feet"][(side+1)//2] if r["feet"] else None
        if foot:
            ankle=foot.point(0,-10)
            # Solve in scaled stage geometry so tall/short silhouettes retain contact.
            # Smoothly enter IK from the original rest geometry; endpoints match holds.
            height=r["bh"]
            ik=elbow((hip[0]/height,hip[1]),(ankle[0]/height,ankle[1]),51,-1)
            if "_pivot_ik" in r:
                mix=r["_pivot_ik"]
            else:
                ftravel=s["_travel"][2]*s["_travel"][1]/base
                remaining=(1-s["_travel"][2])*s["_travel"][1]/base
                mix=min(1., ftravel/14,remaining/14)
            knee=between(knee,(ik[0]*height,ik[1]),mix*mix*(3-2*mix))
        if r.get("seat_legs",0):
            from .performance import seated_knee
            knee=seated_knee(r,hip,ankle,knee)
        def shoe(xy):
            if foot:return foot.point(*xy)
            return (ankle[0]+xy[0],xy[1])
        trouser=tint(pants,"#20263c",.13 if side<0 else 0)
        if design.get("identity") is not None:
            from .identity_art import CUT,tapered
            thick=CUT[design["identity"]["frame"]][2]
            calf=between(knee,ankle,.35)
            tapered(c,r,(hip,knee,calf,ankle),(12.5*thick,8.9*thick,8.3*thick,6.0*thick),trouser)
        else:tube([hip,knee,ankle],trouser,17)
        line([(knee[0]-4,knee[1]-1),(knee[0]+3,knee[1]+1)],tint(pants,"#fbdbc5",.25),1)
        if design.get("art_style")=="gouache" and design.get("identity"):
            from . import gouache
            gouache.shoes(c,design,r,shoe,side)
        else:
            polygon([shoe(pt) for pt in [(-9,-14),(8,-14),(18,-8),(20,-3),(18,0),(-10,0)]],"#38333d")
            line([shoe((-8,-3)),shoe((15,-3))],"#bbab98",2)
    if design.get("art_style")=="gouache" and design.get("identity"):
        from . import gouache
        gouache.dress_skirt(c,design,r)
    def arm(which,front=False):
        side=1 if which=="near" else -1
        identity=design.get("identity")
        shoulder_width=1.
        if identity is not None:
            from .identity_art import CUT
            shoulder_width=CUT[identity["frame"]][0]
        shoulder=up((bw*(21 if front else -20)*shoulder_width,-170))
        wrist=up(r[which])
        j=arm_geometry(r,s,which,shoulder,wrist,design)
        if identity is not None and design.get("art_style")=="gouache":
            from . import gouache
            gouache.arm(c,design,s,r,which,front,shoulder,j,wrist)
            return
        if identity is not None:
            from .identity_art import articulated_arm
            articulated_arm(c,design,s,r,which,front,shoulder,j,wrist)
            return
        sk=skin if front else tint(skin,"#594057",.13)
        tube([shoulder,j,wrist],sk,9)
        cuff=between(shoulder,j,.45)
        tube([shoulder,cuff],tint(shirt,"#332e47",.10 if not front else .03),18)
        ell(wrist[0],wrist[1],7,6,sk,INK,1.5)
        if s.get("pose")=="point" and front:
            tube([wrist,(wrist[0]+13,wrist[1]-1)],sk,3)
        else:
            line([(wrist[0]+1,wrist[1]+2),(wrist[0]+4,wrist[1]+2)],tint(skin,"#544332",.48),1.1)
    arm("far")
    if design.get("identity") is not None:
        from .identity_art import bodice,wardrobe,draw_head
        if design.get("art_style")=="gouache":
            from . import gouache
            gouache.wardrobe(c,design,s,r)
            if design.get("face_plates"):draw_head(c,design,s,r,t,seed,level)
            else:gouache.head(c,design,s,r,t,seed,level)
        else:
            bodice(c,design,r)
            wardrobe(c,design,s,r)
            draw_head(c,design,s,r,t,seed,level)
        arm("near",True)
        return
    # Waist shape differs for build; shoulder/pelvis tilt follows physical effort.
    polygon([up((-bw*16,-179)),up((bw*13,-181)),up((bw*26,-166)),up((bw*24,-124)),
             (bw*26+lean*.4,-108+cr),(bw*23,-96+cr),(-bw*24,-99+cr),up((-bw*25,-150))],shirt)
    line([up((-bw*15,-157)),up((-bw*16,-123)),(-bw*13,-108+cr)],tint(shirt,"#fff2ce",.25),2)
    line([(-bw*20,-102+cr),(bw*21,-100+cr)],tint(shirt,"#332c47",.5),2)
    polygon([up((-8,-195)),up((10,-195)),up((12,-177)),up((5,-168)),up((-9,-175))],skin)
    line([up((-14,-177)),up((-1,-168)),up((12,-176))],accent,3)
    # Collar/pocket/scarf details make a silhouette identity independent of color.
    style=design.get("style","crop")
    if style in {"bun","sidepart"}:
        polygon([up((-19,-172)),up((-11,-176)),up((15,-126)),up((13,-114))],accent,None)
    else:
        polygon([up((7,-158)),up((18,-158)),up((17,-146)),up((12,-143)),up((7,-146))],tint(shirt,"#fff1ce",.23),tint(shirt,INK,.32),1)
    hx,hy=r["head"]
    def facepts(pts):return [(hx+a,hy+b) for a,b in pts]
    def fline(pts,col=INK,w=2):line(facepts(pts),col,w)
    if style=="bun":
        ell(hx-28,hy-19,16,17,hair,INK);ell(hx-29,hy-20,11,12,tint(hair,"#ffeece",.12))
    if style=="bob":
        polygon(facepts([(-29,-18),(4,-33),(22,-22),(17,19),(2,35),(-27,36),(-37,23)]),hair)
    ell(hx-24,hy+4,8,10,skin,INK,1.6)
    polygon(facepts([(-24,-17),(-12,-30),(4,-32),(18,-26),(24,-16),(25,-6),
                     (31,1),(30,5),(25,7),(24,16),(16,26),(2,30),(-13,25),(-21,14),(-24,6)]),skin)
    # Hair masses in ink; not recolored copies of the same head.
    if style=="curls":
        for dx,dy,rad in [(-23,-15,10),(-18,-25,11),(-6,-30,11),(6,-30,11),(17,-26,9),(22,-18,7)]:
            ell(hx+dx,hy+dy,rad,rad,hair,INK,1)
    else:
        crest={"crop":[(-29,-5),(-30,-23),(-22,-33),(-9,-29),(-2,-39),(5,-31),(15,-34),(25,-24),(21,-14),(12,-20),(-4,-19),(-16,-9),(-19,6)],
               "bun":[(-27,4),(-30,-19),(-20,-31),(-2,-35),(17,-31),(26,-17),(19,-12),(8,-21),(-5,-12),(-15,-3),(-19,10)],
               "sidepart":[(-25,8),(-30,-15),(-24,-30),(-5,-39),(14,-37),(27,-29),(28,-22),(10,-15),(-5,-18),(-14,-7),(-18,8)],
               "bob":[(-32,6),(-31,-15),(-21,-31),(-4,-35),(15,-30),(24,-21),(26,-11),(12,-14),(8,-9),(-4,-15),(-14,-8),(-18,12),(-21,24),(-31,23)]}
        polygon(facepts(crest.get(style,crest["crop"])),hair)
        fline([(-22,-22),(-13,-28),(-2,-30)],tint(hair,"#ead5bb",.24),2)
    blink=((t+seed*.137)%3.17)<.115
    gaze=s.get("look","right" if sign==1 else "left")
    pupil=(1 if gaze=="right" else -1 if gaze=="left" else 0)*sign
    for ex in (-4,15):
        ey=hy-1 if ex<2 else hy-2
        offset=1 if ex>0 else 0
        if blink: line([(hx+ex-5,ey),(hx+ex+5,ey-1)],INK,2)
        else:
            ell(hx+ex,ey,5.7-offset,6 if mood=="alarm" else 4.6,"#fff2d7",INK,1.1)
            ell(hx+ex+pupil*2.,ey+(2.1 if gaze=="down" else -1.0 if gaze=="up" else .25),1.9,2.4 if gaze in ("up","down") else 3.1,INK)
        browy=-11-(3 if mood=="alarm" else 0)-(2 if mood=="smug" and ex>0 else 0)
        tilt=3 if mood=="annoyed" else -1 if mood=="pleased" else 0
        fline([(ex-5,browy-tilt),(ex+4,browy+tilt)],hair,2.5)
        if design.get("glasses"):ell(hx+ex,ey,8,7,None,INK,1.6)
    if design.get("glasses"):fline([(3,-2),(8,-2)],INK,1.4)
    fline([(17,3),(16,7),(21,7)],tint(skin,"#624e4d",.46),1)
    vis=s.get("_viseme")
    if vis=="rest": level=0
    if vis and vis!="rest":
        from .identity_art import mouth,EMOTE
        def fshape(pts,col,edge,lw): polygon(facepts(pts),col,edge,lw)
        mouth(fline,fshape,9,15,vis,EMOTE.get(mood,EMOTE["neutral"])[3],skin)
    elif level>.008:
        # RMS drives an aperture, not a phoneme estimate. A voiced speaker
        # still closes their jaw on quieter parts of the single master take.
        op=min(1,max(0,(level-.008)*7))
        ell(hx+9,hy+15,5.7+2.6*op,1.4+5.6*op,"#542f3b",INK,1)
        if op>.4:fline([(6,12),(12,12)],"#f7e6c8",1.6)
    else:
        lip={"annoyed":[(4,17),(10,14),(16,15)],"smug":[(3,15),(10,16),(17,12)],
             "alarm":[(4,17),(7,14),(13,14),(16,17)],"pleased":[(3,14),(9,17),(16,14)]}
        fline(lip.get(mood,[(4,15),(10,16),(15,15)]),INK,1.8)
    arm("near",True)
