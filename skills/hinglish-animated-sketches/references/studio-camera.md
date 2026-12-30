# Direct a shot from its subjects

After locking the take and matching shots to cues, ask for a camera on an existing editable project. Use your own shot, actor and prop IDs. Example: if your reaction shot is named `shoplistener` and the character is `son`:

    python scripts/sketch.py camera ./my-sketch --shot shoplistener --intent reaction --actor son --aspect 9:16

This prints a JSON proposal only. Copy **both** entries in `patch` into **that shot** in project.json after reviewing a frame. It leaves the approved script, take, timings and staging alone. A patch is for one aspect ratio: plan again if you switch orientation. The default 6.5% safety margin is measured on all four edges. To protect the notebook in a reaction to it, add `--prop notebook`.

- **Wide:** protect full named bodies (feet, hair, silhouette), not an empty stage. Default: all staged actors.
- **Two-shot:** name two people using repeated `--actor`; protect both heads and upper bodies. Add the object if the hands are telling the story.
- **Reaction:** name the listener, not automatically the speaker. Prioritize the listener's head, with space for the shoulders. Intentional lower-body cuts are fine.
- **Insert:** use `--prop ledger`, no actor target. Faces must be entirely outside the crop. A book held beside a face may not admit this framing; give the book its own cut on the counter instead.

Plans check the renderer's stage limits, sample the actual delivery frames and authored keys, and measure the pose, stature and drawn head of each subject. Non-target faces must be fully in frame or out. An impossible crop fails with a blocking suggestion. Don't silently use the previous camera as a success. Multi-owner handoff inserts and constrained full-body transfers need authored contact framing; a held object does not become a free-floating close-up.

A readable crop is not a finished shot: check the actual render for foreground occlusion, readable hand contact, screen direction, size on the intended phone, and comedic timing. Props not explicitly targeted are not protected. This plans fixed crops separated by authored cuts, not tracking/pans or a replacement for animating the subjects. The subject-size figure uses the full body height on a wide, head height on a reaction or two-shot, or the larger relative dimension of a prop on an insert. Geometry includes conservative legacy-hair/PNG bounds, not per-pixel visible area.
