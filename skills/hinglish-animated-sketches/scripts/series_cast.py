"""Build a reusable, editable original cast bible from an art director's JSON brief."""
from __future__ import annotations
import argparse, copy, hashlib, json, re, sys
from pathlib import Path
from PIL import Image, ImageDraw
from renderer import identity_art as art
from renderer import puppets
from renderer.identity_plates import validate_specs
from renderer.paper import Canvas,W,H,font_at

COLORS=("skin","hair","shirt","pants","accent")
PALETTES=(("#ae7156","#35313d","#478277","#273d4b","#e9aa52"),("#bd825b","#383543","#b95942","#414550","#dabf6a"),
          ("#92624e","#292d36","#6775a0","#374657","#d28b67"),("#c58c63","#3e323e","#b87a40","#444359","#68a599"),
          ("#ad7859","#484050","#794a60","#3f4658","#dcb785"))
OPTIONS={"jaw":art.JAWS,"haircut":art.HAIR,"outfit":art.CLOTHES,"frame":art.FRAMES,"accessory":art.ACCESSORIES}
META=("name","description","personality","voice_id")
ID=re.compile(r"[a-zA-Z][a-zA-Z0-9_-]{0,63}\Z")

def check_id(v):
    if not isinstance(v,str) or not ID.fullmatch(v):raise ValueError("invalid ASCII series/character id")
    return v

def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))

def secure_write(doc,p):
    with Path(p).open("x",encoding="utf-8") as f:
        json.dump(doc,f,ensure_ascii=False,indent=2);f.write("\n")

def make_series(brief):
    if not isinstance(brief,dict):raise ValueError("brief must be an object")
    series=check_id(brief.get("series_id"));rows=brief.get("characters")
    if not isinstance(rows,list) or not 1<=len(rows)<=48:raise ValueError("brief requires 1..48 characters")
    records={}
    for row in rows:
        if not isinstance(row,dict):raise ValueError("each character must be an object")
        unknown=set(row)-set((*META,"id","age","height_cm",*OPTIONS,*COLORS,"relationships","face_plates","art_style"))
        if unknown:raise ValueError("unsupported character field: "+", ".join(sorted(unknown)))
        who=check_id(row.get("id"))
        if who in records:raise ValueError("duplicate character: "+who)
        for key in ("name","description"):
            if not isinstance(row.get(key),str) or not row[key].strip():raise ValueError(who+": "+key+" required")
        for key in META:
            if key in row and not isinstance(row[key],str):raise ValueError(who+": "+key+" must be text")
        rel=row.get("relationships",{})
        if not isinstance(rel,dict) or not all(isinstance(v,str) and v.strip() for v in rel.values()):raise ValueError(who+": invalid relationships")
        seed=hashlib.sha256((series+"|"+who).encode()).digest()
        age=row.get("age","adult")
        if age not in art.AGES:raise ValueError("unknown age")
        ident={"schema":1,"age":age,"height_cm":row.get("height_cm",{"child":123,"teen":157,"adult":168,"elder":163}[age])}
        for i,(key,opts) in enumerate(OPTIONS.items()):ident[key]=row.get(key,opts[seed[i]%len(opts)] if key!="accessory" else "none")
        art.validate_identity(ident)
        palette=PALETTES[seed[7]%len(PALETTES)]
        d={key:row.get(key,col) for key,col in zip(COLORS,palette)}
        for v in d.values():
            if not isinstance(v,str) or not re.fullmatch(r"#[\da-fA-F]{6}",v):raise ValueError("colors must be #RRGGBB")
        if "art_style" in row:
            if row["art_style"] not in ("ink","gouache"):raise ValueError("art_style must be ink or gouache")
            d["art_style"]=row["art_style"]
        if "face_plates" in row:
            validate_specs(row["face_plates"]);d["face_plates"]=copy.deepcopy(row["face_plates"])
        records[who]={**{k:row.get(k,"") for k in META},"relationships":dict(rel),"design":{**d,"identity":ident}}
    for who,v in records.items():
        if set(v["relationships"])-set(records) or who in v["relationships"]:raise ValueError(who+": relationship needs another registered character")
    return {"schema":"series-cast/1","series_id":series,"characters":records}

