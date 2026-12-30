# Repeatable revisions and honest evaluation

## Optional shot cache

From this skill folder, to avoid redrawing unchanged shots between cuts:

```sh
python scripts/sketch.py render my-project --strict --cache-dir my-project/.shot-cache --out exports/cut-01.mp4
# Edit the project's shot or artwork, keep the earlier cut.
python scripts/sketch.py render my-project --strict --cache-dir my-project/.shot-cache --out exports/cut-02.mp4
```

Every completed picture segment is reusable after an interruption. Each run prints its hit/miss counts, frame ranges, bytes and content keys, muxes a new file and verifies the final stream. Changed scene, artwork bytes, cast, shot, timing, affected speech envelope or viseme data invalidate affected portions. Renderer, encoder or output geometry changes invalidate all segments; later pictures may also be invalid if a timing change shifts them onto different frames. A new audio performance must still be heard and re-cued: caching does not authorize reusing stale timing.

Keep paid/recorded masters, edited projects and exports outside the cache. Choose a new or existing **managed** cache directory; the tool rejects unrelated nonempty directories. No automatic eviction; inspect size and delete only your own dedicated cache when no longer wanted. The source assets remain. Cache disk usage depends on scene complexity and the number of revisions. Never upload cache contents with a public skill.

## Evidence, not an automatic taste score

Create a **private** review folder:

```sh
python scripts/studio_scorecard.py template review/review.json
# Reviewer fills the ledger and places private evidence inside review/.
python scripts/studio_scorecard.py score review/review.json
```

Fill `revision` (source commit or pack checksum), `reviewer` and `scope`. Each `evidence` ID identifies a real, nonempty local file relative to the review JSON, review `mode` (`audio_only`, `video_muted`, `normal_playback`, `frame_step`, `read`, `automated_test`, `resource_measure`) and `observed` (what happened, with time range and any uncertainty). Add `independent: true` **only** if a person or reviewer independent of implementation actually reviewed it. One example:

```json
"cut-check": {
  "path": "cut-check.txt",
  "mode": "video_muted",
  "observed": "At 00:08 the bag moves before the receiving hand reaches it. Zoom hides the fingers."
}
```

Each graded category needs a 0–10 `score`, a nonempty `reason` and the corresponding evidence IDs. Leave `score: null` if not assessed. Grade an aspect rather than the example's whole art style. For voice or sound, actually listen. A waveform, ASR result, synthetic test or process exit alone does not qualify. The program cannot verify honesty; disclose whether observation was human, model-assisted, automatic or incomplete. A still-frame review cannot establish natural speech, motion timing or viewer response.

For each A–M benchmark and readiness gate, use one of `unverified`, `fail`, `partial`, `pass`; non-unverified rows cite evidence. Output separates *points demonstrated*, *percentage of weights assessed*, *fraction among assessed categories* and *overall score only when complete*. Missing points are neither measured zeros nor perfect scores. Meeting mathematical gates is not approval to release. See the review record, playback and direct human feedback before promoting a version.
