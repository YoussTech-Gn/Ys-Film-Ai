# Upgrade plan: Ys-Film-Ai to v2.0.0

**Status:** finished. Released as 2.0.0 on 2026-12-22, then 2.1.0. The text below is the plan as it was written before the work, open questions included.
**Evidence:** [AUDIT.md](AUDIT.md) and [WORKSHOP-STUDY.md](../WORKSHOP-STUDY.md). **Depends on:** Ys-Director v5 Phases 0 and 1.

## 1. Deliverable

One installable skill, `ys-film-ai/`, that turns an approved shot plan into selected takes through the Higgsfield MCP, within an approved credit limit, with every paid job recorded.

**Its value is control, not prompts.** Vendors already publish prompt skills and workflows. What they do not keep is the state of *this* film: which take was approved, what it cost, when a draft expires, and why a retry changed one thing.

**Out of scope:** story, creative direction, technical QC. Those belong to Director.

## 2. Decisions

| Decision | Reason | Cost |
| - | - | - |
| Call official workflows instead of copying them | They change often and have their own checks | A vendor change can alter results, so record the workflow version used |
| Never store a price as fact | Live quotes already differ from the blog and the old plan | One estimate call before each submission |
| Store limits as a dated snapshot, confirm live | Limits are needed offline for planning | The snapshot can be old, so the live answer wins |
| Count paid jobs, not shots | One request can return several shots | Two CSV files joined by `job_id` |
| Grade every rule | The video marks several "laws" as trials | Less tidy than a list of laws |
| Standard library scripts, no MCP client | The agent calls MCP. Scripts only calculate and record | The agent must pass results to the scripts |

## 3. Files

```text
Ys-Film-Ai/
├── LICENSE
├── README.md
├── VALIDATION.md
├── MIGRATION.md
└── ys-film-ai/
    ├── SKILL.md
    ├── assets/
    │   ├── production-contract.schema.json   # pinned copy from Director
    │   ├── job-log.csv                       # same header as Director
    │   └── take-log.csv                      # same header as Director
    ├── specs/models.json
    ├── references/
    │   ├── session-and-budget.md
    │   ├── assets.md
    │   ├── shots-and-previs.md
    │   ├── prompt-grammars.md
    │   ├── take-repair.md
    │   └── post-handoff.md
    ├── scripts/
    │   ├── init_project.py
    │   ├── preflight.py
    │   └── ledger.py
    └── tests/
```

Remove the root v1 skill and the Director clone inside `ys-film-ai/`. Git history keeps both.

## 4. Mechanisms

### 4.1 Credit ledger

`ledger.py` writes to `job-log.csv`, one row per paid request. `take-log.csv` holds one row per shot, points to the job with `job_id`, and carries no cost. Each paid job moves through:

`quoted` → `reserved` → `submitted` → `completed`, `failed` or `unknown`

- Refuse a reservation when `spent + reserved + quote` is above `credit_cap`.
- `job_id` is created locally before sending. `provider_job_id` is added when the provider returns it.
- **After a timeout, set `unknown` and keep the reservation.** Look for the job in recent generations before submitting again. Resubmitting blindly can pay twice.
- A request for four takes is four jobs if the provider returns four job IDs. Reserve the total before sending.
- Cost per usable second = total job cost, rejected jobs included, ÷ seconds of shots marked `selected` or `waived`.
- Release a reservation only after a confirmed failure or refund.
- No `credit_cap` means no paid job. The agent asks for one.

### 4.2 Draft expiry

For Seedance 2.5 480p drafts, store `expires_at` as creation time plus 7 days. `ledger.py due` lists drafts with under 48 hours left.

Before finalising, compare the seconds kept with the seconds billed. Finalising bills the whole draft, so a 30 s draft with 8 s kept pays for 22 unused seconds. Use short drafts when only one beat matters.

### 4.3 Preflight

`preflight.py` checks a planned request against `models.json` before a quote:

- total generated length (all grouped shots plus `setup_seconds`) and resolution against the model and the delivery profile. Too long: split at a cut, never inside a continuous move
- number of image, video and audio references
- total seconds of video references, because each Video ID uses part of the same limit
- start or end frame combined with references, where the model forbids it

It returns PASS, FAIL or UNVERIFIED when the snapshot has no value.

### 4.4 Model snapshot

Each entry in `models.json` holds `id`, `limits`, `source`, `verified_at` and `notes`. It holds **no prices**.

Starting values, from the live catalog on 2026-12-22:

| Model | Length | Resolution | References | Use |
| - | - | - | - | - |
| `seedance_2_6` | 4 to 30 s | 720p, 1080p, 4K | 30 images, 10 videos, 10 audio | Current default |
| `seedance_2_5` | up to 30 s | 480p draft, then 1080p or 4K | 30 images, 10 videos, 10 audio | When a promotable draft matters |
| `happy_wan` | 2 to 45 s | up to 1080p | 50 images, 10 videos (45 s total), 10 audio | Low-cost and long takes |
| `happy_wan_prime` | as above | adds 4K, HDR at 4K | as above | Higher finish |
| `muse_video_2_0` | 4 to 30 s | 720p only | 20 images, 5 videos (30 s total), 5 audio | Only when 720p is acceptable |
| `seedream_5_5` | image | up to 4K | 10 images | Sheets, layouts, edits |

