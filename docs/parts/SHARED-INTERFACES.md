# Shared interfaces

Names that several parts rely on while they work in parallel. Use them exactly. If one is wrong, stop and ask the owner, because another thread may already depend on it.

## Contract

`production-contract.json`, defined by the schema in section 4 of Ys-Director's `docs/UPGRADE-PLAN.md`. P2 writes the schema file. Paths inside a contract are relative to the contract file.

Fields that scripts read: `schema_version` (`1.0.0`), `project_id`, `mode`, `fps`, `shot_plan`, `take_log`, `job_log` (optional), `elements`, `deliveries`, `speech_rates` (optional), `credit_cap` (optional).

## CSV headers

UTF-8, comma separated, one header line. Existing v4 columns keep their order and new ones go last. Read columns by name and treat a missing new column as empty.

`shot-plan.csv`

```text
shot_id,story_purpose,start_frame,end_frame,source_pts,reference_ids,entry_state,action,exit_state,camera,lighting,audio_hit,method,risk,approval,evidence,dialogue,dialogue_lang,spatial_control
```

`take-log.csv`

```text
shot_id,take_id,model_version,input_refs,prompt_path,settings,seed_if_supported,output_path,cost,currency,verdict,defect,next_action,job_id,src_start_frame,src_end_frame,failure_class,root_cause,waiver_reason
```

`job-log.csv`

```text
job_id,provider_job_id,status,model_version,settings,prompt_path,input_refs,seconds,setup_seconds,cost,currency,expires_at,output_path
```

## Values

| Column | Values |
| - | - |
| `verdict` | `rejected`, `usable`, `selected`, `waived`. Film-Ai sets only the first two |
| `failure_class` | `integrity`, `adherence`, `logic`, `cinema` |
| `root_cause` | `asset`, `prompt`, `previs`, `continuity`, `model` |
| `spatial_control` | `none`, `contact_frame`, `map`, `previs` |
| `status` | `quoted`, `reserved`, `submitted`, `completed`, `failed`, `unknown` |

## Meanings

- Several IDs in `reference_ids` or `input_refs` are separated by `;`.
- Ranges include the start frame and exclude the end frame.
- `src_start_frame` and `src_end_frame` count frames of the generated clip at the contract `fps`.
- `seconds` is the full generated length and already includes `setup_seconds`.
- `cost` in `job-log.csv` is the live quote until the job is final, then the amount billed. A confirmed refund is `0`.
- `expires_at` is ISO 8601 in UTC, for example `2026-12-29T10:00:00Z`.
- When a take has a `job_id`, its own `cost` and `currency` stay empty.

## Exit codes

Every checking script: `0` pass, `1` fail, `2` unverified. Warnings do not change the exit code. Print JSON to stdout, as `qc_media.py` does.

## Stable function

`validate_profile(profile)` in Ys-Director's `scripts/qc_media.py` raises `ValueError` on a bad profile. P2 imports it, so P1 keeps its name and behaviour.
