# The voice master: one performance before picture

**Best first choice for comic timing:** record your entire original script in a single comfortable take. A breath that runs through a character's defensive explanation, or a half-beat before admitting defeat, matters more than matching a words-per-minute target. Record a whole-scene alternative if a line misses. Don't splice individual lines/words, extend syllables in post, or cut speech to a template's duration. Listen to the narration **alone** before investing in animation. A voice-registry license doesn't authorize imitation of a real performer.

## Pick one route

| Input | Prerequisites | Where words go | What is verified |
| --- | --- | --- | --- |
| **Your own WAV** (default) | Your original recording or an authorized original stock-voice take | Stays on this computer | Bytes copied unchanged; one-take status is your assertion. |
| **eSpeak NG native** | Optional `espeakng-loader==0.2.4` in the same Python environment | Local | One call with full UTF-8 script, one output stream; optional native word/clause positions. The bundled example uses this mechanical Hindi **diagnostic** voice, not a production-quality performance. |
| **eSpeak CLI** | `espeak-ng` or `espeak` on PATH, `hi` voice data | Local | One complete file read by one process; no app splices. No event sidecar. |
| **Flite** | FFmpeg built with libflite | Local | One whole file. The provided voices are English diagnostic voices; **not** a Hindi pronunciation solution. |
| **Sarvam, explicitly selected** | Internet, your own active account/key and credits | The full text goes to Sarvam | One paid HTTP request, exactly one returned WAV, no retries; provider-internal segmentation is unknown. Not tested with a live paid key. |

For a more natural local neural voice, independently test an authorized stock Hindi voice on a **whole representative exchange**; listen for machine-like clause resets, omitted endings, English names and whether the payoff still lands. The kit accepts the finished WAV rather than promising a neural model install or a context length it hasn't tested. A sentence-at-a-time engine that writes one file is not a continuous-context acoustic performance. Do not ship voice weights or recordings you lack rights to redistribute.

## Import or generate (run from the skill directory)

Replace paths with your local filenames. The output directory must exist; commands refuse to overwrite a take. UTF-8 plain text only: script should contain **only what is actually spoken**. No stage directions, speaker labels, tags, or timing markers.

```bash
# Recommended: your own master (byte-identical copy; no resampling).
python scripts/sketch_audio.py narrate --script my-project/script.txt --input-wav original-take.wav --out my-project/narration.wav
python scripts/sketch_audio.py inspect my-project/narration.wav
```

Use integer PCM WAV, mono/stereo, 8/16/24/32-bit at 8–192 kHz; 512 MiB maximum. For a float WAV, M4A or other unsupported input, explicitly decode **your original recording** before locking it, e.g. `ffmpeg -n -i original.m4a -map 0:a:0 -c:a pcm_s16le original-take.wav`. Keep the source and record the conversion. Inspection gives exact PCM frame count, duration, sample rate, full-file SHA-256, linear RMS/peak and count of samples at either integer rail. Rail count is not a loudness/true-peak measurement, and non-silence isn't proof of fluent speech.

Optional offline diagnostic, including native Hindi timing events:

```bash
# Only to regenerate; not needed to use the already bundled fixture or your own voice.
python -m pip install espeakng-loader==0.2.4
python scripts/sketch_audio.py narrate --engine espeak-native --voice hi --script examples/chutney-ka-wazan/script.txt --out fresh-demo.wav --markers-out fresh-markers.json
```

Stock `hi` is eSpeak NG's formant synthesizer, not a sampled voice or imitation. [eSpeak NG's project and license](https://github.com/espeak-ng/espeak-ng) describe the engine (GPL-3.0-or-later); the wheel is optional and separately installed. Neither the engine binary/language data nor any weights are distributed in this kit. The example waveform is an original rendition of the included writing. An engine's license and rights to your input text/voice are separate matters. If using the CLI instead, use `--engine espeak --voice hi` without `--markers-out`. If only testing English wiring, select `--engine flite --voice slt`.

**Optional hosted route (can cost money):** set **your own** `SARVAM_API_KEY` in the runtime environment/secret manager. Don't paste a key into a project, script, screenshot or commit. The following command intentionally sends the full text to the fixed HTTPS Sarvam endpoint. Nothing defaults to this service, and failures never trigger automatic retries or another provider.

```bash
python scripts/sketch_audio.py narrate --engine sarvam --voice shubh --allow-network-and-cost --script my-project/script.txt --out my-project/narration.wav
```

This adapter selects Bulbul v3, `hi-IN`, stock `shubh` unless changed, 24 kHz WAV. The [current REST specification](https://docs.sarvam.ai/api-reference/text-to-speech/convert) limits the request to 2,500 characters, accepts code-mixed text, and returns an array of base64 audio outputs; the adapter refuses multiple parts. Write Hindi words in Devanagari where appropriate. If your take exceeds a provider limit, shorten and retake the **whole** scene, record yourself, or choose an appropriately licensed engine that fits it. Keep one entire scene as the unit of delivery.

## Lock and place events on the measured timeline

1. Play the master alone. Mark the *actual* phrase start, first frame of contact, accusation/reaction, and reveal with timestamps. Measure where an answer begins; don't divide time by word count. Human listening, reviewed forced alignment, and synth-generated timestamps are different levels of evidence; identify which one you have. For eSpeak native markers, `ms` is time within the generated take, with one-based Unicode-character positions. These are engine predictions with millisecond resolution, not measured mouth shapes. Do not expose this optional script-linked diagnostic sidecar if the words are private.
2. Prefer the main CLI's `cue-sheet` for a new project. If you already authored a JSON sheet, below is the alternate explicit binding step. Schema and timeline samples are in the bundled example. Shots should be ordered, adjacent from zero and cover the master. Ordered speech intervals may have intentional gaps/rests, but this simple rig supports only **one on-screen speaking focus at a time**. An off-camera voice can use `voiceover`; a silent listener reacts without a mouth loop. For actual cross-talk choose one visually dominant speaker for that interval or use a more capable renderer. A cut may occur mid-sentence: keep speech cues and shot boundaries independent.
3. `lock` doesn't infer or listen to anything. It accepts authored timecodes, leaves the source alone, sets the exact WAV digest and optionally the script digest, and refuses a stale hash. If the master changes, go back to the waveform and **reauthor/review** the cue sheet; do not just replace its hash. Native synthesis markers use source `synthesis-markers`; manual audition uses `manual-listen`; reviewed forced alignment uses `aligner-reviewed`. Unreviewed timing can only be a workprint, never a verified final.

```bash
python scripts/sketch_audio.py lock --audio my-project/narration.wav --script my-project/script.txt --cues reviewed-times.json --out my-project/cues.json --confirm-reviewed
python scripts/sketch.py check my-project --strict
```

Review the exported MP4 on a phone as well as on headphones. Fix mumbling, digital clipping, premature reveals or unconvincing acting with a new take or staging choice. Waveform energy may modulate jaw opening; **it is not lip/phoneme alignment, speaker identification, proof of naturalness or listener approval**. No music, reference audio, voice cloning, or publishing occurs here.
