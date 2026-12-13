#!/usr/bin/env python3
"""Compare decoded frame hashes in a half-open range, with timing and audio checked separately."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


LOCAL_INPUT = ["-protocol_whitelist", "file,pipe"]


def run(command):
    result = subprocess.run(
        command, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode or result.stderr.strip():
        raise RuntimeError(result.stderr.strip() or f"{command[0]} failed")
    return result.stdout


def video_format(path):
    streams = json.loads(run([
        "ffprobe", "-v", "error", *LOCAL_INPUT, "-select_streams", "V:0",
        "-show_entries", "stream=pix_fmt,width,height", "-of", "json", str(path),
    ]))["streams"]
    if not streams or any(key not in streams[0] for key in ("pix_fmt", "width", "height")):
        raise ValueError("The primary video stream format could not be established")
    return streams[0]


def frame_hashes(path, start, end, pixel_format, native):
    # The leading '+' tells FFmpeg to reject an unsupported native format without conversion.
    output_format = f"+{pixel_format}" if native else pixel_format
    output = run([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", *LOCAL_INPUT, "-i", str(path),
        "-map", "0:V:0", "-vf", f"trim=start_frame={start}:end_frame={end}",
        "-an", "-fps_mode", "passthrough", "-c:v", "rawvideo", "-threads", "1",
        "-pix_fmt", output_format, "-f", "framehash", "-hash", "sha256", "-",
    ])
    return [
        line.split(",")[-1].strip() for line in output.splitlines()
        if line.strip() and not line.startswith("#")
    ]


def compare(baseline, candidate, start, end, requested_format):
    if not baseline.is_file() or not candidate.is_file():
        raise ValueError("Both inputs must be local files")
    baseline = baseline.resolve()
    candidate = candidate.resolve()
    base_format = video_format(baseline)
    new_format = video_format(candidate)
    native = requested_format == "native"
    pixel_format = base_format["pix_fmt"] if native else requested_format
    if native and pixel_format != new_format["pix_fmt"]:
        raise ValueError(
            f"Native pixel formats differ ({pixel_format}, {new_format['pix_fmt']}). "
            "Agree on a shared representation before using --pixel-format."
        )
    if not re.fullmatch(r"[a-z0-9_]+", pixel_format):
        raise ValueError("Invalid FFmpeg pixel format")

    base_hashes = frame_hashes(baseline, start, end, pixel_format, native)
    new_hashes = frame_hashes(candidate, start, end, pixel_format, native)
    expected = end - start
    dimensions_equal = all(base_format[key] == new_format[key] for key in ("width", "height"))
    differences = [
        start + index for index, (base, new) in enumerate(zip(base_hashes, new_hashes)) if base != new
    ]
    equal = len(base_hashes) == len(new_hashes) == expected and dimensions_equal and not differences
    report = {
        "status": "PASS" if equal else "FAIL",
        "expected_frames": expected,
        "baseline_frames": len(base_hashes),
        "candidate_frames": len(new_hashes),
        "dimensions_equal": dimensions_equal,
        "comparison_pixel_format": pixel_format,
        "comparison_mode": "native" if native else "converted",
        "different_frames": differences[:100],
        "different_frame_count": len(differences),
        "scope": "Decoded pixel hashes in the reported format. Verify alignment, PTS and audio separately.",
    }
    return report, 0 if equal else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--start-frame", type=int, required=True)
    parser.add_argument("--end-frame", type=int, required=True)
    parser.add_argument("--pixel-format", default="native", help="Explicit shared FFmpeg format or native (default)")
    args = parser.parse_args()
    if not 0 <= args.start_frame < args.end_frame:
        parser.error("Invalid range")
    try:
        report, code = compare(
            args.baseline, args.candidate, args.start_frame, args.end_frame, args.pixel_format,
        )
    except (OSError, RuntimeError, ValueError, KeyError) as error:
        report, code = {"status": "UNVERIFIED", "error": str(error)}, 2
    print(json.dumps(report, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
