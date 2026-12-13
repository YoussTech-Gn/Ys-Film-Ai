# Multi-format and output profiles

Check current placement specifications and date, including platform account/region variations. Do not imply that a house limit is official. Defaults below are for SDR social/client review if brief is silent; only produce requested outputs or approved scope.

For a full campaign requesting a house proposal, consider a 20–35 second hero when it fits the story and placement. Confirm duration, ratios, key visuals, editable handover scope and any messaging preview cap with the receiver. Plan separate preview and master files if the approved delivery needs both.

| Variant | Typical house dimensions | Placement intent |
|---|---|---|
| Landscape | 1920x1080 | screen/YouTube/landscape |
| Portrait feed | 1080x1350 | 4:5 feed |
| Vertical | 1080x1920 | stories/reels/shorts |

Create layout per ratio: approved safe-zone overlay, product fully visible in hero and end card unless deliberately cropped, text/CTA within placement-specific UI-safe zones, adequate edge margins and dwell. Stacked layout is a strong starting option for portrait product lineup, not mandatory. Keep logo and tagline in an unobstructed region and product below/beside depending on content; verify using actual platform preview. Use independent repositioning and, where needed, reframed shots or new clean background rather than blind cropping. Check subtitles and long localized strings. Match static visuals per required ratio and use approved final frames or purpose-built art.

## Encoding
Maintain a high-quality archival/edit master (e.g., ProRes/DNxHR or lossless where appropriate), separate publish-ready compressed H.264/AAC MP4 for compatible platforms, and separate broadcaster deliverable if needed. Confirm codec/profile/level, progressive/interlaced, bit depth, FPS, resolution, audio mapping, color, legal range and wrapper requirements. Preserve original cadence unless spec requires otherwise. SDR Rec.709 distribution example after actual color conversion:

```bash
ffmpeg -n -i input.mov -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -ar 48000 -b:a 192k -movflags +faststart output.mp4
```

This is a starting point, not a color transform, size guarantee or universal TV spec. Do not use it on HDR or unknown color input without proper conversion. Use `-n` to avoid overwrite. Choose profile and level consistent with resolution/FPS/bitrate; confirm with ffprobe. If capped size, calculate gross total bitrate = cap bytes × 8 / duration seconds, subtract audio bitrate and container overhead, leave margin, use target bitrate/two-pass if appropriate, then verify final byte count and visual quality. The optional house 25 MB decimal cap is not a verified WhatsApp/Reels universal limit. Confirm actual upload route, device and placement. Never promise messaging apps preserve original quality; provide original files in the authorized cloud kit.

## Local JSON profiles

Copy [the vertical review example](../assets/social-vertical.json) and keep only the confirmed checks.

- Set `audio_stream_count` to the agreed count. Its default is one for compatibility with previous profiles. Set zero for an intentionally audio-free file and leave out audio codec, channel, sample-rate and meter targets. A silent mix with an audio stream still has a stream count of one.
- Audio codec, sample rate, channel count and meter targets apply to each audio stream when present. Review any receiver-specific per-track labels, channel routing or different per-track targets separately.
- Set `fps` to the required average as a rational string, such as `"24000/1001"`. Add `"frame_rate_mode": "cfr"` only when a constant cadence is required. The CFR check uses the video stream's presentation timestamps with a one-tick rounding tolerance.
- Set `duration` in seconds and `duration_tolerance` when the receiver specifies a threshold. The default tolerance is 0.05 seconds. The check uses decoded picture presentation span when available, otherwise explicit video-stream duration. Overall file duration remains visible in the reported metadata.

For protected frames, `compare_frames.py` defaults to the shared native pixel format. A deliberately converted representation can be specified with `--pixel-format`, and the output records that conversion. Compare PTS and audio independently when those are protected.
