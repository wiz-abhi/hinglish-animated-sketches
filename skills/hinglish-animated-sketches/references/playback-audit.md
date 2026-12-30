# Review the movie, not just the render

**First encounter:** Have someone who did not write or animate the scene watch the labelled-only-as-A or -B export muted once at normal speed, at the size a viewer will see it. Don't disclose the prompt, intended gag, fixes, or target score. Ask them to tell you (in their own words) what happened, who caused it, what changed, and what remains unclear. Capture the first reading before replay. A reviewer who already knows the story is a regression reviewer, not a blind one.

**Second pass:** At native size and rate, locate the earliest frame where the audience can read the setup, contact, change of ownership/state, and consequence. At phone size check whether eye direction, motion contrast, scale, silhouette and the next character's reaction still link them. Only then single-step the tricky interval to diagnose it. Do the same check on the next wide shot: if a broken cup is suddenly whole again, the insert alone didn't fix continuity. Stills are good for design/ownership but don't verify normal-speed timing. Use an anonymous, randomized A/B showing the same material at the same duration/gain where possible. Record scores individually, then compare; a single critic isn't audience consensus.

**Audio passes:** First listen through without transcript or images; transcribe the last line from memory, identify the roles and the moment the speaker changed their mind. Then play with picture: a breath or hold counts as useful when it supports the turn; an amplitude trough isn't proof of either. Keep intelligibility, smoothness, emotional motive, overlap, visual sync, effects balance and comedic effect separate. For A/B use the same text, playback conditions and matched loudness, keep randomization and the key separate, and permit “no preference/unclear.” If no qualified listener heard the actual track, say *not auditioned*. A generated file, compiler pass, word timestamps or ASR result is not a substitute.

## Local low-motion and state comparison

From the installed skill directory (core Pillow + FFmpeg):

    python scripts/studio_playback_audit.py movie.mp4
    python scripts/studio_playback_audit.py movie.mp4 --roi .2 .1 .6 .4 --compare 2 8
    python scripts/studio_playback_audit.py movie.mp4 --fps 24 --min-hold 1.5

The utility streams one video track locally, makes 160×90 luma samples at 8 Hz by default and compares above-noise changed area. A candidate interval ends if adjacent changed area >0.5% or cumulative drift from its first sample >2%; per-pixel luma changes ≤8/255 are ignored. Times are relative to decoded samples; interval ends are exclusive, quantized by sample rate. A *candidate* hold of ≥1.25s is a pointer for an editor, not a failure. Read each interval in the context of dialogue and comic tension. Real motion may be below resolution or in an unsampled moment; camera moves, blinks, noise or effects can hide static acting. This is not an optical-flow, silhouette, or semantic detector.

An optional normalized rectangle (left, top, right, bottom; origin top-left) isolates a known object in a **locked camera**. `--compare` reports the fraction of above-noise pixels between two nearest samples in it. A required persistent change with near-zero difference is worth inspecting. Camera misalignment, lighting, pose and background can also change pixels; validate on the original frames with attention to perspective and match-cut. No hypothesis is auto-certified. Save the JSON with your review and hash the tested media.

**Correction ledger:** candidate hash; baseline hash; observation and timestamp; reviewer/mode (mute playback, audio playback, stills, machine); predicted cause; edit actually applied; fresh retest and remaining failures. Restrict judgments to the named evidence. Under the supplied rubric, unverified categories stay ungraded; do not count unperformed listening, new scripts, UI availability, or unit tests as artistic approval.

### Why these tests
- [John Lasseter's original SIGGRAPH paper](https://users.cs.northwestern.edu/~animation/Lasseter_1987.pdf) explains staging, anticipation, timing and follow-through. The evidence to look for here is causal readability and apparent weight, not the number of moving pixels.
- [ITU-R BT.500](https://www.itu.int/rec/R-REC-BT.500/en) informs our separation of labelled criteria, controlled presentation and independent voting. Our quick editorial checks are not an ITU-conformant viewer panel.
- [ITU-T P.808](https://www.itu.int/itu-t/recommendations/rec.aspx?lang=en&rec=14665) supports reporting listener/device conditions and deliberate test design. We adapt that idea, not its telephony scores, to performance review.
- [FFmpeg freeze detection](https://ffmpeg.org/ffmpeg-filters.html#freezedetect) describes the useful but limited idea of finding intervals below a noise threshold. Our changed-area and cumulative-anchor screen is a different metric; neither tells whether a hold is funny.
