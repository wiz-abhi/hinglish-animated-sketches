# Hinglish Animated Sketches

Create original Hindi and Hinglish comedy shorts with a coding agent or a local Python renderer. Start with a premise, record or synthesize the dialogue, and time the animation to the performances.

The included 2D renderer stages conversations between Meera and Kabir in an illustrated apartment. It exports **1280 × 720 MP4 at 24 fps** with AAC audio and a selectable subtitle track. It runs on a CPU. You can use your own recordings without a voice account or API key.

## Use with Codex

Ask Codex to install this folder using its skill installer.

```text
Install the skill from https://github.com/wiz-abhi/hinglish-animated-sketches/tree/main/skills/hinglish-animated-sketches using $skill-installer.
```

Alternatively, clone the repository and copy the entire [hinglish-animated-sketches folder](skills/hinglish-animated-sketches) into `~/.agents/skills/` or your project's `.agents/skills/`. Start a new Codex session after installation. Other agents that support SKILL.md can use the same folder.

### Your first video

Paste this request and change the premise. The agent needs a workspace where it can run Python and write files.

```text
Use $hinglish-animated-sketches to make a 60-second original comedy
about Meera and Kabir disagreeing over who gets the last seat on a train.
Stage the argument at home before they leave. Use conversational Hindi
with natural Hinglish and give the listener a physical punchline.
Write two endings and choose the stronger one. Use an expressive voice
tool if available, or ask which recordings or local voices to use.
Set up the Python environment, create scene.json and render the MP4.
Check timing, foot contact and the final exchange. Save the editable
scene and audio with the film in my project folder.
```

The skill includes character rigs, an original background, a renderer and production notes. Supply voices through an available service, local models or recordings. No prior chat, demo video or private project is needed. Writing and voice generation are separate from the Python renderer.

## Run locally without an agent

Use Python 3.11 and Git. On Windows, run these commands in PowerShell.

```powershell
git clone https://github.com/wiz-abhi/hinglish-animated-sketches.git
cd hinglish-animated-sketches/skills/hinglish-animated-sketches
py -3.11 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe scripts/stride_check.py
```

On macOS or Linux, use a terminal.

```sh
git clone https://github.com/wiz-abhi/hinglish-animated-sketches.git
cd hinglish-animated-sketches/skills/hinglish-animated-sketches
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/stride_check.py
```

For the rest of this guide, Windows users should substitute `.venv/Scripts/python.exe` for `python`. On other platforms keep the environment activated. FFmpeg comes with imageio-ffmpeg on supported platforms.

### Choose your audio

**Recorded dialogue** gives you control over delivery. Save each turn as a separate audio file. Create `scene.json` in the current directory. Use the following structure, replacing the placeholders with your own words and file paths.

```json
[
  {"speaker":"meera","text":"<first line>","audio":"takes/01.wav","gesture":"point","shot":"wide"},
  {"speaker":"kabir","text":"<reply>","audio":"takes/02.wav","mood":"pleading","reaction":"suspicious","shot":"speaker"}
]
```

```sh
python scripts/render.py scene.json out/sketch.mp4
```

**Local text-to-speech** is useful for drafts. Remove the audio field from every turn and enter the spoken words in Devanagari. Review the [voice model terms](skills/hinglish-animated-sketches/references/open-tts.md) before downloading or publishing. The two voices need about 127 MB of downloads in addition to dependencies.

```sh
python -m pip install piper-tts==1.9.3
python -m piper_tts.download_voices --download-dir models hi_IN-pratham-medium hi_IN-priyamvada-medium
python scripts/render.py scene.json out/draft.mp4 --models models
```

Open the resulting MP4 in a player with subtitle support. Use a new output name on subsequent runs. For a repeatable edit, save the selected voice takes and use recorded dialogue mode.

## Direct the scene

| Goal | Control |
| --- | --- |
| Give the listener a reaction | Set `reaction` to `smug`, `shocked` or `suspicious` |
| Change the camera | Use `shot` with `wide`, `speaker` or `listener` |
| Give the actor something to do | Choose `gesture` or a free-handed `motion` such as `walk` |
| Let a joke land | Set `pause` in seconds after the line |
| Use Roman Hindi subtitles | Set `caption` independently of the words spoken |
| Check a strict runtime | Append `--seconds 60` to reject a mistimed cut |

The renderer follows the actual audio length. A minute-long sketch needs a minute of dialogue and intentional pauses. The base rig uses speech energy to open the mouth. Custom props, complex interactions, new characters, and precise phoneme timing require extra scene work. The agent can adapt the drawing code for those shots.

- [Full scene format, limits and troubleshooting](skills/hinglish-animated-sketches/references/render.md)
- [Writing a joke that works on screen](skills/hinglish-animated-sketches/references/writing.md)
- [Character poses and voice direction](skills/hinglish-animated-sketches/references/channel.md)
- [Movement and voice tests](skills/hinglish-animated-sketches/references/acting-tests.md)
- [Reference analysis](skills/hinglish-animated-sketches/references/full-media-evidence.md)

## License

[MIT](LICENSE) covers the original repository materials. Third-party software, models, voices and linked media retain their own terms. Use original or authorized performances. No third-party footage, private voice profiles or model weights are distributed here.
