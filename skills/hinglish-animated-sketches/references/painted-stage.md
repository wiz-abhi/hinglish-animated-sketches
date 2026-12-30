# Painted stages and camera registration

When the seeded room template does not match the creative quality target, design
the actual environment before timing the camera. Use an original drawing or
appropriately authorized master stage plate. A host agent may generate new art
with an available image tool or draw original artwork itself. The script
does not call a model, include a provider credential or pretend that a flat
picture has a 3D layout. If the host cannot create appropriate art, explicitly
retain the CPU renderer as a workprint rather than claiming high-quality art.

## Reusable production contract

1. From the approved scene plan, establish location, two primary screen
   positions, walking floor, interaction surface, viewer attention, key prop
   and intended environmental continuity. Make the background aesthetically
   interesting at the outer edges and quieter behind the face/hand focus.
2. Author a consistent landscape master, no baked actors or active props, no
   unauthorized reference footage or recognizable borrowed character art.
   Illustrate Indian everyday details as relevant; not all locations need a
   stereotype of Indian decor. Record source and permission. Use a finished
   16:9 stage or an explicit crop rectangle with 16:9 aspect, no distortion.
3. Inspect actual image, assign artist-authored normalized staging coordinates
   and matte polygons. A generated image is not semantic geometry; choose
   walkable floor and contact surfaces based on visible pixels.
4. Prepare the registered foreground using `studio_artplates.py`. It extracts
   alpha from the master (foreground regions have same underlying pixels),
   which works with identical camera transforms for actors behind a rail,
   counter or foreground object. **Do not parallax an extracted matte**:
   those pixels still exist in the master. For real multilayer camera travel
   use independently authored clean background + separate transparent art,
   and test that no hidden content is exposed. Preserving the fixed 2D
   shot geometry is preferable to simulated depth that breaks continuity.
5. Use the actual renderer to inspect actors, props and foreground across
   wide/two-shot/reaction/insert camera positions. Verify that crucial
   faces/hands are not blocked or cropped. Repeat if the matte is wrong.

Example layout JSON:

```json
{
  "name": "original stage",
  "provenance": {
    "source": "original-authored",
    "description": "Original artist-created image for this project"
  },
  "crop": [0, 0, 1, 1],
  "walkable_polygon": [[0.1,0.73],[0.9,0.73],[0.95,0.96],[0.05,0.96]],
  "anchors": {"left": [0.22,0.88], "right": [0.78,0.88], "counter": [0.84,0.78]},
  "cameras": {"wide": [0.5,0.5,1], "reaction": [0.22,0.45,2.2]},
  "occlusion_polygons": {"counter": [[0.76,0.7],[0.96,0.7],[0.98,0.98],[0.74,0.98]]}
}
```

Run, preserving source:

```sh
python scripts/studio_artplates.py original.png layout.json my-project/worlds/painted
```

The generated new folder refuses overwrite, includes original pixel-registered
`background.png` and transparent `foreground.png`, the normalized map with
source SHA-256, and a separate `layout-preview.png` for review. The
coordinates are relative to the cropped final stage. Pass the two PNGs as
project-relative `sets[id].background` and `sets[id].foreground`. If
there is no occluder, omit foreground from the project set rather than
pretending an empty layer adds depth. Retain source master and JSON in
the editable project. A source declaration is not a legal rights check.

This import is deterministic on CPU with Pillow. It improves the usable
art path and enables authored occlusion. It does not autonomously draw an
unseen room, infer floor depth, solve collision or make a joke funny.
