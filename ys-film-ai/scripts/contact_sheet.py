#!/usr/bin/env python3
"""Create a numbered sample sheet without overwriting an existing PNG. Requires FFmpeg and Pillow."""
import argparse, io, math, subprocess, sys
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('media',type=Path); p.add_argument('output',type=Path); p.add_argument('--start',type=float,default=0); p.add_argument('--end',type=float,required=True); p.add_argument('--count',type=int,default=8); a=p.parse_args()
    if not a.media.is_file() or a.output.exists() or a.output.suffix.lower()!='.png' or not 1<=a.count<=48 or not 0<=a.start<a.end or not math.isfinite(a.end): p.error('Invalid input, output or range')
    from PIL import Image,ImageDraw
    w,h=320,200; cols=min(4,a.count); sheet=Image.new('RGB',(cols*w,math.ceil(a.count/cols)*h),'#171717'); draw=ImageDraw.Draw(sheet)
    for i in range(a.count):
        t=a.start+(a.end-a.start)*i/a.count
        r=subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file,pipe','-ss',str(t),'-i',str(a.media.resolve()),'-map','0:V:0','-frames:v','1','-vf','scale=312:170:force_original_aspect_ratio=decrease','-f','image2pipe','-c:v','png','-threads','1','-'],capture_output=True,check=True)
        if not r.stdout: raise RuntimeError('No frame decoded at requested time '+str(t))
        im=Image.open(io.BytesIO(r.stdout)).convert('RGB'); x=(i%cols)*w; y=(i//cols)*h; sheet.paste(im,(x+(w-im.width)//2,y+(176-im.height)//2)); draw.text((x+5,y+179),f'Sample {i+1} | seek {t:.3f}s',fill='white')
    with a.output.open('xb') as f: sheet.save(f,format='PNG')
    print('Created sampled sheet; labels are requested seek times, not measured frame PTS.')
if __name__=='__main__':
    try: main()
    except Exception as e: print(str(e),file=sys.stderr); sys.exit(2)
