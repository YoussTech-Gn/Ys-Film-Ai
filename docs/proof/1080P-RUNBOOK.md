# 1080p run: the plan

**Status: run on 2026-12-24 for 88 credits. [The result](1080P-RESULT.md).** The rest of this page was written before any spending, so that the result could not move the goal. It is unchanged.

The same scene as [the first paid run](RESULT.md), now as a 1080p final. It answers three questions:

1. Does the guard let a real paid job through once, and does it read the real answer?
2. Does a repair that changes one thing fix the defect it was made for?
3. Does `reconcile` agree with the account?

The files are ready in the folder [1080p](1080p/production-contract.json). The three reference pictures are the crops of the first run. They are in the owner's Higgsfield library as `odile.png`, `watch.png` and `shop.png`, and not in this repository. Save them in `1080p/refs/` so that the log can keep their hashes.

## What it costs

One take of 11 seconds was quoted at 44 credits on 2026-12-24, with the three references attached. One take and one repair are 88. **Quote again before the owner sets the cap.** Eleven seconds are the 9 planned ones plus [a margin of half a second per shot](../../ys-film-ai/references/shots-and-previs.md#give-every-shot-a-margin), rounded up.

## Steps

1. The owner approves this page and sets `credit_cap`. Nothing below happens before that.
2. Turn on the guard, open a new session, take one estimate. `guard.py status` must say `guard`. If it does not, stop: the first question cannot be answered.
3. Preflight, quote with the `quote_ref`, reserve, submit, send. The owner answers the guard's question about the new cap.
4. Save the raw answer of the paid call. It is the first real one, and `guard.py` was written without having seen it.
5. Measure the file, judge each shot against the reject criteria in `shot-plan.csv`, and fill in `take-log.csv`.
6. If a shot has a defect that a trim does not solve: one repair, with `repairs` in the request. If nothing is wrong, do not buy a repair to have one. Question 2 then stays open.
7. Read the account's transactions, run `reconcile`, and save its output.

## Pass or fail

| Check | Pass | Fail |
| - | - | - |
| Guard | Each paid call matches one reserved job, and the provider's id is in the log without typing it | A paid call without a reserved job, or an id the guard could not read |
| Money | `reconcile` ends with exit 0 and the total is within the cap | Any problem it lists |
| Size | The file measures 1920x1080 at 24 fps | Anything else |
| Length | S01 has at least 72 usable frames, S02 60 and S03 84 | One shot is shorter |
| Picture | Every shot passes its reject criteria | One does not. In the first run it was S02: the second hand started too early |
| Repair | The named defect is gone, no new one came, and one input changed | The defect is back, or a new one came |

A failed check is a result and gets published. It is not a reason for a third take.

## Stop at once

- The guard is not running, or it refuses and the reason is not understood.
- The live quote is higher than the one the owner approved.
- A call times out. Follow [after a timeout](../../ys-film-ai/references/session-and-budget.md#after-a-timeout) and do not send again.
- One take and one repair are done, whatever they look like.

## What the result may claim

One scene, one model, one or two takes. It can show that the loop works at 1080p. It cannot show that `happy_wan` is good, that repairs usually work, or that working this way is cheaper than by hand.
