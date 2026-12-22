# Pilot findings

**The pilot was not run.** The owner declined the spending on 2026-12-22. These findings come from the free preparation only: live catalog reads, live estimates and local checks.

## Script problems

| Finding | Evidence | Suggested change |
| - | - | - |
| A quote cannot be logged before a cap exists, but the owner needs the quote to choose the cap | `preflight.py` fails on a missing `credit_cap`, and `ledger.py quote` runs preflight | Let `quote` record without a cap. Keep the refusal in `reserve`, which already checks it |
| The official character workflow uses models that the snapshot does not know | Preflight returned UNVERIFIED for `soul_2` and `gpt_image_2_6` | Add both to `specs/models.json` |

## Unclear steps

- The plan names `/character-sheet` as one step. Version 2.0 makes three paid pictures for a realistic character (face, outfit, sheet) and asks for approval after the cast, the face and the sheet. The budget must count all three.
- An estimate with references needs their media ids, so a pilot total quoted before the references exist is provisional.

## Quotes seen, 2026-12-22

Only a record of that day, never a price to rely on. Audio on, 16:9, no references attached.

| Model | Setting | Credits |
| - | - | - |
| `happy_wan` | 480p, 4 s / 10 s | 4 / 10 |
| `happy_wan` | 1080p, 10 s | 40 |
| `seedance_2_5` | 480p draft, 4 s / 10 s | 12 / 30 |
| `seedance_2_5` | 1080p, 10 s | 160 |

## What `SKILL.md` must say

1. Get live estimates and show the owner the whole total before asking for a cap.
2. Without an approved cap, stop after the free preparation. A start sentence is not approval to spend.
3. Quote again after the references exist, before reserving.
4. Compare models on the hardest shot, and check that the winner's full-length price fits the cap before the comparison is paid for.

Items 1 and 3 follow from the points above. Items 2 and 4 are judgement, not test results.

## Not learned

These needed the paid run and stay UNVERIFIED:

- whether the logs match the account's real spend
- splitting one grouped job into three takes with separate verdicts, on real output
- cost per usable second and number of retries
- which model handles the hardest shot better
- whether Seedance accepts a start or end frame together with references
