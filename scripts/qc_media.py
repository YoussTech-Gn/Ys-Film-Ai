#!/usr/bin/env python3
"""Read-only local technical QC. JSON stdout; 0=checked pass, 1=failed, 2=unverified/error."""
import argparse, json, math, re, subprocess, sys
from pathlib import Path
from fractions import Fraction

def run(args):
    return subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', check=False)

def audit(path, profile):
    checks=[]; out={'file':str(path),'checks':checks,'visual_audio_review':'UNVERIFIED (manual playback required)'}
    def check(name, actual, expected, ok):
        checks.append(dict(check=name,actual=actual,expected=expected,status='PASS' if ok else 'FAIL'))
    def unknown(name, reason):
        checks.append(dict(check=name,status='UNVERIFIED',reason=reason))
    allowed={'width','height','video_codec','pix_fmt','color_space','color_primaries','color_transfer','sample_aspect_ratio','audio_codec','sample_rate','channels','target_lufs','lufs_tolerance','max_dbtp','max_bytes','fps','duration','duration_tolerance','color_range'}
    if set(profile)-allowed: raise ValueError('Unknown profile keys: '+str(set(profile)-allowed))
    if not path.is_file(): raise ValueError('Input is not a file')
    p=run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path.resolve())]);
    if p.returncode: raise RuntimeError(p.stderr)
    data=json.loads(p.stdout); streams=data.get('streams',[])
    videos=[s for s in streams if s.get('codec_type')=='video' and not s.get('disposition',{}).get('attached_pic')]; audios=[s for s in streams if s.get('codec_type')=='audio']
    v=videos[0] if videos else {}; a=audios[0] if audios else {}
    out['metadata']=data; out['bytes']=path.stat().st_size
    check('video stream count',len(videos),1,len(videos)==1)
    check('audio stream count',len(audios),1,len(audios)==1)
    pairs={k:v.get(k) for k in ('width','height','pix_fmt','color_space','color_primaries','color_transfer','sample_aspect_ratio','color_range')}
    pairs.update(video_codec=v.get('codec_name'),audio_codec=a.get('codec_name'),sample_rate=int(a['sample_rate']) if a.get('sample_rate') else None,channels=a.get('channels'))
    for k,x in pairs.items():
        if k in profile: check(k,x,profile[k],x==profile[k])
    if 'max_bytes' in profile: check('max_bytes',out['bytes'],profile['max_bytes'],out['bytes']<=profile['max_bytes'])
    if 'fps' in profile:
        try: check('average fps',v.get('avg_frame_rate'),profile['fps'],Fraction(v['avg_frame_rate'])==Fraction(str(profile['fps'])))
        except (ValueError,KeyError,ZeroDivisionError): unknown('average fps','Unavailable')
    if 'duration' in profile:
        try:
            d=float(v.get('duration') or data['format']['duration']); t=float(profile.get('duration_tolerance',0.05)); check('video duration',d,profile['duration'],abs(d-float(profile['duration']))<=t)
        except (ValueError,KeyError,TypeError): unknown('video duration','Unavailable')
    if v:
        rotation=v.get('tags',{}).get('rotate',0); rotation=next((s['rotation'] for s in v.get('side_data_list',[]) if 'rotation' in s),rotation)
        check('rotation',rotation,0,float(rotation)%360==0)
    d=run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(path.resolve()),'-map','0:v?','-map','0:a?','-f','null','-']); check('full A/V decode',d.stderr.strip()[:2000] or 'completed','no errors',d.returncode==0 and not d.stderr.strip())
    if a:
        m=run(['ffmpeg','-nostdin','-hide_banner','-i',str(path.resolve()),'-map','0:a:0','-vn','-af','ebur128=peak=true','-f','null','-'])
        summary=m.stderr.rsplit('Summary:',1)[-1] if 'Summary:' in m.stderr else ''
        i=re.search(r'\bI:\s*(-?\d+(?:\.\d+)?|-inf)\s*LUFS',summary); tp=re.search(r'Peak:\s*(-?\d+(?:\.\d+)?|-inf)\s*dBFS',summary)
        if m.returncode or not i or not tp: unknown('encoded loudness/true peak','Meter failed or summary unavailable')
        else:
            lu=float(i.group(1)); peak=float(tp.group(1)); out['audio_measurement']={'integrated_lufs':lu if math.isfinite(lu) else None,'true_peak_dbtp':peak if math.isfinite(peak) else None,'method':'FFmpeg ebur128 peak=true, decoded first audio stream'}
            if not math.isfinite(lu) or not math.isfinite(peak): unknown('audio measurement','Non-finite/silent signal')
            else:
                if 'target_lufs' in profile: check('LUFS',lu,profile['target_lufs'],abs(lu-profile['target_lufs'])<=profile.get('lufs_tolerance',1))
                if 'max_dbtp' in profile: check('true peak dBTP',peak,profile['max_dbtp'],peak<=profile['max_dbtp'])
    else: unknown('audio measurement','No audio stream')
    states={x['status'] for x in checks}; out['technical_status']='FAIL' if 'FAIL' in states else 'UNVERIFIED' if 'UNVERIFIED' in states else 'PASS'
    return out, {'PASS':0,'FAIL':1,'UNVERIFIED':2}[out['technical_status']]

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('media',type=Path); p.add_argument('--profile',type=Path,required=True); a=p.parse_args()
    try: out,code=audit(a.media,json.loads(a.profile.read_text(encoding='utf-8')))
    except Exception as e: out,code={'technical_status':'UNVERIFIED','error':str(e)},2
    print(json.dumps(out,indent=2,allow_nan=False)); return code
if __name__=='__main__': sys.exit(main())
