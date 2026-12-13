"""Regression cases using synthetic media, without provider accounts or client files."""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_tools import call


def render(output, *args):
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *args, str(output)],
                   check=True, capture_output=True, text=True)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg/ffprobe unavailable")
class DeliveryRegressions(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.files = Path(temporary.name)

    def qc(self, path, profile, expected):
        profile_path = self.files / "profile.json"
        profile_path.write_text(json.dumps(profile), encoding="utf-8")
        result = call("qc_media.py", path, "--profile", profile_path)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_picture_duration_does_not_include_audio_tail(self):
        media = self.files / "duration.mkv"
        render(media, "-f", "lavfi", "-i", "color=red:s=64x64:r=24:d=1",
               "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac")
        result = self.qc(media, {"duration": 2}, 1)
        duration = next(check for check in result["checks"] if check["check"] == "video duration")
        self.assertAlmostEqual(duration["actual"], 1.0, delta=0.01)
        self.assertEqual(duration["basis"], "decoded frame presentation span")
        self.qc(media, {"duration": 1}, 0)

    def test_silent_delivery_is_explicit_and_legacy_default_is_retained(self):
        media = self.files / "silent.mp4"
        render(media, "-f", "lavfi", "-i", "color=red:s=64x64:r=24:d=2",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an")
        result = self.qc(media, {"duration": 2, "audio_stream_count": 0, "fps": "24", "frame_rate_mode": "cfr"}, 0)
        sound = next(check for check in result["checks"] if check["check"] == "audio measurement")
        self.assertEqual(sound["status"], "N/A")
        self.qc(media, {"duration": 2}, 1)
        self.qc(media, {"audio_stream_count": 0, "target_lufs": -14}, 2)

    def test_cadence_checks_real_timestamps_when_average_is_24(self):
        media = self.files / "variable.mp4"
        render(media, "-f", "lavfi", "-i", "testsrc2=s=64x64:r=48:d=2",
               "-vf", "select='eq(mod(n,4),0)+eq(mod(n,4),1)*lt(n,93)+eq(n,95)'",
               "-fps_mode", "vfr", "-c:v", "libx264", "-bf", "0", "-pix_fmt", "yuv420p", "-an")
        profile = {"audio_stream_count": 0, "duration": 2, "fps": "24"}
        self.qc(media, profile, 0)
        result = self.qc(media, {**profile, "frame_rate_mode": "cfr"}, 1)
        cadence = next(check for check in result["checks"] if check["check"] == "constant frame cadence")
        self.assertEqual(cadence["first_deviant_frame"], 1)

    def test_fractional_cfr_with_rounded_container_timestamps(self):
        media = self.files / "fractional.mkv"
        render(media, "-f", "lavfi", "-i", "color=red:s=64x64:r=30000/1001:d=2",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-an")
        self.qc(media, {"audio_stream_count": 0, "fps": "30000/1001", "frame_rate_mode": "cfr"}, 0)

    def test_expected_audio_streams_are_measured_individually(self):
        media = self.files / "tracks.mkv"
        render(media, "-f", "lavfi", "-i", "color=red:s=64x64:r=24:d=2",
               "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
               "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000:duration=2",
               "-map", "0:v", "-map", "1:a", "-map", "2:a",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac")
        result = self.qc(media, {"audio_stream_count": 2, "channels": 1, "max_dbtp": 0}, 0)
        self.assertEqual([row["stream_index"] for row in result["audio_measurements"]], [1, 2])
        self.qc(media, {"audio_stream_count": 1}, 1)

    def test_native_comparison_detects_one_step_in_ten_bit(self):
        first, second = self.files / "512.mkv", self.files / "513.mkv"
        for path, value in [(first, 512), (second, 513)]:
            render(path, "-f", "lavfi", "-i",
                   f"nullsrc=s=16x16:r=1:d=1,format=gbrp10le,geq=r={value}:g=512:b=512",
                   "-c:v", "ffv1", "-pix_fmt", "gbrp10le")
        args = ("--start-frame", 0, "--end-frame", 1)
        result = call("compare_frames.py", first, second, *args)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["comparison_pixel_format"], "gbrp10le")
        self.assertEqual(payload["different_frames"], [0])
        converted = call("compare_frames.py", first, second, *args, "--pixel-format", "rgb24")
        self.assertEqual(converted.returncode, 0, converted.stdout + converted.stderr)
        self.assertEqual(json.loads(converted.stdout)["comparison_mode"], "converted")
