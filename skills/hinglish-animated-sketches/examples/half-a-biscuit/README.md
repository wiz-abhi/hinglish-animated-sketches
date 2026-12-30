# Half a Biscuit / आधा-आधा: hand-performance exercise

This original 15-second dialogue-free scene is a compact **diagnostic**, not a complete certified production episode. Two tea companions share a biscuit unfairly; the material consequence changes who ends up with the smallest share.

Build from a fresh installed skill (Python, Pillow and FFmpeg; no model, account, reference media, or API):
```sh
python examples/half-a-biscuit/build.py /path/to/new-half-project
python scripts/sketch.py check /path/to/new-half-project --strict
python scripts/sketch.py render /path/to/new-half-project --strict --out /path/to/half.mp4
```

On Windows replace paths with new local directories. The builder refuses to overwrite an existing project. It generates the original table, ceramic cups, metal plate and fracture-matched biscuit images from source, copies the included original wall painting, then writes project/cue/timing data. The 15s project deliberately uses `audio_mode: silent`; no speech, fake narration track, or background music is needed. `events.json` identifies two real visible contacts if you later add original dry Foley using the documented mix pipeline. It does not automatically produce sound.

## Exercise
The author-owned `build.py` is an editable example, not a special-case renderer. Change actor identities, body poses, sparse wrist angle/roll/elbow keys, which material sockets each hand meets, and authored cuts. Keep world geometry, ownership, and phase clocks common across the four shots. The new `grasp: true` channel targets the actual pinch-pad landmark rather than the old wrist location; both arms and front-arm occlusion use the same solved geometry. This example opts into `round_arms: true` per performer: rounded flesh capsules reduce sharply pointed elbows without changing the material/wrist positions. It does not make bad blocking natural; pose the entire visible arm away from the head and keep idle hands quiet. The large biscuit's rotational exposures come from one piece, and one original jagged mask separates it into two matching halves at the snap.

At the main beat, inspect adjacent frames: fingertips approach biscuit, fingers close before material leaves plate, both hands remain on their own piece through fracture, recipient secures small piece before giver's fingers open, big piece pivots through a stable material contact, then falls with no owner after release, tea rim masks the submerged end, remaining tiny piece transfers back. Check draft at phone size as well as native frame crops. Preserve sufficient visibility; never solve a collision by floating an unrelated hand sprite or hiding every transfer behind a cut.

Read [Directing anatomical hands](../../references/anatomical-hand-performance.md). A numerical wrist/socket match is not proof of correct finger silhouettes, real-world anatomical limits, believable elbow foreshortening, comedy or production quality. Human and independent decoded-frame review remain necessary. Use the projected wrist direction diagnostic: `python scripts/studio_arm_audit.py /path/to/new-half-project --threshold 100`. It reports frame samples and angles; `--out` writes a new JSON report without overwriting. Any projected difference above 100° warrants visual inspection and usually a new pole/angle breakdown, not universal rejection of stylized or foreshortened art.

For an intentional legacy comparison, add `--legacy` at build time using another new folder. This retains the same authored story and prop trajectories but uses older preset palms and the old arm solution; the free wrist interpolator differs. It is not an exact isolated A/B of every pixel. Existing projects without new hand tracks remain unchanged. Don't copy this exact gag into a new episode: author a fresh action score for the new story.
