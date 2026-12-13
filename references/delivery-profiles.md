# Multi-format and output profiles

Check current placement specifications and date, including platform account/region variations. Do not imply that a house limit is official. Defaults below are for SDR social/client review if brief is silent; only produce requested outputs or approved scope.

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
