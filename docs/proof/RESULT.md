# Result of the proof run, 2026-12-22

The skill carried one scene from an approved cap to three usable shots for 16.49 of 33 credits. One shot has a timing defect. This is one scene on one model at 480p, so it is weak evidence.

## Spending

| Job | Model | Credits | Outcome |
| - | - | - | - |
| Face, first | `soul_2` | 0.12 | Rejected: chin-length dark blond hair, not short grey |
| Face, repeat | `soul_2` | 0.12 | Used. Only the hair wording changed |
| Outfit | `seedream_5_5` | 1.5 | Used |
| Character sheet | `gpt_image_2_6` | 1.75 | Used after a free crop: it showed a second face |
| Watch | `seedream_5_5` | 1.5 | Used after a free crop: the side view had a second crown |
| Shop | `seedream_5_5` | 1.5 | Used after a free crop: a second lamp and a window |
| Three shots, 10 s, 480p | `happy_wan` | 10 | S01 and S03 `usable`, S02 `waived` |
| **Total** | | **16.49** | |

The account shows the same seven charges, and its balance fell from 1001.47 to 984.98. Every charge equalled its quote. No job is open. The eight jobs marked `failed` in `job-log.csv` were reserved and never sent.

Credits per generated second, references included: 1.64 (16.49 over 10.04 s). The ledger shows 5.74 per usable second, because it counts only S02 (2.875 s): S01 and S03 are `usable` and have not been marked `selected`.

## Shots

Frames count from the start of the clip at 24 fps.

| Shot | Frames | Plan | What was checked |
| - | - | - | - |
| S01 | 0 to 68 | 72 | Passes its reject criteria. Tracked pendulums swing through the whole shot. Four frames short |
| S02 | 68 to 137 | 60 | Hands, crown and dial hold their shape. **Defect:** the second hand starts during the first turn (about frame 77). The plan wants it after the second (about frame 103). The owner accepted it on 2026-12-22, so it is logged as `waived` |
| S03 | 137 to 241 | 84 | Passes. The two tracked pendulums swing for about one second and then stop together, and Odile turns after that. The turn ends in the last frames, so 84 frames would cut it |

Sound follows the prompt: ticking, two winding sounds, then the room goes quiet near 6.9 s and faint single ticks remain. This was read from the spectrogram, not judged by ear.

The dial's 12 o'clock mark is doubled in S02 and single in the reference. Director's `qc_media.py` was not run, because a 480p test is not a deliverable. Technical QC is UNVERIFIED.

## Compared with the pilot

| Measure | Pilot | This run |
| - | - | - |
| Credits spent | 0, never run | 16.49 |
| Paid jobs | 0 | 7 |
| Repeats | none | 1, the face |
| Credits per usable second | none | 5.74 in the ledger, counting only S02 |
| Rejected takes | none | 1 picture, 0 shots |
| Unlogged jobs | none | 0 |

There is nothing to compare, so nothing here shows an improvement over working by hand.

## What should change in the skill

Not changed in this part. What became of each point: [FOLLOW-UP.md](FOLLOW-UP.md).

1. **Repeats reserved in advance point to the old prompt.** A repeat with new wording had to be released and quoted again. Reserve only first takes, and keep the money for repeats as unreserved room under the cap.
2. **A job that was never sent ends as `failed`.** The summary shows eight failures and there were none. A `released` status would fix that. It changes a shared interface.
3. **"Describe the state you want" is not enough for places.** The pilot's prompt said "no window". This one said "a closed wall" and got a window and a second lamp. One sample: allow a short exclusion for places and test it.
4. **Say to look for a free crop first with references too.** It saved three repeats, worth 4.75 credits. The guide has this rule only for takes.
5. **Say how to send an edited file**: `media_upload`, PUT, `media_confirm`.
6. **Say that a model fills the setup seconds with story.** The extra second did not become spare footage. S01 came out short and S03 long. Give short shots a longer range in the prompt.
7. **The job log does not record which file version was sent.** It holds `@Watch`, not the cropped picture.
8. **Say what to do while a job runs.** The video took more than three minutes, so check back later instead of polling.
9. `SKILL.md` still says that the workflow was never tried on a paid scene.

## Files

The clip is in [docs/media](../media/stopped-watch.mp4), beside a silent preview. The README showed it until the [1080p run](1080P-RESULT.md). The reference pictures are not in the repository. `job-log.csv` and `take-log.csv` name their paths in the owner's project files, folder `p11-proof`.

Director's `validate_contract.py` passes on this folder with one warning: `@Watch` has no `reference` path, because the pictures live outside the repository and it accepts only paths beside the contract.
