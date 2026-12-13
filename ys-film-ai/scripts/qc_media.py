#!/usr/bin/env python3
"""Check a local master against a delivery profile. Exit 0 pass, 1 fail, 2 unverified."""

import argparse
import json
import math
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path


VIDEO_FIELDS = (
    "width", "height", "video_codec", "pix_fmt", "color_space", "color_primaries",
    "color_transfer", "sample_aspect_ratio", "color_range",
)
AUDIO_FIELDS = ("audio_codec", "sample_rate", "channels")
OTHER_FIELDS = {
    "audio_stream_count", "duration", "duration_tolerance", "fps", "frame_rate_mode",
    "lufs_tolerance", "max_bytes", "max_dbtp", "target_lufs",
}
LOCAL_INPUT = ["-protocol_whitelist", "file,pipe"]


def run(command):
    return subprocess.run(
        command, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def probe(path, *options):
    result = run(["ffprobe", "-v", "error", *LOCAL_INPUT, *options, "-of", "json", str(path)])
    if result.returncode or result.stderr.strip():
        raise RuntimeError(result.stderr.strip() or "ffprobe failed")
    return json.loads(result.stdout)


def validate_profile(profile):
    if not isinstance(profile, dict):
        raise ValueError("Profile must be a JSON object")
    unknown = set(profile) - set(VIDEO_FIELDS) - set(AUDIO_FIELDS) - OTHER_FIELDS
    if unknown:
        raise ValueError("Unknown profile keys: " + ", ".join(sorted(unknown)))

    audio_count = profile.get("audio_stream_count", 1)
    if type(audio_count) is not int or audio_count < 0:
        raise ValueError("audio_stream_count must be a nonnegative integer")
    if audio_count == 0 and set(profile) & {*AUDIO_FIELDS, "target_lufs", "lufs_tolerance", "max_dbtp"}:
        raise ValueError("Audio requirements conflict with audio_stream_count=0")

    mode = profile.get("frame_rate_mode")
    if mode is not None and (mode != "cfr" or "fps" not in profile):
        raise ValueError('frame_rate_mode must be "cfr" and requires fps')
    if "fps" in profile and Fraction(str(profile["fps"])) <= 0:
        raise ValueError("fps must be positive")
    for name in ("duration", "duration_tolerance", "lufs_tolerance"):
        if name in profile and (not math.isfinite(float(profile[name])) or float(profile[name]) < 0):
            raise ValueError(f"{name} must be a finite nonnegative number")


def frame_timing(path, stream):
    time_base = Fraction(stream["time_base"])
    raw = probe(
        path, "-select_streams", str(stream["index"]), "-show_frames", "-show_entries",
        "frame=best_effort_timestamp,duration,pkt_duration",
    )
    frames = raw.get("frames", [])
    timestamps = [
        int(frame["best_effort_timestamp"]) if "best_effort_timestamp" in frame else None
        for frame in frames
    ]
    starts = timestamps if all(timestamp is not None for timestamp in timestamps) else []
    last_length = frames[-1].get("duration", frames[-1].get("pkt_duration", 0)) if frames else 0
    duration = None
    if starts and int(last_length) > 0 and starts[-1] >= starts[0]:
        duration = (starts[-1] + int(last_length) - starts[0]) * time_base
    return starts, time_base, duration


def stream_duration(stream):
    if stream.get("duration_ts") not in (None, "N/A") and stream.get("time_base") not in (None, "N/A"):
        result = int(stream["duration_ts"]) * Fraction(stream["time_base"])
        return result if result > 0 else None
    if stream.get("duration") not in (None, "N/A"):
        result = Fraction(stream["duration"])
        return result if result > 0 else None
    return None


def verify_cadence(timestamps, time_base, rate):
    period = 1 / (time_base * rate)
    if len(timestamps) < 2 or period <= 2:
        return None
    for frame, timestamp in enumerate(timestamps[1:], start=1):
        gap = timestamp - timestamps[frame - 1]
        if gap <= 0 or abs(gap - period) > 1:
            return frame
        if abs(timestamp - timestamps[0] - frame * period) > 1:
            return frame
    return -1


def measure_audio(path, stream):
    result = run([
        "ffmpeg", "-nostdin", "-hide_banner", "-nostats", *LOCAL_INPUT,
        "-i", str(path), "-map", f"0:{stream['index']}", "-vn",
        "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-",
    ])
    if result.returncode or "Summary:" not in result.stderr:
        return None
    summary = result.stderr.rsplit("Summary:", 1)[-1]
    integrated = re.search(r"\bI:\s*(-?\d+(?:\.\d+)?|-inf)\s*LUFS", summary)
    peak = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?|-inf)\s*dBFS", summary)
    if not integrated or not peak:
        return None
    lufs, dbtp = float(integrated[1]), float(peak[1])
    return {
        "stream_index": stream["index"],
        "integrated_lufs": lufs if math.isfinite(lufs) else None,
        "true_peak_dbtp": dbtp if math.isfinite(dbtp) else None,
        "method": "FFmpeg ebur128 peak=true, decoded stream",
    }


