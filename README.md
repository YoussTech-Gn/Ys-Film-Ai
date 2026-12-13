# YS Film AI

Plan, review and finish commercial videos with an AI agent.

## Install

Open your project in Codex or Claude Code and paste this:

```text
Install YS Film AI from:
https://github.com/YoussTech-Gn/Ys-Film-Ai

Copy the complete ys-film-ai folder into the skills directory
for the agent I am using in this project.
Verify that ys-film-ai/SKILL.md is installed.
Tell me how to invoke it in a new session.
```

In Codex the project skills directory is `.agents/skills/`.
In Claude Code it is `.claude/skills/`. GitHub access to this
repository is required. You can also download the repository
archive and give the extracted folder to your agent.

## Use it

Start a new session. Type `$ys-film-ai` in Codex or
`/ys-film-ai` in Claude Code, then describe your project.

> Review this ad at phone size. List the most important problems,
> their timestamps, and the smallest fixes.

The skill can also plan shots, guide production and prepare a
delivery review. Actual visual and sound judgments require the
video and playback tools. Local technical checks require Python,
FFmpeg and ffprobe. Pillow is needed for contact sheets.

YS Film AI includes the production and review toolkit also used by
[YS Director](https://github.com/YoussTech-Gn/Ys-Director).

## License

MIT License. Copyright (c) 2026 YoussTech. See [LICENSE](LICENSE).
