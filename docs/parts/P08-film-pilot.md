# P8: Pilot scene

Round 2. Repo: Ys-Film-Ai. Plan: Phase 0. **Spends Higgsfield credits.**

## Goal

Learn from one real scene what the skill must contain, before `SKILL.md` is written.

## Ready check

- `ys-film-ai/scripts/ledger.py` and `preflight.py` exist on this base branch (P4).
- Ys-Director's base branch, or `main` if released, has `validate_contract.py` (P2).
- The Higgsfield connector answers a read-only balance call.

## Owns

- `docs/pilot/` (new). Commit logs, prompts and notes. Leave media files out of git, and link to them.

## Do

1. Prepare without spending: one scene of 8 to 10 s with three shots, a contract, a shot plan and written reject criteria. Use fictional characters, so no consent is needed.
2. Get live quotes for the whole pilot. **Stop and ask the owner to approve the scene, the quoted total and the cap.** The plan proposes 100 credits. The start sentence alone does not approve spending.
3. Set `credit_cap` to the approved number. Run preflight and reserve before each job.
4. Group the three shots into one request at least once.
5. Try the same hardest shot on two models at the lowest useful setting, if the cap allows it.
6. Record every take, including rejected ones. The owner picks the `selected` takes.
7. Write `docs/pilot/FINDINGS.md`: unclear steps, script problems, cost per usable second, retries, and what `SKILL.md` must say.

## Accept

- The total in `job-log.csv` equals the change in the account's balance, or the difference is explained.
- The grouped job is counted once with three separate verdicts.
- Spending stayed at or under the approved cap.
- If the owner declines, close the part with the unspent preparation and say the pilot was not run. P9 can continue.
