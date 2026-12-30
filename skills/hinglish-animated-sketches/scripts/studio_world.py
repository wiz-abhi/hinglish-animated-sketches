"""Original reusable 2D set plates and interaction maps.

This is an authored parametric set library, not unrestricted text-to-world
generation. Three room types support seeded decor and day/dusk. Coordinates are
normalized in the same stage space as sketch_render. Each generated package is
editable. Foreground is emitted separately for compositing or cutaways; the
background alone works with the existing portable renderer.
"""
from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from renderer.paper import Canvas, H, W, tint

STYLES = {
    "stationery-shop": ("#A6C0A5", "#A0826A", "#3C6768", "#765039"),
    "classroom": ("#CBDACB", "#9B9C8A", "#496A6E", "#78604C"),
    "living-room": ("#E2C7A2", "#AB9075", "#5A8580", "#78533D"),
}
SIZE = (1280, 720)
LINE = "#4F4950"

def rounded(c, x, y, w, h, color, edge=LINE, r=5):
    c.box(x,y,w,h,color,edge,1.6,r)

def plaster_wash(image,seed,wall,floor):
    # Subtle pigment blooms on physical walls/floor, before furniture is drawn.
    # Separate translucent brush layer preserves clean ink contours.
    rng=random.Random(seed^17231)
    tmp=Image.new("RGBA",(640,360)); td=ImageDraw.Draw(tmp)
    for _ in range(230):
        x=rng.randrange(640); y=rng.randrange(360)
        rx=rng.randrange(8,46); ry=rng.randrange(5,24)
        if 123<x<560 and y<45: continue
        color=rng.choice([(81,86,60,15),(227,203,152,30),(71,67,74,13),(250,236,191,22)])
        pts=[(x+math.cos(a*math.pi/4)*rx*rng.uniform(.65,1.3),y+math.sin(a*math.pi/4)*ry*rng.uniform(.65,1.35)) for a in range(8)]
        td.polygon(pts,fill=color)
    tmp=tmp.filter(ImageFilter.GaussianBlur(2.0)).resize(image.size,Image.Resampling.BILINEAR)
    image.paste(tmp,(0,0),tmp)

def wall_floor(c, wall, floor, accent, wood):
    c.box(0,0,1000,393,wall)
    c.poly([(0,0),(190,55),(190,393),(0,456)],tint(wall,wood,.17),None)
    c.poly([(875,55),(1000,0),(1000,451),(875,393)],tint(wall,wood,.12),None)
    c.poly([(190,55),(875,55),(1000,0),(0,0)],tint(wall,"#FFF7DA",.26),LINE,1.5)
    c.poly([(0,456),(190,393),(875,393),(1000,451),(1000,H),(0,H)],floor,None)
    c.l([(0,456),(190,393),(875,393),(1000,451)],tint(floor,LINE,.42),5)
    for x in [-800,-340,-40,220,470,700,960,1300,1760]:
        c.l([(530+(x-530)*.34,393),(x,H)],tint(floor,LINE,.23),1.7)
    for y in (406,429,462,510,560):
        c.l([(0,y),(1000,y)],tint(floor,LINE,.22),1.2)
    c.l([(190,56),(190,392)],tint(wall,LINE,.2),2)
    c.l([(875,56),(875,392)],tint(wall,LINE,.2),2)
    c.l([(190,72),(875,72)],tint(wall,"#FFF4D8",.38),4)
    # Painterly warm window cast, subtle enough to keep characters readable.
    c.poly([(201,133),(374,126),(526,384),(300,382)],tint(wall,"#FFDE99",.22),None)
    c.poly([(300,400),(523,401),(775,535),(386,535)],tint(floor,"#EED8A8",.26),None)

def window(c, x, y, w, h, colors):
    wall, floor, accent, wood = colors
    c.box(x-9,y+4,w+18,h+12,tint(wall,LINE,.32),None,r=3)
    c.box(x,y,w,h,tint(wood,"#F1CEAA",.35),LINE,2,4)
    c.box(x+9,y+8,w-18,h-16,"#9FBEC0",LINE,1.5,2)
    # Distant buildings plus sunlit tree canopy; no borrowed textures.
    inner_l,inner_r=x+10,x+w-10
    for i in range(5):
        px=inner_l+i*(w-20)/5
        hh=15+(i*17)%36
        c.box(px,y+h-14-hh,(w-20)/5-2,hh,tint("#647C80","#C4D5C3",.25+i*.08))
    c.el(x+w*.73,y+h*.47,w*.19,h*.24,"#85A17F")
    c.el(x+w*.65,y+h*.56,w*.18,h*.17,"#9BB487")
    c.l([(x+w*.5,y+10),(x+w*.5,y+h-10)],wood,5)
    c.l([(x+9,y+h*.52),(x+w-9,y+h*.52)],wood,5)
    c.poly([(x-13,y+h),(x+w+13,y+h),(x+w+18,y+h+8),(x-18,y+h+8)],tint(wood,"#E9D5AE",.38),LINE,1.5)

