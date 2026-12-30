"""Distance-driven contact for opt-in, horizontal walks/runs on a flat stage.

One explicit x waypoint ends one move on two planted feet; repeated positions
author stops. Footprints are planned in stage space BEFORE camera transforms.
Body acting is independent: a carrying or pointing arm is never overwritten.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from .paper import W, smooth

MODES = {"walk", "run"}


def apply_track(state, shot, ident, u, default_x):
    src = shot["actors"][ident]
    mode = src.get("gait")
    if mode is None:
        if any("gait" in key.get("actors", {}).get(ident, {}) for key in shot.get("keys", [])):
            raise ValueError("gait must be set on the shot's initial actor, not a key")
        return
    if mode not in MODES:
        raise ValueError("gait must be walk or run")
    path = [(0., float(src.get("x", default_x)))]
    for k in shot.get("keys", []):
        patch = k.get("actors", {}).get(ident, {})
        for field, fallback in (("scale", 1.), ("y", .88), ("face", "right"), ("gait", mode)):
            if field in patch and patch[field] != src.get(field, fallback):
                raise ValueError(f"flat-ground gait needs a constant {field}; use a cut between tracks")
        if "x" not in patch:
            continue
        t, x = float(k["at"]), float(patch["x"])
        if not (math.isfinite(x) and path[-1][0] <= t <= 1):
            raise ValueError("invalid gait x waypoint or time")
        if path[-1][0] == t:
            path[-1] = (t, x)
        else:
            path.append((t, x))
    face_sign = -1 if src.get("face") == "left" else 1
    for (_, a), (_, b) in zip(path, path[1:]):
        if (b-a)*face_sign < -1.e-9:
            raise ValueError("gait must move along facing; change face in a new shot")
    for (t0, a), (t1, b) in zip(path, path[1:]):
        if t0 <= u < t1:
            f = smooth((u-t0)/(t1-t0))
            state["x"] = a+(b-a)*f
            if abs(b-a) > 1.e-8:
                state["_travel"] = (mode, abs(b-a)*W, f)
            return
    state["x"] = path[-1][1]


def blend(a, b, t):
    return a+(b-a)*t


def scurve(t):
    return t*t*t*(10+t*(6*t-15))


@dataclass(frozen=True)
class Foot:
    # Coordinates in the puppet's own axes (forward is +x, floor y is zero).
    sole: float
    lift: float
    angle: float
    planted: bool

    def point(self, x, y):
        # Heel/toe are actual material vertices on the shoe polygon, not its centre.
        pivot = 18 if self.angle >= 0 else -10
        sn, cs = math.sin(self.angle), math.cos(self.angle)
        return (self.sole+pivot+cs*(x-pivot)-sn*y, -self.lift+sn*(x-pivot)+cs*y)


def solve(travel, base, height_ratio):
    """Return independently planted far/near soles, torso compression/lean and arm swing."""
    mode, world_length, f = travel
    length = world_length/base
    walk = mode == "walk"
    ideal = (47 if walk else 62)*height_ratio
    # Each leg gets at least one swing; both finish at a neutral stance.
    count = max(2, 2*math.ceil(length/(2*ideal)))
    step = length/count
    d = length*f
    phase = f*count
    amp = min(1., step/ideal)
    envelope = smooth(min(phase, count-phase, 1.))
    feet = {}
    for side, home in ((0, -23.), (1, 23.)):
        anchor = home
        prev = None
        for i in range(side, count, 2):
            start = max(0., i+(.10 if walk else -.12))
            end = min(float(count), i+(.93 if walk else 1.12))
            touchdown = length+home if i+2 >= count else (i+1.35)*step
            if phase < start:
                # Hold the heel after contact, roll through flat to the toe before lift.
                k1 = 0. if prev is None else 1.-smooth((phase-prev)/.20)
                k2 = smooth((phase-start+.25)/.25)
                angle = (-8*k1+14*k2)*amp*envelope
                feet[side] = Foot(anchor-d, 0., math.radians(angle), True)
                break
            if phase < end:
                k = (phase-start)/(end-start)
                x = blend(anchor, touchdown, scurve(k))-d
                lift = (19. if walk else 30.)*amp*(math.sin(math.pi*k)**2)
                angle = blend(14., -8., smooth(k))*amp*envelope
                feet[side] = Foot(x, lift, math.radians(angle), False)
                break
            anchor, prev = touchdown, end
        else:
            angle = 0. if prev is None else -8*(1.-smooth((phase-prev)/.20))*amp*envelope
            feet[side] = Foot(anchor-d, 0., math.radians(angle), True)
    q = envelope*amp
    # Compression on loaded leg, rise at midpass; running has distinct flight windows.
    crouch = (4.5 if walk else 8.)*(.4+math.cos(2*math.pi*(phase-.18)))*q
    lean = (4. if walk else 13.)*q
    swing = (14. if walk else 25.)*math.sin(math.pi*(phase-.4))*q
    return (feet, crouch, lean, swing)
