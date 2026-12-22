# YS Film AI

Turn an approved shot plan into generated takes through Higgsfield, within a credit limit you set, with every paid job recorded.

An AI agent uses this skill to group shots into jobs, prepare references, write prompts, check a request before it is paid for, and repair takes that fail. It keeps a log of what each job cost and when a draft expires.

> **Version 2.0.0 changed what this skill does.** It no longer plans or reviews videos. For that, install [YS Director](https://github.com/YoussTech-Gn/Ys-Director). See [MIGRATION.md](MIGRATION.md).

**Tried on one paid scene so far**, three shots at 480p. That is weak evidence, and no final at 1080p has been made. See [VALIDATION.md](VALIDATION.md).

## Which skill do I need?

| You want to | Use |
| - | - |
| Develop an idea, a script or a shot plan | YS Director |
| Generate the planned shots and control the credits | YS Film AI |
| Choose the final take, review a cut or check a delivery | YS Director |

They work together through shared project files. YS Film AI also runs alone, but then it marks creative approval and technical QC as missing.

## Install

Open your project in Codex or Claude Code and paste this:

```text
Install YS Film AI from:
https://github.com/YoussTech-Gn/Ys-Film-Ai

Copy the complete ys-film-ai folder into the skills directory
for the agent I am using in this project.
Verify that ys-film-ai/SKILL.md is installed and says version 2.1.0.
Tell me how to invoke it in a new session.
```

In Codex the project skills directory is `.agents/skills/`.
In Claude Code it is `.claude/skills/`. You can also download the
repository archive and give the extracted folder to your agent.

You need Python 3.10 or newer for the scripts, and a
[Higgsfield connection](https://higgsfield.ai/mcp) in your agent to generate anything.

## Use it

Start a new session. Type `$ys-film-ai` in Codex or
`/ys-film-ai` in Claude Code, then describe the work.

> Start a project from this shot plan. Quote every job and show me the total before I set a credit cap.

> Shot S04 came back with the cup passing through the table. Repair it with one change.

> How many credits are left, and which drafts expire this week?

Nothing is paid for until you set `credit_cap` in the project contract. The ledger refuses to reserve a job that would go over it. The agent sends the jobs, so this protects you only while it follows the skill. Check the balance in your Higgsfield account too.

## License

MIT License. Copyright (c) 2026 YoussTech. See [LICENSE](LICENSE).
