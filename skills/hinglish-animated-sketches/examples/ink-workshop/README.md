# Painted-puppet cast workshop

Three original, reusable character records. No service, account, downloaded character art, or voice sample is required. These **illustrations** do not supply or certify synthesized voices.

From the skill folder:

```sh
python scripts/series_cast.py make examples/ink-workshop/brief.json --out my-series.json
python scripts/ink_model_check.py my-series.json --out acting-sheet.png
python scripts/series_cast.py attach my-series.json my-episode.json --out episode-with-cast.json
```

Make your own cast by editing a copy of `brief.json`: retain `art_style: "gouache"`, choose IDs referenced by your project's actors, age/height, frame, jaw, haircut, outfit, accessory, skin/hair/shirt/pants/accent, personality, relationships and voice ID. The sheets show full poses, turnarounds, separate eye/brow acting and several mouth exposures. In the animated project, direct `view`, `face`, `look`, `mood`, `pose`, `near_hand` and `far_hand` per acting beat. Mouth exposures follow the renderer’s audio/viseme inputs. Use goal-driven poses rather than changing every option in every shot.

**Rendering contract.** Four original view silhouettes, actor-local paper grain, garment pieces, six hand drawings and foot-anchored cast shadows render directly on the articulated actor. Names or actor IDs never switch in particular faces. Imported custom head PNGs override the built-in head art when supplied; authored PNG faces use the existing plate layout and facial coordinate convention. Keep the same cast bible to reuse the same cast. Deliberately changing it is a new art direction. There is no automatic voice selection of a real person, no implied voice cloning, no trained image model, and no promise that every arbitrary outfit or animal can be illustrated by this finite shape grammar.

**Cameras.** Frame a neutral wide to place the cast, then use a closer view when an eye shift, pinching fingers, or a mouth reaction carries the gag. Check the *actual composited* shot at phone size, including whether a sleeve or prop covers its own contact or whether hair blends into the background. A model sheet is not a substitute for that check.
