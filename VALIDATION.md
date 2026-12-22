# Validation for 2.0.0

Checked on 2026-12-22 on Linux. The tests and the dry run spent no Higgsfield credits. One paid scene was generated afterwards.

## Tests

`python -m unittest discover -s tests` from the `ys-film-ai` folder: 54 tests pass on each of Python 3.10.20, 3.11.18, 3.12.3 and 3.13.18. They also pass on 3.13 with FFmpeg off the PATH. The scripts make no network calls.

The two tests that failed in earlier versions checked the media tools of YS Director. They were removed here together with those tools. YS Director 5.0.0 contains the corrected ones.

## Dry run

With an invented quote of 7 credits per take, and nothing sent:

| Step | Result |
| - | - |
| `init_project.py` with a shot plan in the old 4.0.0 format and no cap | Project created |
| `preflight.py` on two shots, two takes | PASS, with a warning that there is no cap |
| `ledger.py quote` | Two jobs recorded, 14 credits in total |
| `ledger.py reserve` without a cap | Refused |
| `ledger.py reserve` after a cap of 20 was set | Both jobs reserved, 6 credits left |
| YS Director's `validate_contract.py` on the project | PASS |

## One paid scene

Three shots in one 10-second `happy_wan` job at 480p, with five kinds of reference pictures. Details: [result](docs/proof/RESULT.md).

| Check | Result |
| - | - |
| Spending | 16.49 credits under an approved cap of 33. Seven paid jobs, one of them a repeat |
| Job log against the account | Equal: seven transactions, and the balance fell from 1001.47 to 984.98 |
| Shots marked `usable` | 3 of 3. S02 has a known timing defect that waits for the owner's decision |
| Final delivery | Not made. 480p is a test, and nothing was run at 1080p |

One scene on one model is weak evidence. The pilot was never paid for, so this does not show that the skill beats working by hand.

## Package

- `SKILL.md` has 86 lines and its description has 582 characters. The [Agent Skills specification](https://agentskills.io/specification.md) allows 1,024.
- All relative links and anchors in the package, `README.md` and `MIGRATION.md` resolve.
- A search found no stored price and no personal drive path in the package.
- The contract schema is identical to the one on YS Director's 5.0.0 release branch.

## Not tested

- A final at 1080p, a second model on the same shot, drafts that expire, and a real timeout.
- Everything on Windows. From the `ys-film-ai` folder: `py -3 -m unittest discover -s tests`
- Whether the skill activates on the right requests in Claude Code or Codex.
- Whether Seedance on Higgsfield accepts a start or end frame together with references.
