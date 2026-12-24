# P4: Credit ledger and preflight

Round 1. Repo: Ys-Film-Ai. Plan: sections 4.1 to 4.4 and 4.8, and the script half of Phase 2. Evidence: `../WORKSHOP-STUDY.md` sections 1 and 2.

## Goal

An agent cannot send a paid job that breaks a model limit, lacks consent or passes the approved credit cap, and every paid request is counted once.

## Ready check

None. Start at once. Work from `SHARED-INTERFACES.md`. Director's contract (P2) is built at the same time, so do not wait for its files.

## Owns

All new, beside the old files. P9 removes the old ones.

- `ys-film-ai/scripts/ledger.py`
- `ys-film-ai/scripts/preflight.py`
- `ys-film-ai/specs/models.json`
- `ys-film-ai/tests/test_ledger.py`
- `ys-film-ai/tests/test_preflight.py`

## Do

1. `ledger.py` reads the contract, then writes only `job-log.csv`. Commands: quote, reserve, submit, complete, fail, mark unknown, resolve unknown, `due`, and a summary. Refuse status changes that skip a step.
2. Reserve only when `spent + reserved + quote` is at most `credit_cap`. No cap means refuse. `reserved`, `submitted` and `unknown` all hold their reservation. Release it only on a confirmed failure or refund.
3. Create `job_id` locally before sending. Several jobs in one request are reserved together or not at all.
4. Use a lock file and atomic replace, so an interrupted write never leaves half a log. Use calls that also work on Windows. Never delete another writer's lock silently.
5. `due` lists drafts with under 48 hours left. The caller supplies the expiry. The summary gives cost per usable second: all job cost, rejected jobs included, divided by the seconds of `selected` and `waived` takes. With no such seconds, report that it cannot be calculated.
6. `preflight.py` checks a planned request against `models.json`, the contract and the delivery profile. Cover each item in plan section 4.3 and the consent rule in 4.8: a real face or voice needs `rights: consented` and a `rights_ref`. An `unknown` element that the request uses fails.
7. Define the planned-request JSON and document it in `--help`. P7 and P9 will quote it.
8. Fill `models.json` from the live catalog with read-only calls. The table in plan section 4.4 is a starting point from 2026-12-22. Record `source` and `verified_at`, leave out prices, and use `null` for a limit you could not confirm. An entry older than 14 days warns and never blocks.

## Accept

- Tests cover: seven shots in one job counted once, four takes reserved four times, cap exceeded, no cap, timeout then found job, expiring draft, shots plus setup over the model limit, too many reference seconds, start or end frame combined with references, 720p model for a 1080p delivery, unknown limit gives UNVERIFIED, missing consent, and a second writer blocked by the lock.
- Tests need no network, FFmpeg or credits. Windows is an open check. Give the owner the one command to run.
- No price appears in `models.json`.
- The old clone's tests keep their current result: 2 of 9 fail on FFmpeg 6.1.1, and that is not yours to fix.
