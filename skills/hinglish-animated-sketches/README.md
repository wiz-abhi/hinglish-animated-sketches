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

Pick **one** entry (fresh output filenames; the command will not overwrite your work):

| What you bring | Run in the skill folder | What happens |
|---|---|---|
| Your own UTF-8 dialogue | `python scripts/sketch.py story brief --script my-dialogue.txt --out writer-brief.json` | The host works from your source. Carry `--source my-dialogue.txt` through `story script` and `story compile` to reject omitted, reordered or invented spoken text. |
| Only a premise | `python scripts/sketch.py story brief --topic "One family tries to share a single charger" --out writer-brief.json` | A host writer uses the brief to compare reversals and author a new `story-v1` plan. The command alone does not write a script. |

In the agent that has the skill, try: **“Use $hinglish-animated-sketches. Make an original one-minute Hindi/Hinglish comedy about everyone claiming the same charger; keep it private and deliver the take, editable project and MP4.”** Or: **“Use my dialogue file verbatim, local stock narration, and draw the joke through action. Show the short payoff proof before calling the result finished.”** A skill-enabled host conducts the steps below. You do not have to design a timeline just to give it a topic.

1. Have the host write `plan.json` following the [story compiler](references/studio-story.md), with concrete wants, original cast, stage locations, shot choices and material actions. Test a punchline with the [cold-read procedure](references/earned-reveals.md). For a quick editable plan example see [story workshop](examples/story-workshop/README.md).
2. Run `python scripts/sketch.py story script plan.json --out spoken.txt` (append `--source my-dialogue.txt` in supplied-script mode). Generate or record the entire performance *before setting shot lengths*. Importing a recording is local and needs no account:
   ```sh
   python scripts/sketch_audio.py narrate --script spoken.txt --input-wav my-performance.wav --out narration.wav
   python scripts/sketch_audio.py inspect narration.wav
   ```
   Listen at normal speed. For the tested optional [whole-take Mithi CPU adapter](references/mithi-whole-take.md), use the pinned local-only recipe and keep the free import fallback. For alternatives see [voice choices](references/voice-providers.md); import of a WAV checks its container, not its words or comic performance.
3. The host can generate a [persistent illustrated cast](examples/ink-workshop/README.md), use [original registered stage art](references/painted-stage.md) and author a [continuous-core physical action](examples/physical-workshop/README.md). The default set and idle avatar are diagnostic. Pick listener coverage before cutting to the speaker; prove a prop moving through reach, contact, release and retained state. A single character sheet or color swap does not pass the output test.
4. Collect actual master-relative turn intervals in `timing.json` as in the [compiler reference](references/studio-story.md). Use `python scripts/sketch.py story compile plan.json --audio narration.wav --timing timing.json --out my-episode` (and `--source` when applicable). `check --strict` tests hashes and timing consistency, **not** whether the submitted anchors are perceptually accurate.
5. Render and revise the editable project:
   ```sh
   python scripts/sketch.py check my-episode --strict
   python scripts/sketch.py render my-episode --strict --cache-dir my-episode/.shot-cache --out renders/cut-01.mp4 --srt renders/cut-01.srt
   ```
   [Blind playback and inspection](references/playback-audit.md) separates the muted action, audio-only delivery and final synchronized export. Capture the first unaided reading before showing the intended joke. If the result cannot sustain the required quality, share an explicitly labelled workprint and the strongest previous cut rather than claiming a perfect score.

**Optional manual scaffold:** `scripts/sketch.py init` still works for people who want a blank-ish editable counter scene or a technical silent-action test. It is not the recommended premise-to-film route and will never independently generate a story.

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

For consequential hand actions in new episodes, use continuously keyed wrist/roll/finger performance and material pinch sockets: [Directing articulated hands](references/anatomical-hand-performance.md) and [Half a Biscuit](examples/half-a-biscuit/README.md). Verify actual contact and arm/wrist angles, not only exact coordinates. Existing projects retain legacy poses until explicitly revised.
