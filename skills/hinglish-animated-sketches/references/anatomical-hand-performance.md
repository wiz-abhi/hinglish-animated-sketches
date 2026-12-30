# Direct anatomical hand acting (new physical shots)

For new productions using generated identity-backed ink or gouache actors, author an `arms` performance for every hand that changes intention, touches a material, or participates in a reveal. Do not rely on automatic rest/offer/point pose names for hero prop interactions. This is an **explicit authored performance**, not an autonomous 3D hand tracker. Existing projects without `arms` keep their legacy renderer; their old shortcomings are not magically fixed.

All channels share the existing absolute performance clock. Coordinates are 1000 × 562.5 world stage units; angle is actor-local degrees (0 forward, +90 down), and follows the actor's facing transform. Near/far are fixed anatomical sides, not computed from which side of the shoulder the wrist happens to be. Use a new camera, not sign/scale jumps on a continuous contact. An authored pole can pass edge-on with projected foreshortening; this is 2.5D, not an arbitrary 3D shoulder.

```json
{
  "arms": {
    "near": {
      "wrist": [[0,430,350],[0.2,460,335],[0.6,475,341],[1,438,371]],
      "angle": [[0,65],[0.18,-20],[0.5,-10],[0.75,32],[1,65]],
      "closure": [[0,0.3],[0.2,0],[0.3,1],[0.7,1],[0.9,0.3],[1,0.3]],
      "pinch": [[0,0],[0.3,1],[0.7,1],[0.9,0],[1,0]],
      "point": [[0,0],[1,0]],
      "roll": [[0,1],[0.5,0.5],[1,1]],
      "elbow": [[0,22,36],[0.5,12,42],[1,22,36]]
    }
  }
}
```

These are sample values to adapt to actual blocking, not a guaranteed reach on every actor. Required `angle` and any provided channel span exact normalized phase 0..1. Optional `wrist` replaces, rather than duplicates, the existing actor `near`/ `far` free-wrist track. `closure`, `pinch`, `point` are 0..1; `roll` is [-1,1] (back/edge/palm). The `elbow` pair is an artist's local pole direction relative to shoulder. Supply intermediate poses on an arc (angles unwrapped explicitly), not a flip or a direction-instant switch. For long dialogue, hold listening arms rather than constantly repeating hand motion.

Each material contact describes either an old wrist socket or a **new anatomical grasp**. For a small carried item, author a physically meaningful material-point socket on its surface and opt in to `grasp:true`:

```json
{"during":[0.3,0.7],"piece":"biscuit","socket":"edge","grasp":true}
```

The system places the actual thumb/index terminal pad midpoint on that moving socket even as the hand rotates or rolls. The free wrist on both boundaries must match the material-derived wrist (1.5 units tolerance, computed using actual identity proportions). Calculate these with `renderer.arm_motion.grip_wrist(r, side, material_world_xy)` after `drive_arm` has sampled the current phase. The visible pinch should be closed at the active grasp, with shaping anticipation before and release after; the socket is not the centre of a phone or bowl. This pinch landmark is not a general collision solver or five-finger pressure model.

Keep the item visible on the environment until contact, animate its existing identity with the hand while held, and let it remain at its new location after release. Check crossing/overlapping silhouettes in actual frames. A controlled `front_arms` exposure can reveal distal forearm and the exact hand contour over the prop; avoid repainting a whole forearm through a solid lid. Use separate material sockets on opposite edges for an exchange. Author acquisition and release with clearance to avoid overlap/penetration. Do not use a circular mask to invent contact, snap one pose into another, or conceal an out-of-reach target.

Validation samples all authored keys, boundary times and intermediate times, rejects invalid channels, angle jumps >180°, duplicate wrist tracks, non-identity art, impossible reach and grasp boundary discontinuities. Render and inspect adjacent frames near grip, release, reversal, crossing shoulder, mirrored direction and camera cuts. Judge the animation in motion, without needing the numeric validation to explain what happened. A zero-distance grip landmark alone cannot certify visual contact, appeal, finger wrapping, or collision-free animation.

## Hand artwork and review
The art graph contains a palm heel, four fingers and an opposing thumb. Each open, curled, fist, point or pinch drawing shares anatomical root/bend/pad landmarks. Closure/point/pinch alter those points continuously rather than blending images. Edge-on roll compresses finger spacing but retains a nonzero projected heel and finger thickness. On a material reveal, prefer a side of the object and a wrist roll around ±0.8 where the fingers actually read. The small piece should extend outward from the gripping pads instead of being fully covered by the palm. Avoid roll=0 throughout the hero action: that produces intentional profile foreshortening which can look like a sliver.

Choose a meaningful grip and pause: reach open, arrive, thumb/index pinch, transfer an object, release and withdraw without a body or wrist flip. Keep a hand that is not acting rested outside adjacent cups, plates, or furniture. The supplied clip is a test case of these mechanics, not a universal full-volume hand anatomy model.

**Rounded painted elbow contours (optional):** on a performance actor with native gouache authored arms, set `"round_arms": true`. The union of tapered segments uses round flesh joins instead of acute pointed outlines, with modest extra elbow/forearm mass. It leaves arm geometry, wrist radius, grip/contact and all legacy/unflagged projects unchanged. Inspect this exposure in actual shots; it cannot correct an elbow emerging above the cheek or a badly blocked body cross.
