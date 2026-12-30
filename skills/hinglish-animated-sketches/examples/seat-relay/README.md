# Last seat: an independent physical-action benchmark

From the skill root, run the following (Python 3.10+, Pillow and FFmpeg). Output paths must not already exist.

    python examples/seat-relay/build.py my-seat-project
    python scripts/sketch.py check my-seat-project --strict
    python scripts/sketch.py render my-seat-project --strict --out last-seat.mp4

A different silent film exercises the same acting/prop solver at 23 s / 24 fps: approach on foot, faster approach, braking, reach and lift from a stool, moving ownership of a red satchel, turning with one supporting ankle, sitting on that stool and standing up. The red satchel remains in the receiver’s hand. The set, timings and action are original; no voice or music is needed. Source step marks and trajectory are editable.

The opt-in actor fields `near_active` and `far_active` limit *authored free-wrist* tracks to the named phase intervals; outside them natural gait/rest can continue. Contacts still take priority. `pivot: {"during":[0.3,0.4],"from":"right"}` rotates round one ankle with the opposite boot stepping around it, leaving a half-stance root offset after the turn. Do not also key that same offset into actor x. `seat_legs` is a scalar curve from 0 (ordinary legs) to 1 (planted, forward-bent knees). It does **not** guess a seat; stage the pelvis over a real seat, author the timing of weight transfer, and inspect contact on the rendered frames. Check no simultaneously active gait, foot pivot, or seat solve ever tries to drive the same foot.

**Limits**: projected two-dimensional pivot, authored flat floor, stationary seat. Unrelated natural-language prompts still need new blocking. A geometric contact check alone is not an animation-quality grade: review at ordinary speed, slow speed, and phone size.
