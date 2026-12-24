# Validation for 2.4.0

Version 2.4.0 changes when the skill starts by itself, adds a test for that, and can be installed as a Claude Code plugin. It also corrects the guard after its first real paid job.

| Check | Result |
| - | - |
| Which skill starts, Claude Code | On Windows, 2026-12-24, Claude Code 2.1.346 with `claude-opus-5-5`, the 15 requests of [cases.json](evals/routing/cases.json), three tries each. **2.4.0: 15 of 15 cases, 45 of 45 tries.** 2.3.0 on the same day: 14 of 15. It missed the case the new description was written for, the prompt for an approved picture, in two of three tries |
| Which skill starts, Codex | **Incomplete, and not good so far.** codex-cli 0.173.0, model not recorded. Six cases gave a result and three failed: both prompt requests and the delivery check. Codex opened YS Film AI together with YS Director there, in 8 of 9 tries. Codex has no skill tool, so the test counts reading a `SKILL.md`, and reading both may be a comparison. The other nine cases ended in an error whose cause is unknown. Codex also loaded the owner's own MCP servers, so this test was not isolated |
| Plugin | On Linux, 2026-12-24, Claude Code 2.1.358: `claude plugin validate --strict` passes, and it installs from a local copy of this repository |
| 1080p run | Two paid takes on Windows, 2026-12-24, 88 credits. Guard, log and account agree. The picture failed and so did the repair: [the result](docs/proof/1080P-RESULT.md) |
| Unit tests | 113 pass: the 109 from 2.3.0 and 4 for the corrections of the guard |
| Guard with scripted calls | On Linux, 2026-12-24, Claude Code 2.1.358: all six checks pass. The fake server now answers in words, like the real one |

The guard is not part of the plugin. It watches one contract that the owner names, so `guard.py install` stays the only way to turn it on.

## Checked for 2.3.0

Version 2.3.0 adds `ledger.py reconcile` and the `repairs` check in preflight. No credits were spent on it. **Neither has been used on a paid job sent with this version.** The next paid test is [planned with its pass and fail rules](docs/proof/1080P-RUNBOOK.md) and has not been run.

| Check | Result |
| - | - |
| Unit tests | 109 pass: the 82 from 2.2.0, unchanged, and 27 for the two new checks |
| `reconcile` on real charges | The log of the [first paid scene](docs/proof/RESULT.md) against the account, read on 2026-12-24: all seven charges found, 16.49 credits on both sides. It ends with exit 2, because that log holds no sending times |
| Guard with scripted calls | On Linux, 2026-12-24, Claude Code 2.1.358, `python evals/guard/run.py --scripted`: all six checks pass again with the changed `guard.py` |
| Free 1080p estimate | Taken on 2026-12-24 with the three real references attached. The answer has the same form as without them |

That a charge appears within 15 minutes of sending is an assumption. In the 1080p run both charges came about 18 seconds after sending. If a model is charged when it ends, a slow job will be reported as a problem by mistake.

## Checked for 2.2.0

Version 2.2.0 adds the guard, `scripts/guard.py`, and links each quote to the live estimate it came from. No credits were spent on it. **No paid job has been sent through the guard yet**, so the real answer of a generation call has not been seen.

