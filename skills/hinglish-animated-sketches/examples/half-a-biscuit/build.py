"""Authored original 15-second silent half-biscuit scene; all source assets local.
Use build.py NEW_FOLDER [--background optional original registered PNG].
No private dependencies, no network or generated speech; edit key beats below.
"""
from pathlib import Path
import argparse,hashlib,json,math,random,sys,shutil,copy
from PIL import Image, ImageDraw, ImageFilter, ImageChops
HERE=Path(__file__).resolve().parent
KIT=HERE.parents[1]
sys.path.insert(0,str(KIT/'scripts'))
from renderer.paper import Canvas,draw_plate
from renderer.performance import sample, socket
from renderer.identity_art import proportions,CUT
from renderer.hand_art import contact_offset
from renderer.arm_motion import sample_curve
W,H,D=1000,562.5,15.
FPS=24
S=4

def dump(path,v):
    path.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def paint(w,h):
    return Image.new('RGBA',(round(w*S),round(h*S)),(0,0,0,0))
def p(xy):return tuple(round(n*S) for n in xy)
def polygon(d,coords,col,edge=None,width=1):
    xy=[p(q) for q in coords];d.polygon(xy,fill=col)
    if edge:d.line(xy+[xy[0]],fill=edge,width=round(S*width),joint='curve')
def oval(d,box,col,edge=None,width=1):d.ellipse(p(box),fill=col,outline=edge,width=round(S*width))
def rect(d,box,col,edge=None,width=1,r=0):
    if r:d.rounded_rectangle(p(box),round(r*S),fill=col,outline=edge,width=round(S*width))
    else:d.rectangle(p(box),fill=col,outline=edge,width=round(S*width))
def line(d,coords,col,width=1):d.line([p(q) for q in coords],fill=col,width=max(1,round(S*width)),joint='curve')
def grain(im,count,seed=129,alpha=.18):
    rng=random.Random(seed);m=im.getchannel('A');ov=Image.new('RGBA',im.size)
    d=ImageDraw.Draw(ov);w,h=im.size
    for _ in range(count):
        x=rng.randrange(w);y=rng.randrange(h)
        if m.getpixel((x,y))>220:
            shade=(255,240,200,rng.randrange(7,int(255*alpha))) if rng.random()<.45 else (65,43,49,rng.randrange(7,int(255*alpha)))
            d.line((x,y,x+rng.randrange(1,8),y+rng.choice([0,1])),fill=shade,width=rng.choice([1,2]))
    o=Image.alpha_composite(im,ov);o.putalpha(m);return o
