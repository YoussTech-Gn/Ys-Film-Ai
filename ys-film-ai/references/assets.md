# Assets

Use this to make characters, locations, props and voices before any scene is generated. Grades and sources: [how to read these guides](session-and-budget.md#how-to-read-these-guides). Every generated asset is a paid job and goes through [the same loop](session-and-budget.md#one-paid-job-start-to-end).

## Consent comes first

A real face or voice needs `rights: consented` and a `rights_ref` in the contract **before upload**, not before use. `unknown` stops the job, and so does a real person marked `owned` or `licensed`. This is a fixed condition from plan section 4.8, not a graded rule. `preflight.py` checks it.

## Which kind of reference

| Need | Use | Grade | Source |
| - | - | - | - |
| A minor character, or a look only | Image sheet | Observed | W 2:57:11 |
| A lead whose voice, laugh, expressions or habits matter | Video ID | Observed | W 2:57:11 |
| An object with moving parts | A short video of how it operates | Observed | W 1:05:18 |
| An object seen in more than two different shots | Its own sheet | Observed | W 0:37:22 |
| A small worn item that must stay the same | Its own element | Observed | W 3:57:40 |

A Video ID uses up the total seconds allowed for reference video. An image sheet uses none. With a previs in the same job this often decides it: see [the shared seconds](shots-and-previs.md#the-previs-shares-its-seconds).

## Character

**First choice:** the official `/character-sheet` workflow, confirmed live on 2026-12-22. Load it when you need it and follow its current text. Do not copy it here.
**Fallback:** Seedream 5.5 with the rules below.

| Rule | Grade | Source |
| - | - | - |
| Exactly one readable face on a live-action sheet. The full-body views show no face. The drawn styles of the workflow are an exception by design | Official workflow | Live: `/character-sheet`. Reason in W 0:45:28 |
| Two or three clear panels. A 15-panel sheet left the model unsure which face to use | Observed failure | W 2:24:32 |
| Cast in two steps, face first and outfit second. Make many cheap options and let a person pick | Observed | W 1:42:58, 1:54:52 |
| Keep the base sheet clean and dry. Wet, hurt, tired or another outfit is a separate element with its own name | Observed | W 0:48:50, 2:46:45. Skill: Film Asset Prompts |
| Keep small asymmetries. A symmetric, head-on face reads as artificial | Observed | W 0:47:29 |
| Compare every panel: cuffs, boots, trousers, hair, and the face against the approved casting face | Observed | W 2:12:13 |

### Video ID

| Rule | Grade | Source |
| - | - | - |
| Two panels on a plain background: a speaking close-up and a silent full-body turn | Observed | W 2:21:06 |
| Describe the voice by the person behind it, not by pitch and speed | Observed | W 2:14:14 |
| Try it without external audio too. In one comparison the version without it won | Trial | W 2:22:26 |
| Look at the saved element before using it. The first one saved was the sheet, not the video | Observed failure | W 2:34:27 |
| A video element accepts only an uploaded video. Import a generated Video ID as media first | Official workflow | Live: `elements_create` |

## Location

| Rule | Grade | Source |
| - | - | - |
| Motivated light, one prominent anchor object, a three-quarter view | Observed | W 0:43:26 |
| Make a reverse view too. The model fills an unseen side with more of what it has seen | Observed | W 0:37:22. Skill: Film Asset Prompts |
| Give the job one location image, two at most, showing the time of day you need. Do not ask for night in words over a day image | Observed | Skill: Film Take Check |
| Describe every side of the room that can be in the picture, and the number of light sources and where each one is | Trial | Proof: the prompt closed only the wall behind the bench. A window came on the side wall, and a second lamp on the ceiling |
| Grey clay layout plus material swatches, combined in one edit | Trial | W 2:35:52, 2:52:18. The gain seen was mostly fine surface detail |

**Swatch trial:** make one direct image of the location and one from clay plus swatches, with the same brief. Keep the clay route only if the difference is visible at delivery size. Layout and swatches share Seedream's 10 image references. Soul 2 is described as unsuitable for objects, so do not make swatches with it (Live).

## Crop before you repeat

A fault at the edge of a picture or in one panel often needs no new job. Look for a crop first.

1. Crop a copy and save it under a new name. Keep the original.
2. Check that the crop still shows every view and detail the shots need, and is still large enough.
3. Point the element's `reference` in the contract to the crop. A crop is not a generated edit, so `edit_depth` stays the same.
4. [Send the new file](#send-an-edited-file). The original job's ID still points to the uncropped picture.

Trial, Proof: crops removed a second face, a second crown and a window with a second lamp. That saved three repeats, 4.75 credits. The watch lost its side view, which no shot needed.

## Send an edited file

For a file you changed yourself: a crop, a masked repair, a trimmed clip.

1. `media_upload` with the file name returns an upload address and a `media_id`.
2. Send the bytes to that address with HTTP PUT. Go on only after status 200.
3. `media_confirm` with the `media_id` and the `type`: `image`, `video` or `audio`.
4. Use the `media_id` as the reference in the job. For a saved element, pass it to `elements_create` as `media_input`, or as `video_input` for a video.
5. Give the same file as `path` in the request, so the log names the version you sent.

Grade: Official workflow for steps 1 to 4 (Live: `media_upload`, `media_confirm`, `elements_create`). Consent comes before the upload.

## Edits

| Rule | Grade | Source |
| - | - | - |
| Always edit from the original, in one pass. Five chained edits visibly ruined the texture | Observed failure | W 0:50:55, 0:51:38 |
| A new outfit starts from the original face, not from the finished sheet | Observed | W 2:40:39 |
| Name the change, then list what must stay. Repeat that list in every new edit | Official workflow | [Seedream 5.5 editing guide](https://runware.ai/docs/models/bytedance-seedream-5-5/guides/editing-images), a host of the model, 2026-11-09 |
| To repair one spot, edit a copy, then mask only that area onto the original | Observed | W 0:42:46 |

Sources disagree here. The vendor claims that untouched areas stay stable over 100 rounds, as reported by [Higgsfield](https://higgsfield.ai/blog/seedream-5-5-higgsfield), 2026-11-09. The workshop saw damage after five. Until you have compared them on your own image, work from the original.

**Record the family line of every edited image.** The contract has no field for it, so put two lines at the top of the saved prompt file that `prompt_path` points to:

```text
parent: assets/mara-face-v1.png
edit_depth: 1
```

An original is 0. An edit is its parent plus 1. **Above 1, warn the user** and offer to redo it from the original as one combined edit (Hypothesis, based on the failure above).

## Before the first scene

1. Get a person's approval of face, layout, outfit, background and voice (Observed, W 2:31:00).
2. Save each approved asset as an element with a clear name and version.
3. Add it to `elements` in the contract with `kind`, `state`, `reference` and `rights`.
4. Make a scene map: which exact version of each asset every scene uses (Observed, W 2:50:10).
5. Run one short test with character and location together: two shots, about 8 seconds. Judge **only consistency**, not directing or sound (Observed, W 2:54:20, 3:05:45).

Typing `@Mara` does not attach anything through the MCP. The prompt needs the element's ID in the form shown in [references in the prompt](prompt-grammars.md#references-in-the-prompt).