def notice(c, x,y,w,h, colors,rng):
    wall,floor,accent,wood=colors
    rounded(c,x,y,w,h,tint(wood,"#CCAB79",.33),LINE,3)
    c.box(x+8,y+8,w-16,h-16,tint(accent,"#CBC8AA",.3))
    for i in range(5):
        px=x+14+((i*43)%(int(w)-42))
        py=y+13+rng.randrange(max(1,int(h)-42))
        pcol=rng.choice(["#E8D5AE","#DAB5A3","#E5DFCF","#C0D3B8"])
        c.poly([(px,py),(px+23,py-2),(px+26,py+28),(px+1,py+31)],pcol,LINE,1)
        c.el(px+12,py+2,2,2,accent)
        for j in range(3):
            c.l([(px+5,py+9+j*5),(px+17,py+8+j*5)],tint(pcol,LINE,.48),1)

def books(c, x,y, count,rng, palette, *, limit=170):
    xx=x
    for _ in range(count):
        ww=rng.randint(8,21); hh=rng.randint(26,57)
        if xx+ww>x+limit: break
        col=rng.choice(palette); rounded(c,xx,y-hh,ww,hh,col,LINE,2)
        c.box(xx+2,y-hh+5,max(3,ww-4),5,tint(col,"#FDF2D6",.42))
        c.l([(xx+3,y-6),(xx+ww-3,y-6)],tint(col,LINE,.4),1)
        xx+=ww+2

