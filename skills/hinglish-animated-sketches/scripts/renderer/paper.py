"""Small scalable ink-and-paper canvas. All coordinates are on a 1000 x 562.5 stage."""
from __future__ import annotations

import math
import random
from functools import lru_cache
from PIL import Image, ImageColor, ImageDraw, ImageFont

W, H = 1000., 562.5
INK = "#292937"

def tint(col, target, alpha):
    a, b = ImageColor.getrgb(col), ImageColor.getrgb(target)
    return "#" + "".join("%02x" % round(x+(y-x)*alpha) for x,y in zip(a,b))

def lerp(a,b,t):
    return a+(b-a)*t

def smooth(t):
    t=max(0., min(1., t))
    return t*t*(3.-2*t)

class Canvas:
    def __init__(self, image, box=(0,0,W,H)):
        self.image=image
        self.draw=ImageDraw.Draw(image)
        self.x0,self.y0,self.x1,self.y1=box
        self.sx=image.width/(self.x1-self.x0)
        self.sy=image.height/(self.y1-self.y0)
        self.scale=min(self.sx,self.sy)

    def p(self, xy):
        return ((xy[0]-self.x0)*self.sx,(xy[1]-self.y0)*self.sy)

    def l(self, xy, color=INK, width=3):
        if len(xy)>1:
            self.draw.line([self.p(p) for p in xy], fill=color, width=max(1,round(width*self.scale)),joint="curve")

    def poly(self,xy,col,edge=INK,width=2):
        self.draw.polygon([self.p(p) for p in xy],fill=col)
        if edge: self.l(list(xy)+[xy[0]],edge,width)

    def el(self,x,y,rx,ry,col,edge=None,width=2):
        p=self.p((x-rx,y-ry))+self.p((x+rx,y+ry))
        self.draw.ellipse(p,fill=col,outline=edge,width=max(1,round(width*self.scale)))

    def box(self,x,y,w,h,col,edge=None,width=2,r=0):
        p=self.p((x,y))+self.p((x+w,y+h))
        if r:
            self.draw.rounded_rectangle(p,radius=max(1,round(r*self.scale)),fill=col,outline=edge,width=max(1,round(width*self.scale)))
        else:
            self.draw.rectangle(p,fill=col,outline=edge,width=max(1,round(width*self.scale)))

    def txt(self,x,y,value,size,color=INK):
        # Native Pillow fallback is intentionally ASCII-safe; no subtitle font dependency.
        px=max(8,round(size*self.scale))
        font=font_at(px)
        self.draw.text(self.p((x,y)),value,fill=color,font=font)

@lru_cache(128)
def font_at(px):
    try: return ImageFont.truetype("DejaVuSans-Bold.ttf", px)
    except OSError:
        try: return ImageFont.load_default(size=px)
        except TypeError: return ImageFont.load_default()

def draw_plate(width,height,theme,wall,ground,accent):
    """Original editable illustrated scenery. Never downloads images or fonts."""
    im=Image.new("RGB",(width,height),wall)
    c=Canvas(im)
    s=tint(wall,"#342742",.2)
    hi=tint(wall,"#fff5dc",.64)
    dark=tint(accent,"#272638",.48)
    low=tint(ground,"#372335",.19)
    theme=str(theme).lower()
    inside=theme not in {"street","outdoors","exterior","rooftop","market"}
    c.box(0,413,1000,180,ground)
    if inside:
        # Painted coving, tall arches, floorboards and cropped architectural edges
        c.box(0,0,1000,25,s); c.box(0,19,1000,9,hi); c.box(0,27,1000,2,s)
        for x in (30,330,680,920):
            c.l([(x,29),(x,404)],s,1)
        c.box(0,351,1000,57,tint(wall,accent,.23))
        c.box(0,348,1000,4,hi); c.box(0,405,1000,12,dark)
        for xf in (-930,-400,-10,270,515,750,1040,1380,1820):
            c.l([(510+.17*(xf-510),416),(xf,564)],low,1)
        for y in (426,443,470,510,559): c.l([(0,y),(1000,y)],low,1)
        # Window light shape from upper left anchors the room spatially.
        c.poly([(144,90),(341,90),(441,344),(231,344)],tint(wall,"#ffecc0",.28),None)
        c.box(45,69,210,214,s,None,r=12); c.box(52,63,198,217,hi,dark,3,10)
        c.box(62,74,178,191,"#a9c8b9",dark,2,3)
        c.el(186,115,27,27,"#f5d898")
        for x,y in ((64,195),(96,186),(132,201),(166,180),(202,194)):
            c.box(x,y,38,264-y,"#92aaa1"); c.box(x+10,y+9,5,11,"#b9caba")
        c.box(62,158,178,6,hi,dark,1); c.box(147,74,6,191,hi,dark,1)
        c.box(40,273,216,10,hi,dark,2,2)
        # Noticeboard/menu/dressing-room glass: asymmetry helps adjacent widths.
        c.box(748,94,186,153,s,None,r=10)
        c.box(744,88,187,153,"#b88760",dark,3,7)
        board="#3f6564" if theme in {"shop","office","classroom","school","cafe","canteen","hall","library"} else "#8caaa4"
        c.box(752,96,171,135,board,dark,2,4)
        for k,n in enumerate((80,118,60)):
            c.l([(775,127+k*21),(775+n,127+k*21)],tint(board,hi,.49),3)
        if theme in {"shop","cafe","canteen","kitchen","library","office"}:
            for y in (305,345):
                for j in range(6):
                    x=787+j*19
                    c.box(x,y-23-(j%3)*4,13,23+(j%3)*4,(accent,hi,s)[j%3],dark,1,2)
                c.box(771,y,141,6,dark)
        else:
            c.l([(615,47),(615,73)],dark,2)
            c.poly([(591,97),(599,76),(608,72),(623,72),(634,77),(643,97)],accent,dark,2)
            c.el(617,98,25,3,hi,dark,1)
    else:
        c.box(0,0,1000,410,wall)
        c.el(765,81,43,43,hi)
        for x,y,ww in ((0,208,150),(135,168,100),(220,214,131),(337,182,99),(428,221,94),(514,148,148),(651,205,90),(733,170,161),(885,191,130)):
            c.box(x,y,ww,414-y,s); c.box(x-3,y,ww+5,5,hi)
            for a in range(x+14,x+ww-8,24):
                for b in range(y+20,387,39): c.box(a,b,10,18,tint(s,hi,.35))
        for x in (49,956):
            c.box(x,229,13,187,dark)
            c.el(x,214,47,51,tint(accent,"#486b58",.6),dark,2)
            c.el(x-15,226,33,34,tint(accent,"#53785b",.55))
        c.l([(0,138),(250,162),(504,171),(749,163),(1000,140)],dark,2)
        c.box(0,392,1000,30,low); c.box(0,392,1000,5,hi)
        for y in (432,469,533): c.l([(0,y),(1000,y)],low,2)
    # Pigment flecks remain fixed in world space, not flickering frame to frame.
    rng=random.Random(149)
    for _ in range(950):
        x,y=rng.uniform(0,W),rng.uniform(0,H)
        shade=tint(wall if y<405 else ground,"#634752",rng.uniform(.10,.19))
        c.l([(x,y),(x+rng.uniform(.6,2.8),y+.4)],shade,.8)
    return im
