# Audit: Ys-Film-Ai upgrade plan, workshop notes and video

Audited 2026-12-22 against commit `44a29f4`. Companion file: [UPGRADE-PLAN.md](UPGRADE-PLAN.md).
Director has [its own audit](https://github.com/YoussTech-Gn/Ys-Director/blob/main/docs/AUDIT.md).

Labels: **[RUN]** executed. **[CODE]** read in the repo. **[LIVE]** read-only query of the Higgsfield MCP on 2026-12-22, no credits spent. **[DOC]** official page. **[VIDEO]** workshop captions with timestamp. **[INFER]** my reasoning. **[UNVERIFIED]** no evidence found.

## Verdict

The plan's goal is right, but its picture of this repo is wrong, its price table is already wrong against live quotes, and it turns several on-air experiments into laws. It also misses the current default video model and the official workflows that now do much of what it planned to write by hand.

## 1. Repo claims

| Original plan | What is true | Consequence |
| - | - | - |
| Root and `ys-film-ai/` hold identical v1.0.0 files | **False.** The root is `ai-commercial-director` v1.0.0. The subfolder is Director **v4.0.0**, identical except for the name and heading in `SKILL.md`. **[CODE]** | The cleanup steps target the wrong content |
| 9 references and 2 tests | True for the root only. The subfolder has 13 references and 9 tests. **[CODE]** | Wrong baseline |
| No unique logic is lost by deleting | No unique script was found missing. Unique **review rules** would be lost: G0 to G6 table, severity ladder, constraint order. **[CODE]** | Move them to Director first |
| Rebuild as an execution skill | The README sells this repo as a planning and review skill. **[CODE]** | This is a breaking change and needs a migration note |
| Copy sources from `D:\Ai-film\` | A coding agent on another machine cannot see that path | Sources must be in the repo or restated |

`ys-film-ai/` also has the false-failure QC bug described in Director's audit: 9 tests run, 2 fail on FFmpeg 6.1.1. **[RUN]**

## 2. Model and price claims

Live quotes for this account, without references attached. Other plans, options or dates may differ.

| Item | Original plan | Live quote | Official blog |
| - | - | - | - |
| HappyWan 30 s, 480p | 1.75 cr/s (52.5) | **30** | 1.75 cr/s |
| HappyWan 30 s, 1080p | 6.75 cr/s (202.5) | **120** | 6.75 cr/s |
| HappyWan Prime 10 s, 1080p | 9.25 cr/s (92.5) | **65** | 9.25 cr/s |
| Seedream 5.5, 2K | 3.5 | **1.5** | not checked |
| Seedance 2.5 30 s, 480p / 1080p | 90 / 480 | 90 / 480 | not checked |
| Seedance 2.6 30 s, 720p / 1080p | absent | 210 / 480 | 10 s is 80 / 180 |
| Muse Video 2, 10 s | absent | 10 | not checked |

The video gives the same HappyWan figures as the live quote: 30 and 120 credits (1:28:37). The reason for the gap with the blog is **[UNVERIFIED]**. The lesson is structural: a price in a file is wrong as soon as an offer or plan changes.

Other corrections, all **[LIVE]** unless marked:

- **Seedance 2.6 is the current `auto` default and the plan never mentions it.** It runs 4 to 30 s at 720p, 1080p or 4K, with no 480p. ByteDance announced it on 2026-12-16. **[DOC]**
- **A Seedance 2.5 480p draft expires after 7 days**, and finalising it renders and bills the whole draft. "Upscale only after picture lock" can therefore lose the approved take, and cannot upscale just the kept part.
- **A cheap take from another model is not a draft.** I saw no finalise path for HappyWan. Rerunning at 1080p gives a new take, not the approved one. **[INFER]**
- **Muse Video 2 outputs 720p only.** It cannot meet a 1080p delivery without upscaling.
- **Seedream 5.5 accepts up to 10 image references.** Clay layout plus swatches must fit in 10.
- **Soul 2 is not for objects.** The catalog offers `soul_location` for places and `soul_cinematic` for film concepts. The plan uses Soul 2 for material swatches.
- **A video Element needs an uploaded video.** A generated Video ID probably has to be imported first. **[INFER]** from the tool schema.
- **Seed Audio 1.5 for speech, 1.0 for effects:** supported. Higgsfield's own dubbing workflow reports that effects-only prompts on 1.5 failed 3 of 3. That is their test result, not a schema rule.
- **Seedance bracket syntax** `()`, `<>`, `{}`, `【】`: confirmed for 2.5. **[DOC]** The claim that `(no music)` triggers music is **[UNVERIFIED]**. Writing "No background music" in plain words is still a safe choice.
- **DaVinci Resolve has had its own AI assistant connection since 21.1** (2026-09-08), covering Claude, Claude Code and Codex. **[DOC]** Trade press says it is a native MCP server and Studio only. Computer Use should be the fallback, not the main route.

## 3. Official workflows the plan would have rewritten

Read through the MCP. They are maintained by Higgsfield, so copying them creates the version drift the plan wants to avoid.

| Workflow | Covers | Note |
| - | - | - |
| `/character-sheet` | Three-panel sheet with exactly one face, one automatic check and retry | Uses `gpt_image_2_6` for realism sheets. The notes say to avoid GPT Image |
| `/3d-jutsu` | Hosted 3D scene, exports MP4 previs | Building and rendering is listed as free. Better default than local Blender or Three.js |
| `/dubbing` | Redub or translate a finished video | Two takes per part, word and sync checks |
| `/sfx` | Cue map, effects, mix, loudness | Masters at -1 dBTP. Director's social profile requires -1.5, so its output can fail Director QC |

There are also **six free workshop skills**, published 2026-12-16 for viewers to practise with: Film Scene Plan, Film Asset Prompts, Seedance Shot Prompt, Film Take Check, Previz to Film, Creature Sculpt. The notes and the report do not mention them. I read the page, not the files.

## 4. What the video says that the notes missed or changed

| Time | In the video | In the notes or report |
| - | - | - |
| 1:16:53 | Phone-to-Blender is his own app, not released yet | Presented as available |
| 1:28:37 | HappyWan 30 s costs 30 credits at 480p, 120 at 1080p | Omitted. Different rates used without saying so |
| 0:42:46 | Location fix made in Seedream, then applied through a mask | Barely covered |
| 2:30:01 | Earlier lessons came from Seedance 2.5 and should not become fixed rules | Became "8 Non-Negotiable Laws" |
| 2:31, 2:57:33 | Video ID is for voice, expression and quirks. An image sheet is enough for a generic character. He chose the version without external audio | Decision rule missing |
| 2:35:52, 2:52:20 | Gray clay plus swatches is a trial. The gain may be small | Presented as a law |
| 3:05:03 | A test clip added background voices nobody asked for | Missing |
| 3:51:40 | A pinned skills file turns shot lists into prompts | Gap not disclosed |
| 4:09:48 | Storyboards go to Claude, not to the video model | Captured, without the reason |
| 4:11:46 | HappyWan needs emotional context, not muscle detail | Under-captured |
| 4:23:35, 4:24:56 | The prompt asked for the left hand. Both takes used the right | Missing. A sample shot list repeats "Left hand" |
| 5:06:58 | Only some takes followed the previs. The seamless opening transition confused the model | Missing |
| 5:10:25, 5:27:50 | Purple previs lines *may* have leaked into the shot. He did not rerun it | "Critical bug and fix" |
| 5:50:27 | Extra resources ended up tied to the annual plan | Missing |

Also:

- Most of `01-screenwriting-craft.md` is **not from the workshop**. Five beats, McKee, 2.5 words per second and 40 to 60% silence do not appear in the captions, yet the file says the workshop proves them.
- The report claims a 100% audit and "verified" facts without giving links.
- Claude's edit in Resolve added unwanted slow motion and stray frames. A person had to fix it. Agent edits need a frame-level check.

## 5. Limits of this audit

- The full caption track was read (0:09 to 5:51:58). The picture was not watched. Captions contain recognition errors.
- Nothing was generated. Quality claims about models are not tested here.
- The enterprise prompt guide and the dubbing notes may change without notice.

## 6. Sources, read 2026-12-22

- Workshop, 2026-12-16: https://www.youtube.com/live/38f14vHSCFo
- Free workshop skills, 2026-12-16: https://higgsfield.ai/@adilinthewildtempo/blogs/free-higgsfield-workshop-skills
- HappyWan guide, 2026-12-08: https://higgsfield.ai/blog/happy-wan-prompt-guide
- Seedance 2.6, 2026-12-18: https://higgsfield.ai/blog/seedance-2-6-on-higgsfield
- Seedance 2.5 bracket syntax and limits: https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides
- Seedance 2.5 guide, 2026-08-13: https://higgsfield.ai/blog/seedance-2-5-prompting-guide
- Higgsfield MCP setup: https://higgsfield.ai/mcp
- Resolve 21.1 release, 2026-09-08: https://www.blackmagicdesign.com/media/partial/release/20260908-03
- Resolve MCP and Studio limit (trade press), 2026-09-08: https://digitalproduction.com/2026/09/08/resolve-21-1-adds-mcp-and-finally-gets-presets/
- Agent Skills specification: https://agentskills.io/specification.md
