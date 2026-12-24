# P7: Six reference guides

Round 2. Repo: Ys-Film-Ai. Plan: sections 4.2, 4.5 to 4.8 and 5, and the reference half of Phase 3. Evidence: `../WORKSHOP-STUDY.md` sections 3 to 6, `../AUDIT.md` sections 2 to 4.

## Goal

The working knowledge for each step of generation, short enough to load one file at a time.

## Ready check

- `ys-film-ai/scripts/ledger.py` and `preflight.py` exist on this base branch (P4).
- `ys-director/references/take-audit.md` exists on Ys-Director's base branch, or `main` if released (P3).

## Owns

All new, in `ys-film-ai/references/`:

- `session-and-budget.md`
- `assets.md`
- `shots-and-previs.md`
- `prompt-grammars.md`
- `take-repair.md`
- `post-handoff.md`

## Do

1. `session-and-budget.md`: start of session, live quote, preflight, reserve, submit, reconcile, timeouts, draft expiry, choosing a model on the hardest shot. Take commands from the real `--help` of P4's scripts.
2. `assets.md`: the asset rules in `WORKSHOP-STUDY.md` section 3, one face per sheet, Video ID uses, material swatches as a trial, consent. Ask the agent to note the parent image and edit depth, and to warn above one chained edit.
3. `shots-and-previs.md`: grouping shots in one job, setup seconds, splitting at a cut, previs approved before rendering, simple moves, storyboard to the planning agent.
4. `prompt-grammars.md`: the request template, then the syntax per model family. Check each against the vendor's current guide and date it. Prefer plain words where a syntax effect is unverified.
5. `take-repair.md`: Film-Ai's side only. Record `rejected` or `usable`, change one thing, switch method after two repeats. Send `selected` and `waived` decisions to Director. Do not copy Director's audit.
6. `post-handoff.md`: edit from the first result, work on a copy of the timeline, one task at a time, check every cut, sound after picture lock, files returned to Director. Without Director, technical QC is UNVERIFIED.
7. Call the official workflows in plan section 4.6 and give the fallback. Confirm live that each still exists. Do not copy their content.
8. Read the six free workshop skills linked in `../AUDIT.md` section 6. Use them as evidence only, with the source named, and do not copy their text. If they cannot be opened, say so.

## Accept

- Every rule has a grade from plan section 4.7 and a source or timestamp.
- No price, no personal drive path and no unreleased tool appears.
- Every command shown matches P4's scripts. Links between the six files resolve.
- A generated effects mix is checked against the delivery profile's true peak, because the official `/sfx` target differs from `social-vertical.json`.
