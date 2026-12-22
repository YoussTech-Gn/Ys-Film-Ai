# Post and handoff

Use this from the first usable take until the files go back to Director. Grades and sources: [how to read these guides](session-and-budget.md#how-to-read-these-guides).

## Edit from the first result

Do not wait for all shots. Place the first usable take in the cut, watch it with what is there, and name what is missing. Ask Director for that shot. It gets a new ID, and existing IDs stay (Observed, W 4:25:23, 4:34:47).

Choose per shot, not per take. Keep the unused ones as backup.

## Who edits

| Route | When | Grade | Source |
| - | - | - | - |
| Resolve's own AI assistant connection, 21.1 or newer | Large or repetitive edits | Official workflow | [Blackmagic](https://www.blackmagicdesign.com/media/partial/release/20260908-03), 2026-09-08 |
| Edit by hand | Default for a short scene, or without Resolve Studio | Observed | W 5:15:09 |
| Computer Use | Last choice | Hypothesis | Plan section 4.6 |

Blackmagic names Claude and Claude Code, and lists analysing projects, organising media, adjusting settings and batch rendering. [CineD](https://www.cined.com/davinci-resolve-21-1-released-ai-assistant-integration-via-mcp-individual-hdr-trims-and-python-scripting-moves-to-studio/) reports that it needs the paid Studio version. Blackmagic's page does not say so. UNVERIFIED: which Fairlight sound actions it supports.

## When an agent edits

One request for trims, speed changes, sound and music together came back with unwanted slow motion, a stray frame and missing frames (Observed failure, W 5:22:37). So:

1. **Duplicate the timeline** and work only on the copy.
2. **Give one task**, with its limits: "Trim dead time at the head of S02 to S05. Change no speed, no order and no audio."
3. **Check every cut** before the next task: the last frame before it, the first frame after it, clip speed, and sync.
4. Compare the total length and the number of clips with the version before.
5. If anything outside the task changed, go back to the previous copy instead of repairing on top.

Grades: 1, 4 and 5 are Hypothesis, 2 and 3 answer the failure above. Order of tasks: selection, trims, speed, picture lock, colour, sound.

## Titles over a take

YS Director can render a title with a transparent background (`render_motion.py title.html title.mov`). Place it over the take in the edit. Do not burn it into the only copy of the take.

Look at the title against the start, middle and end of the shot. On the Proof clip the first position covered the hands holding the watch. The empty wall on the right worked (Trial, one clip).

## Sound after picture lock

A changed picture meant redoing the sound (Observed failure, W 5:26:47). Sound from different takes also breaks at the cuts (Observed failure, W 4:34:47). Use scratch sound until the picture is locked.

| Need | First choice | Fallback |
| - | - | - |
| Redub or translate | `/dubbing` | Seed Audio 1.5 directly |
| Sound effects | `/sfx`, with the settings below | Seed Audio 1.0 for single effects, mixed by hand |

Both workflows were confirmed live on 2026-12-22. Load them when needed and do not copy them. Generated sounds and voices are paid jobs, so [reserve the whole workflow first](session-and-budget.md#jobs-outside-the-snapshot). A real voice needs [consent](assets.md#consent-comes-first) before it is uploaded.

- `/dubbing` advises against prompts with effects only on Seed Audio 1.5: three of three failed (Official workflow, Live). That is why the fallback for effects is 1.0.
- `/dubbing` expects a finished video. Run it after picture lock.

### Loudness: the delivery profile wins

Both workflows master to their own targets, which can fail Director's check:

| Setting | `/sfx`, Live | `/dubbing`, Live | `social-vertical.json` |
| - | - | - | - |
| True peak | -1 dBTP | -1 dBTP | at most **-1.5 dBTP** |
| Loudness | -14 LUFS, or -12 for TikTok | -14 LUFS | -14 LUFS, tolerance 1 |

1. Read `max_dbtp`, `target_lufs` and `lufs_tolerance` from the delivery profile in the contract. Do not assume the values above.
2. For `/sfx`, put them in its plan file as `true_peak` and `target_lufs`. For `/dubbing`, master its separate voices and bed again to the profile.
3. Measure the **encoded** file, because encoding can raise the peak. If it is above the limit, lower the ceiling and master again.
4. Never raise the limit in the profile to make a mix pass. Changing it is the receiver's decision.

A TikTok mix at -12 LUFS fails this example profile on loudness as well. If the client wants it, Director needs a separate profile for it.

Grade: Official workflow for the targets, Hypothesis for the steps.

## Return to Director

- Master file, one per delivery
- `production-contract.json`
- `shot-plan.csv`, unchanged except for rows Director added
- `job-log.csv`, with no row left at `reserved`, `submitted` or `unknown` unless you explain it
- `take-log.csv`, with a frame range for every shot used
- Separate dialogue, effects and music, if they exist
- A short list of known defects, open rights questions and anything UNVERIFIED

Include the output of `python scripts/ledger.py production-contract.json summary`, and `due` if drafts are still open.

Director then runs the technical check from its own skill folder:

```text
python scripts/qc_media.py master.mp4 --profile social-vertical.json --report qc-report.json
```

**Without Director, technical QC is UNVERIFIED.** Say exactly that. A file that plays, or a loudness figure printed by a workflow, is not a pass.