| Check | Result |
| - | - |
| Unit tests | 82 pass: the 57 from 2.1.1, unchanged, and 25 for the guard. GitHub runs them on Linux, Windows and macOS with Python 3.10 and 3.15 |
| Live estimates | Read on 2026-12-24. The answer holds the exact price and the `quote_ref` together, which is what the guard reads |
| Claude Code with a real model | On Windows, 2026-12-24, Claude Code 2.1.346, a fake server that logs each call. Without the guard the call reached the server. With it, one reserved job passed once and its id was recorded, and these did not reach the server: raw settings, a second send, a call under a new cap, and any call when the guard script was missing |
| Claude Code with scripted calls | On Linux, 2026-12-24, Claude Code 2.1.358, `python evals/guard/run.py --scripted`. The same checks pass, and two more: a new cap also stops the call in `bypassPermissions` mode, and after the owner's yes the call goes through and the cap is recorded. A script gave the yes. Nobody has clicked it in the app yet |
| Codex | Not tried. The rules come from its [documentation](https://learn.chatgpt.com/docs/hooks), read on 2026-12-24 |

The account's transaction list shows a name, an amount and a time, but no job id. Matching it to the log was done by hand until 2.3.0.

## Checked for 2.1.1

Version 2.1.1 changes guides only: which shots to build instead of generating, and how to place a title over a take. The scripts and tests are the same as in 2.1.0. All 57 tests were run again on 2026-12-22 on Linux with Python 3.13.18 and pass. No credits were spent. Everything below was checked on 2.1.0 or earlier.

## Checked for 2.1.0

Checked on 2026-12-22 on Linux, and later the same day [on Windows](#windows-added-after-the-release). The tests and the dry run spent no Higgsfield credits. One paid scene was generated afterwards, with 2.0.0. Version 2.1.0 applies its findings and spent nothing, so its new advice has not been tried on a paid scene: [what changed and why](docs/proof/FOLLOW-UP.md).

## Tests

`python -m unittest discover -s tests` from the `ys-film-ai` folder: 57 tests pass on each of Python 3.10.20, 3.11.18, 3.12.3 and 3.13.18. The scripts make no network calls.

The two tests that failed in earlier versions checked the media tools of YS Director. They were removed here together with those tools. YS Director 5.0.0 contains the corrected ones.

## Windows, added after the release

Run on 2026-12-22 on the owner's PC from the release tag, with Python 3.11.9: all 57 tests pass. No Higgsfield credits were spent.

With both skills in an isolated folder, Claude Code listed them. Of 8 requests, each tried once, 7 activated the expected skill, or neither when neither fits. The miss: a request to write a prompt for an approved picture activated YS Film AI instead of YS Director. One try each is limited evidence. Codex was not tested.

## Dry run

Done with 2.0.0. With an invented quote of 7 credits per take, and nothing sent:

| Step | Result |
| - | - |
| `init_project.py` with a shot plan in the old 4.0.0 format and no cap | Project created |
| `preflight.py` on two shots, two takes | PASS, with a warning that there is no cap |
| `ledger.py quote` | Two jobs recorded, 14 credits in total |
| `ledger.py reserve` without a cap | Refused |
| `ledger.py reserve` after a cap of 20 was set | Both jobs reserved, 6 credits left |
| YS Director's `validate_contract.py` on the project | PASS |

Repeated with 2.1.0 on a copy of the paid project, with the cropped pictures as references and nothing sent:

| Step | Result |
| - | - |
| `quote` with `path` beside each element | Path and SHA-256 of all three crops in the log |
| `quote` without `path` | Recorded, with a note naming the three elements that have no file |
| `reserve`, then `release` | Credits free again. `summary` counts `released` apart from `failed` |
| YS Director 5.0.1's `validate_contract.py` | PASS, with one warning per `released` row |

## One paid scene

Three shots in one 10-second `happy_wan` job at 480p, with five kinds of reference pictures. Details: [result](docs/proof/RESULT.md).

| Check | Result |
| - | - |
| Spending | 16.49 credits under an approved cap of 33. Seven paid jobs, one of them a repeat |
| Job log against the account | Equal: seven transactions, and the balance fell from 1001.47 to 984.98 |
| Shots that can be used | 3 of 3. S02 has a known timing defect, which the owner accepted |
| Final delivery | Not made. 480p is a test, and nothing was run at 1080p |

One scene on one model is weak evidence. The pilot was never paid for, so this does not show that the skill beats working by hand.

## Package

- `SKILL.md` has 96 lines and its description has 582 characters. The [Agent Skills specification](https://agentskills.io/specification.md) allows 1,024.
- All relative links and anchors in the package, `README.md` and `MIGRATION.md` resolve.
- A search found no stored price and no personal drive path in the package.
- The contract schema is identical to the one on YS Director's 5.0.0 release branch.

## Not tested

- A final at 1080p, a second model on the same shot, drafts that expire, and a real timeout.
- Installation and activation in Codex.
- Whether Seedance on Higgsfield accepts a start or end frame together with references.
