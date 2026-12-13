# Review and release evidence

**QC record.** For each required test record deliverable ID and immutable version/hash, method and conditions, expected value/tolerance, observation, evidence path or timecode, reviewer, status and required action. PASS needs applicable evidence, FAIL needs an observed mismatch, UNVERIFIED means evidence is missing, N/A needs a reason tied to scope. Never mark a missing required file N/A. Log critical defects (rights, wrong product/claim, corrupt/missing required master), major defects (illegibility, material sync/fidelity/spec failure, broken promised editability), and cosmetic minor defects separately.

| Check | Evidence for a final master |
|---|---|
| Commercial truth | Compare product/claim/copy against approved sources. At normal viewing distance review the promise, proof and intended response. |
| Image and edit | Watch the full final encode at speed. Inspect first/last frames, every cut and high-risk intervals at native size and frame-by-frame. Check silhouette/label, contact, lighting, flicker, drift, anti-aliasing, matte edges, crop, CTA and hold. |
| Audio and access | Listen to the intended program, including first syllable, cue contacts and last tail. Verify language/caption pairing, audibility, safe zones and each agreed meter limit. |
| File and timeline | Probe actual streams, timestamps and duration. Compare with matrix. Decode required streams fully with error reporting, capture exit status and inspect logs. Inspect timing/packet continuity where contractual. |
| Revision and delivery | Compare protected content/timing, reopen affected evidence, check real rebuilt project if promised, verify rights and included files, deliverable hashes, recipient and access as authorized. |

**Read-only inspection examples** for a final named `final.mp4` with one picture stream and at least one audio program. These use FFmpeg/ffprobe if available. Map every required stream found by inventory explicitly, repeating measurements for each actual audio program. For a silent deliverable with zero audio streams, run the picture decode alone. Inspect caption, data and attachment streams by their own intended use. Capture tool version, command, exit status, stderr and evidence location. These checks complement playback.

```sh
ffprobe -v error -show_format -show_streams -of json "final.mp4"
ffprobe -v error -select_streams v:0 -show_frames -show_entries frame=best_effort_timestamp_time,duration_time,pkt_duration_time -of json "final.mp4"
ffmpeg -nostdin -v error -xerror -i "final.mp4" -map 0:v:0 -map 0:a:0 -f null -
ffmpeg -nostdin -hide_banner -nostats -i "final.mp4" -map 0:a:0 -af ebur128=peak=true -f null -
```

For `framemd5` or `framehash`, explicitly choose the stream, match and document the decoded pixel/sample representation at adequate precision, compare aligned digest and timestamp records separately, and verify frame/sample counts. Audio frame packet boundaries can differ for identical PCM. Compare the contiguous aligned PCM sample sequence in that case. Encoding to a lower-depth comparison format can erase a real difference. Never infer byte identity from a decoded hash.

**Release.** Assign a verdict to each deliverable. NOT READY for a failed mandatory requirement or unresolved critical/major defect. REVIEW ONLY for missing mandatory evidence/approval with no known blocking failure. READY FOR DELIVERY when all applicable mandatory checks pass, required approvals match this version, and the authorized owner accepts any permitted minor deviation. Compute the contracted package verdict from its required items, with NOT READY taking precedence over REVIEW ONLY, then READY. A separately approved partial delivery lists precisely what is included and outstanding. An unavailable playback device, listener or host yields an explicit open check. Creative effectiveness requires its own measured campaign outcome.

Keep an immutable evidence record for each version. Use measured for tool results, observed for viewed or listened evidence, supplied for facts in an approved brief, and inferred for reasoned judgments. A release judgment requires the applicable creative, technical, rights and handover evidence.

In the toolkit, `qc_media.py` handles technical checks only, `compare_frames.py` compares image samples in a stated representation, and `check_kit.py` checks declared local files. Check data, captions, metadata and separate audio timing according to the brief. For subjective and cut-level checks, read [finishing](finishing.md).
