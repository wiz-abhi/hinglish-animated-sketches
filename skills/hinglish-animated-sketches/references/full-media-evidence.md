# Direct full-media evidence (24 December 2026)

The study covered three public episodes. Decoded measurements and inspected frame sequences supersede the earlier preview-only restrictions for those files. They are source-specific observations, not the original animation project. No source media, transcript or character assets are bundled. Captions are automatic and used only for scene interpretation, not exact dialogue or voice timing.

| Episode | Upload runtime | Delivery | Decoded video frames |
|---|---:|---|---:|
| [Indian Winter Struggles](https://youtu.be/ZB6HeCEaDXo) | 566.083s | 854×480, H.264, 24fps | 13,586 |
| [Middle Class Round Table EP01](https://youtu.be/miEoodma_q0) | 621.431s | 854×480, H.264, 24fps | 14,913 |
| [School Annual Function EP06](https://youtu.be/eHQWaFDZvn4) | 553.783s | 854×480, H.264, 30fps | 16,612 |

## Motion: observed vs derived

- Consecutive-frame mean absolute luma difference (MAD, 0–255, grayscale reduced to 160×90 for Winter/Table, 320×180 for School): 49.4%, 50.3%, 49.0% of adjacent pairs respectively <1. Winter even/odd median differences are similar; no global alternating exposure pattern. School's very strong modulo-five near-duplicate phase in selected scenes (98.6% at 36–60s, compared with 7.6–11.8% elsewhere in cycle) is consistent with 24→30fps conversion, not proof of original animation timing. These are composite-image change measures; compression, unchanged backgrounds, repeated frames and local face motion all affect them. Never infer unique drawing count or source software.
- Winter prop explanation 145–148s has 63.9% close-to-held transitions (<0.3 MAD) while 349–351.1s pullback and 7.5–10s cycling have none below that threshold. Table 470–472.875s has 78% of pairs <1, yet the speaker's face and hand poses develop. School 296–304s chase has 69.6% >8 MAD versus 16% during the staff meeting 36–60s. **Design implication:** allocate motion to the current narrative focus; quiet dialogue can be selectively animated, physical action earns smooth translation, cycles, camera and scale changes.
- Winter's visual-change clusters grow from ~21/min in the first two minutes to ~42/min at the finale, as calculated by a thresholded luma/pixel change detector and 0.25s clustering. Table's FFmpeg scene threshold 0.19 produces 594 candidate changes, 423 clusters using >125ms spacing; School threshold 0.25 produces 528 detections. These detectors include pans, smears and gestures, miss some real cuts, and use different settings. They are **not edit counts**, directly comparable episode scores or production targets.

## Evidence log: timed frame sequences

| Episode / time (approx.) | Observed movement, framing and payoff |
|---|---|
| Winter 0:07.1–0:09.9 | Angled group riding shifts around 7.46s to a frontal group; pedaling repeats while one child gestures and others glance across. |
| Winter 0:23.1–0:25.7 | Bedside exaggerated hands hold for over a second; abrupt cut to cold street. Long body payoff, then new vignette. |
| Winter 2:01–2:03.54 | Fire and halo animate against coherent street composition; friends alternate gestures and eyes; hard cut into warm home. |
| Winter 2:25–2:28 | Father holds prop, flourishes/inspects it, changes gaze and points. At 146.750–147.917s mouth shape labels change (open, closed, teeth, rounded), often held 1–4 encoded frames while much of the face stays still. Coarse mixed-RMS drop accompanies a closure and reopening around 146.92–147.00s; another closure occurs during substantial energy. Not proof of phoneme mapping or speaker attribution. |
| Winter 5:39–5:52 | Prop reveal, background darkens/softens as narrator is superimposed; progressive overhead pullback turns a labor gag into an exaggerated scale/world joke at 351.12s. Actual movement, not merely a stack of stills. |
| Winter 8:43–8:46 | Wide crowd tableau holds ~1.5s; cut ~524.92 to a two-shot, then tighter ~525.50 as faces react. |
| Table 0:00–0:29 | Home-base angles and reaction inserts alternate with explanatory fantasy/action; group task is physically enacted rather than simply described. |
| Table 4:55–4:57.5 | Face state swaps include single frames, ~3-frame blink and ≥6-frame mouth hold; cut 295.833s to over-shoulder grouping, 296.125 gesture, ~296.250 prop reveal, 297.458 illustrative cutaway. Stable listeners emphasize the speaker and prop. |
| Table 7:25–7:28 | Diagram changes at 445.208; gestures/mouth animate against held board; 447.375 camera reveal widens to show the absurd social context. Distinguish cut from reveal. |
| Table 7:50–7:53 | Seated speaker leans on hand, changes eyelids/mouth and hand gesture; new silhouette with both hands braced at 471.750s. Background remains coherent. |
| Table 8:57–9:00 | Headlight/scooter moves across static night plate, cut 537.9167s to deep road with sleeping dog foreground; anticipation, rider approaches, scales larger, cut 539.9167 to detail. |
| School 0:38.5–1:00 | Overhead institutional table → over-shoulder → wide, held 41.53–48.47 (~6.9s) with staggered local movements → medium pairs and speaker/reaction shots. |
| School 3:17–3:21 | Darkened group isolates narrator; momentary stretched smear; return to coach. Transitions also use brief directional blur. |
| School 4:48–5:04 | Diagonal split close-up, tilted corridor, high-angle stair shot, blur, overhead run, foreshortened pursuer. Approximate repeating-pose lags 0.5s and 0.33s in sampled segments are not proven original rig loops. |
| School 6:22–6:30 | Held classroom setup with face/lid changes; over-shoulder prop throw; impossibly extended arm 385.83–386.17 followed by a sustained group reaction. Deliberate cartoon physics. |

## Texture, art direction and environmental continuity

Observed full imagery has strong dark readable contours, mostly flat figure fills with localized shading/stubble/hair marks, irregular painted and scuffed backgrounds, perspective tiles/walls, overlapping furniture, chalkboard diagrams, curtain folds and small lived-in props. Domestic scenes use warm color against cooler furniture accents. Night scenes use blue/gray palette, warm fire or headlight cones and depth haze. Larger effects (tints, spotlight, silhouette, smear, dramatic split) are editorial punctuation, not universal overlays. Foreground expressions stay legible. Design original faces, proportions, outfits, locations, lighting and set props; do not trace exact signature figure designs or layouts. Recommended layered implementation details are in [visual production](visual-production.md).

## Audio and writing evidence

All three AAC tracks were measured as existing mixed audio; no isolated stems or reliable pitch/emotion/diarization or native subjective listening verified. 20ms stereo PCM RMS windows (16kHz analysis): P10–P90 range Winter −44.8 to −21.0 dBFS, Table −40.5 to −18.0, School −45.9 to −15.5. Whole-mix energy often falls for 0.16–0.38s in active exchanges and 0.46–1.04s near transitions/responses; this is not proven speech silence. Source levels differ: FFmpeg EBU R128 Winter −21.1 LUFS (−3.3dBTP, LRA 5.4), School −15.2 LUFS (~0dBTP, LRA 4.0). Do not copy those peaks/absolute levels or assign energy changes to specific instruments, voices or effects. ASR cue density about 23–26 starts/min, not speech turns or shot rate. See [dialogue and audio direction](dialogue-and-audio.md) and [initial narrative observations](observations.md).

**Inference limits:** frame measurements are direct, while suggested original production techniques are derived from these visible effects. Mouth/energy correspondence is coarse; no claim of exact phoneme alignment, source voice identity, production rig/software, separate effects/music/voice level, or universal cadence. No protected music or reference dialogue should be copied. Verify any final original media independently in rendered picture and audio.
