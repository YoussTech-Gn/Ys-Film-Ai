# YS Film AI

**You bring the shot plan. Your AI agent makes the shots on Higgsfield, and writes down every credit it spends.**

## Install

Feeling lazy? Good, so am I. Open your project in Codex or Claude Code, paste this, and let the agent do the work:

```text
Install YS Film AI from:
https://github.com/YoussTech-Gn/Ys-Film-Ai

Copy the complete ys-film-ai folder into the skills directory
for the agent I am using in this project.
Verify that ys-film-ai/SKILL.md is installed and says version 2.4.0.
Tell me how to invoke it in a new session.
```

You need Python 3.10 or newer, and [Higgsfield connected](https://higgsfield.ai/mcp) to your agent when you want to generate.

In Claude Code 2.1.275 or newer you can install it as a plugin instead, with one line. Pick one way, not both:

```text
/plugin install ys-film-ai --marketplace YoussTech-Gn/Ys-Film-Ai
```

<details>
<summary>Prefer to do it by hand?</summary>

[Download the project](https://github.com/YoussTech-Gn/Ys-Film-Ai/archive/refs/heads/main.zip) and copy the inner `ys-film-ai` folder, the one with `SKILL.md` in it, to:

| Your agent | Put it here, inside your project |
| - | - |
| Claude Code | `.claude/skills/ys-film-ai` |
| Codex | `.agents/skills/ys-film-ai` |

</details>

**Already have it?** Delete the old `ys-film-ai` folder before you copy the new one, and turn [the guard](#the-guard) on again if you use it. Coming from version 4.0.0 or `ai-commercial-director`? Those did a different job, so read [MIGRATION.md](MIGRATION.md) first.

## Your first five minutes

Start a new session. Type `/ys-film-ai` in Claude Code, `/ys-film-ai:ys-film-ai` if you installed the plugin, or `$ys-film-ai` in Codex. Then talk to it normally:

> Start a project from this shot plan. Quote every job and show me the total before I set a credit cap.

That costs nothing. You get a number, and you decide. Later you can ask things like:

> Shot S04 came back with the cup passing through the table. Repair it with one change.

> How many credits are left, and which drafts expire this week?

## See what it made

[![A watch repairer winds a stopped pocket watch, and every other clock in the shop stops](docs/media/stopped-watch-1080p.webp)](docs/media/stopped-watch-1080p.mp4?raw=true)

*She fixes one watch and breaks every clock in the shop. We have all had that kind of day at work. The preview is small and silent, and the ticking is half the story, so [download the 1080p clip with sound](docs/media/stopped-watch-1080p.mp4?raw=true) (4 MB).*

This skill made that clip, in version 2.3.0: three shots, 11 seconds, 1080p, in one job of **44 credits**. The pictures that guided it came from an earlier 480p version of the scene and had cost 6.49.

It did not go perfectly, and I would rather you hear that from me:

- In the close-up, the second hand starts moving before she has finished winding. An eager little watch.
- I paid another 44 credits to fix that. The second take had the same eager watch, and this time the clocks on the wall forgot to stop. So you are looking at the first take.
- What did work: the price of each take was known before it was sent, and the log matched the account to the last credit.

The [full story of this clip](docs/proof/1080P-RESULT.md) is in the repo, and so is [the first one, at 480p](docs/proof/RESULT.md), with its own mistakes.

## What it does for you

AI video is fun until you ask where the credits went. With this skill, your agent:

1. **Asks the price first.** It gets a live quote for every job before anything is paid for.
2. **Waits for your limit.** You set a credit cap. The log refuses to set aside credits for a job that would go over it, and [the guard](#the-guard) can stop the call itself.
3. **Prepares the pictures.** Faces, places and props come first, to help your character stay the same person in the next shot.
4. **Writes the prompts and sends the jobs.** Neighbouring shots can share one job.
5. **Repairs with one change at a time.** If a cup passes through a table, it looks for a free way out first, such as a trim. If it has to pay for a new take, a script compares the new job with the old one and refuses a second change. Shots that share a job are all made again, so it keeps the good ones it already has. No repair is guaranteed. [Ours failed](docs/proof/1080P-RESULT.md).
6. **Checks the bill.** It compares the charges in your Higgsfield account with its own log and names any it cannot explain.

## The guard

The agent sends the jobs. Without help, your cap only works while the agent remembers it. So ask for a bouncer:

> Turn on the guard for this project. Show me the settings before you write them.

| | Ledger mode | Guard mode |
| - | - | - |
| Who writes down the price | The agent | The guard, straight from Higgsfield's answer |
| A paid call nobody reserved | Goes through | Stopped |
| The same job sent twice | Goes through | Stopped |
| A new or higher cap | Nobody asks | Claude Code asks you, with the number. In Codex the call stops until you approve the cap in your own terminal |

Your yes covers the cap, not each job. While there is room under it, the guard does not ask again.

It runs on your computer as a hook in Claude Code 2.1.295 or newer, or in Codex, and it costs nothing. It is off until you turn it on, also when you installed the plugin. It is a good bouncer, not a bank vault:

- It cannot see calls made outside the Higgsfield tools, and an agent with a terminal could switch it off.
- It is weaker in Codex, which has no setting to stop a call when a hook crashes.
- It can also stop a tool of the same name from another service in that folder, such as `generate_image`. [One setting](ys-film-ai/references/session-and-budget.md#turn-the-guard-on) limits it to Higgsfield.

Look at your Higgsfield balance yourself too. Trust, but count.

## No shot plan yet?

Then start with its sister, [YS Director](https://github.com/YoussTech-Gn/Ys-Director). Director does the thinking, Film AI does the spending. Like most siblings, they get more done when they are on speaking terms.

| You want to | Use |
| - | - |
| Turn an idea into a script or a shot plan | YS Director |
| Generate those shots without losing track of credits | YS Film AI |
| Make a title, a chart or a map that moves, for zero credits | YS Director |
| Pick the best take, or check the video before delivery | YS Director |

Film AI also works alone. It will just tell you that nobody has approved the creative side or run the technical checks.

## What is tested, and what is not

- **One paid scene is all the proof there is.** It was made with one video model, at 480p and again at 1080p. That is a start, not a guarantee.
- **At 1080p the money was right and the picture was not.** The guard, the log and the account agreed on all 88 credits. One shot has a timing defect, and the one paid repair did not fix it. [The result, failures included](docs/proof/1080P-RESULT.md).
- **The guard has watched two paid jobs, both in Claude Code.** Both went through once. It could not read the job number of the first one. That was corrected, and the second was recorded by itself. In Codex it has not been tried.
- The scripts pass their tests on Linux, Windows and macOS.
- In Claude Code the right skill woke up by itself in all 15 test requests, each tried three times. That is a small test with one model.
- **In Codex it is not reliable yet.** The test broke off after 6 of 15 requests, and in 3 of those Codex opened Film AI together with Director. Call the skill by name there.

The details are in [VALIDATION.md](VALIDATION.md).

## Want to help?

Found a bug, a confusing sentence, or a model limit that changed overnight? [CONTRIBUTING.md](CONTRIBUTING.md) tells you what to do in two minutes. You do not need to spend a single credit.

## License

MIT License. Copyright (c) 2026 YoussTech. Use it, change it, make something good with it. See [LICENSE](LICENSE).
