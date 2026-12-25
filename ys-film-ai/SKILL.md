---
name: ys-film-ai
description: "Turn an approved shot plan into generated takes through Higgsfield within a credit limit, with every paid job recorded once. Use inside a generation project: to start one, group planned shots into jobs, prepare character, location or voice references, build a previs, write the Seedance, HappyWan, Muse Video or Seedream prompt of a job that will be quoted and sent, check and quote a request, track credits, drafts and timeouts, repair a paid take, or hand takes back for editing and QC. Not for a prompt on its own, such as one for an approved picture, nor for story, creative direction, shot design, titles and motion graphics, choosing the final take, technical QC or delivery review. Those belong to YS Director."
metadata:
  author: YoussTech
  version: "2.4.0"
---

# YS Film AI

Take shots someone has already approved and return takes that can be used, at a known cost. The value is control: which asset version was used, what each job cost, when a draft expires, and why a retry changed one thing.

**Status: tried on one paid scene, at 480p and at 1080p, which is weak evidence.** The guard let two 1080p jobs through once each and the log matched the account. One shot kept the same timing defect in all three takes, and the one paid repair failed. No second video model, expiring draft or real timeout has been tried. Vendor limits were read on the dates given. Say so when it affects a decision.

## Borders

| Film-Ai does | Film-Ai does not |
| - | - |
| Plan jobs, prepare references, write prompts, record spending | Change story, brand, claims or rights. Propose the change to Director |
| Set `rejected` or `usable` on a take | Set `selected` or `waived`. Director's take audit or the person in charge does |
| Report what it saw in a take | Claim technical QC. Without Director's `qc_media.py` result, technical QC is UNVERIFIED |

[YS Director](https://github.com/YoussTech-Gn/Ys-Director) is a separate skill. If it is not installed, do your part, mark creative approval as missing, and name the open checks. For a request that is only planning, review or QC, say that it belongs to YS Director.

## Guard mode and ledger mode

| Mode | What stops a wrong paid call |
| - | - |
| Guard | `guard.py` runs as a hook. It reads the price from the live estimate and lets a call through once, only for a job you reserved and submitted |
| Ledger | Nothing but you. The log refuses to reserve over the cap, but it cannot stop a call |

Run `python scripts/guard.py status CONTRACT` after the first live estimate. Say which mode is active before the first paid job. In ledger mode, offer to [turn the guard on](references/session-and-budget.md#turn-the-guard-on), and go on if the owner declines. Never edit the guard's settings, its `.guard.json` file or the cap to get past a refusal. Do what the refusal says, or ask the owner.

## Before any credit is spent

1. A request to start is not approval to spend. Only the owner sets `credit_cap`, in the contract.
2. Get live estimates for **every** planned job, references included. Record them with `quote` and add up the totals it prints. Show the owner that sum and, beside it, the room you want for repeats, then ask for a cap.
3. Without an approved cap, stop after this free preparation.
4. An estimate made before the references exist is provisional. Quote again with the real references before reserving, and reserve only the new job ids.
5. When comparing two models, use the hardest shot. First check that the full-length price of either winner fits under the cap.
6. A real face or voice needs `rights: consented` and a `rights_ref` before upload.
7. Never state a price from memory, a file or a web page. Only a live estimate counts.

## Work in this order

Open one guide per step, when you reach it.

| Step | Do | Guide |
| - | - | - |
| 1. Check the contract | Run `summary` and `due`. Settle `submitted` and `unknown` jobs first. No contract yet: [start a project](#start-a-project) | [Session and budget](references/session-and-budget.md#start-of-session) |
| 2. Prepare references | Make characters, places, props and voices, and get a person's approval. Each is a paid job and goes through steps 5 to 9 | [Assets](references/assets.md) |
| 3. Plan the group | Take out shots that [should be built, not generated](references/shots-and-previs.md#build-it-instead-of-generating-it). Put neighbouring shots into one job, split at a cut, choose the cheapest spatial control | [Shots and previs](references/shots-and-previs.md) |
| 4. Write the prompt | Use the grammar of the chosen model and save the prompt as a file | [Prompt grammars](references/prompt-grammars.md) |
| 5. Preflight | `FAIL`: change the plan. `UNVERIFIED`: look it up live | [One paid job](references/session-and-budget.md#one-paid-job-start-to-end) |
| 6. Quote | Take a live estimate for one take, then record it with its `quote_ref` | Same section |
| 7. Reserve | Hold the credits for every take you will send now, before sending the first. Repeats stay unreserved | Same section |
| 8. Submit | Mark the job as submitted, **then** send the `quote_ref` and nothing else, then check that the provider's id is in the log. While it runs, [do other work](references/session-and-budget.md#while-a-job-runs) | Same section |
| 9. Record | Enter the credits really charged. At the end of a session, [compare the account with the log](references/session-and-budget.md#compare-the-account-with-the-log). Then add one row per shot to `take-log.csv` | [Log first](references/take-repair.md#log-first-then-judge) |
| 10. Repair | Reuse, trim or crop first. Otherwise change one thing and name the old job in `repairs`. After two repeats, switch method | [Take repair](references/take-repair.md) |
| 11. Hand back | Return the files, the logs, known defects and every UNVERIFIED point | [Post and handoff](references/post-handoff.md) |

After a timeout, run `unknown` and look for the job. Do not send it again: [after a timeout](references/session-and-budget.md#after-a-timeout).

An official workflow such as `/character-sheet` can send several paid jobs by itself. Quote and reserve all of them first: [jobs outside the snapshot](references/session-and-budget.md#jobs-outside-the-snapshot).

## Start a project

Scripts need Python 3.10 or newer and nothing else. Run them from this skill folder, or use full paths. On Windows use `py -3` in place of `python`.

```text
python scripts/init_project.py PROJECT_FOLDER --project-id my-film --fps 24 --profile vertical.json --shot-plan shot-plan.csv
```

- `--profile` is the delivery profile. Use the one Director prepared. Without Director, write one from the receiver's specification. Preflight needs at least the picture size, for example `{"width": 1080, "height": 1920}`.
- `--shot-plan` is Director's approved plan. The script does not check approval, so read the `approval` column and ask if it is empty. Without it the project gets an empty plan, and the output says that creative approval is missing.
- `--credit-cap` only with a limit the owner approved. It can be added to the contract later.
- Nothing is overwritten. If a project file already exists, the script stops.

## Scripts

They read and write local files only and never call Higgsfield. You make the live calls and pass the results in.

| Script | Use | Exit codes |
| - | - | - |
| `init_project.py` | Create the contract, plan and logs | 0 created, 1 refused |
| `preflight.py` | Check a planned request against the model limits, the plan, consent and the delivery size | 0 pass, 1 fail, 2 unverified |
| `guard.py` | `install` and `status` of the hook, `approve-cap` for the owner | 0 done, 1 refused, 2 not seen running |
| `ledger.py` | `quote`, `reserve`, `release`, `submit`, `complete`, `fail`, `unknown`, `resolve`, `refund`, `due`, `summary`, `reconcile` | 0 done, 1 refused, 2 unverified |

`--help` lists the request fields and the order of the ledger steps. Change `job-log.csv` only through `ledger.py`.

`specs/models.json` is a dated snapshot of limits and holds no prices. The live catalog wins. Rules in the guides carry a grade. Do not present a Trial or a Hypothesis as a fact.

## Report

Give, in this order: what is ready to use, what it cost and what is left under the cap, what failed and the one change you propose, drafts about to expire, and what is UNVERIFIED. Ask for one decision at a time.
