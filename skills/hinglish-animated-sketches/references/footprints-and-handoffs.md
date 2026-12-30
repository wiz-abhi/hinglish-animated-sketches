# Directing a crossing, stop and handoff

Use movement for a story reason: a clerk braces for a parcel that looked light to the sender. Show both feet on the approach, cut closer for the transfer, then cut back wide for the recipient's collapse and the sender's retreat. The close framing is not where the feet should be evaluated.

**A flat-floor crossing.** Put `gait: "walk"` or `"run"` on the actor's **initial** state. Supply a facing and normalized x waypoints. Example extract from a shot:

```json
{
  "actors": {"courier": {"x": 0.12, "y": 0.88, "face": "right", "gait": "run", "pose": "heft"}},
  "keys": [
    {"at": 0.62, "actors":{"courier":{"x":0.49}}},
    {"at": 0.82, "actors":{"courier":{"x":0.49,"pose":"present"}}},
    {"at": 1.00, "actors":{"courier":{"x":0.62}}}
  ]
}
```

Each x waypoint is an intentional stop; leg timing follows distance travelled, independent of upper-body pose keys. The duplicate 0.49 makes a hold before stepping on. Put the x waypoint at the actual sound cue time if the arrival must land on a word. Allow enough screen time for the distance: the solver does not fix slapstick-fast root blocking. Keep actor scale, facing and floor y constant within that track. Camera panning and zooming are fine. A reversal currently needs a cut and a new facing, **not** a claim of an animated pivot. Do not use this for stairs, obstacles, lateral/backward motion or a seated character.

**A carried prop.** For a continuous handoff, set `grip_mode: "locked"` on the **initial shot item**. For example, with two similar adult proportions at default scale:

```json
{
  "actors":{
    "donor":{"x":0.32,"y":0.88,"pose":"present","face":"right"},
    "receiver":{"x":0.482,"y":0.88,"pose":"present","face":"left"}
  },
  "items":{"bag":{"holder":"donor","hand":"near","grip_mode":"locked"}},
  "keys":[
    {"at":0.50,"actors":{"receiver":{"x":0.482,"pose":"present"}},"items":{"bag":{"holder":"receiver"}}},
    {"at":1.0,"actors":{"receiver":{"x":0.52,"pose":"sag","look":"down"}}}
  ]
}
```

Direct the actor shapes before placing the key. A shorter child, taller adult or deeper crouch changes wrist height: don't copy the example's numbers blindly. The engine keeps the prop on the donor up to the transfer, and on the receiver afterwards. Both wrists must be within 28 stage units × the smaller actor's effective scale of each other; the shared grip must be within 89 local units of each shoulder. Otherwise the render stops rather than sliding the prop through air. Hold around the event and give the donor time to release. Locked mode currently supports **one prop per participating hand**, visible hand-to-hand transfers between actors, not a floor pickup, putdown, regrip or prop stack. Preserve owner and location when authoring a cut.

Review at normal speed first to see whether destination, effort and owner read. Then at 0.5×: heel before roll, push from toe, arrival of both feet before the pause, both hands at contact, release *after* acceptance. Camera motion changes every screen x; measure drift relative to the floor, not the screen edge. Passing unit tests proves contacts on tested tracks, not comic timing, body appeal, or every possible shot.
