# Take repair

Use this when a generated take comes back. Film-Ai records the take, says whether it could work, and repairs what fails. Choosing the take for the film belongs to Director. Grades and sources: [how to read these guides](session-and-budget.md#how-to-read-these-guides).

## Who decides what

| Verdict | Set by | When |
| - | - | - |
| `rejected` | Film-Ai | The shot cannot be used |
| `usable` | Film-Ai | The shot could work, seen alone |
| `selected`, `waived` | Director's take audit, or the person in charge | After seeing it between its neighbours |

The four-step diagnosis, the severity test and the waiver rules are in Director's `references/take-audit.md`. They are not repeated here. **Without Director**, stop at `usable` and ask the person in charge to choose. A waiver always needs their reason.

## Log first, then judge

Finish the job in the ledger before discussing the picture, so a bad take is still counted. Then add one row per shot to `take-log.csv`:

- `job_id` from the ledger. Leave `cost` and `currency` empty, because the cost belongs to the job.
- `src_start_frame` and `src_end_frame`: where this shot sits in the generated clip, counted at the contract `fps`. The end frame is not included. At 24 fps, a shot from 2.0 to 5.5 seconds is 48 to 132.
- `verdict`, and for a defect also `defect`, `failure_class`, `root_cause` and `next_action`.

One job can hold both rejected and usable shots. **Do not reject a whole job because one shot failed.** The workshop's final scene was cut together from two takes, shot by shot, without a new generation (Observed, W 4:28:18).

## Before you spend again

Go down this list and stop at the first one that solves it.

1. Is another take of this shot already `usable`?
2. Does a trim remove the defect? For a reference picture, [does a crop](assets.md#crop-before-you-repeat)?
3. Is it harmless to the story? Send it to Director as a possible waiver.
4. Can a small edit of the clip fix it? This is a new paid job.
5. Generate again. Save the new prompt, then quote and reserve it. The room for this is the `available` credits under the cap.

Grade: Hypothesis, cheapest first. Steps 1 and 2 follow W 4:28:18 and 4:26:56.

## Change one thing

1. Write the time and the visible defect: "frame 38, cup passes through the table".
2. Choose one `root_cause`. It is a guess until the next take.
3. Change only that. Same model, settings, references and length.
4. Write the change in `next_action` and save the prompt as a new version. In the new request, name the old job: `"repairs": "JOB_ID"`.
5. Compare the same moment in both takes, then look at the whole take again.

With `repairs`, preflight compares the new request with the old job: the text of the prompt, each reference file, the model, the resolution, the ratio, the length and the shots. It refuses a second difference, and it refuses to send the same request a third time. A job logged before 2.3.0 has no prompt to compare, so the check is UNVERIFIED (Script).

Sometimes more has to change, for example a shorter job for one shot out of three. That is a new approach and not a repair. Leave `repairs` out and tell the owner that the two takes cannot be compared. Preflight then only warns that the shot was generated before (Script).

| `root_cause` | What to change | Do not |
| - | - | - |
| `asset` | Repair or replace the reference, [from the original](assets.md#edits) | Argue with the picture in words |
| `prompt` | Rewrite the one line that is missing or contradicts itself. Remove what caused it before adding | Rewrite the whole prompt |
| `previs` | Fix the blockout, get it [approved again](shots-and-previs.md#approve-it), render it again | Correct a wrong path in words |
| `continuity` | State the starting condition again, or ask Director about the order | Change the order yourself |
| `model` | Simplify the action or run the same request on another model | Send the same request a third time |

| Rule | Grade | Source |
| - | - | - |
| Name the problem, find its cause, change one thing at a time | Observed | W 1:26:37 |
| Look for the cause in the text and references before adding words | Observed | Skill: Film Take Check |
| A defect that was not in the previous version came from what was added since. Remove that first | Observed | Skill: Seedance Shot Prompt |
| Clear the face, structure and movement before asking for better light or style | Observed | W 1:21:07 |

A new take of a group makes every shot again, the good ones too. In the [1080p run](https://github.com/YoussTech-Gn/Ys-Film-Ai/blob/main/docs/proof/1080P-RESULT.md) the repair of S02 left S02 as it was and broke S03 (Observed, one scene). So keep the usable shots of the old take, and take only the repaired shot from the new one.

If an effect must wait for its cause inside one shot, and the first take ignores that, do not only reword it. The same scene showed the effect too early in three takes with three prompts (Observed, one scene). Split the shot, or hide the effect until its moment.

An unchanged rerun is a fair test only when nothing in the prompt or references explains the defect. It counts as a repeat.

## After two repeats, switch method

If the same defect returns in two retries after the first failure, stop retrying that way (Hypothesis, the same limit as in Director's take audit). Preflight counts repairs of the same kind in a row. It refuses the third if `take-log.csv` shows the same `failure_class` on the same shot each time, and asks if the log does not say (Script). Choose one:

- Change the angle or framing so that the defect cannot be seen.
- Split the shot at a cut, or remove the second event.
- Add spatial control: opening shot, map or [previs](shots-and-previs.md#choose-the-cheapest-control-that-works).
- Use another model, tested on this same shot.
- Finish it in the edit, or film it.

Changing the action, the cut or the story needs Director. A cap or an agreed budget can stop the loop sooner.

## Send to Director

Per shot: shot ID, take ID, file, frame range, verdict `usable`, any visible defect, and what depends on it as far as you know. Ask one clear question, for example: "S04 uses the right hand and the row asks for the left. The picture is clean. Waive it or repeat it?"

If watching the cut shows that a shot is missing, propose it. Director adds the row with a new ID. Existing IDs never change.
