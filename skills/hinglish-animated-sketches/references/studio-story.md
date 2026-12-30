# Direct a story, then compile the picture to its performance

Use this when your input is a sentence or a supplied script and you want **editable direction rather than the fixed starter scene**. The author (the skill-enabled agent or a human) makes the creative choices. This offline compiler does not contain an LLM and does not call one. An artist is not expected to write Python.

## A picture that adds information

For each scene identify where people stand relative to a real anchor (counter, entrance or desk) and which side of the camera line they occupy. A reset to the same left-right wide at the same scale is not establishing a new space. A wide that makes the actors smaller than a phone thumbnail earns its duration only if the geography or action reads there. On a revealing line, ask whether the evidence or the listener's response is the more useful image. A detail the audience *needs* to see deserves a dedicated insert, not an unreadable object on a talking body. Anchor its entry to an observed word/event on the real take. Cut back to a person when the meaning changes; clear the prop if it now masks their eyes. Export a contact sheet **and** play the transitions at speed before claiming success. These are editorial decisions, not a mandated wide→close shot pattern.

## Host workflow

1. Run `python scripts/studio_story.py brief --topic "Make a funny 60-second Hinglish cartoon about a surprise test" --out brief.json`, or `--script source.txt` in place of `--topic`. Treat a duration as a creative target, not permission to pad/enforce speed. Keep unresolved constraints such as a duration range in the prompt. If the creator only wants a script, stop after step 3.
2. Draft an original `story-v1` plan. Use the [writing pass](writing.md). When creating a script, try different causal engines and endings, then pick a choice the actor can play. Preserve what a person actually wants even if they never say it. Separate **what the audience expects**, **what someone chooses**, and **what becomes newly true**. The compiler validates structure, not comedy. Avoid requiring a joke per line. For a user-supplied script, preserve the words.
3. Run `python scripts/studio_story.py script plan.json --out script.txt`. Give only the spoken page to a fresh reader, not the intended explanation. For a meaningful revision, freeze versions and store real observations: `python scripts/studio_story.py review plan.json --feedback reader.json --out review.json`. Without feedback the command records **UNVERIFIED**. A feedback file is `{"script_sha256":"…","reviewer_type":"independent-reader","prediction_before_reveal":"…","retold_consequence":"…","specific_observation":"…","decision":"revise","next_change":"…"}`. Use real observations only; other decisions are `retain` and `inconclusive`. A writer reviewing their own work uses `self`, not `independent-reader`. This is writing feedback, not audio/film acceptance.
4. Record the complete performance first. Use stock voices or an authorized recording. Identify actual turn starts and ends, plus any audible or physical action markers on this take; keep the timing in `marks.json`. **Do not insert synthetic silence, stretch words or manufacture timecodes.**
5. Compile: `python scripts/studio_story.py compile plan.json --audio full.wav --timing marks.json --out cut-v1`. Render with `python scripts/sketch.py render cut-v1 --strict --out cut-v1.mp4`. The compiler preserves a new project for each version, the full WAV, spoken script, original plan, measured times and original PNGs. The integrated skill never needs the author’s files outside this project. Changing the words or take invalidates old timing; changing only a camera choice need not.
6. Mute the proof; retell who wants what and what their choice cost them. Listen separately. Adjust the scene if the voice says one thing but the pose or prop suggests another. Render the new cut. **Do not call the film good because strict checks passed.**

## Smallest useful example plan

The fiction below is a schema example, **not** an auditioned production script or a fixed option list. New premises should bring genuinely new characters, settings and comic engines.

```json
{
  "format": "story-v1",
  "id": "rank",
  "title": "गिनती",
  "premise": "A child asks who split the last roti; the father's diet is not the only accounting in the kitchen.",
  "cast": {
    "kid": {"want": "catch father hiding a snack", "design": {"style": "crop", "build": "slim"}},
    "papa": {"want": "deny counting what he eats", "design": {"style": "curls", "build": "stocky", "glasses": true}}
  },
  "locations": {
    "kitchen": {
      "set": {"kind":"kitchen"},
      "actors": {"kid":{"x":0.28,"y":0.88,"face":"right"}, "papa":{"x":0.72,"y":0.88,"face":"left"}},
      "items": {"tin":{"holder":"papa","hand":"near"}}
    }
  },
  "props": {"tin":{"kind":"box"}},
  "turns": [
    {"id":"claim","speaker":"papa","text":"मैं रोटी नहीं गिनता।"},
    {"id":"catch","speaker":"kid","text":"तो आधी किसने की?"}
  ],
  "beats": [
    {"id":"denial","expectation":"Papa denies counting","choice":"He pockets the tin instead of opening it","consequence":"The son notices the halves"},
    {"id":"caught","after":"denial","expectation":"The child will ask for another roti","choice":"He asks who split it","consequence":"Papa freezes"}
  ],
  "shots": [
    {"id":"both","beat":"denial","location":"kitchen","frame":"two","focus":["kid","papa"],"at":"start","purpose":"Establish the tin and the child's attention","actors":{"papa":{"pose":"guard"}}},
    {"id":"listener","beat":"caught","location":"kitchen","frame":"reaction","focus":"papa","at":"catch.start","purpose":"Stay on the father while the child asks","actors":{"papa":{"pose":"recoil","mood":"alarm"}}}
  ]
}
```

