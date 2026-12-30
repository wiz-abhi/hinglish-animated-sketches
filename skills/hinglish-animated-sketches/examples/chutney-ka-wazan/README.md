# चटनी का वज़न · Chutney Ka Wazan

**Original, 13.28-second acting study.** Ira asks her little brother Avi to hold a bag: it’s “just chutney.” He offers one finger. The bag nearly sits him down. How much chutney? One little bowl; the grinding stone is underneath. *Silbatta* is a heavy stone slab and roller used to grind chutney.

![Four frames from the finished study: the offered tote, the weight drop, the tiny chutney bowl and the grinding stone.](frames.webp)

## Try the finished project first

From the skill folder (two levels above this file), with Python, Pillow and FFmpeg installed:

```sh
python scripts/sketch.py check examples/chutney-ka-wazan
python scripts/sketch.py render examples/chutney-ka-wazan --out chutney-demo.mp4 --srt chutney-demo.srt
```

No account, TTS model, credentials, other creator's media or internet connection are required to render this example. Use a new output filename on repeat. This is a **timing and contact proof, not polished voice acting**. The included stock Hindi formant voice is intentionally diagnostic. Listen before assuming that matching timestamps make a convincing performance.

## What was actually made

- `script.txt` is the entire spoken Hindi script. No speaker tags or directions are fed to speech synthesis. `narration.wav` was generated as **one original performance in one native eSpeak NG synthesis request**, using its stock Hindi voice; there are no waveform splices, per-word recordings, stretched words, music or downloaded samples. One narrator enacts both siblings. Read-aside voiceover cues do not animate either mouth.
- `project.json` holds editable cast designs, cameras, set, poses, eye targets, prop ownership and shot keys. The warm shirt and small curly silhouette belong to Avi; the taller figure with glasses, bun and teal sash is Ira. The plum tote has a large handle to preserve the handoff on a phone-size screen. The green bowl and stone deliberately differ in silhouette as well as color.
- `landing.png` is an original deterministic painted landing plate. `katori.png` is the custom transparent steel chutney bowl: the project names its grip point so it travels with Ira’s hand. `python examples/chutney-ka-wazan/draw_set.py` redraws both. All set geometry, texture, person designs, text and prop choreography were created for this example, not traced from a reference video. Cast and prop drawing primitives live in `scripts/renderer/`.
- `cues.json` binds the actual WAV **and** script bytes to four shots and nine speech windows. Times come from the synthesizer’s own events, not a human alignment, per-word recording or a words-per-minute estimate. The encoder rounds the picture up to a whole frame. The packaged WAV is 292,739 mono PCM samples at 22,050 Hz (13.276145 s).

| Time on the original take | What the picture does | What to watch for |
|---|---|---|
| 0–3.072 s | Ira offers the bag; Avi sizes it up without reaching. | Avi steps closer and deliberately offers one finger before the bag changes hands. |
| 3.072–6.731 s | Wrist meets handle; Ira releases before Avi’s wrist drops and knees bend. | Don’t cut between touch and impact. The listener is now carrying the cost of believing her. |
| 6.731–9.132 s | Avi struggles to support the bag. Ira leans in rather than explaining his discomfort. | The weight stays in his body during the line; it doesn’t reset on the cut. |
| 9.132–13.276 s | Ira lifts a small bowl, passes it to her other hand, reaches back and lifts the slab. The unloaded bag jumps back up; hold on Avi’s look. | Keep both objects visible. The proof of weight lands with “सिलबट्टा”, not after a second explanation. |

## Make it yours

Try changing only the hip/shoulder recoil in `weight`; render again and compare at phone size with sound off. If you replace the dialogue, record **the full new script in one continuous take first**, then re-anchor the shots and speech windows. Copying these timestamps onto another take can miss the joke even when the durations look similar. See the main [README](../../README.md) for both the supplied-script and premise-to-script routes.

For a recorded human or higher-quality approved stock performance, use the project's BYO WAV route. To inspect or reproduce the **optional diagnostic** synthesis, see `python scripts/sketch_audio.py narrate --help` (`espeak-native`, voice `hi`, with `espeakng-loader==0.2.4` installed separately); choose a new WAV and optional new markers output so the locked example is not overwritten. Timing markers describe where the engine spoke; neither engine markers nor a technical pass certify comic timing, pronunciation, naturalness or publishability.
