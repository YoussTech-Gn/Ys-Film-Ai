# P6: Project starter and pinned contract

Round 2. Repo: Ys-Film-Ai. Plan: sections 3 and 5, and `init_project.py` from Phase 2.

## Goal

One command creates a project that both Director and Film-Ai accept, and a changed schema is noticed.

## Ready check

On Ys-Director's base branch, or `main` if released, `ys-director/assets/production-contract.schema.json` and `ys-director/scripts/validate_contract.py` exist (P2).

## Owns

- `ys-film-ai/scripts/init_project.py` (new)
- `ys-film-ai/tests/test_init_project.py` (new)
- `ys-film-ai/tests/test_schema_pin.py` (new)
- `ys-film-ai/assets/production-contract.schema.json` (new, exact copy)
- `ys-film-ai/assets/schema-pin.json` (new)
- `ys-film-ai/assets/job-log.csv` (new)
- `ys-film-ai/assets/take-log.csv`

## Do

1. Copy the schema byte for byte from Director. In `schema-pin.json` record the source repo, commit, schema version and SHA-256. Hash the content with line endings normalised to LF, so a Windows checkout does not fail.
2. The pin test compares the local copy with the recorded hash, offline. Document the one-line step to update the pin.
3. `init_project.py` creates the contract, `shot-plan.csv`, `take-log.csv` and `job-log.csv` with the shared headers. It requires a project ID, `fps` and an existing delivery profile, and copies the profile in. `credit_cap` is written only when the user gives one.
4. When no Director plan is supplied, say in the output that creative approval is missing. The schema has no field for it, so do not add one.
5. Never overwrite an existing project. If any target file exists, create nothing.

## Accept

- A new project passes Director's `validate_contract.py`. Run it for real and show the output.
- `ledger.py` from P4 can read the new project if P4 is merged.
- Tests cover: existing file, bad `fps`, bad project ID, missing profile, no cap given, and a changed schema failing the pin test.
