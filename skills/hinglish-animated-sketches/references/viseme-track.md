# Time the mouth to a performance, not a meter

Use the final locked original WAV. Obtain the actual phonetic timings for that same file, not a new reading of the text. Never adjust words to fit a storyboard. A short bilabial contact can occur when adjoining vowels are loud; RMS is not a pronunciation detector.

## Choose the truthful source

1. **The recorded performance:** A voice actor can supply an original one-take WAV. Annotate against it (or use an appropriate Hindi-capable acoustic aligner, then correct by ear). This kit imports the result; it does not contain a pretrained alignment model. Preserve names, code-switches, pauses, interruptions and the dramatic hold. Manually confirm the last words are present. Do not mark an ASR pass as a listening review.
2. **Timed events from the actual generation:** Use the provider's phone markers from the take, never timings from a synthetic proxy for someone else's take. Native event times are predictions, not acoustic measurements. The included eSpeak lane exists to exercise transport/sync on a clean clone. It is **not** the recommended voice for performance.
3. **No alignment available:** Keep the old speaking-cue/RMS fallback for a draft and record that limitation. Do not call the resulting mouth motion phoneme sync.

## Import. Inspect. Wire into the project.

In the skill directory, prepare UTF-8 TSV with exact headers `speaker`, `start_sample`, `end_sample`, `ipa`, and optional `shape`. Sample bounds are zero-based integers, end-exclusive, *not* milliseconds. Convert a timestamp once using the actual source sample rate. Every interval must lie in a matching speaker cue. Save the WAV's SHA-256 in the annotation session before editing; do not substitute a freshly computed digest to mask an edited take. Keep mixed music/effects away from voice alignment. Unknown IPA is an error unless the artist supplies a supported explicit shape.

```sh
python scripts/viseme_track.py import-tsv --audio episode/narration.wav --cues episode/cues.json --tsv episode/timed-phones.tsv --source-audio-sha256 "$ANNOTATED_WAV_SHA256" --method manual --source "Original Hindi performance; manual annotation in audio editor" --out episode/visemes.json
python scripts/viseme_track.py inspect --audio episode/narration.wav --cues episode/cues.json --track episode/visemes.json --fps 24
```

Use `--method forced-alignment` if an actual aligner supplied the time spans. Use `--reviewed` only after a person has checked the performance alongside the visual output. This is an attestation, not automatic certification. Outputs are never overwritten; revise a versioned file. The renderer manifest's optional `"visemes": "visemes.json"` points to this sidecar. Omit it to use the existing draft fallback.

To reproduce a measured diagnostic on the bundled Chutney example, install its documented optional eSpeak dependency, substitute its folder name below, then run:

```sh
E=examples/chutney-ka-wazan
python scripts/viseme_track.py native --audio "$E/narration.wav" --cues "$E/cues.json" --script "$E/script.txt" --voice hi --out /tmp/chutney-phones.json
python scripts/viseme_track.py inspect --audio "$E/narration.wav" --cues "$E/cues.json" --track /tmp/chutney-phones.json --fps 24
```

If the installed synthesizer reproduces different audio, creation fails rather than borrowing those timings. Diagnostic reproduction labels the result provider-timing, reviewed=false. No neural weight download, speech service, or API key is needed for import/inspection.

## Anatomy of a frame
- Shapes: rest / closed (bilabial) / teeth (fricative and affricate approximation) / narrow (front vowels) / round (back/labial) / open / neutral. An artist may override a single phone for the chosen character. These groups are design conventions, not a universal Hindi viseme ontology.
- Gaps, off-screen narration and the non-speaking actor do not flap. A speaking mouth normally holds the shape occupying the greatest part of the frame; at least one quarter of a frame of bilabial contact wins that frame. Do not mistake high frame count for perfectly timed lips.
- The current lane routes one dominant speaker at a time. It does not infer overlapping speakers, syllable stress, face acting, or emotions; overlaps require separately authored future support. Actor IDs in a cue file do not prove different performances/voices.
- Inspect a bilabial, sustained vowel, pause, speaker handoff, and the line on which the joke turns, on a phone at normal speed and frame-by-frame. Record timecoded failures, not only a mean offset.
