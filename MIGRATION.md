# Moving from an older version

## You have 2.0.0 or newer

Delete the old `ys-film-ai` folder, copy the new one and start a new session. Your projects and logs stay as they are. If you use the guard, run `guard.py install` again, because its settings hold the full path of the script.

Two things to know about older projects:

- A job logged before 2.3.0 holds no sending time, so `ledger.py reconcile` needs `--since` and ends with exit 2 at best.
- It holds no prompt to compare either, so a repair of such a job is UNVERIFIED.

## You have something older than 2.0.0

Version 2.0.0 is a breaking change. Earlier versions of this repository planned and reviewed commercial videos. This one only generates shots that are already planned. Planning and review live in [YS Director](https://github.com/YoussTech-Gn/Ys-Director).

### Which skill replaces mine

| You have | Where it was | Install now |
| - | - | - |
| `ai-commercial-director` 1.0.0 | Root of this repository | `ys-director` |
| `ys-film-ai` 4.0.0 | Folder `ys-film-ai/`, a copy of YS Director 4.0.0 | `ys-director` for planning and review, this `ys-film-ai` for generation |
| `commercial-video-playbook` | Earlier name of YS Director | `ys-director` |

The number goes down from 4.0.0 to 2.0.0 because 4.0.0 was the version of the YS Director copy. If a tool compares version numbers, it may call 2.0.0 older. It is the newer one.

### Steps

1. Back up any file you edited inside the old skill folder.
2. Planning or reviewing videos? Install YS Director and use `ys-director` in your prompts.
3. Generating through Higgsfield? **Delete** the old `ys-film-ai` folder and copy the new one. Copying over it leaves old files behind.
4. Remove `ai-commercial-director` and `commercial-video-playbook` once the new skills work.
5. Start a new session.

### Your existing projects

| Old file | What to do |
| - | - |
| Shot plan | Pass it to `init_project.py --shot-plan`. Its older header is accepted |
| Take log | Keep it with the old project. A new project starts with an empty log |
| Delivery profile | Pass it to `init_project.py --profile` |
| Brief, continuity, rights and release files | Use them with YS Director |

### Where the old files went

| Removed from this repository | Now in YS Director |
| - | - |
| Creative, cinematography, audio, finishing, delivery and handover guides | `references/` |
| `qc_media.py`, `compare_frames.py`, `contact_sheet.py`, `check_kit.py` | `scripts/` |
| Brief, continuity, rights, release and manifest templates | `assets/` |
| Production gates and severity rules of version 1 | `references/quality-control.md` |

To get the old files back, open this repository at commit [`44a29f4`](https://github.com/YoussTech-Gn/Ys-Film-Ai/tree/44a29f4f1e013081316a961b01616d03c1ee6da8).
