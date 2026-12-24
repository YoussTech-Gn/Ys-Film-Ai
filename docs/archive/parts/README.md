# Upgrade parts

Ys-Director v5.0.0 and Ys-Film-Ai v2.0.0, split into 11 parts that separate threads can carry out. This file and `SHARED-INTERFACES.md` are identical in both repos. Each part file lives only in the repo it changes.

**Status: finished.** All 11 parts were merged and released on 2026-12-22, except the paid pilot in P8, which the owner declined. This page stays as a record. Do not start a part again.

The text below still names the old base branch, `youssagent/project-thread-lbqdyh`. It is not needed any more: everything is on `main`.

## How a part was started

Inside the project: `Start part P1`, or `نفّذ الجزء P1`. To start a whole round: `Start round 1`, or `ابدأ الجولة 1`.
Anywhere else, name the repo and the branch: `Do part P1 from docs/parts on branch youssagent/project-thread-lbqdyh of YoussTech-Gn/Ys-Director`.

## Parts

| Part | Repo | What it does | Needs merged first |
| - | - | - | - |
| **Round 1** | | | |
| [P1](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/parts/P01-director-qc.md) | Ys-Director | Fix the QC false failure, add `--report`, port the review gates and severity rules | none |
| [P2](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/parts/P02-director-contract.md) | Ys-Director | Production contract: schema, example, validator, job and take logs | none |
| [P3](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/parts/P03-director-craft.md) | Ys-Director | Story and take-audit guides, cinematography additions, scenarios | none |
| [P4](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/archive/parts/P04-film-ledger-preflight.md) | Ys-Film-Ai | Credit ledger, preflight, model snapshot | none |
| **Round 2** | | | |
| [P5](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/parts/P05-director-release.md) | Ys-Director | Route the new files in `SKILL.md`, release v5.0.0 | P1, P2, P3 |
| [P6](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/archive/parts/P06-film-project-kit.md) | Ys-Film-Ai | Project starter, pinned schema, drift test | P2 |
| [P7](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/archive/parts/P07-film-references.md) | Ys-Film-Ai | The six reference guides | P3, P4 |
| [P8](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/archive/parts/P08-film-pilot.md) | Ys-Film-Ai | Paid pilot of one short scene. Spends credits | P2, P4 |
| **Round 3** | | | |
| [P9](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/archive/parts/P09-film-release.md) | Ys-Film-Ai | Remove both old copies, write `SKILL.md`, release v2.0.0 | P1, P4, P6, P7. P8 if approved |
| **Round 4** | | | |
| [P10](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/parts/P10-director-vendor-handover.md) | Ys-Director | Move neutral rules out of `higgsfield.md`, delete it | P5, P9 |
| [P11](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/archive/parts/P11-film-proof.md) | Ys-Film-Ai | Repeat the pilot with the finished skill. Spends credits | P8, P9 |

Parts in the same round never edit the same file. A round starts when the pull requests it needs are merged into the base branch.

## Rules for every part

1. Read this file, `SHARED-INTERFACES.md`, your part file, then the plan sections it names in `../UPGRADE-PLAN.md`. The part file wins over the plan where they differ.
2. Work on your own thread's branch, reset to the base: `git fetch origin youssagent/project-thread-lbqdyh`, then `git checkout -B <your-branch> FETCH_HEAD`. Do this only while your branch has no work of its own. If the base branch no longer exists, use `main`.
3. Run the part's **Ready check**. If it fails, stop and name the part that must be merged first. Do not build the missing piece yourself.
4. Change only the files under **Owns**. If another file needs a change, write it in the pull request under "For later parts".
5. The start sentence is the owner's approval to carry out that part. It does not approve spending credits, merging, or anything outside the part.
6. Use only the Python standard library (3.10+). Pillow stays limited to contact sheets. Scripts make no network calls.
7. Check facts that can change (model limits, vendor workflows, tool versions) against an official or live source, and record the date. Mark what you could not check as UNVERIFIED.
8. Run the tests you added and the existing suite: `python -m unittest discover -s tests` from the skill folder. Report real output. Windows results count only if someone ran them on Windows.
9. Open one pull request **into the base branch**, not `main`, titled `P<n>: <what changed>`. List each acceptance item with its evidence. Do not merge it.
10. Do not edit `docs/parts/`. A merged pull request is what marks a part as done.
