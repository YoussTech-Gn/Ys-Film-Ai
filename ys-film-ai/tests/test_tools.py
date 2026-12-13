import importlib.util
import json, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def call(script,*args):
    return subprocess.run([sys.executable,str(ROOT/'scripts'/script),*map(str,args)],capture_output=True,text=True)

class KitTests(unittest.TestCase):
    def test_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); (p/'README.md').write_text('ok'); m=p/'manifest.json'
            for path,code in [('README.md',0),('missing.txt',1),('../outside',1)]:
                m.write_text(json.dumps({'files':[{'path':path}]})); self.assertEqual(call('check_kit.py',m).returncode,code)

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
class MediaTests(unittest.TestCase):
    def test_media(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t); v=p/'sample.mp4'; other=p/'other.mp4'; profile=p/'profile.json'
            for dest,color in [(v,'red'),(other,'blue')]:
                subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color={color}:s=64x64:r=24:d=2','-f','lavfi','-i','sine=frequency=440:sample_rate=48000:duration=2','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac','-shortest',str(dest)],check=True,capture_output=True)
            profile.write_text(json.dumps({'width':64,'height':64,'fps':'24','duration':2,'sample_rate':48000,'channels':1,'max_dbtp':0}))
            r=call('qc_media.py',v,'--profile',profile); self.assertEqual(r.returncode,0,r.stdout+r.stderr); self.assertIn('integrated_lufs',json.loads(r.stdout)['audio_measurement'])
            profile.write_text(json.dumps({'width':999})); self.assertEqual(call('qc_media.py',v,'--profile',profile).returncode,1)
            for dest,code in [(v,0),(other,1)]: self.assertEqual(call('compare_frames.py',v,dest,'--start-frame',0,'--end-frame',12).returncode,code)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow unavailable")
    def test_contact_sheet_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            video = path / "sample.mp4"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=64x64:r=24:d=2",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)],
                check=True, capture_output=True,
            )
            sheet = path / "sheet.png"
            result = call("contact_sheet.py", video, sheet, "--end", 1.5, "--count", 3)
            self.assertEqual(result.returncode, 0, result.stderr)
            before = sheet.read_bytes()
            self.assertNotEqual(call("contact_sheet.py", video, sheet, "--end", 1.5).returncode, 0)
            self.assertEqual(sheet.read_bytes(), before)
if __name__=='__main__': unittest.main()
