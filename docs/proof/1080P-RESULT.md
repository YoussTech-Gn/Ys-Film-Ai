# 1080p run: the result

**The money side passed. The picture side failed.** Two takes were bought on 2026-12-24 for 88 credits, the whole approved cap. The guard, [the log](1080p/job-log.csv) and the account agree. The repair did not fix the defect it was bought for, and it broke a shot that had been good.

The [plan with its pass and fail rules](1080P-RUNBOOK.md) was written before any spending. This page answers it line by line.

| Check | Take 1 | Take 2, the repair |
| - | - | - |
| Guard | **Fail.** The call matched its reserved job and went through once, but the guard could not read the provider's id | Pass, after the guard was corrected. The id was in the log before anyone typed it |
| Money | Pass. Quoted 44, billed 44, `reconcile` exit 0 | Pass. Quoted 44, billed 44, `reconcile` exit 0 with 88 on both sides |
| Size | Pass. 1920x1080, 24 fps, 265 frames | Pass. The same |
| Length | Pass. 85, 72 and 108 frames for 72, 60 and 84 | Pass. The same |
| Picture | **Fail.** S01 and S03 pass, S02 does not | **Fail.** S01 passes, S02 and S03 do not |
| Repair | | **Fail.** The defect is back and a new one came |

## The shots

The red second hand in S02, take 1 above and take 2 below, at clip frames 86, 98, 114, 136 and 155:

![The second hand moves between the first two pictures of both rows](../media/1080p-second-hand.jpg)

| Shot | Take 1 | Take 2 |
| - | - | - |
| S01, frames 0 to 85 | Passes. The pendulums swing to the last frame | Passes |
| S02, frames 85 to 157 | Hand, crown and dial hold their shape. **Defect:** the second hand moves at about frame 92, during the first turn of the crown. The plan wants it after the second | **The same defect** at about frame 93. The hand jumps by about 8 degrees, and again at 110, 131 and 153 |
| S03, frames 157 to 265 | Passes. The tracked pendulum swings for about 0.8 seconds, then settles. She looks up after that, and turns later | **New defect:** the tracked pendulum still swings in the last frame, and the ticking goes on to the end |

Sound was read from the spectrogram, not judged by ear. In take 1 the ticking stops near 7.5 seconds, as asked. In take 2 it does not. Three more limits: one pendulum was tracked frame by frame and the others were looked at in stills, the clips were judged from frames and not watched at speed, and Director's `qc_media.py` was not run.

Take 1 is the clip in the README. It is in [docs/media](../media/stopped-watch-1080p.mp4) with all its frames, compressed again from 24.7 to 3.8 MB, beside a silent preview.

## What was changed for the repair

Only the text of shot 2. [Prompt 01](1080p/prompts/01-group.md) said that the hand is still until the second click. [Prompt 02](1080p/prompts/02-group.md) gave the two events their own times: turning until 5.3 seconds, then fingers at rest, and only then the hand. Preflight compared both requests and confirmed that nothing but the prompt differs.

## What this shows

- **The second hand starts with the first turn in all three takes of this scene**, the [480p one](RESULT.md) included. Two of them used the same words for this shot, the third used new ones. On `happy_wan`, for this shot, better words did not separate cause and effect. The next try should be another method: split the shot, or hide the dial until the hand may move.
- **Repairing one shot of a group buys the whole group again.** Nothing about S03 was changed, and it still came out worse. Keep the good shots of the first take and use only the repaired one from the second. For a short shot, compare the price of sending it alone.
- **A test server does not replace a real call.** The guard had passed all its checks, and the first real paid answer was in words instead of the JSON it expected. It said so and did not guess. In the app, the server also had a random id instead of the name Higgsfield. Both are corrected in 2.4.0, and take 2 went through the corrected version.

## The money

| | Take 1 | Take 2 |
| - | - | - |
| Live quote, read by the guard | 44 | 44 |
| Sent (UTC) | 21:27:57 | 21:56:38 |
| Charged (UTC) | 21:28:14 | 21:56:56 |
| Balance after | 942.98 | 898.98 |

The guard asked the owner about the new cap of 88 before take 1, and the owner accepted. Take 2 stayed under that cap, so the guard did not ask again. That is how it is built: **the cap is the approval, not each take.**

Usable result, as the [take log](1080p/take-log.csv) says: S01 and S03 of take 1, and S01 of take 2. S02 is `rejected` until the owner decides otherwise. In the 480p run the owner accepted the same defect.

## What it does not show

One scene and one model. It does not show that `happy_wan` is bad at other shots, that repairs usually fail, or that working this way is cheaper than by hand. Codex, a second video model, an expiring draft and a real timeout are still untried.
