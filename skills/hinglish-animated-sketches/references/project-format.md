# Portable sketch project, version 1

One project folder is one film. Move it as a unit. Only the skill's helper scripts need to be installed; no previous thread, saved skill state, fixed absolute paths or hosted service is needed. The default renderer uses your original drawn cast definitions, set plates and prop keys. It does not turn arbitrary words into authored animation by itself. The skill-enabled writer/director or the creator does that part.

## Start from your own text, or from a premise

```sh
python scripts/sketch.py init my-cut --script my-original.txt
# OR
python scripts/sketch.py init my-cut --topic "Our building has promoted the spare key to manager"
```

The first command copies the UTF-8 file **without rewriting a byte**. Keep any edits in a separate revision. The second writes an empty script and a **writer's brief**. Give both to your skill-enabled writing agent; ask it to pitch several reversals, choose one, do a cold read, and save the resulting words as `script.txt`. In either route, storyboard only after the complete take is chosen. The starter's counter, two people and card are a *template*, not an automatic interpretation of your script. Replace their wants, assets, actions, cameras and timing to fit your story. For a complete working specimen, see [Chutney Ka Wazan](../examples/chutney-ka-wazan/).

## Files

| File | Who makes it | What it means |
|---|---|---|
| `project.json` | Creator / directing agent | Art, spatial staging, shot order. No fixed dialogue slots. |
| `script.txt` | Creator / writing agent | The performed words, UTF-8. Keep acting notes elsewhere. |
| `narration.wav` | Narrator or chosen voice tool | One continuous original take. Use integer PCM WAV, 8–192 kHz, mono/stereo. No phrase-by-phrase production. |
| `cues.json` | Editor / alignment tool + reviewer | Exact audio fingerprint, exact script fingerprint, real cue times in **seconds**, plus which character is speaking. |
| Original PNG plates | Artist; optional | Declare by a relative path in a set, or use the built-in illustrated set. |

File references stay inside the project, not next to the Python executable. The commands below assume your shell is opened at the skill root; alternatively give the absolute paths of the entrypoint and project. Output filenames are relative to your shell directory. Commands never silently replace an existing cut.

## Make cuts from the actual recording

1. Listen to the chosen take uninterrupted. Find the moment where an expression or object **must** change. Note seconds at the first syllable, contact and reaction. In a waveform editor, zoom and listen either side of your marker; silence alone cannot identify a word or a mouth shape.
2. Give each shot in `project.json` a unique ID. The first starts at 0; the last ends exactly at the recorded WAV's end. Example with two shots named `offer` and `return` and an **illustrative** measured cut at 4.185 seconds:

   ```sh
   python scripts/sketch.py cue-sheet my-cut --source manual-listen --at return=4.185
   ```

   For a one-shot starter there is no `--at`. The command never guesses times. Don't type this example's timestamp for a different performance. Use `synthesis-markers` when boundaries come from real known synthesis events, `aligner-reviewed` for checked alignment, or `estimate` for an explicitly unverified rough cut only. Native TTS token events do not prove pronunciation or natural delivery.
3. Add honest speech spans to the generated JSON. Example row: `{"start":1.12,"end":2.61,"speaker":"lead","text":"वही तो मैं कह रहा था।"}` (illustration only). Use stable cast IDs. For a narrator not speaking through an on-screen mouth, use `"voiceover"`. A character may be off-camera; the mouth moves only if present. Times are ordered, nonoverlapping, beginning-inclusive/end-exclusive; leave rests as gaps. The selected mouth is animated by frame-window RMS, **not phoneme/viseme alignment**. For a cross-talk scene choose a visual focus per interval or build a custom multi-track adapter. Empty speech is allowed only as a no-caption/no-mouth workprint.
4. Convert each **measured** action time to a within-shot animation key: `at = (event_seconds - shot_start) / (shot_end - shot_start)`. Place preparation / contact / transfer / reaction around that real accent, not at robotically even intervals.
5. `python scripts/sketch.py check my-cut --strict`. The strict check requires measured timing, exact script + WAV fingerprints, and speaker spans. It checks those data, not whether the recording actually says the text. If you replace or edit the take, listen and re-time, **never just paste the new hash into the old cues**. Save prior versions outside your new project. For a draft only, `check` or `render` with `--allow-estimated` accepts clearly labeled estimates.
6. `python scripts/sketch.py render my-cut --strict --out first-cut.mp4 --srt first-cut.srt`. `--srt` writes an optional selectable sidecar, **not** burned-in text. `--preview` caps the longest side at 640 pixels; frame rate and timing do not change. For a final use full resolution. The H.264/AAC encoder keeps the entire take, does not add music, compress pauses, or fit/stretch speech to a guessed runtime; the video tail is rounded up by under one delivery frame.
7. Watch normally, once with sound off and once listening without picture. A passing strict check and decode are not a release decision.

