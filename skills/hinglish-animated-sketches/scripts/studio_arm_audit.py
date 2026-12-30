"""Optional authored-arm diagnostic (not a human quality grade).

Report large projected wrist-to-forearm turns on the actual master frame
clock. Authored 2.5D projection, occlusion and extreme cartoon shapes can
make intentional poses look large: inspect consecutive rendered frames.
Does not adjust the project, reject poses, or claim collision/anatomic proof.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import sys

def projected_turn(frame, joint, wrist):
    dx,dy=wrist[0]-joint[0],wrist[1]-joint[1]
    if math.hypot(dx,dy)<1e-8:
        return None
    tangent=math.degrees(math.atan2(dy,dx))
    # Lowest unsigned circular difference, including explicit unwrapped roll.
    return abs((frame['angle_deg']-tangent+180.)%360.-180.)

def report(project,shots,duration,threshold=100.):
    if not 0<=threshold<=180 or not math.isfinite(threshold):
        raise ValueError('threshold must be a finite angle between 0 and 180 degrees')
    from sketch_render import actor_state,index_color
    from renderer import performance,puppets
    from renderer.identity_art import CUT
    fps=project['fps']
    rows={}
    for shot in shots:
        data=performance.selection(project,shot)
        if not data:continue
        start,end=shot['start'],shot['end']
        for frame_no in range(math.ceil(start*fps-1e-8),math.ceil(end*fps-1e-8)):
            t=frame_no/fps
            u=max(0.,min(1.,(t-start)/(end-start)))
            phase=performance.phase(data,t)
            for i,actor in enumerate(shot.get('actors',{})):
                perf=data['actors'].get(actor,{})
                if not perf.get('arms'):continue
                s=actor_state(shot,actor,u,(i+1)/(1+len(shot['actors'])))
                if not s.get('visible',True):continue
                design=project['cast'][actor]
                r=puppets.rig(s,design,t,index_color(actor)%997,0.)
                performance.drive(data,actor,s,r,t)
                for side,frame in r.get('_arm_frames',{}).items():
                    shoulder=r['upper']((r['bw']*(21 if side=='near' else -20)*CUT[design['identity']['frame']][0],-170))
                    wrist=r['upper'](r[side])
                    joint=puppets.arm_geometry(r,s,side,shoulder,wrist,design)
                    delta=projected_turn(frame,joint,wrist)
                    held=any(g['during'][0]<=phase<=g['during'][1] for g in perf.get('contacts',{}).get(side,[]))
                    key=(actor,side,'contact' if held else 'free')
                    rows.setdefault(key,[]).append((frame_no,delta,shot['id']))
    results=[]
    for (actor,side,state),samples in sorted(rows.items()):
        flagged=[x for x in samples if x[1] is not None and x[1]>threshold]
        spans=[]
        for row in flagged:
            if not spans or row[0]!=spans[-1][-1][0]+1 or row[2]!=spans[-1][-1][2]:
                spans.append([])
            spans[-1].append(row)
        windows=[]
        for group in spans:
            peak=max(group,key=lambda x:x[1])
            windows.append({'shot':peak[2],'start_frame':group[0][0],'end_frame_inclusive':group[-1][0],
              'frames':len(group),'peak_frame':peak[0],'peak_degrees':round(peak[1],2),
              'start_s':round(group[0][0]/fps,6),'end_s_inclusive':round(group[-1][0]/fps,6)})
        results.append({'actor':actor,'side':side,'state':state,'sampled_frames':len(samples),
          'undefined_tangent_frames':sum(x[1] is None for x in samples),
          'flagged_frames':len(flagged),'worst_degrees':round(max((x[1] for x in samples if x[1] is not None),default=0.),2),
          'windows':windows})
    return {'threshold_degrees':threshold,'fps':fps,'duration_s':duration,
        'total_authored_hand_frames':sum(x['sampled_frames'] for x in results),
        'total_flags':sum(x['flagged_frames'] for x in results),'channels':results,
        'scope':'Projected 2.5D angle on authored arms, not wrist physiology, pixels, object collision, naturalness or approval. Review normal-rate and adjacent real frames before revising.'}

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project',help='path to directed project directory')
    ap.add_argument('--threshold',default=100.,type=float)
    ap.add_argument('--out',type=Path,help='optional new JSON report (never overwrite)')
    args=ap.parse_args(argv)
    try:
        from sketch import load_project
        _,p,_,info,shots,_,_=load_project(args.project,strict=True)
        data=report(p,shots,info['duration'],args.threshold)
        result=json.dumps(data,indent=2,ensure_ascii=False)
        if args.out:
            with args.out.open('x',encoding='utf8') as fp:fp.write(result+'\n')
        else:
            print(result)
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(f'arm audit: {exc}',file=sys.stderr)
        return 2
    return 0
if __name__=='__main__':
    raise SystemExit(main())
