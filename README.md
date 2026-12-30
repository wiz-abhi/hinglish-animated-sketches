# Hinglish Animated Sketches

A reusable skill for writing, voicing and staging original Hindi/Hinglish animated comedy. Bring a premise **or** your own script. Lock a single complete performance first, then animate its measured cuts, reactions and handoffs.

**[Start here: install, render the included example, then make your own →](skills/hinglish-animated-sketches/README.md)**

- **For a coding agent:** install [the complete skill folder](skills/hinglish-animated-sketches/) into its supported skill location. The skill can take a premise through an original script, visual direction and revision, or preserve your existing dialogue.
- **For a local editor:** clone this repository, enter `skills/hinglish-animated-sketches`, and follow the README. Python, Pillow and FFmpeg render [a complete original sample](skills/hinglish-animated-sketches/examples/chutney-ka-wazan/) on a CPU without keys or downloaded models. You can record your own voice; local TTS is optional.
- **For existing users:** the apartment rigs and `scripts/render.py` remain available for legacy per-turn scenes. The primary renderer is `scripts/sketch.py`, which uses one locked WAV and a separate cue file.

The included renderer is an editable starting point, not an automatic animation studio: cast, staging, marked dialogue and physical poses need direction. No third-party reference clips, voices, transcripts, music or channel credentials are required. Original repository materials are [MIT licensed](LICENSE); voice and dependency rights are separate.
