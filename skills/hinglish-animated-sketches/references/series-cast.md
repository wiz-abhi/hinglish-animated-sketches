# Recurring original cast

A bible stores editable names, relationships, performance and voice notes, plus
the exact design parameters used by the renderer. Keep one copy per series.
With only a premise or script, the **authoring agent** infers who appears and
authors the brief. This tool does not infer identities from text, clone
reference people/voices, or book a voice provider.

A minimal UTF-8 brief (add a second actor with a different ID to cast a duo):

    {"series_id":"lost-property","characters":[
      {"id":"ira","name":"Ira","description":"Volunteer who distrusts the claim ticket",
       "personality":"A raised brow before every question","age":"teen",
       "height_cm":159,"frame":"lanky","jaw":"heart","haircut":"braid",
       "outfit":"jacket","accessory":"studs","shirt":"#83485e",
       "voice_id":"unassigned","relationships":{}}
    ]}

Run from the skill directory:

    python scripts/sketch.py cast-sheet make brief.json --out series.json
    python scripts/sketch.py cast-sheet sheet series.json --out models.png
    python scripts/sketch.py cast-sheet attach series.json episode/project.json --out episode/candidate.json

Review candidate.json, then intentionally use it as this episode's project.json.
For editors preparing new projects, `cast-sheet export series.json --out cast.json`
writes just the project-ready cast object. All four commands refuse to replace
an existing file. Reuse the same bible across episodes; attach records its cast
digest. A deliberate recast should produce a separate bible and reference sheet.
It does not automatically find matching actors under aliases.

Supported age: child, teen, adult, elder; height: 85–215 cm (consistent relative
stature at equal actor scale); frame: compact, lanky, broad, pear, balanced; jaw:
round, angular, long, square, heart; haircut: quiff, braid, coils, crop, bun, part,
bald; costume: jacket, kurta, dungarees, shirt, sweater, sari; accessory: none,
glasses, studs, moustache, hearing-aid. Author skin, hair, shirt, pants and
accent as #RRGGBB when a particular palette matters. Missing traits are stable
procedural defaults, not open-ended design generation. Up to 48 identities per
bible, 12 per model-sheet PNG.

Set actor `view` to front, three-quarter, profile or rear in a shot or acting key.
`face: left|right` selects the facing side. Frontal and ¾ use one interior nose;
profile uses the nose as part of its silhouette and one eye; rear has a nape,
back-of-costume details and no face. Views are authored graphic poses, **not**
a 3-D rotation, and the skeletal body/feet use a limited two-and-a-half-D rig.
To sell a turn, author the motivated change on a cut or successive acting keys;
a front→rear key alone is a snap, not a smooth turnaround. The sheet includes
a standing comparison at the same scale and enlarged front, ¾, side and back
portraits. Neutral, suspicious, guilty, embarrassed, forced-polite, relief,
deadpan, alarm, panic, annoyed, angry, smug, confident, confused, sad, pleased,
happy, surprised and tired have explicit facial controls. Do not count a named
emotion as successful until its face is readable at delivery size.

Check each actor at phone size/in grayscale, compare hair/face/garment identity
across the sheet, then render both a wide and a close-up with an on-screen point
of attention. An instrumented viseme test can confirm that closures override
RMS; it cannot certify comic timing, natural speech or artistic quality.

### Hands, body and original art

For opted-in series identities, shoulder/hip ratios, garment seams, upper arm,
forearm, thigh, calf and child/adult head-to-body proportions affect the drawn
silhouette. The hand follows the actual IK wrist, not a second detached sprite.
Set actor `near_hand` or `far_hand` to `open`, `pinch`, `grip`, `point`,
`relaxed` or `stop` if the pose defaults do not sell the transaction. To pass an
item, explicitly author contact, grip, release and the empty hand. Hand shapes
alone do not schedule those beats.

For custom artwork, a character brief can include this optional top-level field:

    "face_plates": {
      "three-quarter": {"image":"art/face-3q.png","bounds":[-40,-48,40,37]}
    }

Place original transparent PNG art relative to the bible for model sheets and
relative to the project for episode rendering. Copy the art directory along
with the bible; a JSON export does **not** embed or transfer images. Each plate
(≤4 megapixels, alpha required) replaces the head base on the specified view.
Draw the skull, hair, ears and identifying details but **leave the brows, eyes,
nose interior and lips unpainted**. The face rig paints them live so an authored
head can still blink, frown and speak. Profile artwork should draw only the
profile nose silhouette; rear plates get no facial features. Omitted angles use
the procedural original: supply all required views for a fully custom recurring
identity. Check against the turnaround; the tool does not infer the reverse of
a custom hairstyle, invent art, or guarantee a consistent artist on your behalf.

Bounds are in signed **head-local** x/y units; rightward and downward are
positive. For three-quarter right: eye centers are approximately (1,-3) and
(15,-3); nose base (10,6), lips (7,15), chin around (4,30). Front eye centers
(-9,-3) and (9,-3); nose near (0,6), lips (0,15). In profile the visible eye
is near (14,-3), lips near (17,15). Age/jaw scale, camera and horizontal flip
apply to the plate and animated facial features jointly. Inspect original
whole-puppet pixels, not only the PNG file.

To see a real asset-backed example in under a minute, copy the **entire**
`examples/cast-workshop/` folder to a working directory. Run (change paths
to your copy):

    python scripts/sketch.py cast-sheet make my-workshop/brief.json --out my-workshop/bible.json
    python scripts/sketch.py cast-sheet sheet my-workshop/bible.json --out my-workshop/model-sheet.png

Its four original head plates deliberately omit live features; profile/ear/nape
geometry differs by angle and the cranberry headwrap stays identifiable. Edit
the images or brief to create your own cast. This example demonstrates the art
contract, not a required look for every new character.

A project with a series_lock refuses detached JSON design changes at check/render time. Its digest covers cast JSON descriptors and plate references, not material authorship, original actor voice, perceptual recognizability or a freeze of PNG bytes. Cache invalidation separately checks the image bytes. Keep approved original art under version control.
