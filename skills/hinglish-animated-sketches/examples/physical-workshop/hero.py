"""Original worked example. Returned JSON has no dependency on this generator at playback."""
from math import cos,sin,pi
def hero(start,end,art='art',name='tiffin',scene='corridor'):
    """Five-camera-optional, one-clock final physical beat. Stage 1000×562.5."""
    box='lunchbox'; rotis='loose-puri'; ladle='serving-spoon'
    x,y=498.,365.
    bpos=[[0,x-10,y+24],[.005,x-11,y+23],[.014,x-8,y+17],[.023,x-2,y+3],[.028,x,y],[.19,x,y],[.235,x,y+1.5],[.27,x,y],[.43,x,y],[.51,x,y+1],[.57,x,y],[.74,x,y],[.77,x,y+2],[.8,x,y],[.83,x,y],[.867,502,360],[.91,501,347],[.95,498,343],[1,498,345]]
    # Independent anticipation path from mother's wrist, then a seated disk at the tray left.
    puri=[[0,437,349],[.05,433,344],[.105,445,337],[.16,467,334],[.2,477,345],[.212,478,347],[.23,478,361],[.235,478,364],[1,478,364]]
    spoon=[[0,573,355],[.265,573,355],[.31,577,350],[.365,558,342],[.415,538,345],[.46,521,355],[.50,519,363],[.525,524,360],[.55,531,353],[.583,548,348],[.62,562,353],[.655,574,356],[1,574,356]]
    def add(track,dx,dy):return [[t,a+dx,b+dy] for t,a,b in track]
    variants={**{f'o{i}':f'{art}/tiffin-open-{i}.png' for i in range(6)},**{f'c{i}':f'{art}/tiffin-close-{i:02}.png' for i in range(13)},**{f'l{i}':f'{art}/tiffin-latch-{i}.png' for i in range(5)}}
    variant=[[0,'o0'],[.235,'o1']]+[[.48+.01*i,f'o{i+1}'] for i in range(1,5)]+[[.648+i*.0075,f'c{i}'] for i in range(13)]+[[.77+.006*i,f'l{i}'] for i in range(5)]
    # Display width 114 / 180 logical sprite coordinates. World (0,0) is artwork (90,97).
    k=114/180
    lid=[[0,43*k,(29-97)*k],[.648,43*k,(29-97)*k]]
    for i in range(1,13):
        a=i/12
        lid.append([.648+i*.0075,(43+13*sin(pi*a))*k,(-17-(51 if a<.5 else 25)*cos(pi*a))*k])
    lid.append([1,43*k,8*k])
    boxs={'base':[[0,-20,18]],'rim':lid,'clasp':[[0,10,9],[.77,10,9],[.795,10,14],[1,10,14]],'hug':[[0,25,13]]}
    pieces={box:{'anchor':bpos,'variant':variant,'sockets':boxs},rotis:{'anchor':puri,'visible':[[0,1],[.235,0]],'sockets':{'edge':[[0,-16,0]]}},ladle:{'anchor':spoon,'sockets':{'handle':[[0,40,-7]]},'variant':[[0,'4'],[.49,'3'],[.5,'2'],[.51,'1'],[.52,'0']]}}
    def con(a,b,p,s):return {'during':[a,b],'piece':p,'socket':s}
    def p(x):return list(x)
    # Exact stage endpoints shared by the independent free-hand tracks and contact sockets.
    actors={
    'adult':{'body':[[0,0,0],[.055,-4,2],[.135,7,3],[.235,18,9],[.25,19,10],[.31,7,5],[.38,0,0],[.80,0,0],[.87,-3,1],[1,-2,0]],
      'head':[[0,0,0],[.135,2,-3],[.235,3,1],[.31,-2,-2],[.42,0,0]],'near':[[0,428,349],[.212,469,347],[.235,467,346],[.255,464,346],[.28,457,350],[.31,452,351],[.36,436,361],[.41,426,370],[1,426,370]],'contacts':{'near':[con(0,.212,rotis,'edge')]},'near_form':[[0,'pinch'],[.205,'open'],[.38,'relaxed']],'mood':[[0,'confident'],[.79,'surprised'],[.9,'pleased']]},
    'aunt':{'body':[[0,0,0],[.27,0,0],[.305,-5,1],[.37,4,3],[.49,17,9],[.52,19,10],[.57,10,6],[.64,0,0],[.81,0,0],[.89,-3,0],[1,0,0]],'head':[[0,1,0],[.27,1,0],[.31,-3,-2],[.46,3,3],[.54,2,1],[.65,0,0]],'contacts':{'near':[con(0,1,ladle,'handle')]},'near_form':[[0,'grip']],'mood':[[0,'neutral'],[.47,'confident'],[.8,'confused'],[.9,'pleased']]},
    'kid':{'body':[[0,1,3],[.18,1,3],[.235,1,6],[.29,0,3],[.47,0,3],[.52,1,5],[.565,0,3],[.62,-3,2],[.69,6,7],[.742,12,13],[.77,11,14],[.80,7,9],[.85,-3,6],[.90,-8,2],[.955,-2,1],[1,-4,2]],
    'head':[[0,0,0],[.12,-4,1],[.24,-3,3],[.35,3,0],[.5,4,2],[.61,2,0],[.72,-2,4],[.77,1,4],[.83,0,1],[.9,4,3],[.95,1,3],[1,2,2]],
    'near':[[0,534,385],[.555,534,385],[.6,545,366],[.625,541,342],[.648,x+43*k,y-68*k],[.738,x+43*k,y+8*k],[.753,516,373],[.77,x-2,y+2+9],[.795,x-2,365.148148148+14],[.812,504,383],[.833,517,382],[.85,524,374],[1,523,358]],
    'contacts':{'far':[con(0,1,box,'base')],'near':[con(.648,.738,box,'rim'),con(.77,.795,box,'clasp'),con(.85,1,box,'hug')]},'near_form':[[0,'open'],[.625,'pinch'],[.748,'point'],[.812,'open'],[.85,'grip']],'far_form':[[0,'open']],'mood':[[0,'suspicious'],[.29,'pleased'],[.40,'suspicious'],[.57,'pleased'],[.75,'confident'],[.84,'smug'],[.95,'pleased']],'look':[[0,'left'],[.32,'right'],[.63,'down'],[.92,'left']]}}
    # Entrance: the reveal is his own latched divided tin; let the boy actually
    # open the empty lid before the first food arrives. Distinct material exposing
    # the still empty interior prevents food appearing during this reverse swing.
    variants.update({f'e{i}':f'{art}/tiffin-empty-{i:02}.png' for i in range(13)})
    reveal=[(0.,12),(.028,12)]+[(.032+i*.006,11-i) for i in range(12)]
    pieces[box]['variant']=[[t,f'e{i}'] for t,i in reveal]+variant[1:]
    lidopen=[]
    for t,i in reveal:
        a=i/12;lidopen.append([t,(43+13*sin(pi*a))*k,(-17-(51 if a<.5 else 25)*cos(pi*a))*k])
    boxs['rim']=lidopen+lid[1:]
    actors['kid']['near']=[[0,x+43*k,y+8*k],[.098,x+43*k,y-68*k],[.13,537,341],[.175,540,365],[.21,534,385]]+actors['kid']['near'][1:]
    actors['kid']['contacts']['near'].insert(0,con(0,.098,box,'rim'))
    actors['kid']['head']=[[0,-3,1],[.005,-4,1],[.012,0,5],[.02,1,4],[.028,2,0]]+actors['kid']['head'][1:]
    actors['kid']['near_form']=[[0,'pinch'],[.11,'open']]+actors['kid']['near_form'][1:]
    actors['kid']['front_arms']={'near':[[0,.14],[.595,1.]]}
    actors['aunt']['front_arms']={'near':[[0,1]]}
    actors['adult']['front_arms']={'near':[[0,.30]]}
    # Suspended half-offer at the end; the two women do not flinch on the
    # same frame. Mother fingers the absent bowl, aunt draws spoon back late.
    actors['adult']['near'][-1:]=[[.72,426,370],[.78,425,370],[.812,447,354],[.845,451,351],[.88,445,354],[.92,437,355],[1,437,355]]
    actors['adult']['near_form'] += [[.808,'pinch'],[.87,'open']]
    actors['adult']['look']=[[0,'right'],[.7,'down'],[.82,'right']]
    actors['aunt']['body'][-2:]=[[.865,0,0],[.895,-8,4],[.936,-4,2],[1,-3,1]]
    spoon[-1:]=[[.84,574,356],[.875,574,356],[.904,582,343],[.947,578,347],[1,577,347]]
    actors['kid']['far_form']=[[0,'open'],[.845,'grip']]
    actors['kid']['front_arms']['far']=[[.85,1]]  # fingers close around bottom edge

    # Never change actor scale across cuts: only camera crop/focal center.
    places={'adult':dict(x=.392,y=.876,scale=1.,face='right',pose='rest',far_hand='open'),
            'kid':dict(x=.497,y=.880,scale=1.,face='right',pose='rest'),
            'aunt':dict(x=.611,y=.876,scale=1.,face='left',pose='rest')}
    props={box:{'image':variants['o0'],'variants':variants,'size':114,'grip':[.5,97/149]},rotis:{'image':f'{art}/puri.png','size':30,'grip':[.5,.5]},ladle:{'image':f'{art}/spoon-4.png','variants':{str(i):f'{art}/spoon-{i}.png' for i in range(5)},'size':57.4,'grip':[19/108,23/40]}}
    score={'start':start,'end':end,'actors':actors,'pieces':pieces}
    # Avoid roundoff and spline drift between authored free wrist and material constraints.
    from renderer.performance import socket
    for a in actors.values():
        for side,groups in a.get('contacts',{}).items():
            if side not in a:continue
            keys={e[0]:e[1:] for e in a[side]}
            for g in groups:
                for when in g['during']:
                    if 0<when<1:keys[when]=list(socket(score,g['piece'],g['socket'],when))
            a[side]=[[t,*v] for t,v in sorted(keys.items())]
    shot={'start':start,'end':end,'scene':scene,'actors':places,'items':{id:{'x':.5,'y':.65} for id in pieces},'performance':name,'camera':[.505,.67,2.1],'speaker':None}
    return score,props,shot
