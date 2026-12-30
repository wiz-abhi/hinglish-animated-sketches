"""Original painted Indian canteen backing plate, no actor/prop/copyright source."""
from PIL import Image, ImageDraw, ImageFilter
import random, math
from pathlib import Path
R=random.Random(211)
W,H=1280,720
im=Image.new('RGB',(W,H),(202,166,110))
d=ImageDraw.Draw(im)
# Subtle warm shift on lime plaster, not a hard uniform digital fill.
for y in range(H):
    v=y/H
    d.line((0,y,W,y), fill=(int(218-36*v),int(184-34*v),int(132-29*v)))
# Broad ragged color patches, blur then overlay granular plaster.
tex=Image.new('RGBA',(W,H),(0,0,0,0)); t=ImageDraw.Draw(tex)
for _ in range(200):
    x=R.randrange(W); y=R.randrange(H); rx=R.randrange(14,100); ry=R.randrange(8,48)
    col=R.choice([(245,216,165,18),(113,104,73,13),(172,124,75,18),(235,193,133,24)])
    t.ellipse((x-rx,y-ry,x+rx,y+ry),fill=col)
im=Image.alpha_composite(im.convert('RGBA'),tex.filter(ImageFilter.GaussianBlur(23))).convert('RGB')
d=ImageDraw.Draw(im)
# Low wainscot and floor outside primary framing area.
d.polygon([(0,608),(1280,595),(1280,720),(0,720)],fill='#7a6150')
d.polygon([(0,587),(1280,576),(1280,602),(0,618)],fill='#987449')
d.line([(0,590),(1280,579)],fill='#c1a075',width=4)
for i in range(8):
    x=100+i*190
    d.line((x,617,x+(x-640)*.14,720),fill='#5b4a43',width=2)
# High window well at far left, skewed just enough for hand-drawn perspective
d.polygon([(43,65),(245,53),(246,276),(42,289)],fill='#827351')
d.polygon([(57,78),(229,66),(229,259),(57,273)],fill='#464e47')
d.polygon([(67,90),(219,80),(219,248),(67,262)],fill='#91b0a5')
# Foliage through glass: translucent-looking aggregate of paper brush dabs
for _ in range(160):
    x=R.randrange(72,214); y=R.randrange(128,247); rx=R.randrange(4,18); ry=R.randrange(4,13)
    d.ellipse((max(68,x-rx),max(88,y-ry),min(218,x+rx),min(250,y+ry)),fill=R.choice(['#738b6e','#6c917f','#94a181','#aabc9c','#809872']))
d.line((145,84,145,255),fill='#46544c',width=8)
d.line((68,170,220,159),fill='#46544c',width=7)
d.line((63,81,63,265),fill='#b3a17a',width=3)
d.polygon([(28,279),(253,265),(263,278),(34,296)],fill='#bba276')
d.line((34,296,261,278),fill='#726043',width=3)
# Remote far-right portion: tea-corner details kept outside main silhouette
d.polygon([(1072,9),(1280,0),(1280,586),(1092,590)],fill='#a48a60')
for y in range(55,560,68):
    for x in range(1100,1270,53):
        d.line((x,y,x+15,y+9,x+29,y,x+15,y-9,x,y),fill='#b39a6a',width=2)
d.polygon([(1069,198),(1280,184),(1280,201),(1069,217)],fill='#615546')
d.line((1070,196,1280,182),fill='#b2a076',width=4)
# Small stack of plain ceramic bowls on high shelf; no cups/food or text.
# Keep shelf visually secondary and do not draw anything that could be mistaken for handled prop.
# Weathered linework mostly outside center. Very faint freckles on surface.
for _ in range(2600):
    x=R.randrange(W); y=R.randrange(35,592)
    if 300<x<940 and 265<y<550 and R.random()<.8: continue
    old=im.getpixel((x,y))
    delta=R.choice([-10,-7,-4,4,7,9])
    d.line((x,y,x+R.randrange(1,5),y+R.choice([0,0,1])),fill=tuple(max(0,min(255,c+delta)) for c in old),width=1)
# Soft unpainted edge, subtle pixel paper grain. Keep luminance variation small.
p=im.load()
for y in range(H):
    for x in range(W):
        c=p[x,y]
        noise=R.randrange(-4,5)
        edge=int(8*((x-W/2)/(W/2))**2+3*((y-H*.45)/H)**2)
        p[x,y]=tuple(max(0,min(255,v+noise-edge)) for v in c)
im.save(Path(__file__).with_name('canteen.png'),optimize=True)
