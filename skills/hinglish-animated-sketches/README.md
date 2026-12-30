# Hinglish Animated Sketches

Make an original Hindi/Hinglish comedy sketch from **your script** or **a premise**. The skill directs writing, performance, staging and review. The local, offline renderer turns a *directed project* and one continuous recording into a timed MP4. It doesn't invent dialogue, automatically illustrate a screenplay, clone a voice or publish to a channel.

**Experimental studio workbench:** For a new production, go to [one job, from a brief to a reviewed export](references/studio-workflow.md). It separates the host agent's creative work from what each local tool actually automates. For a new premise, use the **story** command, not the old demonstration counter scene. The team has *not* established autonomous, broadcast-quality comedy or a professional Hindi voice.

**Check your installation with the included scene.** Two people, one heavy bag and a misunderstanding at the door. Its script, editable actors, drawn set, timed cues and complete stock-voice take ship together; nothing from a reference video is needed. The example only verifies installation and technical regression. **It is not the creative quality standard.**

## 1 · Install once

You need Python **3.11 or 3.12** (3.12 tested), Git if cloning, and **both** `ffmpeg` and `ffprobe` on PATH. Use a build with the `libx264` and `aac` encoders. On Debian/Ubuntu the system package is `ffmpeg`; on macOS it is Homebrew's `ffmpeg`. On Windows, install a full FFmpeg distribution and add the **bin** directory containing both executables to PATH, then open a new PowerShell. Python wheels alone are not a substitute for these commands. You don't need a GPU, API key, account, paid voice or model download for the sample.

