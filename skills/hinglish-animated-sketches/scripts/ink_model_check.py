#!/usr/bin/env python3
"""Make a compact acting and turnaround proof from a real, self-contained cast bible."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw
from renderer import puppets
from renderer.paper import Canvas,font_at, W,H
from series_cast import read,series_cast,portrait_tile

def panel(design,state,w,h,full=False):
    state={'x':.5,'y':.88,'scale':1,'mood':'neutral','view':'three-quarter','look':'right','blink':False,'pose':'rest',**state}
    actor=puppets.rig(state,design,.53,5,.0);hx,hy=actor['P'](actor['head'])
    if full:
        high=340;cx=hx+9;cy=actor['world_y']-153
    else:
        high=106*actor['base'];cx=hx;cy=hy-4*actor['base']
    wide=high*w/h;im=Image.new('RGB',(w*2,h*2),'#e3d9c0')
    c=Canvas(im,(cx-wide/2,cy-high/2,cx+wide/2,cy+high/2));puppets.draw(c,design,state,actor,.53,5,.0)
    return im.resize((w,h),Image.Resampling.LANCZOS)

def board(bible):
    casts=series_cast(bible);items=list(casts.items());tw=165;th=137
    columns=[('front',{'view':'front'}),('left 3/4',{'face':'left'}),('profile',{'view':'profile'}),('rear',{'view':'rear'}),('side-eye',{'mood':'suspicious','look':'left'}),('realization',{'mood':'surprised'}),('mouth O',{'_viseme':'round'}),('alarm',{'mood':'panic','_viseme':'open'})]
    acting=[('weight','rest','neutral','relaxed'),('refuse','recoil','annoyed','stop'),('count','point','suspicious','point'),('offer','offer','forced-polite','open'),('inspect','think','confused','grip'),('protect','guard','smug','grip'),('reach','reach','surprised','pinch'),('relent','shrug','relief','open')]
    out=Image.new('RGB',(tw*len(columns),50+(2*th+64)*len(items)),'#30303b');draw=ImageDraw.Draw(out)
    draw.text((13,9),bible['series_id']+'  |  ACTING / TURNAROUND   •   real puppet exposures',font=font_at(20),fill='#ffefcc')
    for j,(actor,design) in enumerate(items):
        yy=50+j*(2*th+64);draw.text((10,yy),actor+' / '+bible['characters'][actor]['name'],font=font_at(15),fill='#fbce7c');yy+=20
        for i,(label,state) in enumerate(columns):
            x=i*tw;out.paste(panel(design,state,tw-1,th),(x,yy));draw.text((x+6,yy+th+2),label,fill='#fff0d3',font=font_at(12))
        yy+=th+21
        for i,(label,pose,mood,hand) in enumerate(acting):
            x=i*tw;out.paste(panel(design,{'pose':pose,'mood':mood,'near_hand':hand},tw-1,th,True),(x,yy));draw.text((x+6,yy+th+1),label,fill='#fff0d3',font=font_at(12))
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('bible');ap.add_argument('--out',required=True);a=ap.parse_args()
    bible=read(a.bible)
    if len(bible.get('characters',{}))>12:ap.error('12 actors maximum per sheet: split larger casts')
    # Honour relative PNG face-plate paths without serialising workstation-local paths.
    for entry in bible.get('characters',{}).values():entry['design']['_asset_root']=str(Path(a.bible).resolve().parent)
    im=board(bible)
    with Path(a.out).open('xb') as f:im.save(f,'PNG')

if __name__=='__main__':main()
