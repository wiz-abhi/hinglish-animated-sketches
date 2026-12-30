"""Build an original editable 23-second silent motion benchmark. No downloads."""
from pathlib import Path
import sys,json,math,hashlib,random
from PIL import Image,ImageDraw
SK=Path(__file__).resolve().parents[2];sys.path.insert(0,str(SK/'scripts'))
from renderer.paper import draw_plate,W,H
from renderer.performance import validate_score
from renderer.identity_art import CUT
from renderer.puppets import rig,hand
def pack(o,p):p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def build(dest):
 dest=Path(dest);dest.mkdir(exist_ok=False,parents=True);cast0=json.loads((SK/'examples/ink-workshop/cast.json').read_text());cast={k:cast0[k] for k in ('kid','adult')}
 # Original station platform backdrop and stool share a single stage registration.
 bg=draw_plate(1200,675,'room','#d6be91','#ad7e61','#537f7e');d=ImageDraw.Draw(bg);scale=1.2
 def pt(coords):return [round(scale*a) for a in coords]
 def poly(xy,c,ink='#4a4350',w=2):d.polygon([tuple(pt(x)) for x in xy],fill=c);d.line([tuple(pt(x)) for x in xy+[xy[0]]],fill=ink,width=round(w*scale),joint='curve')
 def line(xy,c,w=2):d.line([tuple(pt(x)) for x in xy],fill=c,width=round(w*scale),joint='curve')
 def rect(coords,c,ink,w=2):d.rectangle(pt(coords),fill=c,outline=ink,width=round(w*scale))
 # Angled glass partition, half-drawn metal shutter, ticket-window trim, tiled enamel plaques and age marks.
 rect([30,66,965,306],'#659697','#654f4d',6)
 rect([42,77,955,289],'#aac5b8','#719e98',2)
 for x in (73,255,433,619,805,918):
  poly([(x,80),(x+12,80),(x-24,283),(x-37,283)],'#c1d0b5','#c1d0b5',1)
 for x in (90,285,480,675,870):
  rect([x,72,x+9,302],'#a57654','#735e55',2);line([(x+2,75),(x+2,294)],'#e4c6a0',2)
 for x,y in [(345,101),(725,110)]:
  rect([x,y,x+76,y+41],'#e5d2a8','#6d7d7b',2)
  line([(x+12,y+10),(x+62,y+10)],'#8a514a',4);line([(x+13,y+23),(x+50,y+23)],'#8f9c8b',3)
 line([(15,309),(978,309)],'#866455',4);line([(15,314),(978,314)],'#c9a27b',2)
 # Visible seat front edge y=420.5 under seated pelvis; actor painted in front of stool legs.
 for xl in (470,551):
  poly([(xl-5,422),(xl+4,422),(xl+10,494),(xl+3,494)],'#664d43')
  line([(xl+1,429),(xl+6,488)],'#ae8051',1.6)
 for xl in (475,547):
  poly([(xl-5,416),(xl+4,416),(xl-1,479),(xl-6,479)],'#745d48')
 poly([(455,415),(550,412),(567,419),(564,428),(462,431),(451,424)],'#b78354')
 poly([(454,415),(547,411),(563,417),(464,421)],'#d1a16a')
 line([(464,424),(555,420)],'#8d644e',1.4)
 bg.save(dest/'station.png')
 def ac(name,x,face='right',**k):return dict(x=x,y=.880,scale=1.,face=face,view='three-quarter',pose='rest',**k)
 starts=[];shots=[]
 def shot(id,t,actors,cam,keys=None):
  starts.append(t);shots.append(dict(id=id,scene='station',camera=cam,actors=actors,items={'bag':{'x':.519,'y':.652}},keys=keys or [],performance='seat-relay'))
 def k(t,a):return {'at':t,'actors':a}
 mom=lambda x=.627,**v:ac('adult',x,'left',**v)
 shot('arrival',0,{'kid':dict(ac('kid',.085,gait='walk'),view='profile'),'adult':mom()},[.382,.64,1.23],[k(.82,{'kid':{'x':.216}}),k(.97,{'kid':{'x':.216,'look':'right','mood':'alarm'}})])
 shot('run-and-brake',3.0,{'kid':dict(ac('kid',.216,gait='run',mood='alarm'),view='profile'),'adult':mom()},[.427,.635,1.54],[k(.48,{'kid':{'x':.465}}),k(.61,{'kid':{'x':.465,'pose':'recoil'}}),k(1,{'kid':{'x':.465,'pose':'rest','look':'down'}})])
 shot('grasp',5.55,{'kid':ac('kid',.465),'adult':mom()},[.493,.674,2.02])
 shot('pass',9.45,{'kid':ac('kid',.465,gait='walk'),'adult':mom()},[.537,.64,1.98],[k(.55,{'kid':{'x':.506}}),k(.98,{'kid':{'x':.506}})])
 shot('seat',14.2,{'kid':ac('kid',.506),'adult':mom()},[.521,.663,1.88],[k(.06,{'kid':{'view':'front'}}),k(.14,{'kid':{'look':'left','mood':'suspicious','view':'front'}}),k(.22,{'kid':{'face':'left','view':'three-quarter','mood':'pleased'}}),k(.82,{'kid':{'mood':'surprised'}})])
 shot('rise',20.4,{'kid':ac('kid',.506,'left',mood='surprised'),'adult':mom()},[.52,.659,1.87])
 def keys(*rows):return [[t/23,*v] for t,*v in rows]
 def w(a,b,p,s):return {'during':[a/23,b/23],'piece':p,'socket':s}
 # Fixed floor at 495; satchel spans 52-stage-width art with lowest leather edge +68*40/52.
 # At t=0 its base y=418 exactly rests on stool; it does not rise during preparation.
 bx,by=519,418-68*40/52
 bagpos=keys((0,bx,by),(6.55,bx,by),(6.82,bx,by),(7.12,bx,by),(7.5,516,by-4),(7.98,512,336),(8.4,509,324),(8.84,507,328),(9.45,509,328),(10.,519,328),(10.7,542,325),(11.25,552,327),(11.7,555,337),(12.,556,341),(12.25,558,343),(12.6,561,344),(13.,571,349),(13.5,580,353),(14.2,580,352),(18.,580,352),(18.4,580,350),(19.,578,342),(19.6,581,345),(23,581,345))
 piece={'anchor':bagpos,'sockets':{'handle':[[0,0,0]],'opposite':[[0,7,1]]}}
 kid={'body':keys((0,0,0),(2.3,0,0),(2.7,2,1),(3,0,0),(3.19,17,5),(3.82,20,6),(4.11,16,7),(4.24,-12,12),(4.48,-8,8),(5.1,-4,4),(5.45,0,0),(5.7,-4,3),(6.15,13,10),(6.55,15,18),(6.83,15,19),(7.12,19,21),(7.5,18,14),(8.1,3,1),(8.47,-4,4),(8.9,0,4),(9.9,3,4),(11.7,12,6),(12.25,16,8),(12.75,0,3),(13.15,-3,2),(14.2,0,0),(15.,-2,3),(15.6,1,1),(16.2,-5,3),(16.63,11,12),(17.0,15,20),(17.23,10,23),(17.5,2,19),(17.78,-5,18.5),(18.8,-5,18.5),(19.2,-4,18.5),(20.4,1,18.5),(20.8,11,23),(21.03,16,21),(21.28,12,19),(21.68,3,3),(21.96,-4,0),(22.25,-2,0),(23,0,0)),
 'head':keys((0,0,0),(2.2,0,0),(2.7,5,1),(3.2,4,-1),(4.8,2,2),(5.1,-5,1),(5.5,0,0),(6.33,1,4),(7.02,2,6),(7.95,-4,2),(8.8,2,0),(12.4,1,0),(13.4,-2,0),(14.3,0,0),(14.65,-4,0),(15.34,-1,1),(16.8,1,1),(17.5,1,6),(18.1,-2,-1),(18.83,-2,-1),(19.22,4,-4),(20.4,2,-2),(21.25,2,5),(21.9,1,-3),(22.4,0,0)),
 'contacts':{'near':[w(6.55,12.55,'bag','handle')]},'near_form':keys((0,'relaxed'),(5.85,'open'),(6.63,'grip'),(12.52,'open'),(13.84,'relaxed'),(16.35,'open'),(18.05,'relaxed'),(20.5,'open'),(22.08,'relaxed'))}
 adult={'body':keys((0,0,0),(10.25,0,0),(11.,4,2),(11.7,13,7),(12.35,17,10),(12.75,12,9),(13.1,-3,6),(13.7,-3,3),(14.1,0,3),(18.3,0,3),(18.8,-4,2),(19.3,3,4),(20.15,0,4),(23,0,4)),'contacts':{'near':[w(12.,23,'bag','opposite')]},'near_form':keys((0,'relaxed'),(10.6,'open'),(12.20,'grip'))}
 # Free wrist before grasp may swing with gait; an explicit approach/release is ramped from that native pose.
 # The performance resolver blends constraints during authored windows only; no wrist glued to the stationary bag during the run.
 def pw(rows):return keys(*rows)
 kid['near']=pw([(5.56,490,390),(5.9,495,390),(6.12,502,378),(6.39,513,368),(6.55,bx,by),(12.55,0,0),(12.78,544,347),(13.1,535,359),(13.55,532,378),(14.11,534,383),(14.9,533,383),(15.45,484,385),(16.,479,379),(16.7,478,389),(17.2,480,403),(17.65,475,389),(18.9,475,389),(19.3,485,380),(20.55,482,389),(21.25,477,388),(21.9,478,375),(23,481,383)])
 kid['near_active']=[[5.55/23,1.]]
 adult['near']=pw([(0,601,387),(10.05,602,386),(10.7,593,373),(11.24,584,357),(11.68,575,345),(12.,563,342),(23,588,346)])
 kid['pivot']={'during':[14.47/23,15.46/23],'from':'right'}
 kid['seat_legs']=keys((0,0),(15.9,0),(16.6,.3),(17.28,1),(20.55,1),(21.3,.55),(22.05,0),(23,0))
 for key in kid['near']:
  u=key[0]*23
  if u>14.47:
   q=max(0,min(1,(u-14.47)/.99));key[1]+=46*(160/166)*(q*q*(3-2*q))
 # Opposed arm drive is phase-aligned with steps; the native elbows still
 # articulate those real positions. A sprint differs from fast translation.
 from sketch_render import actor_state
 from renderer.paper import smooth
 rshot=shots[1]
 akeys=[];fkeys=[]
 for i in range(33):
  sec=3.0+i*(1.48/32);q=actor_state(rshot,'kid',(sec-3)/2.55)
  rel=(sec-3)/(.48*2.55)
  f=smooth(max(0,min(1,rel)));stride=f*6;en=smooth(min(stride,6-stride,1))
  pulse=math.sin(math.pi*(stride-.38))*en
  x=q['x']*1000; y=.880*562.5
  akeys.append([sec/23,x+26+39*pulse,y-126-18*pulse-10*en])
  fkeys.append([sec/23,x-15-34*pulse,y-119+19*pulse-9*en])
 kid['near_active']=[[3/23,4.48/23],[5.55/23,1.]]
 kid['far_active']=[[3/23,4.48/23],[16.4/23,18.3/23],[20.5/23,21.7/23]]
 kid['near']=akeys+kid['near']
 # A planted hand on the bench both breaks the fall and makes sitting distinct
 # from a free-standing squat. The same hand pushes down before the rise.
 kid['far']=fkeys+keys((16.4,567,377),(16.77,565,397),(17.1,565,415),(17.26,564,417),(17.86,564,417),(18.04,561,406),(18.3,557,390),(20.5,559,398),(20.72,564,417),(21.15,564,417),(21.40,561,392),(21.7,553,366))
 kid['far_form']=keys((0,'relaxed'),(16.4,'open'),(18.25,'relaxed'),(20.5,'open'),(21.66,'relaxed'))
 # Shoulder load and opposite hand cue distinguish idle mother from receiver.
 adult['far_form']=keys((0,'relaxed'),(13.00,'open'),(19.,'point'))
 score={'start':0.,'end':23.,'pieces':{'bag':piece},'actors':{'kid':kid,'adult':adult}}
 from renderer.performance import socket
 for c in (kid,adult):
  for side,groups in c['contacts'].items():
   ks={key[0]:key[1:] for key in c[side]}
   for g in groups:
    for u in g['during']:ks[u]=list(socket(score,'bag',g['socket'],u))
   c[side]=[[t,*v] for t,v in sorted(ks.items())]
 validate_score(score)
 p={'schema_version':1,'id':'last-seat','title':'Last seat, lost wallet','width':640,'height':360,'fps':24,'script':'action.txt','cues':'cues.json','duration':23.,'audio_mode':'silent','cast':cast,'sets':{'station':{'kind':'room','background':'station.png'}},'props':{'bag':{'kind':'bag','color':'#b5443e','size':40}},'performances':{'seat-relay':score},'shots':shots}
 spec=b'A waiting commuter notices a forgotten satchel. He runs and braces, peels it off the stool, carries it to its owner, transfers it hand-to-hand, then turns to take his newly freed seat. The woman points; he pushes up again.\n'
 (dest/'action.txt').write_bytes(spec);pack(p,dest/'project.json');pack({'schema_version':1,'script_sha256':hashlib.sha256(spec).hexdigest(),'timing_source':'silent-authored','speech':[],'shots':[{'id':s['id'],'start':a,'end':b} for a,b,s in zip(starts,starts[1:]+[23],shots)]},dest/'cues.json')
if __name__=='__main__':build(Path(sys.argv[1]).resolve())
