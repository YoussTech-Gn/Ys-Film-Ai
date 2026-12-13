# QA and release rules

## Evidence tiers
Measured (tool output with path/version), observed (actual visual/audio review with time/frame), supplied (client spec/asset), inferred (reasoned but not established), unverified (unavailable). Keep reports scoped and attach raw tool output where useful. Distinguish technical checks, creative quality and advertising performance.

## Review passes
1. Brief/claims: approved message, rights, disclosures, CTA, contacts, language, captions, accurate product and legal copy.
2. Full playback for every ratio: start/end, rhythm, comprehension, brand recognition, readability, cropping, missing frames, freezes, glitches, unexpected black/silence. Test representative device/placement preview if available. Frame-step every cut and high-risk motion; inspect actual start/end/keyframe PTS and full-resolution regions (hands, labels, faces, metallic rims, liquids, alpha).
3. Technical: ffprobe streams/format, rational FPS, frame PTS for exact cuts, dimensions, SAR/DAR, rotation, duration, codec/pix_fmt, colorspace/transfer/primaries/range, audio sample rate/channels, file bytes. Fully decode all mapped audio/video streams with FFmpeg error detection. Confirm metadata is consistent with actual conversion; review waveform/color scopes for pixel correctness. Check exact frame count/duration against profile; container duration can include audio padding. Do not infer native cadence from FPS metadata alone.
4. Audio: listen at normal and small speaker levels, check first syllable, hits, silence/decay, encoded LUFS/true peak, mono if required, stem timeline and rights. Measure final encoded outputs, not just pre-encode WAV.
5. Regression: protected-range exact or tolerance-based comparison, including audio and time alignment; report what was actually tested. Reopen impacted gates after any fix.
6. Packaging: manifest and files, README matches actual deliverables, no confidential extras, verify relink/open on target environment where possible, correct sharing audience and access, download/playback if available.

## Severity
- BLOCKER: unauthorized distribution or unsupported claim, wrong product/brand/mandatory text, corrupted required output, unapproved spend, broken required delivery spec or unverified critical QC. Do not release.
- MAJOR: material continuity/physics error, unreadable hero/CTA, distracting audio or visual artifact, missing required kit/source, localization or framing problem. Fix or obtain authorized scope/spec change (not waiver for legal/rights).
- MINOR: nonmaterial polish defect, optional documentation gap; state impact and recommendation.
- NOTE: preference or observation with no defect claim.

Report file, ratio, timestamp/frame, evidence, severity, impact, proposed localized fix and retest. Avoid numerical scores unless rubric and evidence defined; a strong image does not guarantee an effective ad. READY only after all required checks pass and material issues resolved. REVIEW ONLY for incomplete verification or preview. NOT READY for known blocker/major issue. Do not fake user approval. Run automation as supporting evidence; it cannot assess narrative, aesthetics, product rights, visual continuity or intelligibility by itself.
