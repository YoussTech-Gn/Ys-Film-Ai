# Validation for 2.0.0

Checked on 2026-12-22 on Linux. No Higgsfield credits were spent and no video was generated.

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

## Package

- `SKILL.md` has 86 lines and its description has 582 characters. The [Agent Skills specification](https://agentskills.io/specification.md) allows 1,024.
- All relative links and anchors in the package, `README.md` and `MIGRATION.md` resolve.
- A search found no stored price and no personal drive path in the package.
- The contract schema is identical to the one on YS Director's 5.0.0 release branch.

## Not tested

- **The workflow on a paid scene.** The pilot was prepared and priced, but the owner chose not to run it. See [the findings](docs/pilot/FINDINGS.md).
- Everything on Windows. From the `ys-film-ai` folder: `py -3 -m unittest discover -s tests`
- Whether the skill activates on the right requests in Claude Code or Codex.
- Whether Seedance on Higgsfield accepts a start or end frame together with references.