## Art contract and units

Top-level fields are `schema_version:1`, short stable `id`, `title`, even integer `width,height`, integer `fps`, relative `script,audio,cues`, `cast`, optional `sets,props`, and ordered `shots`. IDs use letters, digits, dash or underscore. The skill defaults to 1280×720 at 24 fps. Other aspect ratios are a camera reframing job: a portrait crop does not magically restage the characters. Check phone-size composition and keep anything important within the chosen frame.

- **Cast:** ID → design. `skin,hair,shirt,pants,accent` are `#RRGGBB`. Choose `style`: crop, bob, bun, curls, sidepart; `build`: slim, stocky, tall, round; `glasses`: boolean. Change more than color: choose a physical contrast, a default posture and a personal object.
- **Sets:** ID → `{kind,wall,floor,accent}`. Interior bases include room, shop, kitchen, classroom, office, café (`cafe`); use street or rooftop for outdoor layouts. Or supply your own `background:"art/room.png"`; it replaces the procedural plate and must fit an original 16:9 stage. Do not use extracted reference frames.
- **Props:** ID → design. For any new object, provide a project-relative transparent PNG: `{"image":"art/grocery tote.png","size":65,"grip":[0.15,0.22]}`. The grip is the normalized point **on the artwork** that stays inside the palm. Keep silhouette and handle readable at phone size. Without custom artwork, built-in kinds include card, book, phone, cup, bag, stone, key, ticket, stamp, envelope and box. `size` gives approximate prop size in drawing units on the 1000-wide stage, not screen pixels. `mark` is an optional very short label on a card (don't explain a joke on a prop).
- **Shot:** `id,scene,actors,items,keys`. `camera:[cx,cy,zoom]` is a normalized stage center plus zoom (1 = wide); `camera_to` is an optional glide. Reframe to direct attention, not to hide a static pose.
- **Actors on stage:** map cast ID → `{x,y,scale,face,pose,mood,look}`. x/y are normalized foot coordinates (0,0 at upper left), scale 1 is standard. Base poses: rest, guard, think, offer, reach, recoil, point, shrug, proud, present, sag, heft. Set `face` left/right; set `look` independently for the listener's reaction. The body shifts from pose to pose, but repeating the same rig in every scene is not a substitute for acting.
- **Objects on stage:** map prop ID → either `{holder:"lead",hand:"near"}` or `{x:0.5,y:0.8}`. x/y is the world-space **grip point**. Put a repeated hold before release, move the characters' hands together, switch the prop's holder at contact, then separate. Changing owners across a wide gap can make the object float. Items may also specify `visible,scale,tilt,layer` (back/front). Start every animated actor/item in the shot's base map. Set `visible:false` until a planned reveal.
- **Keys:** cumulative list of `{at,actors:{...},items:{...}}`. `at` is a fraction of this shot, strictly increasing from 0..1; patches persist to the next key. Numeric channels interpolate. Repeat identical values at two key positions to hold. Only list changed fields. To pose/paint a completely different action, extend the small renderer modules or supply your own artwork/renderer; don't promise the stock library can draw any script.

### Cut-and-paste cue-sheet shape

```json
{
  "schema_version": 1,
  "audio_sha256": "<computed by cue-sheet from the complete WAV>",
  "script_sha256": "<computed from the exact UTF-8 script file bytes>",
  "timing_source": "manual-listen",
  "shots": [{"id": "offer", "start": 0.0, "end": 4.185}, {"id": "return", "start": 4.185, "end": 8.35}],
  "speech": [{"start": 1.12, "end": 2.61, "speaker": "lead", "text": "वही तो मैं कह रहा था।"}]
}
```

All numbers in this snippet are illustrative. The duration is taken from your real PCM WAV, not an assumed 8.35 seconds. A SHA mismatch prevents accidentally timing new audio to old animation. It is **not** identity verification or a transcriber. Cue updates are authored—not silently applied to another take. Audio rails, unintelligible syllables and someone speaking with the wrong rhythm still require listening.

## Legacy mode is separate

The existing `scripts/render.py` / `scene.json` tool is retained for Meera and Kabir's apartment, including the two original rigs and older shot tools. Its separate dialogue turns, file format and requirements are not the single-performance pipeline above; do not mix the two JSON formats. [Legacy format](render.md).
