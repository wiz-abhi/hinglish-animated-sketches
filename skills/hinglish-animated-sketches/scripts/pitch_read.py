import numpy as np, parselmouth as pm, wave
from parselmouth.praat import call
from pathlib import Path


def direct(a, r, m, curve):
    snd = pm.Sound(a, r)
    man = call(snd, "To Manipulation", 0.01, 105 if m else 72, 440 if m else 310)
    tier = call(man, "Extract pitch tier")
    tab = call(tier, "Down to TableOfReal", "Hertz")
    xy = np.array(
        [
            [call(tab, "Get value", j, 1), call(tab, "Get value", j, 2)]
            for j in range(1, call(tab, "Get number of rows") + 1)
        ]
    )
    med = np.median(xy[:, 1])
    start, end = xy[0, 0], xy[-1, 0]
    call(tier, "Remove points between", 0, snd.duration)
    for t, f in xy:
        st = np.interp(
            (t - start) / (end - start), np.linspace(0, 1, len(curve)), curve
        )
        call(tier, "Add point", t, f * (f / med) ** 0.14 * 2 ** (st / 12))
    call([tier, man], "Replace pitch tier")
    v = call(man, "Get resynthesis (overlap-add)").values[0]
    return v[: len(a)]


if __name__ == "__main__":
    import sys, json

    source, target, profile, points = sys.argv[1:]
    if Path(target).exists():
        raise FileExistsError(target)
    snd = pm.Sound(source)
    if snd.n_channels != 1:
        raise ValueError("Use a mono voice take")
    curve = json.loads(points)
    if len(curve) < 2 or max(map(abs, curve)) > 4:
        raise ValueError("Use two or more gentle semitone offsets in [-4,4]")
    v = direct(snd.values[0], snd.sampling_frequency, profile == "high", curve)
    pm.Sound(v * min(1, 0.95 / max(abs(v))), snd.sampling_frequency).save(target, "WAV")