**How direction becomes pictures.** Each location initializes a persistent world-space `actors` and `items` map. A shot starts with that location’s last state; its sparse `actors`/`items` patches override it. A within-shot `actions` entry like `{"at":"event:grip","actors":{"kid":{"pose":"reach"}},"items":{"tin":{"holder":"kid"}}}` becomes a key at the fraction computed from the actual audio clock. The change persists on return to that location. A holder change is an authored continuity decision, **not** evidence that palms meet; inspect rendered frames before release. Each cast member appears on all shots of their location unless staged `visible:false`. An absent speaker can speak off camera; `voiceover` is reserved for a narrator, never a visible identity. Cross-location travel, prop ownership between locations and entrances/exits still need deliberate staging.

`at` is `start`, `TURN_ID.start`, `TURN_ID.end` or `event:EVENT_ID`. Never pick cuts by counting words per shot. Reaction focus is independent of speech: the listener may fill the frame while an offscreen voice continues. Use `wide/group` for geography, `two` with two actor IDs, `medium/close/reaction` with one visible actor, `insert` with a world-positioned prop; for a handheld insert, specify `camera:[cx,cy,zoom]` after inspecting the actual hand position. A camera override and optional `camera_to` are supported; a different camera crop does not create a true alternate viewpoint. Default 1280×720/24, override dimensions/fps on the plan. A portrait should be reblocked, not cropped. Cast, custom PNG prop/set and artwork conventions are documented in [project format](project-format.md).

**Create measured marks.** Use JSON like this, replacing placeholders with actual hashes, event times on the recorded master and the complete ordered turn list:

```
{"audio_sha256":"…","script_sha256":"…","timing_source":"manual-listen",
 "turns":[{"id":"claim","start":0.12,"end":1.58},{"id":"catch","start":1.92,"end":3.35}],
 "events":{"grip":1.63}}
```

On Windows, `Get-FileHash -Algorithm SHA256 script.txt` and `Get-FileHash -Algorithm SHA256 full.wav` supply hashes (lowercase in JSON); on Linux `sha256sum script.txt full.wav`. Manual marks are the editor’s responsibility. Audio rest can remain between turns. This compiler rejects overlap (the existing visual focus model is single-speaker), stale hashes, missing turns/assets, out-of-order cuts or undefined actors. It cannot determine whether the voice performed the intended text.

For an **optional offline technical drill**, if a local native eSpeak installation is already configured: generate one entire take with `python scripts/sketch_audio.py narrate --engine espeak-native --voice hi --script script.txt --out full.wav --markers-out events.json`, saving its UTF-8 JSON stdout as `receipt.json` (Windows PowerShell: pipe output through `Set-Content -Encoding utf8 receipt.json`). Then `python scripts/studio_story.py time-native plan.json --audio full.wav --markers events.json --receipt receipt.json --out marks.json`. This maps actual native word onsets and clause endings to each exact contiguous turn after checking the source/receipt/WAV identities. No durations derived from words-per-minute. If an end cannot be attributed to a turn, it fails rather than guessing; use listening/aligner-reviewed marks. Supply measured action events separately when the cut plan requests them. Single-voice formant speech is **diagnostic, not expressive acting**. No paid provider is selected automatically.

**Use someone's script without rewriting it.** Include `source_sha256` in the plan and pass `--source original.txt` to script, compile, review and time-native commands. For purely spoken input, ordered turn wording must match source (whitespace normalized for verification); `script.txt` remains byte-for-byte identical, including UTF-8 BOM/CRLF. If labels/directions must be excluded, each turn needs a `source:[start,end]` exact Unicode character span (BOM excluded; CR and LF each count). Every other non-whitespace character must be an explicitly declared `nonspoken` span, e.g. `{"source":[0,5],"kind":"speaker-label","reason":"Printed name not spoken."}`. A `direction` requires the same explicit classification. Raw bytes always survive in `source-original.txt`; the spoken page contains the exact selected spans separated by newlines. Non-contiguous, missing or reordered source words fail instead of silently rewriting a supplied performance.
