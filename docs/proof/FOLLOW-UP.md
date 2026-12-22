# What became of the nine points

Reviewed on 2026-12-22 against the code, the pictures, the clip and current vendor pages. No credits were spent. Seven points were applied as written. Points 3 and 6 were changed first, because the evidence says something slightly different.

| # | Point | Decision | Where |
| - | - | - | - |
| 1 | Repeats reserved in advance point to the old prompt | Applied. Takes of the same prompt that are sent together are still reserved together | `session-and-budget.md` |
| 2 | A job never sent ends as `failed` | Applied: new command `release` and status `released`. `fail` now refuses a job that was never sent | `ledger.py` |
| 3 | A short exclusion for places | **Changed.** See below | `prompt-grammars.md`, `assets.md` |
| 4 | Look for a free crop first | Applied, with a check that no needed view is lost: the watch lost its side view | `assets.md`, `take-repair.md` |
| 5 | How to send an edited file | Applied, from the live tool descriptions | `assets.md` |
| 6 | Setup seconds are filled with story | **Changed.** See below | `shots-and-previs.md` |
| 7 | The log does not say which file was sent | Applied: `quote` stores each path and its SHA-256 in `settings`. The CSV columns stay the same | `ledger.py` |
| 8 | What to do while a job runs | Applied, with the limits of `jobs_wait` | `session-and-budget.md` |
| 9 | "Never tried on a paid scene" | Applied, also in `README.md` | `SKILL.md` |

## Point 3

The run does not show that describing the wanted state fails. The prompt said "behind it, a closed wall", and that wall is closed in the picture. The window is on the side wall and the second lamp hangs from the ceiling, and the prompt mentioned neither place. The pilot's "no window" prompt was never run, so nothing was compared.

So the first rule is now to describe every visible side and every light source. A short exclusion at the end is allowed for stills, because a host of Seedream 5.5 writes its examples that way. Its effect is marked as a Hypothesis.

## Point 6

The model did not invent use for a spare second. The prompt gave it away: ranges of 72, 72 and 96 frames for plans of 72, 60 and 84. S01 had no margin and came back at 68. S02 and S03 had 12 frames each. The cuts came 4 and 7 frames early.

So the rule is a margin for every shot, not only for short ones, and an action that ends before its range does.

## Still open

- `released` is a new value in a shared interface. YS Director 5.0.1 warns about it and still passes. Adding the word to its `validate_contract.py` removes the warning.
- `job-log.csv` in this folder keeps its eight `failed` rows. It is the record of the run.
- The three gaps listed in [README.md](README.md#where-skillmd-was-not-enough) are not part of the nine and were not changed.
