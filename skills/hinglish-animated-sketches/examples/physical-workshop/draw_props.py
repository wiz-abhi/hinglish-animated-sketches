"""Draw original kitchen prop artwork, transparent and printlike; image registration constant across states."""
from PIL import Image,ImageDraw
from pathlib import Path
from math import sin,cos,pi
import random
out=Path(__file__).resolve().parent/'art';out.mkdir(parents=True,exist_ok=True)
S=2
def new(w,h):
 global im,d
 im=Image.new('RGBA',(w*S,h*S));d=ImageDraw.Draw(im)
def pts(p):return [(round(x*S),round(y*S)) for x,y in p]
def poly(p,c,ink='#3e3b43',width=2): 
 d.polygon(pts(p),fill=c)
 if ink:line(p+[p[0]],ink,width)
def line(p,c,width=1):d.line(pts(p),fill=c,width=max(1,round(width*S)),joint='curve')
def ell(b,c,ink=None,width=1):d.ellipse(tuple(round(a*S) for a in b),fill=c,outline=ink,width=max(1,round(width*S)))
def save(name):im.save(out/(name+'.png'),optimize=True)
def wood(t):return '#745059'
def lids(a):
 # orthographic lid hinged at back, apparent height varies through vertical; top surface becomes visible on close
 # shape at 0 open tilts back; at 1 it nests exactly over the contour of the rectangular box
 y=80 - (51 if a<.5 else 25)*cos(pi*a)
 x=13 * sin(pi*a)
 outer=[(23,81),(26+x,y),(149+x,y+1),(155,82)]
 if abs(y-80)>3:
  poly(outer,'#9dbbb6' if y<80 else '#b1c4bb','#39484c',2.4)
  inset=[(31,79),(34+x,y+(5 if y<80 else -4)),(142+x,y+1+(5 if y<80 else -4)),(148,80)]
  poly(inset,'#82a6a3' if y<80 else '#c4d1bd','#607d7c',1)
  line([(32+x,y+2),(131+x,y+2)],'#ffecc3',1.5)
  if y>94:
   line([(52,90),(125,91),(137,100)],'#6a908b',1.3)
   line([(52,92),(119,93)],'#e1e6c9',1.1)
 else:line([(23,80),(155,82)],'#55696b',4)
def cooking(x,y,sz):
 # irregularly fried puri; no emoji geometry
 rng=random.Random(184)
 points=[]
 for j in range(36):
  rad=sz*(.94+.06*rng.random())
  points.append((x+rad*cos(2*pi*j/36),y+rad*.56*sin(2*pi*j/36)))
 poly(points,'#e7a448','#74492f',1.5)
 ell((x-sz*.61,y-sz*.33,x+sz*.31,y+sz*.1),'#f4c56d')
 for i in range(34):
  xx=rng.uniform(-.84,.84);yy=rng.uniform(-.40,.40)
  if xx*xx+(yy/.54)**2>.76:continue
  r=rng.choice([.5,.7,1.3])*max(.65,sz/20)
  ell((x+xx*sz-r,y+yy*sz-r/2,x+xx*sz+r,y+yy*sz+r/2),'#b77939' if i%3 else '#ffe499')
def halwa(x,y,size):
 if size<=0:return
 rng=random.Random(36)
 p=[(-1,.01),(-.79,-.20),(-.60,-.26),(-.41,-.41),(-.12,-.47),(.13,-.40),(.44,-.44),(.59,-.28),(.86,-.18),(.98,-.02),(.78,.11),(.38,.2),(-.39,.18)]
 poly([(x+a*size,y+b*size) for a,b in p],'#b56b32','#724930',1.3)
 for j in range(28):
  xx=rng.uniform(-.74,.74);yy=rng.uniform(-.25,.08)
  if abs(xx)>.45 and yy<-.14:continue
  line([(x+xx*size,y+yy*size),(x+(xx+.06)*size,y+(yy-.035)*size)],'#f5cd78' if j%3 else '#925029',.9)
 line([(x-.38*size,y-.20*size),(x-.14*size,y-.27*size)],'#ebd5a3',1.4)
