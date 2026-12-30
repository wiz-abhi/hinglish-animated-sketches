# Authored environment kits

The studio has three original parametric 2D locations, not a general text-to-3D world generator. Each has a consistent project-space floor, reusable interactables and quiet central staging space. Generate separate worlds, and use an original asset-backed plate for other locations rather than mislabeling a stock room.

From the skill folder:

```sh
python scripts/studio_world.py my-project/worlds/shop --kind stationery-shop --seed 18
python scripts/studio_world.py my-project/worlds/classroom --kind classroom --seed 3
python scripts/studio_world.py my-project/worlds/home --kind living-room --lighting dusk
```

The destination must not already exist. Keep `world.json` as an editable layout map with normalized interaction coordinates, walkable space and camera starting points. The seed changes decor and pigment, not the identity or physical positions of important landmarks. Dusk is a palette/lighting treatment, not a physically simulated time-of-day model.

In `project.json`:

```json
{
  "sets": {
    "shop": {
      "kind": "stationery-shop",
      "background": "worlds/shop/background.png",
      "foreground": "worlds/shop/foreground.png"
    }
  }
}
```

Use the separate transparent foreground only when its depth is intentional; it should obscure actors actually blocked behind it. The map does not automatically solve staging, perspective rotation, prop pickup or collision detection. If an actor needs to be in front of the counter, use a separately composited shot/layer or move the actor and camera; do not silently pretend an opaque overlay solves 3D depth.

The default `preview.png` is for material review, not a background with foreground flattened into it. Use the actual actor and prop action under the scene camera to verify framing, scale, legibility and occlusion. Avoid defaulting to a wide shot for every scene. A quiet stage plus subject-sized closeups and insert shots builds focus, whereas an excessively empty frame or visually dense face background harms performance.

The artwork is drawn by Pillow with fixed seed, original colors, material composition, perspective cues, and antialiased strokes. Nothing is retrieved from the Internet. Other locations and multiple genuine viewing angles still require additional original art or a verified world generator.
