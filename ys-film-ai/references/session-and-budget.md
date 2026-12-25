# Session and budget

Use this at the start of every working session and around every paid job, image and audio jobs included. No paid job is sent outside this loop.

## How to read these guides

The same grades and source codes are used in all six guides of this skill.

| Grade | Meaning | How to use it |
| - | - | - |
| Official workflow | Stated by a vendor workflow, vendor document or live tool description, read on the date given | Follow it, and confirm live, because it can change |
| Observed | Seen or taught by the workshop team | Good default. One team does not prove it elsewhere |
| Observed failure | Seen going wrong there | Avoid it, then still check each take |
| Trial | Being tried, no clear result | Test cheaply against the simple way first |
| Hypothesis | Our own reasoning, not tested on a paid scene | Follow it if it is free or protects money. Do not state it as a fact |

| Source | Meaning |
| - | - |
| `W 1:29:23` | Time in the captions of the [workshop recording](https://www.youtube.com/live/38f14vHSCFo), 2026-12-16. The picture was not watched |
| `Skill: name` | One of the six [free workshop skills](https://higgsfield.ai/@adilinthewildtempo/blogs/free-higgsfield-workshop-skills), 2026-12-16, read in full on 2026-12-22 |
| `Live` | Higgsfield tool description, model catalog or workflow, read through its MCP on 2026-12-22 without spending credits |
| `Proof` | This skill's [one paid scene](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/proof/RESULT.md), 2026-12-22, 480p. One sample, so a rule that rests on it alone is at most a Trial |
| `Script` | Enforced by `preflight.py` or `ledger.py` in this skill |

A step, list item or table row with no grade in it, beside it or under its table is Hypothesis.

UNVERIFIED means no source settled it. Treat it as unknown, not as probably fine.

## Start of session

1. Open `production-contract.json`. Without `credit_cap` you can plan and record quotes, but `reserve` refuses. Show the owner the whole quoted total and the room for repeats, then ask for a cap.
2. Run `summary` and `due`. Then read `job-log.csv` for rows that are `submitted` or `unknown`, and settle those before planning anything new.
3. Read the account balance. It must be able to cover the remaining cap.
4. Read the live entry of each model you plan to use (`models_explore`, action `get`) and compare it with `specs/models.json`. The live answer wins.

```text
python scripts/ledger.py production-contract.json summary
python scripts/ledger.py production-contract.json due
```

Commands here assume the skill folder is the current folder and the contract path is adjusted. On Windows use `py -3` in place of `python`.

## Turn the guard on

The cap in the contract is a promise. The guard makes the agent keep it: a hook that checks every Higgsfield tool call before it leaves. It needs Claude Code 2.1.295 or newer, or Codex, and it watches one contract at a time.

```text
python scripts/guard.py install production-contract.json --agent claude --project FOLDER_YOU_OPEN
```

This only shows the settings. The owner looks at them, then the same command with `--write` adds them to `.claude/settings.local.json`, or to `.codex/hooks.json` with `--agent codex`. Other hooks in the file stay. It knows Higgsfield's tools by their names, because an app may show the server under a random id. To watch every tool of the server, new ones included, add `--server` with a part of its name. Do the same if another server in this folder has a tool of the same name, such as `generate_image`, because the guard would refuse it. `status` shows that name after the first estimate. For another film, run `install` again with its contract. The settings hold the full path of `guard.py`. If the skill moves, or a plugin update puts it in a new folder, Claude Code blocks the calls because the script is missing. Run `install` again then. To turn the guard off, the owner deletes its entries from that file.

1. Trust the folder. Claude Code ignores the hooks of a folder that is not trusted, and Codex skips hooks nobody reviewed.
2. Take one live estimate, which is free. Start a new session first if the guard does not see it.
3. Run `python scripts/guard.py status production-contract.json`. `guard` means the hook saw a call in the last hour. Anything else means **ledger mode**, whatever the settings say.

| With the guard on | |
| - | - |
| Price | Read from the estimate itself. `quote` refuses a different `--cost-each`, and an estimate for another model, length or size |
| Sending | Only `{"ref": "QUOTE_REF"}`, once per submitted job. Put every setting in the estimate |
| New or higher cap | Claude Code asks the owner at the first paid call. In Codex the owner runs `guard.py approve-cap` in their own terminal |
| A tool that takes no `quote_ref`, such as `upscale_video` | Claude Code asks the owner each time. Codex refuses it |
| After sending | The provider's id is recorded. If the guard cannot read it, it says so and you add it with `submit`. If the call failed, the job becomes `unknown` and its credits stay held |

**When the owner says no, or a call never left,** the job still counts as sent. Close it with `unknown`, then `resolve JOB_ID --outcome failed --billed 0`, and take a new estimate.

**What it cannot stop:** a call made outside these tools, such as a shell command or the website, and an agent that edits the settings, the log or the guard's file. Codex documents no way to block a call when a hook crashes, so there the guard is weaker. The balance in the account is the last word.

Grade: Script for the rules. Observed for two paid jobs in Claude Code: it asked once for the cap, let each job through once and kept the prices. It could not read the provider's id of the first. After the correction in 2.4.0 it recorded the second by itself.

## One paid job, start to end

Grade of the loop: Trial. On one paid scene the log matched the account, job by job (Proof). The order and the cap are enforced by Script.

1. **Write the request** as a JSON file. `python scripts/preflight.py --help` lists every field.

```json
{
  "model": "seedance_2_6",
  "purpose": "final",
  "resolution": "1080p",
  "aspect_ratio": "9:16",
  "seconds": 12,
  "setup_seconds": 2,
  "takes": 2,
  "shots": [{"shot_id": "S01", "seconds": 4}, {"shot_id": "S02", "seconds": 6}],
  "references": [{"role": "image", "element": "@Mara", "path": "assets/mara-sheet-v2.png"}],
  "prompt_path": "prompts/s01-s02.md"
}
```

   `path` is the exact file you will send, a crop for example. The log keeps it with its SHA-256 under `reference_files` in `settings`. Without `path` it takes the element's `reference` from the contract, and `quote` prints a note if there is none. The log records what you declare. It cannot see what was uploaded, so if the file changes, quote again.

2. **Preflight.** `FAIL` means change the plan. `UNVERIFIED` means look it up live.

```text
python scripts/preflight.py production-contract.json requests/s01-s02.json
```

3. **Get a live estimate** for one take, with the real prompt, references and settings. Never reuse an old figure or one from a web page.
4. **Record, then reserve.** `quote` runs preflight again and prints one `job_id` per take. Give it the `quote_ref` of the estimate. `--cost-each` may be left out when the guard saw that estimate, and `price_source` in the answer says who gave the price: `guard` or `typed`. `reserve` takes all of them or none.

```text
python scripts/ledger.py production-contract.json quote requests/s01-s02.json --quote-ref QUOTE_REF --cost-each LIVE_QUOTE
python scripts/ledger.py production-contract.json reserve JOB_ID_1 JOB_ID_2
```

   Do not reserve repeats in advance. A repeat nearly always needs a new prompt, and a reserved job keeps the old `prompt_path`. Leave that money unreserved: `available` in `summary` shows it. When a repeat is needed, save the new prompt, quote it and reserve it. If it no longer fits, stop and ask. Several takes of the **same** prompt that you will send together are not repeats: reserve them all.

   For a check you confirmed live, add `--accept-unverified CHECK_NAME`. The name is kept in the row.

5. **Mark as submitted, then send.** Do this for each job, in this order, so a crash never hides a job that may have been paid. Send `params: {"ref": "QUOTE_REF"}` with no other field. The second command is not needed when the guard already recorded the id.

```text
python scripts/ledger.py production-contract.json submit JOB_ID
python scripts/ledger.py production-contract.json submit JOB_ID --provider-job-id PROVIDER_ID
```

6. **Close the job** with the credits really charged, read from the account's transactions and not from the quote.

```text
python scripts/ledger.py production-contract.json complete JOB_ID --billed CREDITS --output-path takes/s01-s02-a.mp4
python scripts/ledger.py production-contract.json fail JOB_ID --billed 0
python scripts/ledger.py production-contract.json refund JOB_ID
```

   Use `fail` only when the provider confirms the failure. `refund` is for a finished job whose credits came back later. A job that will never be sent is not a failure. Release it, or an old quote that a new one replaced:

```text
python scripts/ledger.py production-contract.json release JOB_ID_1 JOB_ID_2
```

   YS Director up to 5.0.1 does not know the status `released`. Its `validate_contract.py` prints a warning for each such row and still passes.

| Rule | Grade | Source |
| - | - | - |
| Count paid jobs, not shots. Seven shots in one generation are one job | Observed | W 4:23:19 |
| Reserve every take you will send now before sending the first | Hypothesis | Script |
| Keep repeats as unreserved room under the cap | Trial | Proof: the only repeat needed new wording, so its reserved job was useless |
| Estimate with `count` 1. The estimate covers the whole requested quantity, while `--cost-each` wants one take | Official workflow | Live: `estimate_video_cost` |
| Generate from the `quote_ref` the estimate returned, so what is sent is what was priced | Official workflow | Live: `generate_video` |
| Read `adjustments` in the answer. An unsupported duration is moved to an allowed one without an error | Official workflow | Live: `generate_video` |
| If the number of returned job IDs differs from the takes you reserved, stop and check the transactions before sending more | Hypothesis | Plan section 4.1 |

## Compare the account with the log

Do this at the end of a session and before you ask for more credits.

1. Settle every job that has ended.
2. Call the `transactions` tool. It is free. Go on with `next_cursor` until you are past the first job. The guard keeps what it sees, without older entries. Without the guard, save each answer as a JSON file.
3. Run `reconcile`. In ledger mode add `--transactions PAGE_1.json PAGE_2.json`.

```text
python scripts/ledger.py production-contract.json reconcile
```

| Exit | Meaning | Do |
| - | - | - |
| 0 | Every charge has its job and every paid job its charge | Report the two totals |
| 1 | A charge has no job, a job has no charge, or the amounts differ | Tell the owner before anything else is sent |
| 2 | Something is open: a running job, a page not read, a job without a sending time | Do what the line says, then run it again |

The account gives a name, an amount and a time, and no job id. So the match rests on the model, the price and the time: a charge must appear within 15 minutes of sending. With the guard, the 15 minutes start when the provider answers, so the owner may take their time over its question. Two equal jobs sent together can be swapped, which does not change the totals.

The same account may pay for other work. **Only the owner can say so.** Then add `--not-ours CREATED_AT` for that charge, with the time copied exactly. `--since` and `--until` limit the period. Logs from before 2.3.0 hold no sending time, so they need `--since` and end with exit 2 at best.

Grade: Script for the comparison. Trial for the match: on the account of the one paid scene it found all seven charges (Proof). That a charge appears when the job is sent, and not when it ends, is Hypothesis.

## While a job runs

A slow job is not a timeout. Once the provider's ID is in the log, the job stays `submitted` until it ends, however long that takes. Do not mark it `unknown` and do not send it again.

1. Do free work: check another take, write the next prompt, fill in the logs.
2. Look again with `jobs_wait`. It waits 15 seconds at most. If `all_terminal` is false, wait at least the `poll_after_seconds` it returns (Official workflow, Live: `jobs_wait`).
3. Still running after a few looks? Stop asking in a loop. Tell the user what is running and check back later, with a reminder if your tools have one. The next session finds the job through `summary`.

A 10-second 480p clip took more than three minutes (Trial, Proof). No official running time was found.

## After a timeout

A timeout says nothing about payment. Do not send again.

```text
python scripts/ledger.py production-contract.json unknown JOB_ID
```

1. The credits stay reserved.
2. Look in recent generations, with unfinished jobs included, for the same model, time and prompt. Then look in the transactions.
3. Close it with what you found. Until one of these is true, the job stays `unknown`.

```text
python scripts/ledger.py production-contract.json resolve JOB_ID --outcome submitted --provider-job-id PROVIDER_ID
python scripts/ledger.py production-contract.json resolve JOB_ID --outcome completed --provider-job-id PROVIDER_ID --billed CREDITS
python scripts/ledger.py production-contract.json resolve JOB_ID --outcome failed --billed 0
```

Grade: Official workflow. The tool description itself says a transport timeout leaves the outcome unknown and forbids an automatic resend (Live: `generate_video`).

## Drafts that expire

Only `seedance_2_5` at 480p makes a draft that can be finalised later. Use `"purpose": "draft"`.

```text
python scripts/ledger.py production-contract.json complete JOB_ID --provider-job-id PROVIDER_ID --billed CREDITS --expires-at 2026-12-29T10:00:00Z
```

| Rule | Grade | Source |
| - | - | - |
| Set `--expires-at` to creation time plus seven days, in UTC. If unsure, count from the moment you sent it | Official workflow | Live: `seedance_2_5` |
| Finalising renders and bills the whole draft, whatever part you keep. Compare the two figures `due` prints first | Official workflow | Live: `seedance_2_5` |
| Keep a draft short when only one beat matters | Hypothesis | Follows from the rule above |
| The workshop upscales after the timeline is locked. With an expiring draft, decide 48 hours before expiry even if the cut is not locked | Hypothesis | W 1:27:58 against the seven-day limit |
| A cheap take from any other model is not a draft. Running it again at a higher resolution gives a different take | Hypothesis | The live entries show no way to finalise |

To finalise, write a new request with `"purpose": "final"`, the same `model` and `seconds`, and `"finalises": "JOB_ID"` of the draft. It is a new paid job and goes through the same loop.

## Jobs outside the snapshot

`specs/models.json` holds eight models. Any other one, such as an audio model, gives UNVERIFIED for the check `model`.

- Read its live limits yourself, then quote with `--accept-unverified model`.
- `resolution` is a required field. For audio write `"audio"`.
- `"auto"` is not a model ID. Name the model the estimate resolved to. If it names none, choose a model explicitly.

**An official workflow can send several paid jobs by itself.** List every job it may send, its automatic retries included. Quote and reserve them all first, then release what was not used. `/character-sheet` may redo a failed picture once. `/dubbing` runs without stopping to ask, sends two takes per part, resends failed ones and may add a round (both Live). If that worst case does not fit under the cap, do not start it.

## Choosing a model

1. Drop models that fail preflight for this delivery.
2. Use a leaderboard category close to the scene only for a shortlist of two (Observed, W 1:29:23).
3. Run **the same hardest shot** on both at the lowest setting that still shows the problem. Same references, same length, `"purpose": "test"`.
4. Compare adherence, then integrity, then cost per usable second.
5. Write the choice and its reason in the project. It holds for this project only.

Steps 1, 3, 4 and 5 are Hypothesis (plan section 4.5). `summary` gives cost per usable second once Director has marked takes `selected` or `waived`. During a two-model test there is no such verdict yet, so divide the cost of each test by the seconds you would keep, and say that it is your estimate. Lessons from one model do not carry over to the next without a new test (Observed, W 2:30:06).
