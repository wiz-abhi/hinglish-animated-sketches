"""Redraw the original landing plate. Run with Pillow; no downloaded art or fonts."""
from pathlib import Path
from random import Random
from PIL import Image, ImageDraw

W,H=1280,720
r=Random(248)
im=Image.new('RGB',(W,H),'#ceccae'); d=ImageDraw.Draw(im)
def poly(points,fill,line=None,n=3):
    d.polygon(points,fill)
    if line: d.line([*points,points[0]],fill=line,width=n,joint='curve')
def line(points,c,n=2): d.line(points,c,width=n,joint='curve')
def rounded(box,radius,fill,outline=None,n=1): d.rounded_rectangle(box,radius,fill,outline,n)
# Across the landing: warm reflected sunlight fading to blue-green limewash.
for y in range(501):
    t=y/501
    d.line((0,y,W,y),fill=tuple(round(a*(1-t)+b*t) for a,b in zip((209,214,185),(178,197,174))))
poly([(0,0),(555,0),(448,62),(0,304)],'#d8d7b6')
poly([(0,153),(432,0),(516,0),(0,211)],'#e3dcba')
poly([(0,263),(280,138),(273,153),(0,277)],'#e5debb')
# High wiring runs around the corner to a small enamel doorbell.
line([(0,67),(129,67),(166,43),(873,43),(913,24),(1089,24)],'#94a391',3)
line([(0,72),(132,72),(170,48),(873,48)],'#e0ddbd',2)
# Left: old side-light, perforated brickwork, angled sill and sparse leaves.
poly([(0,90),(149,105),(149,315),(0,345)],'#b6aa8d','#7e8878')
poly([(0,99),(136,112),(136,306),(0,329)],'#596f68','#7b8a75')
for j in range(4):
    for i in range(4):
        x=-12+39*i; y=113+49*j
        poly([(x+3,y+11),(x+16,y),(x+30,y+13),(x+17,y+25)],'#acae91')
        poly([(x+3,y+11),(x+16,y),(x+30,y+13),(x+17,y+7)],'#d2c9aa')
poly([(0,331),(144,312),(162,319),(0,348)],'#e5dec0','#879383')
# The right-hand flat's recessed doorway, painted muted lapis alongside a terracotta arch.
poly([(871,61),(1227,37),(1265,490),(854,511)],'#ac9b85')
poly([(885,73),(1218,55),(1240,483),(868,497)],'#d0b294','#a4937c')
poly([(907,86),(1200,72),(1218,484),(891,496)],'#5c716d','#827f6f')
poly([(915,95),(1193,83),(1208,482),(901,492)],'#63847f')
poly([(938,120),(1174,109),(1176,169),(934,177)],'#728c84','#496f6d',3)
for x in (942,1068):
    poly([(x,208),(x+99,202),(x+102,421),(x-3,430)],'#6b8880','#537671',3)
    line([(x+4,215),(x+94,209),(x+95,216)],'#84988b',2)
poly([(902,494),(1213,480),(1245,490),(920,511)],'#9b9d89')
line([(922,510),(1244,490)],'#d6cfb1',3)
rounded((1123,245,1141,269),5,'#455d59'); line([(1131,251),(1131,260),(1156,258)],'#c8ae79',5)
# Repeating mango-leaf door decoration, intentionally understated and all original art.
line([(899,80),(952,93),(1037,87),(1114,78),(1208,70)],'#756f5a',3)
for i in range(13):
    x=903+i*24; y=83+int(8*(1-abs((x-970)/160)))
    poly([(x,y),(x+10,y+5),(x+12,y+18+(i%3)*3),(x+5,y+15)],r.choice(['#698775','#73866c','#859175']))
# Wall details stay outside the action area: the building number is painted, no text/font dependency.
rounded((793,224,848,261),5,'#9aa494','#788c80',2); rounded((796,226,844,257),4,'#cbccaf')
for x in (810,824):
    line([(x+5,231),(x,236),(x,249),(x+6,253),(x+11,248),(x+11,235),(x+5,231)],'#788978',2)
# Lower limewash, threshold and hand-scored kota-stone tiles on the floor.
poly([(0,479),(W,452),(W,499),(0,535)],'#9aa899')
line([(0,482),(W,455)],'#dce0bc',3); line([(0,517),(W,486)],'#788c81',2)
poly([(0,533),(W,497),(W,H),(0,H)],'#a7ada0')
for j,(ya,yb) in enumerate(((557,523),(619,583),(715,674))):
    line([(0,ya),(W,yb)],'#8f9e93',3);line([(0,ya+3),(W,yb+3)],'#bdc0af',2)
for x0,x1 in [(-320,100),(18,311),(357,518),(705,731),(1044,941),(1388,1156)]:
    line([(x0,H),(x1,502)],'#8b9d93',3)
# Two subdued ambient highlights near edges, avoid hotspots behind faces.
poly([(0,540),(151,522),(232,548),(0,611)],'#c6c3a6')
poly([(0,553),(138,532),(158,537),(0,578)],'#d6cbb0')
# A single pair of slippers cropped at right; supply scale, not scene exposition.
for x,y in [(1132,544),(1171,548)]:
    rounded((x,y,x+28,y+41),13,'#85918a'); rounded((x-2,y-4,x+26,y+35),12,'#7f8174');
    line([(x+2,y+9),(x+10,y+4),(x+22,y+10)],'#ad977a',4)
# Loose stippled paper tooth: bounded and seeded to avoid animation shimmer.
over=Image.new('RGBA',im.size); g=ImageDraw.Draw(over)
for _ in range(15000):
    x=r.randrange(W); y=r.randrange(H)
    g.point((x,y),fill=r.choice([(62,68,60,21),(252,242,205,32),(250,235,202,24)]))
im=Image.alpha_composite(im.convert('RGBA'),over).convert('RGB')
out=Path(__file__).with_name('landing.png'); im.quantize(190).save(out,optimize=True)
print(out.name, im.size)
# A shallow steel katori, seen slightly from above: curved lip, green chutney and chilli.
bowl=Image.new('RGBA',(240,160)); b=ImageDraw.Draw(bowl)
b.polygon([(14,48),(227,48),(216,89),(197,117),(171,135),(150,141),(89,141),(65,132),(39,113),(23,84)],fill='#A6B7AC',outline='#323744',width=5)
b.polygon([(18,57),(47,66),(59,99),(82,127),(57,117),(34,96)],fill='#D0D5BA')
b.polygon([(198,63),(221,55),(207,91),(191,112),(169,126),(148,133),(152,125),(179,108)],fill='#707F7C')
b.ellipse((11,22,229,76),fill='#D7D9C1',outline='#333B44',width=5)
b.ellipse((22,31,217,66),fill='#608742',outline='#445F40',width=3)
b.arc((43,35,155,61),200,350,fill='#B5BE68',width=4);b.arc((92,38,179,55),12,160,fill='#9CAD59',width=3)
b.polygon([(147,43),(159,37),(172,34),(168,42),(160,46)],fill='#A94F39');b.line([(164,37),(176,33)],'#586541',3)
b.arc((45,82,202,137),36,154,fill='#E8E7CB',width=3)
bowl.save(Path(__file__).with_name('katori.png'),optimize=True)