def shop(c,fg,colors,rng):
    wall,floor,accent,wood=colors
    window(c,218,96,158,186,colors)
    # Open storefront side of frame; depth/threshold.
    c.poly([(8,117),(149,96),(149,411),(8,446)],tint(wood,"#26343B",.35),LINE,3)
    c.poly([(19,130),(134,113),(134,399),(19,432)],"#A2B9A6",LINE,2)
    c.poly([(19,297),(134,275),(134,399),(19,432)],"#C0AA88",None)
    for x,y in [(25,201),(61,174),(96,181)]:
        c.box(x,y,32,112,"#879E92",None)
        c.box(x+7,y+8,11,17,"#D5DEBD")
    c.l([(137,117),(137,411)],tint(wood,"#E3CE9D",.3),7)
    # Packed original shelving and goods, with quiet central negative space.
    c.poly([(637,95),(865,95),(875,115),(875,397),(650,397),(637,385)],tint(wall,LINE,.25),None)
    c.box(640,97,218,288,tint(wood,LINE,.3),LINE,2,4)
    c.box(654,109,190,262,tint(wood,"#E9CFA9",.14))
    c.l([(644,104),(644,379)],tint(wood,"#E5C093",.28),3)
    c.l([(851,105),(851,381)],tint(wood,LINE,.42),3)
    palette=["#9E5949","#6F8E8D","#D2A956","#798760","#A6A0BB","#C6AF89"]
    for i,yy in enumerate([156,226,293,359]):
        if i%2==0: books(c,660,yy-4,14,rng,palette,limit=178)
        else:
            for j in range(5):
                px=661+j*35; h=rng.randrange(27,50); col=rng.choice(palette)
                rounded(c,px,yy-h-4,25,h,col,LINE,3)
                c.box(px+2,yy-h-1,21,8,tint(col,"#E8D8B8",.5))
                c.l([(px+5,yy-h+13),(px+20,yy-h+13)],tint(col,LINE,.45),1)
        c.poly([(652,yy),(847,yy),(856,yy+5),(645,yy+5)],wood,LINE,1)
        c.box(646,yy+5,210,6,tint(wood,LINE,.12))
        c.l([(650,yy+7),(851,yy+7)],tint(wood,"#E9C991",.16),1)
        for _ in range(6):
            gx=rng.randint(652,817); gw=rng.randint(7,24)
            c.l([(gx,yy+9),(gx+gw,yy+9)],tint(wood,LINE,.25),.75)
    for i in range(4):
        px=652+i*47
        c.poly([(px,367),(px+42,367),(px+40,384),(px+2,384)],rng.choice(palette),LINE,1)
    notice(c,425,92,166,100,colors,rng)
    c.box(405,232,168,64,tint(wall,"#EAD5AC",.31),LINE,1,3)
    for x,y in [(181,192),(193,302),(605,148),(604,328),(553,373)]:
        c.l([(x,y),(x+5,y-4),(x+9,y+1),(x+16,y-2)],tint(wall,LINE,.18),1)
        c.l([(x+1,y+2),(x+7,y-1),(x+12,y+3)],tint(wall,"#F8E8BA",.3),1.4)
    c.txt(425,242,"PAPER",16,tint(accent,LINE,.38));c.txt(425,264,"PENS  /  BOOKS",10,tint(accent,LINE,.3))
    # Cash counter foreground output. Stage remains usable with alpha layer disabled.
    fg.poly([(634,411),(928,411),(993,451),(705,451)],tint(wood,"#D9BC8B",.43),LINE,2)
    fg.poly([(705,451),(993,451),(993,562),(705,562)],wood,LINE,2)
    fg.poly([(634,411),(705,451),(705,562),(634,518)],tint(wood,LINE,.16),LINE,2)
    for xx in (716,851):
        fg.box(xx,462,125,91,tint(wood,"#C99D72",.27),tint(wood,LINE,.48),2,3)
        fg.box(xx+5,467,115,81,tint(wood,"#D6AD81",.26),tint(wood,"#EEE1BE",.3),1.5,2)
        for k in range(5):
            yy=480+13*k
            fg.l([(xx+12,yy),(xx+40,yy-2),(xx+73,yy+1),(xx+113,yy-1)],tint(wood,LINE,.15),.8)
        fg.l([(xx+61,456),(xx+83,456)],"#D4B77A",3)
    # Countertop jar and note ledger at edge, distinct silhouettes.
    rounded(fg,912,367,50,61,"#ADC9A0",LINE,9)
    fg.box(911,363,52,8,"#D3AB59",LINE,1,3)
    for i in range(12):
        xx=920+(i*13)%35; yy=390+(i*7)%27
        fg.el(xx,yy,5,3,rng.choice(["#BA7D43","#CBA34E","#A36B44"]),LINE,1)
    fg.poly([(731,423),(774,418),(794,435),(752,440)],"#DFD6B7",LINE,1)
    return {"counter_top":[.84,.746],"entry":[.11,.76],"shelf":[.76,.63],"floor_pickup":[.42,.91]}

def classroom(c,fg,colors,rng):
    wall,floor,accent,wood=colors
    window(c,207,102,180,160,colors)
    rounded(c,397,104,411,200,wood,LINE,3)
    c.box(408,114,389,176,"#485D58",LINE,1)
    for _ in range(40):
        x=rng.randint(415,770);y=rng.randint(120,283)
        c.l([(x,y),(min(790,x+rng.randint(3,26)),y+rng.randint(-1,1))],"#526860",.8)
    # Original diagram on board, not text copied from references.
    chalk="#C7D2BB"
    for i in range(4):
        c.l([(430,139+22*i),(525+16*(i%2),139+22*i)],chalk,2)
    c.l([(586,254),(586,157),(760,254),(586,254)],chalk,2)
    c.l([(586,223),(617,223),(617,254)],chalk,2)
    c.box(400,289,406,8,tint(wood,"#E3D0AD",.35),LINE,1)
    for i in range(3):
        c.box(443+i*22,284,17,4,"#DDD6BE")
    notice(c,270,282,111,78,colors,rng)
    c.poly([(876,103),(975,70),(975,428),(876,393)],tint(wood,"#D0AA87",.2),LINE,2)
    c.poly([(886,117),(953,95),(953,255),(886,270)],"#90BEBB",LINE,2)
    c.el(948,302,4,7,"#D5B270",LINE,1)
    # Back benches and bags kept at edge; teacher and moving students have open center.
    for xx in (8,202):
        c.poly([(xx,328),(xx+152,328),(xx+173,343),(xx+20,343)],tint(wood,"#D8B88E",.4),LINE,2)
        c.poly([(xx+20,343),(xx+173,343),(xx+173,367),(xx+20,367)],wood,LINE,2)
        for dx in (27,152): c.l([(xx+dx,367),(xx+dx-5,406)],tint(wood,LINE,.5),6)
        rounded(c,xx+40,375,33,31,"#8B6654",LINE,4)
    fg.poly([(0,441),(236,441),(290,475),(0,475)],tint(wood,"#DBB888",.5),LINE,2)
    fg.poly([(0,475),(290,475),(290,513),(0,513)],wood,LINE,2)
    fg.l([(270,514),(264,562)],tint(wood,LINE,.4),9)
    for i in range(3):
        fg.poly([(52+i*29,453),(77+i*29,449),(92+i*29,461),(67+i*29,465)],["#8B9B8D","#BE966B","#9C6E6A"][i],LINE,1)
    return {"blackboard":[.62,.48],"door":[.93,.77],"desk":[.12,.81],"seat":[.26,.66],"floor_pickup":[.62,.91]}