From a repository clone, start in `skills/hinglish-animated-sketches`. From a standalone ZIP, extract it and start in the folder containing **this README, SKILL.md and scripts/**. No need to clone again.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-core.txt
.\.venv\Scripts\python.exe scripts/sketch.py doctor
```

**macOS / Linux**

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-core.txt
python scripts/sketch.py doctor
```

The clean-environment run was performed on Linux; the Windows and macOS command variants were not executed on those operating systems. The helper’s file hashing checks bytes, so the original example script's line endings are intentionally preserved.

The commands below use `python` from that environment. In PowerShell substitute `.\.venv\Scripts\python.exe`; there's no need to change execution policy or activate a script. Dependency installation may use the network once. Checking and rendering the supplied project work offline.

## 2 · Render a reference-free example

```sh
python scripts/sketch.py check examples/chutney-ka-wazan --strict
python scripts/sketch.py render examples/chutney-ka-wazan --preview --out renders/chutney-preview.mp4 --srt renders/chutney.srt
```

Open the MP4 locally. The SRT is an optional, **separate** caption file. Omit `--preview` for the configured full dimensions; choose a fresh output name. Frames are timed to the recording at the project FPS, not vice versa. The WAV hash in the cues is checked, and the final H.264 picture and AAC sound are decoded to the end. These checks establish file integrity, **not** that a joke lands. Explore [the editable project](examples/chutney-ka-wazan/) and [the project format](references/project-format.md).

## 3 · Bring a script, or start with an idea

**Install the skill into a coding agent** if you want help writing or directing. Copy this **whole folder** into your project's `.agents/skills/hinglish-animated-sketches/` for Codex. For this experimental build, use the extracted candidate folder; the restored default GitHub branch is not the candidate. Start a new session. For another SKILL.md-compatible agent use its skill directory; it needs permission to run local commands to render. This installation is separate from the Python and FFmpeg setup above.

Pick **one** entry:

| You have | Initialize | What happens |
|---|---|---|
| A UTF-8 script | `python scripts/sketch.py init projects/my-scene --script my-dialogue.txt` | Copies the script byte-for-byte. Retain your lines unless you request a rewrite. |
| An idea | `python scripts/sketch.py init projects/my-scene --topic "The flatmate who weighs leftovers"` | Creates a writing brief and an empty `script.txt`. A host agent or human writes the actual words, not the CLI. |

Try this prompt after installation (substitute your project path):

> Use $hinglish-animated-sketches on projects/my-scene. If I supplied dialogue, preserve it; if I supplied only a topic, pitch three different reversals, pick the strongest and draft the original scene. Keep the character's argument connected instead of announcing scenery. Put only the spoken words in script.txt. Direct a physical payoff the viewer can read with sound off. After I approve the continuous voice performance, animate its measured beats, render a short proof, and show me what still doesn't read. Don't publish.

**Finish that new project:**

1. **Lock the words and voice.** Record or import one natural, continuous performance from beginning to end. Keep acting notes and speaker labels out of TTS input. Save a mono/stereo integer PCM WAV (8–192 kHz). If you have a take:
   ```sh
   python scripts/sketch_audio.py narrate --script projects/my-scene/script.txt --input-wav my-performance.wav --out projects/my-scene/narration.wav
   python scripts/sketch_audio.py inspect projects/my-scene/narration.wav
   ```
   The import copies bytes; it doesn't generate new speech, time-stretch words, or certify that audio matches the text. Audition at normal speed before picture work. For optional local draft speech, see [voice providers](references/voice-providers.md); BYO stays the default. No API key is supplied. A provider receiving one full-script submission can still split it internally.
2. **Stage, don't just transcribe.** Replace the scaffold's counter handoff in `project.json` with your cast, set, props, shots and acting keys. The sample shows optional custom artwork and how to maintain hand/prop ownership. A new scene does *not* automatically get unique art or convincing acting. Design the listener's eyeline and change of weight; draw an extra pose or prop variant if the generic rig hides the consequence.
3. **Time the shots against that exact WAV.** If you keep the one-shot scaffold, `python scripts/sketch.py cue-sheet projects/my-scene --source manual-listen` creates a cue file from the WAV boundaries. For more shots, give the *actual* start of each shot after the first, e.g. `--at reaction=3.75` **only if** that is a real observed cue and `reaction` is your authored shot ID. In the resulting `cues.json`, add measured `speech` spans with speaker, text, start and end. Without these, the renderer can't assign a speaking mouth or produce captions. Guessing? Use `--source estimate` and pass `--allow-estimated` to both `check` and `render` only for a labeled workprint. Never relabel estimates merely to pass a check. Changing the WAV invalidates the timeline; re-listen and re-time before re-locking.
4. **Render and review.** A final `check PROJECT --strict` additionally requires a matching script hash, reviewed (not estimated) timing metadata and at least one speech cue; this does not certify listening or lip accuracy. Run the two sample commands with `projects/my-scene` and fresh output names. Watch silently at phone size: who wants what, who touches which object, and what visibly changes? Then listen, watch in sync, and compare adjacent frames around the hardest moment. An envelope-driven mouth is not phoneme-accurate lip sync. Keep the better cut rather than adopting a revision just because it is newer. [Independent review](references/independent-review.md) explains what can and cannot be scored.

To calibrate against your own lawful reference, privately study the **function** of a comparable moment (hesitation, contact, reaction) in motion and its relation to spoken thought. Do not ship the reference, trace a character, transplant the gag or imitate an identifiable voice. The [evidence and performance notes](references/reference-to-performance.md) are enough to start without access to any private files.

## Troubleshooting and tests

- **“ffmpeg/ffprobe missing” or “encoder libx264”**: install a full FFmpeg build, reopen the terminal and rerun `doctor`; both commands must work in that terminal.
- **WAV or lock mismatch**: compressed MP3/AAC renamed to WAV doesn't work. Re-export the original performance to PCM before timing; don't change the file after review. If speech/WAV is replaced, review and save new matching cue timestamps.
- **Silent mouths / empty subtitles**: an audio file alone doesn't identify the speaker. Add speech intervals to cues; use `voiceover` for an off-screen narrator. A subtitle sidecar needs at least one valid speech interval.
- **“Output already exists”**: pick a versioned output name. Scene files, WAV and previous deliverables are not scratch outputs.
- **Tests**: `python -m unittest discover -s tests -v`. To also encode and fully decode the example (slower), set the environment variable `SKETCH_RENDER_TEST=1` for that run. On PowerShell: `$env:SKETCH_RENDER_TEST="1"`; POSIX: `SKETCH_RENDER_TEST=1 python -m unittest discover -s tests -v`. These are local checks, not a perceptual voice/animation review.

## Existing projects and licences

The earlier `scripts/render.py scene.json out.mp4` and character kits are retained for existing **per-turn** projects. They use a different scene format and `requirements.txt` (NumPy, skia-python, imageio-ffmpeg and Pillow); see [legacy renderer format](references/render.md). An existing per-turn file is **not** a master recording or drop-in input for `scripts/sketch.py`. New work should use the continuous performance workflow above. No publisher, social channel or reference account is connected by this package.

[MIT](LICENSE) covers original repository code and artwork. Dependencies, TTS engines, weights and voices retain their own terms; obtain permission for your input script, recordings and artwork, particularly before commercial release. See [the example's provenance notes](examples/chutney-ka-wazan/README.md) for its included voice. Don't put private reference clips, scripts, API keys or personal voice profiles in a public clone.