An age check warns after 14 days. It never blocks, because the live catalog decides.

### 4.5 Choosing a model

1. Remove models that fail preflight.
2. Use a leaderboard category that matches the scene only to make a shortlist.
3. Run **the same hardest shot** on two models at the lowest useful setting.
4. Score adherence, integrity and cost per *usable* second. Record the choice for this project only.

### 4.6 Routing

| Need | First choice | Fallback |
| - | - | - |
| Character sheet | `/character-sheet` | Seedream 5.5 with the one-face rule |
| Previs | `/3d-jutsu` | Local Blender |
| Redub, translation | `/dubbing` | Seed Audio 1.5 directly |
| Sound effects | `/sfx`, set to the profile's true peak | Seed Audio 1.0 plus manual mix |
| Edit | Resolve Studio 21.1+ assistant connection | Manual edit. Computer Use last |

Edit from the first result: place it in the cut, find the gap, ask Director for the next shot. Mix sound after picture lock.

An agent edits a copy of the timeline, one task at a time. After an agent edit, check every cut for stray frames, speed changes and lost sync.

### 4.7 Rules and their evidence

| Rule | Grade | How to use it |
| - | - | - |
| One face per character sheet | Official workflow | Default |
| Storyboard goes to the planning agent, not the video model | Observed | Default |
| Video ID for voice, expression or quirks only | Observed | Use an image sheet for minor characters |
| Keep previs moves simple. Split at transitions | Observed failure | Default, then check each take |
| Do not hang the story on left or right hand | Observed failure | Default |
| Clay layout plus material swatches | Trial | Test against one direct image first |
| Remove coloured lines from previs | Hypothesis | Free to follow. Do not state it as a fix |
| Phone camera to Blender | Not released | Do not include |

### 4.8 Consent

A real face or voice needs `rights: consented` and a `rights_ref` in the contract before upload. `unknown` stops the job.

## 5. Handoff with Director

- **In:** `production-contract.json`, `shot-plan.csv`, delivery profiles. Film-Ai does not change story, brand or rights.
- **During the edit:** Film-Ai may propose a missing shot. Director adds it to `shot-plan.csv` with a new ID, and existing IDs stay.
- **Verdicts:** Film-Ai records `rejected` or `usable`. Director's take audit, or the person in charge, sets `selected` or `waived` after seeing the shot between its neighbours. A waiver needs a reason.
- **Standalone:** Film-Ai creates a minimal contract and marks creative approval as missing.
- **Out:** master file, job log, take log, contract. Director runs `qc_media.py --profile <delivery profile>`.
- **Without Director:** report technical QC as UNVERIFIED. Do not claim a pass.
- **Schema drift:** a test compares the pinned schema's hash with the recorded Director release.

## 6. Phases

**Phase 0. Pilot before building**
- One scene of 8 to 10 s, three shots, run by hand with this plan. Proposed cap: **100 credits**.
- Basis: HappyWan was quoted at 1 credit/s for 480p and 4 credits/s for 1080p. Four 10 s takes at 480p plus one at 1080p is about 80. Get live quotes first.
- Group the three shots into one request at least once, to test the job and take split.
- *Accept:* complete job and take logs whose total matches the account's real spend, and a list of steps that were unclear. Those decide what the skill must contain.

**Phase 1. Clean base**
- Confirm Director has received the v1 gates and severity rules. Then remove both old copies. Add `MIGRATION.md`: planning and review users install Ys-Director.
- *Accept:* no Director files remain, and the README describes the new purpose.

**Phase 2. Scripts**
- Build `init_project.py`, `preflight.py`, `ledger.py`, with tests.
- *Accept:* tests cover seven shots in one job counted once, four takes reserved four times, shots plus setup seconds over the model limit, cap exceeded, timeout then found job, expiring draft, too many reference seconds, 720p model for a 1080p delivery, and unknown limit. All pass on Windows with no network.

**Phase 3. Skill and references**
- Write `SKILL.md` and six references. Give every rule a grade and a source.
- *Accept:* `SKILL.md` is under 500 lines, the description is at most 1,024 characters, all links resolve, no price is stored, and no path points to a personal drive.

**Phase 4. Prove it**
- Repeat the pilot scene using the finished skill.
- *Accept:* compare credits per usable second, retries and unlogged jobs with Phase 0. Release only if logging is complete and results are not worse.

## 7. Risks

| Risk | Early sign | Response |
| - | - | - |
| Vendor renames a workflow or model | Preset or model lookup fails | Use the fallback column, update the snapshot |
| Two agents write the ledger together | Missing or repeated rows | Lock file. One writer per project |
| Official workflow spends without the ledger | Balance and ledger disagree | Quote and reserve the whole workflow first, reconcile after |
| Existing users expect the old skill | Review requests to Film-Ai | Migration note and a route to Director |
| One pilot scene is weak evidence | Results change with a new scene | Keep choices per project, not global |

## 8. Unknown

- Why live quotes differ from the blog.
- Whether a generated video can become an Element without importing it.
- Whether the six free workshop skills include useful rules. Reading them is a cheap early task.
- Which Resolve actions the built-in connection supports, Fairlight in particular.

## 9. Owner decisions

1. Approve the pilot and its 100-credit cap?
2. Is it acceptable that this repo stops being a planning and review skill?
3. Is Resolve **Studio** available? Without it, the edit step is manual.
