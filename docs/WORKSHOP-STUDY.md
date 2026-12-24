# Workshop study: changes for Ys-Film-Ai

Studied 2026-12-22 from the full transcript (0:34:41 to 5:51:58). The main study and the time-stamped table are in the Ys-Director repo: [study](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/WORKSHOP-STUDY.md) and [table](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/WORKSHOP-REFERENCE-TABLE.md). Plan discussed: [UPGRADE-PLAN.md](archive/UPGRADE-PLAN.md).

## 1. The ledger must count jobs, not shots

The plan writes paid jobs into `take-log.csv`, which has one row per shot. The workshop's main scene was one 18-second job holding **seven shots** (4:23:19), later mixed with a second job shot by shot (4:28:18).

At 1 credit per second, that job costs 18. Repeated on seven rows it becomes 126, and the credit cap would stop real work.

- `ledger.py` writes `job-log.csv`, one row per paid request, with `cost`, `status`, `expires_at` and `setup_seconds`.
- `take-log.csv` points to it with `job_id` plus the source frame range of each shot.
- Cost per *usable* second = job cost ÷ seconds of its shots marked `selected`.
- A request for four takes is four jobs if the provider returns four job IDs. Reserve the total before sending.

**Tests:** seven shots in one job count once. One job can hold both selected and rejected shots. Four takes reserve four times one quote.

## 2. Preflight additions

- Generation length = shots **plus** `setup_seconds`. Check that total against the model limit.
- If the shots do not fit, split at a cut, never inside a continuous move (0:58:29).
- One generation can hold several shots, so check the planned group, not single shots.

## 3. Asset rules missing from the plan

| Rule | Grade | Evidence |
| - | - | - |
| Edit from the original image, one pass. Five chained edits ruined the texture. Record `parent` and `edit_depth`, and warn above 1 | Observed, shown on screen | 0:50:55, 0:51:38 |
| A new outfit starts from the original face, not from the finished sheet | Observed | 2:40:39 |
| Fix a location defect in the editor, then mask only that area onto the original | Observed | 0:42:46 |
| Cast in two steps, face then outfit, many cheap options, a person picks | Observed | 1:42:58, 1:54:52 |
| Before a scene, run one short test of character plus location. He used 8 s and two shots. Judge consistency only | Observed | 2:54:20, 3:05:45 |
| An object with moving parts gets its own reference video | Observed | 1:05:18 |
| After saving an element, confirm it is the video and not the sheet. He saved the wrong one first | Observed failure | 2:34:27 |

## 4. Previs: approve before rendering

The first grey-box version had the bike going the wrong way, a slow transition and a camera too close. All three were fixed in the previs, before any video was generated (4:45:37). So the previs needs its own approval step: *build, review, fix, render, then generate*.

A good previs still did not guarantee the take. Several takes followed it poorly (5:06:58), so the adherence check stays.

## 5. Agent editing: a narrow brief

His request mixed four jobs: trim, speed ramps, sound and music. The result had unwanted slow motion, an extra frame and missing frames (5:22:37). Give one job at a time, work on a **copy** of the timeline, check every cut, and do sound last. He would edit a scene this short himself (5:15:09).

## 6. Prompt request template

The order he uses when asking the LLM for a video prompt (1:10:48): model, number of shots, seconds per shot, tagged characters and place, action, line in quotation marks, tone. For acting on HappyWan, give the reason for the emotion, not the muscles (4:11:46).

## 7. Corrections to our own audit

- The masked location fix is at **0:42:46**. `AUDIT.md` said 1:43.
- The remark that Seedance 2.5 lessons should not become fixed rules is at **2:30:01**. `AUDIT.md` said 2:29:03.

Both were fixed at the time.

## Limits

Captions only, no picture. Nothing was generated and no code was changed. Model behaviour above is one presenter's experience on one day.
