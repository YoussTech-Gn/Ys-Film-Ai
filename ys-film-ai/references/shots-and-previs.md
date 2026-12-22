# Shots and previs

Use this to turn approved rows of `shot-plan.csv` into generation jobs, and to build a previs for shots that words cannot control. Grades and sources: [how to read these guides](session-and-budget.md#how-to-read-these-guides).

Film-Ai does not change the story. A missing or impossible shot goes back to Director.

## Build it instead of generating it

Do this before grouping. Some rows of the plan should never reach a video model:

| The shot is | Do this |
| - | - |
| A title, chart, map, counter, logo or product screen with exact content | Leave it out of the job. YS Director builds it locally with its `motion-graphics.md` guide, at no credits |
| A generated shot with words over it | Generate the shot **without** the words. Ask Director where they will sit, and keep that area calm in the prompt |
| A real sign or label inside the place | Generate it blank or out of focus, and add the approved artwork in the edit |

Tell the owner which rows you took out and what that saves, using a live estimate if you give a number. `method` belongs to Director's shot plan, so propose the change there.

Grade: Official workflow for not relying on generation for exact text ([Seedance 2.5 guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides)). Trial for a transparent title over a finished take, done once on the Proof clip. Hypothesis for the rest.

## Group shots into a job

1. Take neighbouring shots that share a place, light and characters.
2. Add their lengths, then add `setup_seconds` for footage you pay for and cut away: an opening shot and [a margin for every shot](#give-every-shot-a-margin).
3. Compare the total with the model's limit. `preflight.py` does the same check.
4. Too long? Move the last shots to a second job. **Split at a cut, never inside a continuous move.**
5. Too many events for the seconds? Split as well, even when the length fits.

**Example.** Shots of 14, 9 and 8 seconds plus 2 seconds of setup make 33. A 30-second model refuses that. Send the first two with setup (25), and the third alone. If the third continues the same camera move, the cut is in the wrong place: ask Director for a cut, or use a model with a longer limit.

| Rule | Grade | Source |
| - | - | - |
| Group by the model's limit and split the overflow at a cut | Observed | W 0:58:29 |
| Preflight the group, not the single shot | Hypothesis | Script |
| A 2-second wide shot at the start can fix where everyone stands. Log it as `setup_seconds` and set `spatial_control` to `contact_frame` | Observed | W 1:07:21 |
| One action and one camera move per shot | Observed | Skill: Film Scene Plan |
| In a take of three long shots, make the last one the shortest and give it an action. Long last shots tended to freeze | Observed failure | Skill: Film Scene Plan |
| Start each shot in the state the previous one ended in, and write that state out | Observed | Skill: Seedance Shot Prompt |
| Do not make the story depend on the left or right hand. A clean take used the wrong one twice | Observed failure | W 4:23:35, 4:24:56 |
| Keep each side of the place on the same side of the frame across cuts | Observed | W 4:19:31 |

A second job does not remember the first. Attach the same elements and describe the starting state again.

## Give every shot a margin

The model never sees `setup_seconds`. It sees only the ranges in the prompt, and it fills all of them with story. A spare second that is not shared out does not come back as footage you can trim.

1. Give each shot a range of its planned length plus about half a second. A shot whose range equals its plan can come back too short.
2. Add the margins up and count them in `setup_seconds`. If the job allows whole seconds only, round up.
3. Finish the action before the range ends, then say what holds: "She has turned to the wall and stands still."
4. When the take comes back, compare each shot's real length with the plan before you judge it.

| Shot in Proof, at 24 fps | Plan | Range in the prompt | Came back |
| - | - | - | - |
| S01 | 72 frames | 72 | 68, too short |
| S02 | 60 | 72 | 69 |
| S03 | 84 | 96 | 104, but the action ended in the last frames |

Grade: Trial. One clip on `happy_wan`, where the two cuts came 4 and 7 frames early. Half a second (12 frames) is our choice, a little more than that. That ranges are not exact cut points is Official workflow for Seedance 2.5 ([guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides)).

## Choose the cheapest control that works

| Problem | Use | `spatial_control` | Grade | Source |
| - | - | - | - | - |
| None. Words are enough | Prompt only | `none` | Hypothesis | Cheapest first |
| People stand in the wrong places | Wide opening shot | `contact_frame` | Observed | W 1:07:21 |
| The camera path keeps failing | Path drawn on a top-down map, given to the planning agent | `map` | Observed | W 1:05:59 |
| Camera and people move together in a complex way | Previs | `previs` | Observed | W 1:04:37 |

`spatial_control` belongs to Director's shot plan. Propose a change, do not make it silently.

**Storyboards go to the planning agent, not to the video model** (Observed, W 4:09:50). The agent turns the drawing into shot rows and prompt text. The Seedance 2.5 guide also allows a simple grid as a model reference, up to 15 panels, with its reading order stated ([guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides), read 2026-12-22). Use that as a second choice.

## Previs

Order: **build, review, fix, render, approve, generate.** Approval comes before any paid video. In the workshop the first version had a wrong travel direction, a slow transition and a camera too close, and all three were fixed at no video cost (Observed, W 4:36:14, 4:45:37).

**First choice:** `/3d-jutsu`, confirmed live on 2026-12-22. Building and rendering spend no credits there. Its AI image and AI video tools do, so never call them from inside the workflow without a reserved job.
**Fallback:** local Blender.

**Know its limit before you promise a clip.** The workflow gives each operation about five minutes and calls an MP4 a stretch goal. Prove the motion with stills first. Then render a short range, small and in the simplest render engine. If it still times out, export the `.blend` and render it locally (Official workflow, Live: `/3d-jutsu` animation guide).

### Build it so the model can read it

| Rule | Grade | Source |
| - | - | - |
| One simple camera move per shot. Break at transitions. A seamless opening transition confused several takes | Observed failure | W 5:06:58 |
| Give each lead a plain figure in its own flat colour, and list which colour is who | Observed | Skill: Previz to Film |
| Use a plain grey floor with a thin grid. A realistic ground tends to be copied into the film | Observed failure | Skill: Previz to Film |
| Do not model dust or debris as blocks. Describe effects in words | Observed failure | Skill: Previz to Film |
| Leave out path lines, axes and camera outlines. The vendor asks for this in detailed blockouts | Official workflow | [Seedance 2.5 guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides) |
| Coloured lines in a previs were what spoiled the workshop's mountain shot | Hypothesis | W 5:10:25. He guessed this and never reran it |

### Approve it

A person checks, in this order: number and time of cuts, travel direction, camera distance, hardest camera move, where each figure stops. Write the approval and the file version in `evidence` in the shot plan, through Director.

### Send it

- Upload the approved clip and attach it as a **video reference**, not as a start frame.
- Say what to take from it and what to ignore: see [previs in the prompt](prompt-grammars.md#previs-in-the-prompt).
- Do not also attach footage of the person who acted the move. The face in it competes with your character (Observed failure, Skill: Previz to Film).
- Check adherence on every take. An approved previs did not guarantee it (Observed failure, W 5:06:58).

### The previs shares its seconds

All video references in a job count toward one total. On a model with a 30-second total, an 18-second previs leaves 12 seconds for every Video ID together. If that is not enough, in this order:

1. Use an image sheet for characters without a line.
2. Trim the Video ID to the part that is needed.
3. Split the job at a cut and trim the previs to match.

Grade: Hypothesis, from the official totals. Current values are in `specs/models.json`, and preflight adds them up.

## Hand over to the prompt

Continue only when each job has its shot IDs, seconds per shot, setup seconds, elements, sides of the frame, first and last state, and an approved previs if one is used. If a shot row has an empty cell, the shot is not ready (Observed, W 0:57:09).