def art(im,dir,name):
    # Dense artwork but 2x source pixels is enough for our 720p native crop.
    im.resize((max(1,im.width//2),max(1,im.height//2)),Image.Resampling.LANCZOS).save(dir/(name+'.png'))

def props(dir):
    # The wooden tea-table has a depth surface, rounded painted edging, grain,
    # many small abrasion marks and a front apron. Registered x=500, y=414.
    table=paint(500,122);d=ImageDraw.Draw(table)
    polygon(d,[(15,12),(480,12),(497,64),(3,64)],'#b68d65','#56483c',1.7)
    polygon(d,[(3,64),(497,64),(493,73),(7,73)],'#8d583b','#56483c',1.6)
    polygon(d,[(11,73),(487,73),(487,118),(11,118)],'#87583d','#56483c',1.4)
    polygon(d,[(19,78),(479,78),(479,86),(19,87)],'#a9774c',None)
    line(d,[(17,14),(480,14)],'#d7b48a',1.6)
    rng=random.Random(231)
    for i in range(105):
        x=rng.uniform(17,451);y=rng.uniform(18,62);l=rng.uniform(5,40)
        line(d,[(x,y),(min(x+l,486),y+rng.uniform(-.5,.6))],rng.choice(['#a67a57','#c09a70','#c9a27a']),rng.uniform(.25,.65))
    for x in (91,298,419):
        line(d,[(x,18),(x-5,63)],'#a87d59',.8)
    art(grain(table,43000),dir,'table')
    # Steel serving saucer: rim, well, warm bounce and a scratched metal line.
    plate=paint(104,42);d=ImageDraw.Draw(plate)
    oval(d,(1,8,103,40),'#67594d')
    oval(d,(2,2,102,35),'#ddd1b7','#60594f',1.6)
    oval(d,(8,6,96,31),'#b6b4a6','#eee0d1',1.25)
    oval(d,(17,10,87,28),'#a4a59b','#8c8c84',.9)
    line(d,[(17,13),(39,8),(69,9),(90,14)],'#e6d8ba',.9)
    line(d,[(15,27),(48,31),(77,28)],'#e6d8ba',1.1)
    art(grain(plate,3500),dir,'plate')
    # Ceramic cups (back cup complete, near lip masks only dipped biscuit).
    # Exact top center (38,12), handle on right. Near lip layer is transparent
    # above tea plane, with a scalloped rim to show liquid and contact.
    for nm,base,lit,shadow in [('chai','#627d76','#a4b3a0','#47675f'),('chai-friend','#aa7c4d','#dabb85','#82593e')]:
        cup=paint(90,75);d=ImageDraw.Draw(cup)
        oval(d,(6,53,83,71),'#71594d')
        oval(d,(62,15,88,45),lit,'#4d4a3d',1.4)
        oval(d,(66,20,82,39),(0,0,0,0),'#766a57',1)
        polygon(d,[(4,12),(10,54),(21,61),(50,63),(62,56),(70,12)],base,'#4d4a3d',1.5)
        polygon(d,[(12,20),(19,49),(25,55),(34,57),(28,21)],lit,None)
        polygon(d,[(62,19),(58,49),(48,59),(57,58),(64,50)],shadow,None)
        oval(d,(4,4,70,22),'#d6c3a3','#4d4a3d',1.4)
        oval(d,(9,7,65,19),'#99663f','#654c3a',1)
        line(d,[(15,9),(30,8),(51,9),(60,11)],'#c3955d',1.2)
        line(d,[(13,28),(20,45)],'#b7c0a9' if nm=='chai' else '#e5c69b',2.1)
        line(d,[(11,48),(21,57),(50,60)],'#696653',1.0)
        textured=grain(cup,3400)
        art(textured,dir,nm)
        # identical silhouette front matte hides a descending immersed object;
        # do not mask above the actual lower ellipse of the rim.
        mask=Image.new('L',cup.size);m=ImageDraw.Draw(mask)
        m.polygon([p(v) for v in [(0,13),(7,18),(16,21),(38,22),(60,19),(72,13),(90,13),(90,75),(0,75)]],fill=255)
        layer=textured.copy();layer.putalpha(ImageChops.multiply(mask,layer.getchannel('A')))
        art(layer,dir,nm+'-lip')
    # Original 76×26 biscuit texture. The whole and halves share exact
    # underlying pigment and holes. One jagged line maps cleanly at break.
    bis=paint(76,26);d=ImageDraw.Draw(bis)
    rect(d,(.5,.5,75.5,25.5),'#cb9251','#75452c',1.2,r=3.7)
    rect(d,(2.2,2.1,73.8,23.9),'#e1b56e','#be8640',.65,r=2.5)
    rect(d,(5,4.4,71,21.8),'#dbaa60','#f1ce89',.7,r=1.8)
    for x in (10,19,28,37,46,55,64):
        for y in (8.5,17.5):
            oval(d,(x-.8,y-.8,x+.8,y+.8),'#956633')
            line(d,[(x+.3,y+1),(x+1,y+.4)],'#ebc88b',.55)
    for x in range(5,74,5):
        line(d,[(x,1),(x-.5,2.6)],'#8d6037',.55);line(d,[(x,25),(x+.5,23.6)],'#8d6037',.5)
    bis=grain(bis,3100,41,.22)
    origin=(52,52)
    def centered(im,cx,cy):
        out=paint(104,104);out.paste(im,(round((52-cx)*S),round((52-cy)*S)),im);return out
    # Jagged split at x54. Left and right polygons reproduce original pixels.
    seam=[(55,-1),(53,4),(56,7),(53,10),(55,13),(51,16),(55,19),(53,23),(54,27)]
    left=Image.new('L',bis.size);d=ImageDraw.Draw(left);d.polygon([p(x) for x in [(-1,-1)]+seam+[(-1,27)]],fill=255)
    right=ImageChops.invert(left)
    big=bis.copy();big.putalpha(ImageChops.multiply(left,bis.getchannel('A')))
    tiny=bis.copy();tiny.putalpha(ImageChops.multiply(right,bis.getchannel('A')))
    for name,part,cx in [('whole',bis,38),('big',big,27),('tiny',tiny,65)]:
        if name!='whole':
            # A porous fracture edge, not two unrelated regenerated objects.
            layer=paint(76,26);d=ImageDraw.Draw(layer)
            line(d,seam,'#9a6433',.72);line(d,[(x+(.65 if name=='big' else -.65),y) for x,y in seam],'#f8ce83',.55)
            part=Image.alpha_composite(part,layer);part.putalpha(ImageChops.multiply(part.getchannel('A'),left if name=='big' else right))
        master=centered(part,cx,13)
        # Rotations are individual frame material variants, not crossfaded art.
        for a in range(-24,121,4):
            if name=='whole' and a!=0:continue
            if name=='tiny' and a!=0:continue
            image=master.rotate(-a,Image.Resampling.BICUBIC,expand=False,center=(52*S,52*S))
            art(image,dir,name+('-a'+str(a) if name=='big' else ''))
    # Small shards at snap and original liquid arcs at impact. Each sprite
    # is a coherent authored exposure, not a noise-generated particle field.
    for i in range(9):
        im=paint(104,104);d=ImageDraw.Draw(im)
        q=i/8
        for x,y,dx,dy in [(52,52,-12,-5),(57,53,9,-9),(53,56,2,7)]:
            xx=x+dx*q; yy=y+dy*q+25*q*q
            if i<7:
                polygon(d,[(xx-1.8,yy),(xx+1.7,yy-1),(xx+1.5,yy+1.8)],'#d9ad66','#9c6d39',.4)
        art(im,dir,'crumb-'+str(i))
    for i in range(14):
        im=paint(104,104);dr=ImageDraw.Draw(im)
        q=i/13;fac=math.sin(math.pi*q)
        if 0<i<13:
            for x,y,dx,dy,w in [(45,52,-20,-20,2),(58,52,19,-25,2.3),(50,52,-4,-35,2.4),(54,53,10,-14,1.4)]:
                xx=x+dx*q;yy=y+dy*fac
                oval(dr,(xx-w,yy-w*1.6,xx+w,yy+w*.8),'#b97c4d','#885d42',.55)
            if i<9:
                line(dr,[(27,52),(40-8*fac,50-16*fac),(43,51),(49,52),(56,51),(63+6*fac,50-19*fac),(74,51)],'#cc9962',1.6+fac)
        art(im,dir,'splash-'+str(i))

def rotated(q,a):
    a=math.radians(a);return (q[0]*math.cos(a)-q[1]*math.sin(a),q[0]*math.sin(a)+q[1]*math.cos(a))
def K(*rows):return [[t/D,*v] for t,*v in rows]
def track(rows):return K(*rows)
def visible(*rows):return track(rows)
def P(rows):return track(rows)
def sample_t(rows,t):return sample(track(rows),t/D)
def form_track(rows):return track(rows)
def config(dest,background=None,legacy=False):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);adir=dest/'art';adir.mkdir()
    props(adir)
    default=HERE/'canteen.png'
    if background is not None:shutil.copyfile(background,dest/'canteen.png')
    elif default.exists():shutil.copyfile(default,dest/'canteen.png')
    else:draw_plate(1280,720,'cafe','#dec5a0','#896c53','#6d857c').save(dest/'canteen.png')
    cast={
      'owner':{'skin':'#b78561','hair':'#362f34','shirt':'#326c76','pants':'#374452','accent':'#ebbd68','art_style':'gouache','identity':{'schema':1,'age':'teen','height_cm':160,'jaw':'heart','haircut':'quiff','outfit':'shirt','frame':'lanky','accessory':'none'}},
      'friend':{'skin':'#98634b','hair':'#332d35','shirt':'#bd754d','pants':'#334957','accent':'#92ada0','art_style':'gouache','identity':{'schema':1,'age':'teen','height_cm':162,'jaw':'round','haircut':'coils','outfit':'sweater','frame':'compact','accessory':'glasses'}}
    }
    # Free leading poses followed by deliberately directed movement. All data
    # are on ONE scene clock; insert shots do not restart or retime gestures.
    actors={'owner':{'x':.418,'y':.956,'scale':1.32,'face':'right','view':'three-quarter','pose':'rest'},'friend':{'x':.582,'y':.956,'scale':1.32,'face':'left','view':'three-quarter','pose':'rest'}}
    whole_xy=[(0,480,406),(1.4,480,406),(1.65,478,405),(2.03,474,384),(2.62,472,365),(2.91,470,365),(3.12,471,366),(3.25,470,365),(15,470,365)]
    break_pos=(470,365)
    # Before the split use the exact same coordinate basis.
    big_xy=[(0,459,365),(3.25,459,365),(3.38,445,363),(3.62,445,365),(4.25,435,363),(5.05,438,362),(5.45,442,362),(6.02,443,362),(6.36,415,366),(6.8,382,373),(7.25,360,383),(7.6,360,389),(8.06,360,389),(8.36,360,361),(8.65,360,361),(8.75,360,363),(8.88,361,370),(9.0,361,382),(9.13,360,430),(15,360,430)]
    tiny_xy=[(0,497,365),(3.25,497,365),(3.38,511,364),(3.72,511,365),(4.24,511,367),(4.80,512,368),(5.04,512,368),(5.34,512,368),(5.85,548,372),(6.4,548,372),(8.5,548,372),(9.1,548,373),(9.7,548,373),(10.6,548,372),(11.4,530,366),(11.75,507,365),(12.10,507,365),(12.62,475,366),(13.04,460,366),(14.65,449,358),(15,449,358)]
    big_angle=[(0,0),(3.25,0),(3.38,-8),(3.62,-4),(4.25,-8),(5.05,-4),(5.45,0),(6.02,-12),(6.36,16),(6.8,54),(7.25,92),(8.36,92),(8.65,92),(9.0,100),(9.13,100),(15,100)]
    # Actual exposure angles in art and socket registration agree at every
    # frame. Quantisation is 4 degrees (<=2° error); wrists interpolate between
    # author keys rather than flipping the sprite as it crosses the chest.
    frames=[min(D,i/FPS) for i in range(round(D*FPS)+1)]
    art_angles=[(t,round(sample_t(big_angle,t)[0]/4)*4) for t in frames]
    va=[(t,'a'+str(a)) for t,a in art_angles]
    pieces={
      'whole':{'anchor':P(whole_xy),'visible':visible((0,True),(3.25,False)),'sockets':{}},
      'big':{'anchor':P(big_xy),'variant':P(va),'visible':visible((0,False),(3.25,True),(9.13,False)),'sockets':{}},
      'tiny':{'anchor':P(tiny_xy),'visible':visible((0,False),(3.25,True)),'sockets':{}},
      'crumb':{'anchor':K((0,470,365)),'variant':P([(0,'0')]+[(3.25+i/FPS,str(i)) for i in range(9)]),'visible':visible((0,False),(3.25,True),(3.25+9/FPS,False)),'sockets':{}},
      'splash':{'anchor':K((0,360,399)),'variant':P([(0,'0')]+[(9+i/FPS,str(i)) for i in range(14)]),'visible':visible((0,False),(9,True),(9+14/FPS,False)),'sockets':{}}
    }
    # Desired physical contact point in item space (NOT wrist). Big left
    # edge is fixed in material coordinates across the dunk rotation. Small
    # giver has lower-left lip; receiver closes on separate right edge.
    contacts={
      'owner':{
        'far':[(1.4,3.25,'whole','left',(-33,0)),(3.25,8.65,'big','left',(-22,0))],
        'near':[(1.4,3.25,'whole','top-right',(31,-8)),(3.25,5.34,'tiny','top-right',(4,-8)),(11.75,15.,'tiny','upper',(-10,5))]
      },
      'friend':{'near':[(5.04,12.10,'tiny','right',(10,-3))], 'far':[]}
    }
    # Artist-authored local hand orientation independently of body facing,
    # e.g. owner.near holds lower rim pointing up, then rolls into receiving
    # palm after refusal. Explicit keyframes include anticipation and recoil.
    angles={
      'owner':{'far':[(0,8),(1.05,0),(1.4,0),(2.62,0),(3.25,0),(3.38,-8),(3.62,-4),(4.25,-8),(5.05,-4),(5.45,0),(6.02,-12),(6.36,15),(6.8,38),(7.25,65),(7.91,65),(8.08,78),(8.36,104),(8.65,108),(8.89,105),(9.13,91),(9.46,83),(9.7,105),(10.4,145),(11.8,158),(15,158)],
         'near':[(0,75),(.85,32),(1.4,36),(2.62,32),(3.25,30),(4.2,37),(5.34,38),(5.8,35),(6.3,75),(8.65,75),(9.15,52),(9.55,60),(10.3,55),(11.2,12),(11.75,0),(12.1,0),(13.04,4),(14.65,-10),(15,-10)]},
      'friend':{'near':[(0,70),(3.8,70),(4.3,38),(4.75,0),(5.04,0),(8.45,0),(8.92,18),(9.2,23),(9.75,23),(10.35,12),(10.6,-3),(11.75,0),(12.10,0),(12.8,58),(13.7,70),(15,70)],'far':[(0,75),(5.4,75),(8.6,75),(9.35,55),(10.65,75),(15,75)]}
    }
    bodies={'owner':[(0,0,0),(.55,6,1),(1.1,9,12),(1.4,12,19),(1.70,12,19),(2.62,5,4),(2.96,3,3),(3.20,2,4),(3.40,-4,1),(4.2,6,2),(5.05,12,4),(5.34,11,4),(5.82,-5,0),(6.38,-5,1),(7.2,-2,9),(7.6,3,9),(8.36,-4,0),(8.65,-4,0),(8.9,1,8),(9.2,5,10),(9.6,-3,6),(10.2,-2,9),(11.6,5,10),(12.2,7,11),(13.1,-6,13),(15,-6,13)],
       'friend':[(0,0,1),(.65,6,3),(1.4,7,3),(2.62,5,1),(3.35,-5,3),(4.3,7,5),(5.04,13,9),(5.34,11,6),(6.05,-5,3),(8.75,-4,3),(9.15,5,4),(9.65,6,3),(10.3,-2,2),(11.75,9,5),(12.1,8,5),(12.8,-5,2),(15,-5,2)]}
    looks={'owner':[(0,'down'),(.7,'left'),(1.03,'down'),(2.78,'right'),(3.07,'down'),(3.7,'right'),(6.32,'down'),(7.44,'right'),(8.64,'down'),(9.12,'down'),(9.75,'right'),(10.45,'down'),(11.05,'right'),(12.27,'down'),(14.6,'right')],
       'friend':[(0,'down'),(.85,'left'),(1.6,'down'),(3.38,'down'),(5.72,'left'),(6.25,'down'),(8.85,'down'),(9.8,'left'),(11.45,'down'),(12.4,'left')]}
    moods={'owner':[(0,'neutral'),(.7,'suspicious'),(1.2,'pleased'),(2.72,'confident'),(3.22,'neutral'),(3.55,'smug'),(5.68,'pleased'),(6.20,'smug'),(8.72,'confused'),(9.04,'alarm'),(9.55,'sad'),(10.6,'embarrassed'),(11.52,'forced-polite'),(12.32,'embarrassed')],
       'friend':[(0,'neutral'),(1.0,'confident'),(3.45,'confused'),(4.6,'deadpan'),(6.16,'suspicious'),(8.92,'surprised'),(9.65,'deadpan'),(10.7,'smug'),(11.4,'pleased'),(12.4,'deadpan')]}
    heads={'owner':[(0,0,0),(.85,4,2),(1.40,5,5),(2.55,-2,-3),(3.12,3,4),(3.42,-4,-2),(4.0,5,-4),(5.7,-7,-3),(6.21,-4,-5),(7.56,1,4),(8.35,-4,-2),(8.65,-4,-2),(8.86,3,5),(9.2,8,8),(9.75,1,7),(10.3,4,9),(11.6,3,4),(12.5,-3,7),(15,-5,6)],
       'friend':[(0,0,0),(.9,2,0),(1.6,5,3),(3.4,-5,-3),(5.02,5,3),(5.85,4,4),(6.23,-2,-3),(8.9,0,-5),(9.14,6,3),(10.25,-2,0),(11.5,4,-3),(12.5,-4,-2),(15,-4,-2)]}
    expanded={
      'owner':{'far':[(0,395,376),(0.85,400,374),(1.15,409,388),(1.4,428,406),(8.65,360,332),(8.88,344,342),(9.20,344,352),(9.7,354,373),(10.32,355,377),(15,355,377)],
          'near':[(0,446,367),(.9,463,367),(1.18,490,378),(1.4,490,390),(5.34,520,380),(5.62,480,380),(6.1,457,374),(7.4,457,374),(8.65,457,374),(9.12,452,372),(9.48,452,372),(10.2,462,374),(11.2,478,356),(11.75,495,350),(12.1,495,350),(15,434,336)]},
      'friend':{'near':[(0,549,376),(4.05,549,376),(4.5,548,372),(4.9,540,360),(5.04,542,360),(12.1,532,355),(12.38,548,371),(12.82,549,376),(15,549,376)],
          'far':[(0,611,367),(2.8,611,367),(6.2,611,367),(8.75,611,367),(9.12,609,360),(9.5,611,367),(10.6,611,367),(15,611,367)]}
    }
    pinches={'owner':{'far':[(0,0),(.95,0),(1.25,.65),(1.4,1),(8.65,1),(8.80,0),(9.3,0),(15,0)],'near':[(0,0),(.95,0),(1.27,.65),(1.4,1),(5.34,1),(5.55,0),(10.8,0),(11.48,.3),(11.75,1),(15,1)]},'friend':{'near':[(0,0),(4.6,0),(4.90,.55),(5.04,1),(12.10,1),(12.35,0),(15,0)],'far':[(0,0),(15,0)]}}
    closures={'owner':{'far':[(0,.30),(.98,.10),(1.4,.32),(8.60,.32),(8.76,.20),(9.2,.22),(9.75,.31),(15,.31)],'near':[(0,.40),(.9,.15),(1.4,.35),(5.04,.35),(5.34,.08),(5.8,.42),(8.65,.42),(9.13,.28),(9.8,.42),(11.2,.04),(11.75,.32),(15,.32)]},'friend':{'near':[(0,.38),(4.2,.14),(5.04,.35),(11.75,.35),(12.10,.02),(12.6,.38),(15,.38)],'far':[(0,.44),(8.8,.44),(9.14,.31),(10.6,.44),(15,.44)]}}
    rolls={'owner':{'far':[(0,-.76),(1.4,-.86),(3.25,-.9),(5.2,-.85),(6.5,-.7),(7.54,-.60),(8.65,-.72),(9.1,.6),(9.8,.75),(15,.75)],'near':[(0,.6),(1.4,.88),(5.34,.83),(6.2,.45),(8.8,.8),(9.15,.95),(10.4,.60),(11.75,.9),(15,.85)]},'friend':{'near':[(0,-.6),(4.4,-.7),(5.04,-.84),(9.6,-.72),(11.75,-.88),(12.1,-.82),(12.7,.65),(15,.65)],'far':[(0,.62),(15,.62)]}}
    poles={'owner':{'far':[(0,-18,38),(1.4,-14,36),(2.6,-24,28),(4.4,-32,23),(5.3,-34,18),(6.6,-35,5),(7.6,-42,-6),(7.94,-38,-10),(8.65,-40,-5),(9.33,-40,7),(9.55,-25,31),(10.0,-12,35),(15,-12,35)], 'near':[(0,16,39),(.85,18,38),(1.4,29,20),(2.65,39,9),(3.25,39,9),(5.34,35,17),(5.8,16,38),(6.4,16,38),(8.65,16,38),(9.15,16,38),(10.1,16,38),(11.75,-15,35),(15,-20,35)]},
        'friend':{'near':[(0,18,36),(4.10,16,38),(4.6,-14,36),(5.04,-25,32),(8.4,-25,32),(8.89,-31,25),(9.25,-31,25),(9.8,-31,25),(10.35,-25,30),(10.6,-25,32),(11.75,-21,34),(12.10,-21,34),(12.7,17,38),(15,18,36)],'far':[(0,-13,36),(15,-13,36)]}}
    acting={}
    for who in actors:
        state={'body':P(bodies[who]),'look':P(looks[who]),'mood':P(moods[who]),'head':P(heads[who]),'contacts':{},'arms':{},'front_arms':{},'front_depth':.28,'round_arms':True}
        for side in ('near','far'):
            # NOTE: one single angle convention with explicit chirality in the
            # reusable renderer. Socket helper is filled below from this path.
            at=angles[who][side]
            ct=contacts[who][side]
            arms={'angle':P(at),'closure':P(closures[who][side]),'pinch':P(pinches[who][side]),'point':K((0,0),(15,0)),'roll':P(rolls[who][side]),'elbow':P(poles[who][side])}
            # Keep the four differently behaving hands visible over tabletop
            # and held object's edge only where needed. Grip ownership itself
            # does not depend on foreground occlusion heuristics.
            state['contacts'][side]=[]
            free={t/D:(x,y) for t,x,y in expanded[who][side]}
            for a,b,piece,name,offset in ct:
                # World-space wrist socket derived from desired authored
                # thumb/index contact, not inferred from an arbitrary prop center.
                # Motion worker's exact reusable landmark function is used if
                # present. Legacy comparison intentionally retains same wrist path.
                tset=sorted(set([a,b]+[t for t in frames if a<=t<=b]))
                identity=who+'-'+side+'-'+name
                sok=[]
                base=actors[who]['scale']*proportions(cast[who])[0]
                sign=1 if who=='owner' else -1
                def local_off(t):
                    u=t/D
                    shape=lambda k: sample_curve(arms[k],u)[0]
                    scale=1.42*min(1.08,CUT[cast[who]['identity']['frame']][2])
                    ox,oy=contact_offset(shape('closure'),0,shape('pinch'),shape('roll'),shape('angle'),side,scale)
                    return ox*sign*base,oy*base
                for t in tset:
                    oa=round(sample_t(big_angle,t)[0]/4)*4 if piece=='big' else 0
                    grip=rotated(offset,oa);off=local_off(t)
                    sok.append((t,grip[0]-off[0],grip[1]-off[1]) if legacy else (t,*grip))
                pieces[piece]['sockets'][identity]=P(sok)
                g={'during':[a/D,b/D],'piece':piece,'socket':identity}
                if not legacy:g['grasp']=True
                state['contacts'][side].append(g)
                for t in (a,b):
                    u=t/D
                    target=socket({'pieces':pieces},piece,identity,u)
                    if not legacy:
                        off=local_off(t);target=(target[0]-off[0],target[1]-off[1])
                    free[u]=target
            path=[[t,*v] for t,v in sorted(free.items())]
            if legacy:
                state[side]=path
                key={'owner':{'near':[(0,'relaxed'),(1.1,'open'),(1.4,'pinch'),(5.34,'open'),(5.8,'relaxed'),(9.1,'open'),(9.7,'relaxed'),(11.5,'open'),(11.75,'pinch')],'far':[(0,'relaxed'),(1.1,'open'),(1.4,'pinch'),(8.65,'open'),(9.7,'relaxed')]},'friend':{'near':[(0,'relaxed'),(4.5,'open'),(5.04,'pinch'),(12.10,'open'),(12.8,'relaxed')],'far':[(0,'relaxed')]}}[who][side]
                state[side+'_form']=P(key)
            else:
                arms['wrist']=path;state['arms'][side]=arms
            # Table/cup foreground masks require hand or distal wrist only
            # while making contact with held props; no duplicate sleeve.
            state['front_arms'][side]=([[.92/D,9.18/D]] if side=='far' else [[.92/D,5.56/D],[10.90/D,1.]]) if who=='owner' else ([[4.5/D,12.45/D]] if side=='near' else [])
        if legacy:state.pop('arms')
        acting[who]=state
    score={'start':0.,'end':D,'pieces':pieces,'actors':acting}
    # Items paint after actors in original stage order; source plate provides
    # furnishings, table hides lower bodies, cup lip overlays immersed biscuit.
    def png(n,size,grip=(.5,.5),variants=None):
        d={'kind':'image','image':'art/'+n+'.png','size':size,'grip':list(grip)}
        if variants:d['variants']={k:'art/'+v+'.png' for k,v in variants.items()}
        return d
    art_specs={'table':png('table',500,(.5,.41)),'plate':png('plate',104,(.5,.5)),
        'cup-friend':png('chai-friend',80,(38/90,12/75)),'cup':png('chai',80,(38/90,12/75)),
        'whole':png('whole',104),'big':png('big-a0',104,variants={'a'+str(a):'big-a'+str(a) for a in range(-24,121,4)}),'tiny':png('tiny',104),
        'cup-lip':png('chai-lip',80,(38/90,12/75)),'crumb':png('crumb-0',104,variants={str(i):'crumb-'+str(i) for i in range(9)}),
        'splash':png('splash-0',104,variants={str(i):'splash-'+str(i) for i in range(14)})}
    def item(x,y,layer='front'):return {'x':x/W,'y':y/H,'layer':layer}
    items={'table':item(500,433),'plate':item(480,416),'cup-friend':item(642,405),'cup':item(360,400),'whole':item(480,406),'big':item(459,359),'tiny':item(497,359),'cup-lip':item(360,400),'crumb':item(470,359),'splash':item(360,399)}
    # Motivated cuts: read one biscuit, split looks physically clear, show
    # unequal hands plus faces, cut to actual tea loss, then stay on status reversal.
    editorial=[('one-left',0,[.5,.581,1.98]),('unfair-split',2.58,[.500,.573,2.12]),('big-dip',6.12,[.453,.581,2.05]),('return-favor',9.52,[.50,.581,1.98])]
    shots=[{'id':n,'scene':'tea-corner','camera':cam,'actors':copy.deepcopy(actors),'items':copy.deepcopy(items),'performance':'half-action'} for n,t,cam in editorial]
    action='दो दोस्त चाय पर। एक बचा हुआ बिस्कुट। पहला बड़ा हिस्सा रख कर छोटा दूसरे को देता है। बड़ा हिस्सा चाय में गिर जाता है। दूसरा बचा हुआ छोटा टुकड़ा उसी को लौटा देता है।\n'.encode()
    (dest/'action.txt').write_bytes(action)
    proj={'schema_version':1,'id':'half-a-biscuit','title':'आधा-आधा','width':1280,'height':720,'fps':FPS,'script':'action.txt','cues':'cues.json','audio_mode':'silent','duration':D,'cast':cast,'sets':{'tea-corner':{'kind':'cafe','background':'canteen.png'}},'props':art_specs,'performances':{'half-action':score},'shots':shots}
    dump(dest/'project.json',proj)
    dump(dest/'cues.json',{'schema_version':1,'script_sha256':hashlib.sha256(action).hexdigest(),'timing_source':'silent-authored','speech':[],'shots':[{'id':n,'start':t,'end':e} for (n,t,_),e in zip(editorial,[v[1] for v in editorial[1:]]+[D])]})
    dump(dest/'events.json',{'fps':24,'frames':360,'events':[{'frame':78,'sound':'snap','visible_contact':'same biscuit splits','gain_db':-3},{'frame':216,'sound':'splash','visible_contact':'big biscuit submerged','gain_db':-2}]})
    dump(dest/'anchor-map.json',{'biscuit':'same material until split; exact left and right masked from common source; fixed material edge through dunk','physical_beats':{'first_pinches':1.4,'split':3.25,'tiny_grip_begins':5.04,'tiny_giver_releases':5.34,'big_releases':8.65,'splash':9.,'tiny_return_grip':11.75,'tiny_return_release':12.10},'stage':{'plate':[480,416],'owner_chai_rim':[360,400],'actor_center':[418,582],'table_top':[385,440]}})
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('dest',type=Path);ap.add_argument('--background',type=Path);ap.add_argument('--legacy',action='store_true');args=ap.parse_args();config(args.dest,args.background,args.legacy)
