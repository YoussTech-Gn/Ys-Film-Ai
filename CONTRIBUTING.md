# Helping with YS Film AI

Thank you for being here. Most people close the tab at this point.

You do not need permission, and you do not need to be a programmer. A clear "this confused me" is a real contribution.

## Something is wrong

[Open an issue](https://github.com/YoussTech-Gn/Ys-Film-Ai/issues/new) and tell me:

1. What you asked, in your own words. Paste the prompt if you can.
2. What you expected, and what you got.
3. Your agent (Claude Code or Codex), your system, and the version written at the top of `ys-film-ai/SKILL.md`.
4. If credits were involved: the model, the settings, the quoted price and the price you really paid.

Issues are public. Leave out API keys, client files, and faces or voices of people who did not agree to be there.

## Which project is it?

There are two, and they are easy to mix up:

| It is about | Report it in |
| - | - |
| Generating shots, prompts for a model, credits, the job log | YS Film AI, right here |
| Ideas, scripts, shot plans, choosing takes, checking a finished video | [YS Director](https://github.com/YoussTech-Gn/Ys-Director/issues) |

Not sure? Pick one. I will not send you to another counter with a form.

## You want to change something

For a typo, just send the pull request. For something bigger, open an issue first, so you do not lose a weekend on an idea I would have to refuse.

1. Fork the repo and make a branch.
2. Change one thing. Two ideas are two pull requests.
3. Run the tests:

```text
cd ys-film-ai
python -m unittest discover -s tests
```

On Windows, use `py -3` in place of `python`. You only need Python 3.10 or newer. The tests never call Higgsfield, so they cost nothing. GitHub runs them again on Linux, Windows and macOS when you open the pull request.

If you changed the guard and have Claude Code, also run `python evals/guard/run.py --scripted` from the repo folder. It uses a fake server and a fake model, so it costs nothing.

4. Open the pull request. Say what changed, why, and what you checked. "I did not test this on Windows" is a perfectly good sentence.

## House rules

- **No surprise bills.** Scripts never call Higgsfield or any other network. The agent does that, after the owner sets a limit.
- **No prices in the files.** They change faster than we can edit. A live quote is the only price.
- **Python standard library only** in the scripts.
- **The contract schema comes from YS Director.** Change `production-contract.schema.json` there first. A test here notices if the copy was edited.
- **Say how you know.** A fact about a tool or a model needs a source and a date. A guess is welcome when it says it is a guess.
- **Write for a tired person.** Short sentences, common words. A joke is fine if the sentence still works without it.

By sending a change, you agree that it is shared under the [MIT License](LICENSE).