def box(close,food=0,catch=0):
 new(180,149)
 if close<.5:lids(close)
 poly([(22,80),(151,81),(166,106),(164,125),(157,131),(31,130),(18,120)],'#718b8b','#3f4848',2)
 poly([(19,102),(165,106),(164,124),(156,129),(32,129),(21,123)],'#486e74','#35494c',1.6)
 poly([(23,105),(160,109),(159,119),(152,123),(34,123),(24,117)],'#6d9090',None)
 line([(25,109),(146,112)],'#d0d7bd',2);line([(38,125),(150,125)],'#304b57',1.2)
 poly([(24,79),(153,80),(166,103),(161,109),(28,108),(19,103)],'#bccac0','#3b5656',1.7)
 poly([(29,83),(147,84),(157,101),(153,104),(34,103),(27,99)],'#536d70','#4e6262',1)
 poly([(34,86),(145,87),(153,100),(36,98)],'#78928e',None)
 if food>=1:cooking(60,94,21)
 if food>=2:halwa(120,96,23*(food-1)/4)
 poly([(88,83),(91,83),(98,103),(94,104)],'#d3d7c3','#6e8382',.8)
 if close>=.5:lids(close)
 line([(30,79),(149,80)],'#d6dfc7',1)
 # toggle latch physically drops from top to closed band
 cy=110+8*catch
 poly([(80,107),(93,107),(94,cy+6),(80,cy+5)],'#d8bf83','#595441',1.2)
 line([(81,cy+2),(91,cy+2)],'#786a53',1.1)
for f in range(6):
 box(0,f); save('tiffin-open-'+str(f))
for i in range(13):
 box(i/12,5);save('tiffin-close-%02d'%i)
 box(i/12,0);save('tiffin-empty-%02d'%i)
for i in range(5):
 box(1,5,i/4);save('tiffin-latch-'+str(i))
new(56,35);cooking(28,17,24);save('puri')
for i in range(5):
 new(108,40)
 poly([(8,22),(24,17),(100,6),(102,8),(31,25),(23,32),(13,31)],'#97aaa8','#3e4b50',1.5)
 line([(39,20),(96,8)],'#f0e5c8',1.1)
 if i:halwa(19,23,17*(i/4)**.5)
 save('spoon-'+str(i))
new(140,100);ell((14,32,126,90),'#788c8d','#424d54',2)
poly([(13,31),(127,32),(122,67),(116,76),(99,84),(70,89),(42,84),(25,73),(17,60)],'#82999a','#444953',2)
line([(22,62),(34,73),(61,81),(94,78),(112,71)],'#d4d2bc',2)
ell((8,16,131,49),'#b3c4bd','#364d53',2.5);ell((17,20,122,42),'#889f9b','#607e7d')
ell((48,14,90,29),'#827c74','#3c5054',2);ell((55,9,83,21),'#d8c489','#6d6a59',1.8);save('round-dabba')

for filled in (False,True):
 new(136,70);poly([(7,27),(126,27),(119,51),(102,61),(75,65),(49,63),(27,56),(13,44)],'#819994','#40525a',2)
 ell((6,15,129,43),'#b7c4b4','#40545a',2.1);ell((13,19,122,37),'#697977','#789797',1)
 if filled:halwa(68,28,40)
 line([(34,54),(55,60),(80,61),(103,55)],'#dcd8b4',2);save('katori-halwa' if filled else 'katori-empty')
new(136,82);ell((7,28,129,74),'#708d8a','#3b4a4e',2);ell((6,23,130,69),'#c3cbc1','#495555',2)
ell((15,29,121,62),'#78928c','#9fada2',1.3)
for x,y in ((44,44),(76,33),(88,49),(60,55)):cooking(x,y,20)
save('plate-four-puris')
