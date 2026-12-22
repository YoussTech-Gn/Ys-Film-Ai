# Proof run: the stopped watch, with skill 2.0.0

**Status:** run on 2026-12-22. The owner approved a cap of 33 credits. 16.49 were spent. The result is in [RESULT.md](RESULT.md); this page is the plan as it was quoted.

Same scene, shots, reject criteria and delivery profile as [the pilot](../pilot/README.md): `shot-plan.csv` and `film-16x9.json` are unchanged copies. The pilot was never paid for, so there is no earlier result to compare with. The ready check of P11 therefore fails as written. This run can only show whether the skill works on a paid scene, not whether it beats the hand-run version.

## Live quotes, 2026-12-22

Taken without reference images, so they are provisional. Quote again once the references exist.

| Request | Model | Setting | One take | With one repeat |
| - | - | - | - | - |
| 01 face | `soul_2` | 3:4, 2K | 0.12 | 0.24 |
| 02 outfit | `seedream_5_5` | 3:4, 2K | 1.5 | 3 |
| 03 character sheet | `gpt_image_2_6` | 16:9, 2K | 1.75 | 3.5 |
| 04 watch | `seedream_5_5` | 16:9, 2K | 1.5 | 3 |
| 05 shop | `seedream_5_5` | 16:9, 2K | 1.5 | 3 |
| 06 three shots in one job | `happy_wan` | 480p, 10 s | 10 | 20 |
| **Total** | | | **16.37** | **32.74** |

These 12 jobs were quoted before the owner chose. The current state is in `job-log.csv`.

- Smaller: 04, 05 and S02 alone on `happy_wan` (480p, 4 s, 4 credits) cost 7, or 14 with one repeat each. It leaves out grouping, the character and continuity.
- Larger: the pilot's own plan costs 82.37 again at today's quotes. It adds a two-model comparison and a 1080p take.

## Where `SKILL.md` was not enough

- It asks for an approved shot plan. The pilot's plan says `pending` in `approval` for every shot, and no script stops on that.
- `prompts/01-face.md` to `03-sheet.md` did not exist when they were quoted, and `quote` accepted their paths without a warning. The `/character-sheet` workflow writes each prompt when its picture is made.
- HappyWan's own guide calls hands and small objects in close-up a weak spot, which is what S02 shows. The skill has the fact but no step that applies it when the model is chosen.

These are for a later change. This part does not edit the skill.