def series_cast(doc):
    if not isinstance(doc,dict) or doc.get("schema")!="series-cast/1":raise ValueError("not a series-cast/1 bible")
    check_id(doc["series_id"]); records=doc.get("characters")
    if not isinstance(records,dict) or not 1<=len(records)<=48:raise ValueError("invalid cast size")
    output={}
    for who,entry in records.items():
        check_id(who);d=entry["design"];art.validate_identity(d["identity"])
        for key in COLORS:
            if not isinstance(d.get(key),str) or not re.fullmatch(r"#[\da-fA-F]{6}",d[key]):raise ValueError("invalid "+key)
        if d.get("art_style","ink") not in ("ink","gouache"):raise ValueError("unknown art_style")
        if "face_plates" in d:validate_specs(d["face_plates"])
        output[who]=copy.deepcopy(d)
    return output

def attach(doc,project):
    """Return a copy of a project with this cast locked, never modify input."""
    cast=series_cast(doc)
    if not isinstance(project,dict) or not isinstance(project.get("shots"),list):raise ValueError("project needs a shots array")
    required=set()
    for shot in project["shots"]:
        for state in [shot,*shot.get("keys",[])]:required.update(state.get("actors",{}))
    missing=required-set(cast)
    if missing:raise ValueError("actors missing from series: "+", ".join(sorted(missing)))
    key=hashlib.sha256(json.dumps(cast,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    result=copy.deepcopy(project)
    result["cast"]=cast
    result["series_lock"]={"id":doc["series_id"],"cast_sha256":key}
    return result

def portrait_tile(d,view,mood,w=210,h=200,full=False,pose="rest",focus=.47):
    """Actual production puppet paint at supersampled stage coordinates."""
    s={"x":.5,"y":.9,"view":view,"pose":pose,"mood":mood,"look":"left" if mood=="suspicious" else "right","blink":False}
    r=puppets.rig(s,d,.6,3,0.); foot=r["P"]((0,0)); hx,hy=r["P"](r["head"]);st=r["base"]
    if full:
        high=351.; cy=foot[1]-high*.47;cx=foot[0]
    else:high=112.*st;cy=hy+high*(.5-focus);cx=hx
    wide=high*w/h
    im=Image.new("RGB",(w*2,h*2),"#e7d9b9");c=Canvas(im,(cx-wide/2,cy-high/2,cx+wide/2,cy+high/2))
    puppets.draw(c,d,s,r,.6,3,0.)
    return im.resize((w,h),Image.Resampling.LANCZOS)

def render_sheet(doc,out,asset_root=None):
    cast=series_cast(doc);tilew,tileh=182,167;cols=[("standing","front","neutral"),("front","front","neutral"),("3/4","three-quarter","suspicious"),("profile","profile","embarrassed"),("back","rear","neutral")]
    if len(cast)>12:raise ValueError("model sheet limit: 12 characters per page; use smaller subsets")
    sheet=Image.new("RGB",(tilew*len(cols),67+(tileh+24)*len(cast)),"#273741");draw=ImageDraw.Draw(sheet)
    draw.text((10,8),doc["series_id"]+"  /  original cast model sheet",font=font_at(19),fill="#fff0d4")
    for n,(lab,_,_) in enumerate(cols):draw.text((tilew*n+8,40),lab,font=font_at(13),fill="#cfe4ce")
    for i,(who,d) in enumerate(cast.items()):
        if asset_root:d["_asset_root"]=str(asset_root)
        yy=67+i*(tileh+24)
        for j,(_,view,mood) in enumerate(cols):sheet.paste(portrait_tile(d,view,mood,tilew-1,tileh,full=j==0),(j*tilew,yy))
        draw.text((9,yy+tileh+2),who+"   |   "+doc["characters"][who]["name"]+"   |   "+str(d["identity"]["height_cm"])+" cm",font=font_at(12),fill="white")
    with Path(out).open("xb") as f:sheet.save(f,"PNG")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);ss=p.add_subparsers(dest="cmd",required=True)
    for key in ("make","export","sheet"):
        q=ss.add_parser(key);q.add_argument("input");q.add_argument("--out",required=True)
    q=ss.add_parser("attach");q.add_argument("input");q.add_argument("project");q.add_argument("--out",required=True)
    a=p.parse_args(argv)
    try:
        doc=read(a.input)
        if a.cmd=="make":secure_write(make_series(doc),a.out)
        elif a.cmd=="export":secure_write(series_cast(doc),a.out)
        elif a.cmd=="attach":secure_write(attach(doc,read(a.project)),a.out)
        else:render_sheet(doc,a.out,Path(a.input).resolve().parent)
    except (ValueError,TypeError,KeyError,OSError) as e:print("cast-sheet:",e,file=sys.stderr);return 2
    print(a.out);return 0

if __name__=="__main__":raise SystemExit(main())
