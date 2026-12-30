"""Validate the rig's no-slip claim during fixed-speed and eased ground contact."""

from body import STRIDE, bob, _foot
from math import sin, cos, pi


def check():
    for pose, stride in STRIDE.items():
        limit = 0.345 if pose == "run" else 0.56
        anchor = 45 if pose == "run" else 50
        worst = 0.0
        for i in range(501):
            q = i / 500
            u = limit * q * q * (3 - 2 * q)
            travel = u * stride
            lift = bob(pose, travel)
            (x, y), angle = _foot(pose, u, lift)
            a = angle * pi / 180
            pivot = 39 if angle > 0 else -18
            floor = y - lift + pivot * sin(a) + 21 * cos(a)
            drift = x + travel + pivot * cos(a) - 21 * sin(a) - pivot - anchor
            worst = max(worst, abs(floor - 384), abs(drift))
        print(pose, "maximum contact error, rig units", round(worst, 7))
        assert worst < 1e-5


if __name__ == "__main__":
    check()
