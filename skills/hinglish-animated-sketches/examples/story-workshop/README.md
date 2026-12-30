# Worked original story plan: Gate Tak

This is a small **authoring starter**, not a finished film or quality benchmark. Original writing, one original drawn coriander sprig. There are no voices, reference clips, borrowed images or private take files here. The kid claims to need sandals only for a quick errand; his mother has a stake in the food stall too. The mother's reaction, not whoever speaks most, drives several shot choices.

From the skill folder:

    python scripts/sketch.py story script examples/story-workshop/story-plan.json --out my-script.txt

Open the result alongside the editable JSON to see how cast, goals, beats, turns, reactions, props and camera intentions work together. Create a different project for your own story; do not rename the cast and repeat this shot list. The story compiler never silently makes an artistic choice approved by the user.

Record the entire approved script as one original performance. Listen and time the actual turns, then use the **measured** timing/voice process in [the story guide](../../references/studio-story.md). Do not copy example times onto an unrelated recording. The optional diagnostic voice is for technical testing only. With your own actual take and measured timing you can run:

    python scripts/sketch.py story compile examples/story-workshop/story-plan.json --audio my-take.wav --timing my-timing.json --out my-episode
    python scripts/sketch.py render my-episode --strict --out renders/my-episode.mp4

For a supplied rather than newly written script, use the source-preservation route in the guide.
