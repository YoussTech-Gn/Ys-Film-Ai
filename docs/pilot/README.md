# Pilot: the stopped watch

**Status:** prepared, waiting for the owner's approval of the scene, the total and the cap. No credits spent.

A watch repairer restarts a dead pocket watch, and every other clock in the shop stops. Three shots, 9 s, 16:9, 1080p, 24 fps. The character is fictional.

- Contract: `production-contract.json`. It has no `credit_cap` yet, so `ledger.py` refuses every paid job.
- Shots and reject criteria: `shot-plan.csv`, column `risk`.
- Planned requests: `requests/`. Prompts: `prompts/`.
- `prompts/01-face.md` to `03-sheet.md` are written when the job runs, because the official `/character-sheet` workflow (version 2.0) builds each prompt from its own text and the picture before it.

## Live quotes, 2026-12-22

Each number came from a Higgsfield estimate call without reference images, because the references do not exist yet. Every job is quoted again, with its references, before it is reserved.

| Request | Model | Setting | Jobs | Credits |
| - | - | - | - | - |
| 01 face | `soul_2` | 3:4, 2K | 1 | 0.12 |
| 02 outfit | `seedream_5_5` | 3:4, 2K | 1 | 1.5 |
| 03 character sheet | `gpt_image_2_6` | 16:9, 2K | 1 | 1.75 |
| 04 watch | `seedream_5_5` | 16:9, 2K | 1 | 1.5 |
| 05 shop | `seedream_5_5` | 16:9, 2K | 1 | 1.5 |
| 06 hardest shot S02 | `happy_wan` | 480p, 4 s | 1 | 4 |
| 07 hardest shot S02 | `seedance_2_5` | 480p draft, 4 s | 1 | 12 |
| 08 three shots grouped | `happy_wan` | 480p, 10 s | 2 | 20 |
| 09 three shots grouped | `happy_wan` | 1080p, 10 s | 1 | 40 |
| **Planned total** | | | **10** | **82.37** |
| Left for repeats under a cap of 100 | | | | 17.63 |

Balance before the pilot: 1001.47 credits.

The final uses `happy_wan` even if Seedance does better on S02. The same 10 s at 1080p was quoted at 160 credits on `seedance_2_5`, which is over the cap. The comparison informs the skill, not this final.

## Order

1. References 01 to 05. Check each before using it.
2. The hardest shot on both models. If both fail, simplify S02 before paying for the group.
3. The grouped request at 480p. Give each shot its own verdict.
4. The 1080p request, only if a grouped test shows that all three shots can work.

## Findings so far, for `FINDINGS.md`

- `preflight.py` fails without `credit_cap`, and `ledger.py quote` runs preflight. A quote can therefore not be logged before the owner approves a cap, although the owner needs the quote to choose one. The plan was checked on a temporary copy with a cap of 100.
- `soul_2` and `gpt_image_2_6`, which the official character workflow uses, are not in `specs/models.json`, so preflight returns UNVERIFIED for both.
