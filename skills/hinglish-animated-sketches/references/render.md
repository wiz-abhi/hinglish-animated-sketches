# Render a new sketch

Use Python 3.11. Run the commands below with the project folder as your working directory and an isolated Python environment activated. Replace SKILL with the full path to the installed hinglish-animated-sketches directory, including quotes around paths with spaces.

```sh
python -m pip install -r "SKILL/requirements.txt"
python "SKILL/scripts/stride_check.py"
python "SKILL/scripts/render.py" scene.json out/sketch.mp4
```

The renderer uses the FFmpeg binary provided by imageio-ffmpeg. If the platform has no bundled binary, install FFmpeg with H.264 and AAC support and set IMAGEIO_FFMPEG_EXE to the executable. Some optional inspection scripts also need ffmpeg and ffprobe on PATH.

## Inputs

Write scene.json as a UTF-8 JSON array. One object represents one uninterrupted turn. This is a field example with placeholder values. Replace the text and audio path before rendering.

```json
[
  {
    "speaker": "meera",
    "text": "<spoken line>",
    "caption": "<optional Roman Hindi subtitle>",
    "audio": "takes/01.wav",
    "mood": "suspicious",
    "reaction": "pleading",
    "gesture": "point",
    "shot": "wide",
    "pause": 0.35
  }
]
```

- speaker is meera (mother, left) or kabir (adult son, right). text is required. caption defaults to text. Roman Hindi has broad player support.
- audio is a file path relative to scene.json or an absolute path. Use one clean recording per turn with consistent levels. Avoid leading silence. Split long recordings only at natural boundaries. The renderer reads mono or stereo, converts to mono at 48 kHz and adds pause seconds after each file. Use 0 to 10 seconds. Defaults are 0.28 between turns and 0.65 at the end.
- mood controls the speaker and reaction controls the listener. Choose normal, annoyed, smug, shocked, pleading, smile, angry, panic or suspicious.
- shot accepts wide, speaker or listener. Plan the cuts explicitly for the strongest result. Give the viewer time to notice a reaction.
- gesture accepts none, point, palm, fist, phone, money or box. A prop belongs to one turn. Use custom blocking for a handoff or persistent object.
- motion accepts walk or run. Keep the shot wide and hands free. A motion turn advances the speaker by a full stride toward the other actor. Allow at least 1.4 seconds for walking or 1 second for running. The actor stays at the new position. The renderer rejects crossing the center boundary. Start a new scene or customize the path for further travel.
- Replace the apartment with an original 16:9 image via --background room.png. Stage the floor near y=636 in 1280×720 coordinates.

## Local speech from text

For a CPU draft without recordings, omit audio on every turn. Use Devanagari text for pronunciation. Set caption separately when needed. Verify [voice terms and setup](open-tts.md) first.

```sh
python -m pip install piper-tts==1.9.3
python -m piper_tts.download_voices --download-dir models hi_IN-pratham-medium hi_IN-priyamvada-medium
python "SKILL/scripts/render.py" scene.json out/draft.mp4 --models models
```

The renderer maps kabir to pratham and meera to priyamvada. Optional voice and speed override those settings. For reproducible final renders use hindi_take.py to save WAVs first, then render their paths in audio mode. Inline --models synthesis uses temporary files and can vary across runs.

## Deliver

The output is 1280×720 at 24 fps with AAC audio and a selectable subtitle track. The duration follows the recordings plus pauses, rounded up to the next frame. Add --seconds 60 to require a one-minute cut within one frame. If the duration is wrong, adjust the dialogue and meaningful reactions. Use a fresh output filename for each take.

This is a two-person conversation renderer. It supports basic poses, energy-driven lip opening, blinks and cuts. To add an insert, another character, Foley, vertical framing, phoneme cues or a custom physical payoff, copy the renderer and rigs to the project, preserve their relative asset paths, and adapt frames() and prepare(). Inspect the result at playback speed.
