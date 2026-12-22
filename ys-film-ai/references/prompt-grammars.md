# Prompt grammars

Use this to write the video prompt for one planned job. Grades and sources: [how to read these guides](session-and-budget.md#how-to-read-these-guides). Vendor pages were read on 2026-12-22. Read the page of your model again when the snapshot is older than 14 days.

## The request template

Fill these in order before writing any prompt (Observed, W 1:10:48). An empty line means the shot is not ready.

```text
Model:
Number of shots:
Seconds per shot, setup included:
Who and where (elements):
Action, one per shot:
Line, exact words in quotation marks, with language:
Tone of the line:
```

Then add what the plan already decided: first state, last state, sides of the frame, light, camera, sound.

## Rules for every model

| Rule | Grade | Source |
| - | - | - |
| Give each reference one job in words: face, place, movement or sound | Official workflow | Seedance 2.5 and HappyWan guides below |
| Do not describe again what a reference already shows. Spend words on action and camera | Official workflow | [HappyWan guide](https://higgsfield.ai/blog/happy-wan-prompt-guide) |
| Write time ranges that follow each other without gaps. They budget time and are not exact cut points | Official workflow | [Seedance 2.5 guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides) |
| Give **every** shot a range longer than its planned length, and end its action before the range ends: [margins](shots-and-previs.md#give-every-shot-a-margin) | Trial | Proof |
| Say "while" for things that happen together. Otherwise they tend to play one after another | Observed | Skill: Seedance Shot Prompt |
| Say where each person looks. Without it they tend to look into the lens | Observed failure | Skill: Seedance Shot Prompt |
| Describe the state you want. Naming an unwanted thing, even to forbid it, can bring it in. For stills of places there is [an exception to try](#seedream-55) | Observed failure | Skill: Film Take Check |
| Leave about 2.5 words per second for plain speech, less for slow speech. If the contract has `speech_rates`, that wins | Observed | Skill: Seedance Shot Prompt |
| Do not rely on generation alone for text, logos or subtitles that must be exact. Finish them in the edit | Official workflow | [Seedance 2.5 guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides) |
| Ask in plain words: "No background music". It lowers the risk but does not remove it, so listen to every take | Observed failure | W 1:56:58, 3:05:01 |

## References in the prompt

Through the Higgsfield MCP there are two ways, and they are easy to mix up:

| Way | In the prompt | Grade | Source |
| - | - | - | - |
| Saved element | The element's ID in triple angle brackets: `<<<ELEMENT_ID>>>`. A typed `@Mara` alone links nothing | Official workflow | Live: `show_reference_elements` |
| File attached to the job | A numbered tag such as `@Image 1`, with its job in words | Official workflow | Vendor guides below |

UNVERIFIED: whether saved elements change the numbering of attached files in the same job. Use one way per job, or prove the mix with a cheap test.

Keep the contract name beside each ID in the saved prompt file, for example `@Mara = <<<ELEMENT_ID>>>`, so a person can read it.

## Seedance

Models: `seedance_2_6`, `seedance_2_5`.

| Topic | 2.5 | 2.6 |
| - | - | - |
| Reference tags | `@Image 1`, `@Video 1`, `@Audio 1`, each with its role | The same tags, with and without the space, in the [vendor document](https://docs.byteplus.com/docs/en/modelark/seedance-2-6.md) |
| Shots | Time ranges such as `0-5 seconds:` or numbered shots | Time ranges appear in the vendor's 30-second example |
| Special brackets | Optional: `()` music, `<>` sound effects, `{}` dialogue, `【】` subtitles | UNVERIFIED. The 2.6 document does not mention them |
| Dialogue | Name the language before the line if it is not Chinese | UNVERIFIED as a rule. Do it anyway, it costs nothing |
| Start or end frame with other references | UNVERIFIED | UNVERIFIED. The catalog suggests yes, another host forbids it |

Grade: Official workflow for the 2.5 column ([guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides), a copy of ByteDance's own, undated). For 2.6, Official workflow where the document is named.

- **Default to plain words in both.** The 2.5 guide says natural language is enough and brackets only separate things more clearly.
- **Quotation marks or braces for a line?** The vendor offers braces, the workshop skill uses quotation marks. No comparison was found. Use quotation marks. Try braces on 2.5 only if a direction gets spoken or a line comes out in the wrong language.
- **Do not write `(no music)`.** Parentheses mark music in 2.5. That this triggers music is Hypothesis, and the plain sentence avoids the question.
- Brackets here are prompt text. The triple brackets of an element ID are a different thing.

```text
Two shots, 10 seconds, real speed. @Image 1 is Mara: face, hair and clothes. @Image 2 is the diner: design and light only, not its camera angle.
0-4 seconds: medium shot from the counter side. Mara pushes the door open and, while it swings shut, looks along the booths toward the right of the frame.
4-10 seconds: close-up, her head left of the middle. She sets the thermos down, then says quietly in English: "I was told someone would be here."
Sound: rain on glass, the door, her breath. No background music.
```

## HappyWan

Models: `happy_wan`, `happy_wan_prime`. Vendor: [Alibaba guide](https://www.alibabacloud.com/help/en/model-studio/happywan-guide), updated 2026-12-21.

| Topic | Rule | Grade | Source |
| - | - | - | - |
| Tags | `@Image1`, `@Video1`, `@Audio1`, without a space. Numbering restarts for each type and follows the order of attachment | Official workflow | Alibaba guide |
| Shots | Time ranges, or `Shot 1` with its range | Official workflow | Alibaba guide |
| Dialogue | Speaker, language in parentheses, then the line in quotation marks | Official workflow | Alibaba guide |
| Start or end frame | Cannot be combined with any reference | Official workflow | Alibaba guide, Live |
| Audio references | 45 seconds in total. Preflight checks this for `happy_wan`. The guide does not name Prime, so add them up yourself there | Official workflow | Alibaba guide |
| Acting | Give the situation and the reason for the emotion, not the muscles | Observed | W 4:11:46 |
| Camera | One move per shot. Several moves or fast pans tend to jitter | Official workflow | [Higgsfield guide](https://higgsfield.ai/blog/happy-wan-prompt-guide), 2026-12-08 |
| Weak spot | Small detailed objects and hands in close-up | Official workflow | The same guide |

```text
weak:    Her brow tightens, her lower lip trembles, her eyes fill.
better:  She has waited all night for a buyer who is not coming, and this is the moment she knows it. She does not want anyone to notice.
```

## Muse Video 2

Model: `muse_video_2_0`. 720p only, so preflight refuses it for a larger delivery. Meta's own [announcement](https://about.fb.com/news/2026/12/introducing-muse-image-2-muse-video-2-new-ai-features/) has no prompt syntax. These rules come from two hosts, so test them first.

| Topic | Rule | Grade | Source |
| - | - | - | - |
| Length | A few full sentences can be enough. Add timings per shot when the cuts matter | Observed | W 4:58:14. [Higgsfield guide](https://higgsfield.ai/guides/muse-video-2), 2026-12-16 |
| Tags | `@Image1` or `@Image 1`: the two hosts write it differently | Official workflow | The same guide, [Runware](https://runware.ai/docs/models/meta-muse-video-2/guides/reference-images), 2026-12-16 |
| Dialogue | Each line once, in quotation marks, with the speaker named | Official workflow | [Runware](https://runware.ai/docs/models/meta-muse-video-2/guides/prompting), 2026-12-16 |
| Text in the picture | Quote the exact words and name the surface. Check the spelling through the whole move | Official workflow | The same page |
| Start or end frame | Not offered on Higgsfield | Official workflow | Live |

## Seedream 5.5

For stills and edits. One change per edit, then the list of what must stay. Put words that must be printed in quotation marks and say where they go ([Higgsfield](https://higgsfield.ai/blog/seedream-5-5-higgsfield), 2026-11-09, Official workflow). Before a second edit on the same image, read [edits](assets.md#edits).

**Exclusions in stills.** First describe [the whole room and its lights](assets.md#location). Then one short exclusion may close the prompt, for example "no people, no windows, no text". A host of the model writes its own examples this way ([Runware](https://runware.ai/docs/models/bytedance-seedream-5-5/guides/prompting), 2026-11-09, Official workflow). Whether it really keeps a window out is a Hypothesis: our paid scene had no exclusion in the prompt, so the two ways were never compared. If the thing appears anyway, [look for a crop](assets.md#crop-before-you-repeat), then remove the exclusion instead of making it stronger.

## Previs in the prompt

The Seedance 2.5 guide separates two kinds (Official workflow, [guide](https://higgsfield.ai/enterprise-help-center/platform/seedance-prompt-guides)). Decide which one you have:

| Kind | Take from it | Ignore |
| - | - | - |
| Coarse: plain blocks | Paths, positions, camera, cuts | Shapes, materials, empty set |
| Fine: finished models | The above plus structure and layout | Grey materials, empty background |

```text
@Video 1 is a coarse blockout. Take only the walking path, positions, camera movement and cuts from it. Ignore its grey shapes and empty set.
The orange figure is the person in @Image 1. The white cylinder is her steel thermos.
```

Write acting, eyes and lines in words, because a blockout has no face (Observed, Skill: Previz to Film). The same wording on HappyWan or Muse is UNVERIFIED.

## Before you quote

1. Save the prompt at the `prompt_path` of the request.
2. Every reference in the request appears in the prompt with a role, and the other way round.
3. Shot count and total seconds match the request. Each range is the planned length plus its margin.
4. Each line is there once, and fits its time.
5. Go to [the paid job loop](session-and-budget.md#one-paid-job-start-to-end).