def audit(path, profile):
    validate_profile(profile)
    if not path.is_file():
        raise ValueError("Input is not a local file")
    path = path.resolve()
    metadata = probe(path, "-show_streams", "-show_format")
    streams = metadata.get("streams", [])
    videos = [
        stream for stream in streams
        if stream.get("codec_type") == "video" and not stream.get("disposition", {}).get("attached_pic")
    ]
    audios = [stream for stream in streams if stream.get("codec_type") == "audio"]
    checks = []
    out = {
        "file": str(path), "checks": checks, "metadata": metadata, "bytes": path.stat().st_size,
        "visual_audio_review": "UNVERIFIED (manual playback required)",
    }

    def check(name, actual, expected, success, **details):
        checks.append(dict(
            check=name, actual=actual, expected=expected, status="PASS" if success else "FAIL",
            **details,
        ))

    def unknown(name, reason):
        checks.append(dict(check=name, status="UNVERIFIED", reason=reason))

    def inspect_fields(expected, actual, **details):
        for key, value in actual.items():
            if key in expected:
                check(key, value, expected[key], value == expected[key], **details)

    expected_audios = profile.get("audio_stream_count", 1)
    check("video stream count", len(videos), 1, len(videos) == 1)
    check("audio stream count", len(audios), expected_audios, len(audios) == expected_audios)
    if "max_bytes" in profile:
        check("max_bytes", out["bytes"], profile["max_bytes"], out["bytes"] <= profile["max_bytes"])

    if videos:
        video = videos[0]
        fields = {key: video.get(key) for key in VIDEO_FIELDS}
        fields["video_codec"] = video.get("codec_name")
        inspect_fields(profile, fields)
        rotation = video.get("tags", {}).get("rotate", 0)
        rotation = next((entry["rotation"] for entry in video.get("side_data_list", []) if "rotation" in entry), rotation)
        check("rotation", rotation, 0, float(rotation) % 360 == 0)

        if "fps" in profile:
            try:
                average = Fraction(video["avg_frame_rate"])
                check("average fps", str(average), profile["fps"], average == Fraction(str(profile["fps"])))
            except (KeyError, ValueError, ZeroDivisionError):
                unknown("average fps", "Video stream average frame rate unavailable")

        wants_cfr = profile.get("frame_rate_mode") == "cfr"
        timestamps, time_base, picture_duration = [], None, None
        if "duration" in profile or wants_cfr:
            try:
                timestamps, time_base, picture_duration = frame_timing(path, video)
            except (KeyError, TypeError, ValueError, ZeroDivisionError, RuntimeError):
                pass

        if "duration" in profile:
            basis = "decoded frame presentation span"
            if picture_duration is None:
                basis = "video stream duration metadata"
                picture_duration = stream_duration(video)
            if picture_duration is None:
                unknown("video duration", "Neither frame presentation span nor video stream duration available")
            else:
                expected = Fraction(str(profile["duration"]))
                tolerance = Fraction(str(profile.get("duration_tolerance", 0.05)))
                check("video duration", float(picture_duration), profile["duration"],
                      abs(picture_duration - expected) <= tolerance, basis=basis)

        if wants_cfr:
            first_error = verify_cadence(timestamps, time_base, Fraction(str(profile["fps"]))) if time_base else None
            if first_error is None:
                unknown("constant frame cadence", "Too few timestamps or insufficient timestamp precision")
            else:
                check("constant frame cadence", first_error == -1, True, first_error == -1,
                      first_deviant_frame=None if first_error == -1 else first_error,
                      time_base=str(time_base), tolerance_ticks=1)

    decoded_streams = sorted(videos + audios, key=lambda stream: stream["index"])
    if decoded_streams:
        maps = [part for stream in decoded_streams for part in ("-map", f"0:{stream['index']}")]
        decode = run([
            "ffmpeg", "-nostdin", "-v", "error", "-xerror", *LOCAL_INPUT,
            "-i", str(path), *maps, "-f", "null", "-",
        ])
        clean = decode.returncode == 0 and not decode.stderr.strip()
        check("full A/V decode", decode.stderr.strip()[:2000] or ("completed" if clean else "error"), "no errors", clean)

    measurements = []
    for stream in audios:
        index = stream["index"]
        inspect_fields(profile, {
            "audio_codec": stream.get("codec_name"),
            "sample_rate": int(stream["sample_rate"]) if stream.get("sample_rate") else None,
            "channels": stream.get("channels"),
        }, stream_index=index)
        measurement = measure_audio(path, stream)
        if measurement is None:
            unknown(f"encoded loudness/true peak (stream {index})", "Meter failed or summary unavailable")
            continue
        measurements.append(measurement)
        lufs = measurement["integrated_lufs"]
        peak = measurement["true_peak_dbtp"]
        if lufs is None or peak is None:
            unknown(f"audio measurement (stream {index})", "Non-finite/silent signal")
            continue
        if "target_lufs" in profile:
            check("LUFS", lufs, profile["target_lufs"],
                  abs(lufs - profile["target_lufs"]) <= profile.get("lufs_tolerance", 1), stream_index=index)
        if "max_dbtp" in profile:
            check("true peak dBTP", peak, profile["max_dbtp"], peak <= profile["max_dbtp"], stream_index=index)

    if expected_audios == 0 and not audios:
        checks.append(dict(check="audio measurement", status="N/A", reason="Profile requires no audio stream"))
    if measurements:
        out["audio_measurement"] = measurements[0]  # Compatibility with single-stream reports.
        out["audio_measurements"] = measurements
    states = {item["status"] for item in checks}
    status = "FAIL" if "FAIL" in states else "UNVERIFIED" if "UNVERIFIED" in states else "PASS"
    out["technical_status"] = status
    return out, {"PASS": 0, "FAIL": 1, "UNVERIFIED": 2}[status]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    parser.add_argument("--profile", type=Path, required=True)
    args = parser.parse_args()
    try:
        output, code = audit(args.media, json.loads(args.profile.read_text(encoding="utf-8-sig")))
    except (OSError, RuntimeError, ValueError, KeyError, TypeError, ZeroDivisionError) as error:
        output, code = {"technical_status": "UNVERIFIED", "error": str(error)}, 2
    print(json.dumps(output, indent=2, allow_nan=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
