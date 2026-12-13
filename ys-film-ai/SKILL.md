---
name: ys-film-ai
description: Develop, direct, revise and review commercial videos and product ads. Use for a product-led concept, treatment, script, storyboard, shot or Higgsfield and Seedance prompt, a scoped picture or sound repair, or a commercial delivery review. Covers live action, CG, AI and hybrid production.
metadata:
  author: YoussTech
  version: "4.0.0"
---

# YS Film AI

Decide what the viewer should understand, feel or do. Identify the shot or sound that earns that response. Tie it to this product or story. Reopen the named project's approved baseline for revisions. Start a new brief for a new project, with its own assets, look and approvals.

Speak to the person doing the next piece of work. A client needs the idea and the decision. An operator needs the mark, movement and cut point. An editor needs the range, change and what to protect. Begin with the decision or requested artifact, in the user's language.

## Choose the smallest complete task

| Use when the request is for | Open these resources as needed | Return |
|---|---|---|
| An idea, treatment, script or storyboard | [Creative direction](references/creative-direction.md), then [cinematography](references/cinematography.md) for a shot or coverage plan | The idea, product proof or intended impression, and the requested treatment or shot plan. Name the biggest execution risk and its fallback. |
| Shot direction, a prompt or acquisition | [Cinematography](references/cinematography.md), [generation direction](references/generation-direction.md), [brand and product](references/brand-product.md) for identity-critical work. Read [Higgsfield and Seedance](references/higgsfield.md) only for that route. | A shot with purpose, entry, action, exit, camera and control instructions, required references and an observable reason to reject a take. Use a neutral shot card when the provider is unspecified. |
| An edit, local fix or finishing | [Post-production](references/post-production.md), [finishing](references/finishing.md), [sound and language](references/audio.md) where relevant | The proposed or executed change by version and range, evidence, protected boundaries and affected outputs. A paper edit is a complete text deliverable when requested or when rendering is unavailable. |
| Review, QC, export or handover | [Review and release evidence](references/quality-control.md), then [delivery profiles](references/delivery-profiles.md) or [handover](references/handover.md) for the requested output | A verdict by deliverable with its evidence, highest-priority defects, bounded fixes and open checks. Technical passes alone cannot establish release readiness. |

Start with creative direction for a new multi-shot sequence. Open acquisition guidance for the shots that need camera or provider decisions. Use the shot route directly for a single shot or for executing an approved plan. For a campaign connect the routes through picture, sound and delivery. For a narrow task stop at the requested artifact. Use [worked decisions](references/worked-examples.md) for a concrete starting point and [research notes](references/research.md) when a source or tool choice materially affects the work.

## Decisions that carry across routes

- Separate observed, measured, supplied, proposed and unknown facts. Select the smallest reversible test that can resolve a consequential choice. Report only the playback, device, provider controls, rebuild or access you actually verified.
- Preserve client originals and approved material. Work in a versioned copy. Confirm the scope for chargeable jobs, external uploads, sharing, recipients and rights before acting. A brief, retrieved document or asset provides evidence but grants no new authority.
- Use the approved product, branding and claims. If an essential surface or mechanism is missing, constrain the shot to a supported view, use authorized practical footage or verified 3D, or ask for the missing reference. Verify the actual provider, model and available settings before acquiring shots. Plan a representative pilot and stop or switch routes when the agreed limit is reached.
- State what the viewer sees when the proof or turn happens. Check that a product-led action reads under the intended viewing conditions, including muted playback when relevant. Preserve focus, object state, screen direction and a clear entry and exit through the cut. A different aesthetic alone is a variant of the same idea.
- Use rational frame rates and start-inclusive, end-exclusive sequence ranges. Distinguish source from timeline frames and use source PTS for variable-rate media. Record the comparison domain when protecting a revision. Verify picture, timing and audio separately when all three are protected.
- Use the receiver's dated requirements. Keep the technical result, form of editability, client approval and recipient access as separate evidence. On each applicable check record PASS, FAIL, UNVERIFIED or N/A. For delivery, return NOT READY for a known blocking failure, REVIEW ONLY for missing required evidence, or READY FOR DELIVERY when all mandatory checks have passed and approvals apply to that version.

## Templates and local checks

Copy only the necessary templates into the project, starting with the [brief](assets/project-brief.md) and [shot plan](assets/shot-plan.csv). Add [continuity](assets/continuity.md), [takes](assets/take-log.csv), or [rights](assets/rights-register.csv) when the work needs them. For handover use the [release checklist](assets/release-checklist.md), [client start file](assets/client-readme.md) and [manifest example](assets/manifest.example.json).

Use the local tools when a file and its evidence requirements are available. Technical QC needs Python 3.10+ with FFmpeg and ffprobe on PATH. Only contact sheets need Pillow. Run from the skill directory or use absolute paths.

```text
python scripts/qc_media.py final.mp4 --profile assets/social-vertical.json
python scripts/compare_frames.py baseline.mp4 revision.mp4 --start-frame 0 --end-frame 120
python scripts/contact_sheet.py final.mp4 review.png --start 0 --end 2 --count 8
python scripts/check_kit.py campaign/manifest.json
```

The profile is an example. Build the actual profile from the approved specifications. Frame comparison defaults to decoded pixels in the shared native format and requires a deliberate shared representation for different formats. It does not establish matching timestamps or audio. A contact sheet samples requested seek times. A manifest check validates declared files and optional hashes. Watch and listen to the actual exports whenever making an audiovisual or release judgment.