def living_room(c,fg,colors,rng):
    wall,floor,accent,wood=colors
    window(c,226,104,207,182,colors)
    # Drapes, naturally folded in a distinct original pattern.
    for xx,flip in [(209,1),(428,-1)]:
        c.poly([(xx,91),(xx+38*flip,89),(xx+29*flip,175),(xx+44*flip,288),(xx,301)],tint(accent,"#C6B59B",.22),LINE,1.5)
        for k in range(1,5):
            c.l([(xx+k*7*flip,99),(xx+k*4*flip,177),(xx+k*8*flip,290)],tint(accent,LINE,.2),1.3)
    c.l([(202,92),(475,92)],wood,5)
    # Framed calendar, low bookshelf, wall clock. Everyday objects tucked to edges.
    rounded(c,518,111,92,122,"#E3D7BA",LINE,3)
    c.box(525,119,78,24,tint(accent,"#CDB694",.32))
    c.txt(541,124,"MON",12,"#F4E9C9")
    for i in range(5):
        for j in range(5):
            c.box(528+j*14,151+i*13,9,8,tint(wall,LINE,.12))
    c.el(772,123,37,37,tint(wood,"#E7CE9F",.17),LINE,2)
    c.el(772,123,33,33,"#E3DFCC",LINE,1)
    for a in range(12):
        theta=math.pi*a/6
        c.l([(772+26*math.sin(theta),123+26*math.cos(theta)),(772+30*math.sin(theta),123+30*math.cos(theta))],LINE,1.5)
    c.l([(772,123),(758,108)],LINE,3);c.l([(772,123),(787,135)],LINE,2)
    c.box(679,259,177,122,tint(wood,"#DCB58E",.18),LINE,2,3)
    for y in (305,351):
        books(c,692,y,12,rng,["#B4885D","#7F9A8A","#9F706D","#A3A1AF"],limit=151)
        c.box(685,y,161,6,wood,LINE,1)
    # Sofa in back-left, roomy central playing area for full-body staging.
    c.el(160,414,149,12,tint(floor,LINE,.19))
    c.box(12,295,283,97,tint(accent,"#B9A687",.18),LINE,2,15)
    c.box(18,367,289,38,tint(accent,"#E2C9A9",.15),LINE,2,11)
    for x in (31,157):
        rounded(c,x,310,111,52,tint(accent,"#E4D0AD",.14),LINE,9)
        for j in range(3):
            for k in range(2):
                xx=x+23+30*j; yy=323+20*k
                c.el(xx,yy,1.4,1.4,tint(accent,LINE,.18))
                c.l([(xx-3,yy-1),(xx,yy),(xx+3,yy+1)],tint(accent,LINE,.14),.65)
    for x in (9,279): rounded(c,x,352,35,58,tint(accent,LINE,.12),LINE,10)
    c.l([(31,410),(26,424)],wood,7);c.l([(280,410),(287,423)],wood,7)
    c.poly([(276,313),(312,319),(305,350),(268,341)],"#B78677",LINE,2)
    c.poly([(308,424),(595,424),(723,532),(238,532)],tint(floor,"#773F50",.19),None)
    for i in range(4):
        c.l([(300-i*15,434+i*22),(608+i*22,434+i*22)],tint(floor,"#EEE0C2",.40),1.7)
    # Foreground end table plus tea mug can occlude actors on purpose.
    fg.poly([(796,446),(939,446),(984,480),(759,480)],tint(wood,"#E3C29A",.48),LINE,2)
    fg.poly([(759,480),(984,480),(984,493),(759,493)],wood,LINE,2)
    for xx in (772,965): fg.l([(xx,494),(xx-4,562)],tint(wood,LINE,.34),9)
    rounded(fg,839,430,34,35,"#DDC7AD",LINE,5)
    fg.el(856,431,17,5,"#7A6250",LINE,1)
    fg.el(876,442,8,10,tint(wood,"#E3C29A",.48),LINE,1)
    return {"sofa":[.15,.70],"side_table":[.87,.83],"bookshelf":[.77,.67],"floor_pickup":[.54,.91]}

