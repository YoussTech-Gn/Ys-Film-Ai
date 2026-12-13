# Generation and camera direction

## Shot card
For each shot: ID, story purpose, start/end frame, subject and action, environment, product state, camera position/height/angle/lens intent, motion, lighting, composition, entry/exit state, reference IDs, audio cue, risk and acceptance evidence. Maintain screen direction, geography, eye lines, wardrobe, prop positions, hand grip, packaging open/closed state, liquid level, reflections and contact shadows for continuous action. For POV explicitly map actor position, view direction, hands, surface and what the camera can see. Break continuity deliberately only if story allows and record why.

## Select method per shot
| Shot | Prefer | Fallback |
|---|---|---|
| Exact hero logo/label/geometry | real photo/video, verified CGI, tracked label | image-to-video with locked reference + post |
| Character or location continuity | reference-conditioned generation / reusable elements | approved keyframes and controlled compositing |
| Hand interaction / liquid / complex physics | practical footage, rigged CGI, constrained short action | reference animation with inspection; simplify angle/action |
| Background or abstract element | text-to-video or procedural | stock with rights |
| End card and text | vector, text layers, deterministic layout | high-res flat PNG and editable typography |

Read provider docs for actual model capabilities. Higgsfield reusable elements and camera controls, Runway motion prompts and Veo supported reference/endpoint controls are examples, not universal APIs (R5–R7). Verify model version, plan, input formats, output resolution, duration, watermark, seed support, usage rights, costs, region and confidentiality before sending assets. Never pretend a seed guarantees reproducibility across model changes.

## Prompt compilation
Keep reference image responsible for appearance when image-to-video supports it. Describe motion in concrete positive language: action, direction, speed, camera movement, environmental response and end state. Avoid contradictory camera cues and motion baked into a still. Use model-specific syntax only if documented. Separate generation intent from editor-only instructions. Start with one primary action for hard interactions; use multiple beats only when the model and shot support them. Choose clip length according to action and model, including handles. Do not hardcode 3–5s or one camera move across all projects.

Approve critical keyframes before costly animation. For hand shots verify grip, fingers, contact, force, occlusion and anatomy. For liquid verify gravity, flow, volume plausibility, cap state and spill continuity. For POV, compare entry/exit frames to location and preceding action. Vary one causal parameter per retry, preserve accepted references, log input/prompt/model/settings/output/rejection reason/cost. Review at speed and frame-by-frame around risk events. A repeated defect is a routing problem: change source, method, camera, timing or compositor rather than blind prompt escalation. Stop at agreed budget; if none, do not spend paid credits. Use only authorized job execution and local polling within available runtime; do not promise asynchronous results.
