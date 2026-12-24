# P9: Clean base and v2.0.0

Round 3. Repo: Ys-Film-Ai. Plan: Phase 1, and the `SKILL.md` half of Phase 3.

## Goal

This repo holds one skill with one purpose: turn an approved shot plan into selected takes within a credit limit.

## Ready check

- This base branch has `scripts/ledger.py` and `scripts/preflight.py` (P4), `scripts/init_project.py` (P6) and `references/post-handoff.md` (P7), all inside `ys-film-ai/`.
- Ys-Director's `ys-director/references/quality-control.md`, on its base branch or `main`, contains the G0 to G6 table, the BLOCKER to NOTE ladder and the constraint order (P1). Compare them with this repo's root `SKILL.md` and `references/quality-control.md` before deleting anything.
- `docs/pilot/FINDINGS.md` exists (P8), or the owner said the pilot will not run.

## Owns

- Every file of the root v1 skill: root `SKILL.md`, `assets/`, `references/`, `scripts/`, `tests/` (delete)
- Every Director clone file inside `ys-film-ai/` (delete)
- `ys-film-ai/SKILL.md` (rewrite)
- `README.md`, `VALIDATION.md`, `MIGRATION.md`

## Do

1. List the files to delete by comparing `ys-film-ai/` with Ys-Director at commit `db9e0e6`. Keep the files added by P4, P6 and P7, including `assets/take-log.csv`, which P6 changed. Keep `LICENSE` and `docs/`.
2. Write `SKILL.md` as a router: check the contract, plan the group, preflight, quote, reserve, submit, record, repair, hand back. Load one reference per step. Set the version to `2.0.0`.
3. State the borders. Film-Ai does not change story, brand or rights, does not set `selected` or `waived`, and does not claim technical QC.
4. Use the findings from P8. If it did not run, mark the workflow as not tried on a paid scene.
5. `MIGRATION.md`: planning and review users install Ys-Director. Map the old skill names to the new ones. The README describes the new purpose.
6. Open the part's pull request first. After the owner merges it, open a second one from the base branch into `main` to release v2.0.0, and leave that merge to the owner. It changes what existing users get, so say so clearly.

## Accept

- The tree matches plan section 3, plus `assets/schema-pin.json` and `docs/`.
- `SKILL.md` is under 500 lines, the description is at most 1,024 characters, and all links resolve.
- No price and no personal drive path appears in the package.
- All remaining tests pass without network or FFmpeg.
- A dry run from `init_project.py` to a reserved job works with no paid call. Show the output.
