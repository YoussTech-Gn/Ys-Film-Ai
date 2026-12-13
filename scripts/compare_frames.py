#!/usr/bin/env python3
"""Compare decoded RGB frame SHA-256 hashes in [start,end); not audio, PTS or container equality."""
import argparse, json, subprocess, sys
from pathlib import Path

def hashes(path,start,end):
    r=subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path.resolve()),'-map','0:v:0','-vf',f'trim=start_frame={start}:end_frame={end},format=rgb24','-an','-fps_mode','passthrough','-c:v','rawvideo','-threads','1','-f','framehash','-hash','sha256','-'],capture_output=True,text=True,check=True)
    rows=[line.split(',')[-1].strip() for line in r.stdout.splitlines() if line.strip() and not line.startswith('#')]; dims=[line for line in r.stdout.splitlines() if line.startswith('#dimensions')]; return rows,dims

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('baseline',type=Path); p.add_argument('candidate',type=Path); p.add_argument('--start-frame',type=int,required=True); p.add_argument('--end-frame',type=int,required=True); a=p.parse_args()
    if not 0<=a.start_frame<a.end_frame: p.error('Invalid range')
    try:
        x,dx=hashes(a.baseline,a.start_frame,a.end_frame); y,dy=hashes(a.candidate,a.start_frame,a.end_frame); n=a.end_frame-a.start_frame
        complete=len(x)==len(y)==n; diffs=[a.start_frame+i for i,(b,c) in enumerate(zip(x,y)) if b!=c]; equal=complete and dx==dy and not diffs
        print(json.dumps({'status':'PASS' if equal else 'FAIL','expected_frames':n,'baseline_frames':len(x),'candidate_frames':len(y),'dimensions_equal':dx==dy,'different_frames':diffs[:100],'different_frame_count':len(diffs),'scope':'decoded RGB only; verify alignment, timing and audio separately'},indent=2)); return 0 if equal else 1
    except Exception as e: print(json.dumps({'status':'UNVERIFIED','error':str(e)})); return 2
if __name__=='__main__': sys.exit(main())