DRAW = {"stationery-shop":shop,"classroom":classroom,"living-room":living_room}

def make_layers(kind, seed=1, lighting="day", size=SIZE):
    if kind not in STYLES: raise ValueError(f"Unsupported world: {kind}")
    if lighting not in ("day","dusk"): raise ValueError("lighting must be day or dusk")
    if isinstance(seed,bool) or not isinstance(seed,int): raise ValueError("seed must be integer")
    if tuple(size)!=SIZE: raise ValueError("world plates use 1280 x 720 for stage consistency")
    colors=STYLES[kind]
    if lighting=="dusk": colors=tuple(tint(x,"#4C506D",.38) for x in colors)
    rng=random.Random(seed)
    # 2x antialiasing; fixed textured marks do not flicker in animation.
    im=Image.new("RGB",(2560,1440),colors[0]); fore=Image.new("RGBA",im.size)
    c=Canvas(im);fg=Canvas(fore);wall_floor(c,*colors)
    plaster_wash(im,seed,colors[0],colors[1])
    anchors=DRAW[kind](c,fg,colors,rng)
    # Low-contrast texture, seeded once; not independent frame noise.
    surface=Image.new("RGBA",im.size);d=ImageDraw.Draw(surface)
    for _ in range(28000):
        x=rng.randrange(im.width);y=rng.randrange(im.height)
        d.line((x,y,x+rng.randrange(1,5),y),fill=rng.choice([(71,52,49,21),(246,228,190,26),(79,91,80,13)]),width=1)
    im=Image.alpha_composite(im.convert("RGBA"),surface).convert("RGB")
    # Foreground should retain transparency; do not paint noise across empty alpha.
    if lighting=="dusk":
        im=Image.blend(im,Image.new("RGB",im.size,"#454561"),.16)
        alpha=fore.getchannel("A")
        fore=Image.blend(fore.convert("RGB"),Image.new("RGB",fore.size,"#454561"),.16).convert("RGBA")
        fore.putalpha(alpha)
    im=im.resize(size,Image.Resampling.LANCZOS);fore=fore.resize(size,Image.Resampling.LANCZOS)
    meta={"version":1,"kind":kind,"seed":seed,"lighting":lighting,
          "stage":{"width":W,"height":H,"normalized":True,"walkable_polygon":[[.32,.75],[.6,.75],[.71,.97],[.27,.97]]},
          "anchors":anchors,
          "cameras":{"wide":[.5,.52,1],"interaction":[.5,.68,1.6],"reaction":[.53,.43,2.2]},
          "layers":{"background":"background.png","foreground":"foreground.png"},
          "limits":["fixed 2D perspective, not virtual camera geometry","foreground occlusion requires a compatible compositor or editor","explicit actor/prop blocking remains necessary"]}
    return im,fore,meta

def create_world(dest:Path, kind:str, seed:int=1, lighting:str="day"):
    dest=Path(dest)
    # Refuse overwrite, including symlinks, before any writes.
    if dest.exists() or dest.is_symlink(): raise FileExistsError(f"World destination exists: {dest}")
    bg,fg,meta=make_layers(kind,seed,lighting)
    dest.mkdir(parents=True,exist_ok=False)
    bg.save(dest/"background.png",optimize=True)
    fg.save(dest/"foreground.png",optimize=True)
    (dest/"world.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8")
    # Composited preview for artist review (not the renderer's background).
    Image.alpha_composite(bg.convert("RGBA"),fg).convert("RGB").save(dest/"preview.png",optimize=True)
    return meta

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination",type=Path)
    parser.add_argument("--kind",required=True,choices=DRAW)
    parser.add_argument("--seed",type=int,default=1)
    parser.add_argument("--lighting",choices=("day","dusk"),default="day")
    args=parser.parse_args(argv)
    try: create_world(args.destination,args.kind,args.seed,args.lighting)
    except (ValueError,FileExistsError,OSError) as e: parser.exit(2,f"world: {e}\n")
    print(f"World created: {args.destination}")
if __name__=="__main__": main()
