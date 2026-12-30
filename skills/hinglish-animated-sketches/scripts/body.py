"""Original full-body rig. All coordinates anchored to the head centre."""

from math import sin, cos, pi, hypot, atan2, degrees, sqrt, acos
import skia
from functools import lru_cache

ink = "302339"
cream = "fff2ce"
teal = "147974"
teald = "10555c"
jade = "2c9485"
red = "e95e55"
gold = "fac15a"
navy = "323653"
chili = "c7383e"


def color(s):
    return 0xFF000000 + int(s, 16)


@lru_cache(None)
def paint(col, w=0):
    p = skia.Paint(AntiAlias=True, Color=color(col))
    if w:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


class Art:
    def __init__(self, c):
        self.c = c

    def shape(self, f, *a, o=ink, w=3):
        q = skia.Path().moveTo(*a[0])
        for p in a[1:]:
            if len(p) == 2:
                q.lineTo(*p)
            elif len(p) == 4:
                q.quadTo(*p)
            else:
                q.cubicTo(*p)
        if f:
            q.close()
            self.c.drawPath(q, paint(f))
        if o:
            self.c.drawPath(q, paint(o, w))

    def dot(self, x, y, r, f, o=None, w=2):
        self.c.drawCircle(x, y, r, paint(f))
        if o:
            self.c.drawCircle(x, y, r, paint(o, w))

    def rect(self, x, y, w, h, r, f, o=ink, b=2):
        rec = skia.Rect.MakeXYWH(x, y, w, h)
        self.c.drawRoundRect(rec, r, r, paint(f))
        if o:
            self.c.drawRoundRect(rec, r, r, paint(o, b))

    def line(self, *a, col=ink, w=2):
        self.shape(None, *a, o=col, w=w)

    def mv(self, x, y, r=0):
        self.c.save()
        self.c.translate(x, y)
        self.c.rotate(r)

    def pop(self):
        self.c.restore()


def local(d, p, q):
    x, y = p
    dx, dy = q[0] - x, q[1] - y
    d.mv(x, y, degrees(atan2(-dx, dy)))
    return max(1, hypot(dx, dy))


def shoe(d, mom, x, y, swing):
    d.mv(x, y, swing)
    b = d.shape
    if mom:
        b(
            "cb8058",
            (-14, -8),
            (11, -11),
            (12, 2),
            (18, 5, 32, 5, 37, 12),
            (33, 21, -14, 19),
            (-19, 10, -14, -8),
        )
        b("77394a", (-18, 9), (6, 17, 36, 10), (41, 12, 38, 19), (16, 25, -17, 21))
        b(red, (3, 14), (8, -4, 24, 3), (13, 6, 11, 15), w=2)
        d.dot(13, 7, 3, gold)
    else:
        b(cream, (-13, -14), (12, -15), (13, 3), (-14, 3), w=2)
        b(
            "db4942",
            (-19, 13),
            (-20, 5, -17, -5),
            (-4, 1, 7, -6),
            (12, -9, 17, -6),
            (26, 3, 31, 3),
            (41, 4, 41, 15),
        )
        b("a72a3b", (-17, -2), (-5, 1, -4, 8), (4, 13), (-17, 14), o=None)
        b(cream, (-19, 11), (11, 16, 41, 10), (45, 13, 41, 20), (9, 25, -20, 20), w=2.8)
        d.line((-11, 6), (1, 9), (19, 3), col=cream, w=3)
        for i in range(2):
            d.line((14 + i * 5, -3 + i * 3), (9 + i * 5, 1 + i * 3), col=cream, w=2.2)
        d.line((-14, 17), (0, 18), col="c0907a", w=1.6)
    d.pop()


# One same-foot stride in unscaled drawing coordinates. Local +x is forward.
STRIDE = {"walk": 192.0, "run": 352.0}


def _ease(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3.0 - 2.0 * x)


def bob(pose, travel):
    """Height to subtract from the character's y, before multiplying by scale."""
    if pose not in STRIDE:
        return 0.0
    a = 4 * pi * travel / STRIDE[pose]
    if pose == "run":
        return -10 * sin(a) - 2 * (1 - cos(a))
    return 2.8 * (1 - cos(a)) - 1.8 * sin(a)


def _lean(pose, t):
    return (
        (0.135 + 0.018 * sin(t * 2))
        if pose == "run"
        else 0.034
        if pose == "walk"
        else 0.0
    )


def _foot(pose, u, lift, settle=0.0, home=0.0):
    # The supporting foot tracks the floor in world space. Pivot about toe/heel
    # while rolling instead of pivoting about the ankle and sliding the sole.
    run = pose == "run"
    stride = STRIDE[pose]
    contact = 0.345 if run else 0.56
    heel = -7 if run else -10
    toe = 28 if run else 17
    start = 45 if run else 50
    if u <= contact:
        x = start - u * stride
        angle = heel * (1 - _ease(u / 0.095)) + toe * _ease((u / contact - 0.68) / 0.32)
        height = 0.0
    else:
        q = (u - contact) / (1 - contact)
        # Same stance velocity at both joins, even for variable speed edits.
        x = start - u * stride + stride * _ease(q)
        x -= (30 if run else 13) * sin(2 * pi * q) * sin(pi * q) ** 2
        angle = toe + (29 if run else 10) * _ease(q / 0.22)
        angle += (heel - (toe + 29 if run else toe + 10)) * _ease((q - 0.22) / 0.64)
        height = (63 if run else 19) * sin(pi * q) ** 2 * (1 + 0.47 * sin(2 * pi * q))
    # Roll to rest about the same contact point. The rear foot settles
    # independently from the lead foot, which is already carrying the weight.
    angle *= 1 - settle
    height *= 1 - settle
    x += settle * (home - x)
    a = angle * pi / 180
    pivot = 39 if angle > 0 else -18
    px = pivot * (1 - cos(a)) + 21 * sin(a)
    py = 21 * (1 - cos(a)) - pivot * sin(a)
    return (x + px, 363 + lift + py - height), angle


def _blend(a, b, s):
    return a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s


def leg(d, mom, side, pose, t, lift=0, settle=0.0):
    hip = (side * 26, 215)
    swing = 0
    if pose == "crouch":
        ankle = (side * 77, 280)
        knee = (side * 101 + 13, 237)
    elif pose in STRIDE:
        u = (t / (2 * pi) + (0 if side == 1 else 0.5)) % 1.0
        hip = (side * 12 - _lean(pose, t) * 145, 215)
        hip = _blend(hip, (side * 26, 215), settle)
        ankle, swing = _foot(pose, u, lift, settle, side * (38 if mom else 43))
        dx = ankle[0] - hip[0]
        dy = ankle[1] - hip[1]
        l = hypot(dx, dy)
        # Soft IK changes gradually near full extension and never flips the knee.
        z = 79**2 - (l * 0.5) ** 2
        h = sqrt(45 + 0.5 * (z + hypot(z, 310)))
        knee = (hip[0] + dx * 0.5 + h * dy / l, hip[1] + dy * 0.5 - h * dx / l)
        knee = _blend(knee, (side * 37 + 7, 287), settle)
    else:
        ankle = (side * (38 if mom else 43), 363)
        knee = (side * 37 + 7, 287)
    col = ("f6c899" if mom else navy) if side < 0 else ("d49a7b" if mom else "282b49")
    shade = "c0806d" if mom else "21253d"
    for i, (a, b) in enumerate([(hip, knee), (knee, ankle)]):
        l = local(d, a, b)
        w = 24 if not i else 20
        v = 20 if not i else 14
        h = l - 10 if i else l
        d.shape(
            col,
            (-w, 0),
            (-w, -25, w, -25, w, 0),
            (w + 2, h * 0.4, v, h),
            (v, h + 24, -v, h + 24, -v, h),
            (-w - 4, h * 0.43, -w, 0),
        )
        d.shape(
            shade,
            (-w + 2, 0),
            (-w + 3, h * 0.6, -v + 2, h),
            (-v + 10, h),
            (-w + 11, h * 0.4, -w + 8, -2),
            o=None,
        )
        if i:
            d.rect(-15, h - 5, 30, 10, 3, shade, ink, 2)
            d.line((12, h - 20), (1, h - 15), col=shade)
        else:
            d.line((17, h - 19), (6, h - 11), col=shade)
        d.pop()
    d.dot(*knee, 17, col)
    d.line((knee[0] + 15, knee[1] - 4), (knee[0] + 6, knee[1]), col=shade)
    shoe(d, mom, *ankle, swing)


def torso(d, mom, pose, t):
    b = d.shape
    if mom:
        b(
            "b63947",
            (-50, 88),
            (-73, 90, -65, 167, -75, 244),
            (-88, 279),
            (-53, 292),
            (-30, 118),
        )
        d.line((-60, 160), (-69, 265), col=gold, w=3)
        b(
            teal,
            (-63, 124),
            (-65, 96, -28, 84),
            (19, 81),
            (51, 87, 59, 112),
            (64, 147, 43, 182),
            (53, 230, 75, 306),
            (13, 324, -76, 309),
            (-68, 254, -46, 188),
            (-59, 143, -63, 124),
        )
        b(
            teald,
            (-49, 169),
            (-36, 199, -26, 214, -44, 310),
            (-73, 307),
            (-57, 233, -44, 190),
            o=None,
        )
        for j in range(5):
            x = j * 21 - 42
            d.line((x, 206 + abs(j - 2) * 5), (x * 1.35, 304), col="106463", w=2.3)
        for j in range(4):
            for i in range(5):
                x = i * 21 - 42 + (j % 2) * 6
                y = 218 + j * 24
                b("78b396", (x, y - 5), (x + 4, y), (x, y + 4), (x - 4, y), o=None)
                d.dot(x, y, 1.3, teal)
        b(gold, (-74, 300), (-2, 313, 73, 297), (75, 307), (0, 325, -76, 309), w=2.3)
        d.line((-71, 295), (-2, 308, 70, 292), col="e8cc87")
        b(
            "cb8058",
            (-23, 57),
            (-20, 85),
            (-34, 89),
            (-13, 133, 12, 135),
            (32, 130, 39, 87),
            (21, 83),
            (21, 56),
        )
        b("a85a4c", (-19, 71), (-18, 85), (5, 96, 20, 93), (19, 69), o=None)
        d.line((-30, 90), (-4, 133, 32, 99), col=gold, w=2.7)
        d.dot(9, 114, 4, gold, ink, 1.3)
        b(
            red,
            (-58, 90),
            (-42, 79, -25, 85),
            (-16, 135, 51, 174),
            (55, 213),
            (-26, 177, -58, 90),
        )
        d.line((-49, 88), (-19, 156, 52, 199), col=gold, w=3)
        d.line((-35, 89), (-14, 142, 50, 184), col="ffbc8a", w=2)
        for x, y in [(-33, 107), (-18, 131), (1, 152), (23, 171), (41, 184)]:
            d.dot(x, y, 2.4, cream)
    else:
        b(
            "eaa135",
            (-61, 115),
            (-65, 92, -22, 83),
            (28, 82),
            (65, 87, 65, 111),
            (53, 162),
            (64, 219),
            (24, 239, -64, 223),
            (-57, 170),
        )
        b(
            "ffbf41",
            (-59, 106),
            (-46, 85, 10, 85),
            (51, 87, 61, 112),
            (48, 161),
            (58, 211),
            (2, 221, -39, 212),
            (-33, 181, -59, 106),
            o=None,
        )
        b(
            "c87931",
            (-57, 132),
            (-39, 164, -23, 170),
            (-44, 170),
            (-39, 192, -53, 218),
            (-62, 222),
            (-54, 166),
            o=None,
        )
        d.line((-58, 215), (-2, 227, 57, 211), col="a86236", w=1.8)
        d.line((55, 189), (33, 197), col="bd7433")
        d.line((53, 175), (42, 181), col="bd7433")
        b(navy, (-30, 85), (-15, 120, 16, 116), (32, 112, 38, 84), w=2.5)
        b(
            "e9a16d",
            (-22, 55),
            (-17, 77),
            (-24, 85),
            (-1, 119, 21, 105),
            (30, 99, 31, 84),
            (20, 80),
            (18, 60),
        )
        b("ba6b4a", (-17, 75), (-20, 84), (3, 94, 26, 92), (26, 86), (17, 78), o=None)
        d.dot(31, 140, 15, navy, ink, 2)
        d.dot(31, 140, 11, "484567")
        b(
            cream,
            (32, 128),
            (23, 142),
            (31, 141),
            (28, 153),
            (41, 137),
            (33, 139),
            (36, 128),
            o=None,
        )


def phone_overlay(c, mom, hand):
    d = Art(c)
    d.mv(*hand, 5)
    skin = "cb8058" if mom else "e9a16d"
    d.rect(-17, -40, 35, 72, 6, "211830", ink, 3)
    d.rect(-14, -39, 31, 69, 5, "6ba7bd", ink, 2)
    d.rect(-10, -35, 14, 20, 4, "42667f", ink, 1)
    for j in range(2):
        d.dot(-4, -30 + 9 * j, 3.5, ink)
    d.dot(9, -29, 2, cream)
    d.dot(3, 1, 5, "bddcd9")
    for j in range(3):
        d.rect(-22, 3 + 7 * j, 19 - j * 2, 9, 4, skin, ink, 1.8)
    d.pop()


def draw_hand(d, mom, xy, prop, side):
    skin = "cb8058" if mom else "e9a16d"
    sh = "994c49" if mom else "be6650"
    b = d.shape
    x, y = xy
    d.mv(x, y)
    if prop == "box":
        d.rect(-24, -57, 111, 75, 3, "cc8754", ink, 3)
        b("eab477", (-24, -57), (-11, -68), (101, -68), (87, -57))
        b("a25e42", (87, -57), (101, -68), (101, 5), (87, 18))
        d.rect(17, -55, 23, 71, 0, "f5d29b", None)
        d.rect(49, -44, 29, 25, 0, cream, None)
        for i in range(8):
            d.line((54 + 2.5 * i, -39), (54 + 2.5 * i, -31), w=1 if i % 3 else 2)
        d.line((55, -26), (68, -26))
    if prop == "money":
        for j in [-18, -3]:
            d.mv(1, 0, j)
            d.rect(0, -28, 69, 35, 1, "99bd98", ink, 2.5)
            d.rect(4, -24, 61, 27, 1, "b9d9a0", "578475", 1.7)
            d.dot(43, -11, 9, "74a37a")
            d.line((9, -19), (21, -19), col="578475")
            d.pop()
    if prop == "phone":
        d.dot(-7, 9, 16, skin, ink, 2.5)
        d.pop()
        phone_overlay(d.c, mom, xy)
        return
    if prop == "point":
        b(
            skin,
            (-12, 9),
            (-12, -8),
            (-4, -13),
            (33, -15),
            (42, -14, 38, -7),
            (17, -4),
            (22, 2, 16, 6),
            (15, 18, 2, 15),
            (-10, 13),
        )
        for i in range(2):
            d.line((8, -4 + i * 7), (16, -4 + i * 7), w=1.7)
    elif prop == "palm":
        b(
            skin,
            (-14, 8),
            (-14, -6),
            (-10, -21, -5, -21),
            (-1, -17, -2, -8),
            (5, -7),
            (21, -19, 24, -16),
            (29, -12, 17, -4),
            (32, -9, 31, -3),
            (32, 0, 24, 4),
            (27, 9, 17, 12),
            (11, 20, -6, 14),
        )
        d.line((14, 1), (26, -5), w=1.7)
        d.line((12, 7), (24, 3), w=1.7)
        d.line((-5, -6), (0, -5, 2, 3), col=sh, w=1.6)
    elif prop == "none":
        b(
            skin,
            (-13, -8),
            (8, -11),
            (16, -4, 15, 10),
            (13, 15, 9, 10),
            (8, 19, 4, 20),
            (-4, 22, -11, 15),
            (-15, 7, -13, -8),
        )
        d.line((2, 18), (1, 11), w=1.5)
        d.line((-5, 17), (-6, 10), w=1.5)
        d.line((9, 10), (6, 2), w=1.5)
    else:
        b(
            skin,
            (-13, -8),
            (-2, -18, 5, -14),
            (17, -11, 17, -6),
            (21, -3, 17, 2),
            (18, 7, 14, 10),
            (12, 18, 1, 15),
            (-11, 14, -14, 7),
        )
        b(skin, (-7, -4), (-5, -13, 9, -12), (21, -11, 17, -4), (5, -4), (0, 3), o=None)
        d.line((-10, -6), (-7, -15, 7, -13), (19, -12, 16, -6), (7, -4), (5, 1), w=2)
        for i in range(2):
            d.line((8 - i * 2, 3 + i * 6), (16 - i * 3, 2 + i * 6), w=1.7)
    d.pop()


def arm(d, mom, side, pose, t, hand, prop, settle=0.0):
    shoulder = (side * 50 - _lean(pose, t) * 37 * (1 - settle), 107)
    near = side < 0
    x, y = shoulder
    if hand is None and pose in STRIDE:
        # Opposite arm leads the planted leg. Explicit joint angles keep the
        # elbows on a continuous arc even as a hand crosses behind the body.
        run = pose == "run"
        a = t + (0 if near else pi)
        sw = cos(a + 0.13)
        upper = (-0.42 if run else -0.13) + (0.95 if run else 0.54) * sw
        lower = upper + (1.61 if run else 0.38) + (0.21 if run else 0.14) * sin(a)
        elbow = (x + 74 * sin(upper), y + 74 * cos(upper))
        hand = (elbow[0] + 74 * sin(lower), elbow[1] + 74 * cos(lower))
        if run:
            prop = "fist"
        if settle:
            # Keep the elbow moving around the shoulder rather than letting the
            # wrist fall through the upper arm on the way to the neutral pose.
            phi = atan2(26, 141)
            bend = acos(hypot(26, 141) / 152)
            u = upper * (1 - settle) + settle * side * (phi + bend)
            v = lower * (1 - settle) + settle * side * (phi - bend)
            length = 74 + 2 * settle
            elbow = (x + length * sin(u), y + length * cos(u))
            hand = (elbow[0] + length * sin(v), elbow[1] + length * cos(v))
            if settle > 0.74:
                prop = "none"
    else:
        if hand is None:
            if pose == "crouch":
                hand = (x + side * 33, 217)
            else:
                hand = (x + side * 26, 248)
        dx, dy = hand[0] - x, hand[1] - y
        l = max(1, hypot(dx, dy))
        a = atan2(dy, dx)
        sign = 1 if near or dx > 35 else -1
        if dy < 0 and dx < 0:
            sign = -1
        h = sqrt(max(120, 76**2 - (l * 0.5) ** 2))
        ex = x + dx * 0.5 - h * sin(a) * sign
        ey = y + dy * 0.5 + h * cos(a) * sign
        elbow = (ex, ey)
    skin = "cb8058" if mom else "e9a16d"
    sh = "a6584a" if mom else "bd704b"
    if not near:
        skin = "b86951" if mom else "d5875c"
    fabric = jade if mom else "ffc449"
    shade = teald if mom else "d98929"
    if not near:
        fabric = teal if mom else "eaa135"
    b = d.shape
    u = local(d, shoulder, elbow)
    b(skin, (-17, 0), (18, 0), (16, u), (15, u + 20, -15, u + 20, -16, u))
    b(sh, (-15, 0), (-14, u), (-6, u + 8), (-9, 0), o=None)
    h = u - 2 if mom else min(57, u * 0.7)
    b(fabric, (-23, 1), (-22, -28, 18, -28, 21, -2), (24, h), (0, h + 7, -24, h))
    b(
        shade,
        (-21, 0),
        (-15, -15, -11, -13),
        (-15, h - 5, -1, h),
        (0, h + 2, -22, h - 2),
        o=None,
    )
    d.line((-21, h - 6), (2, h, 20, h - 6), col=gold if mom else "ad6730", w=2.3)
    if mom:
        for k in range(3):
            d.dot(-11 + k * 11, h - 16, 2.6, "add1aa")
    else:
        d.line((17, h - 14), (9, h - 23), col="c78639", w=1.8)
    d.pop()
    v = local(d, elbow, hand)
    b(skin, (-16, 0), (-16, -19, 15, -19, 16, 0), (12, v), (0, v + 9, -12, v))
    b(sh, (-14, 1), (-10, v - 1), (-6, v), (-8, 0), o=None)
    if mom:
        for j in range(3):
            d.rect(-15, v - 26 + j * 5, 30, 6, 3, gold if j != 1 else red, ink, 1.4)
    elif near:
        d.rect(-15, v - 23, 30, 13, 3, navy, ink, 2)
        d.rect(-9, v - 25, 17, 17, 5, ink, "70677b", 1.6)
        d.line((-4, v - 17), (-1, v - 13), (5, v - 21), col="91dfcd", w=1.7)
    d.pop()
    draw_hand(d, mom, hand, prop, side)


def body(
    c,
    mom=False,
    pose="stand",
    phase=0,
    hand=None,
    farhand=None,
    prop="none",
    travel=None,
    settle=0.0,
):
    """Blend a gait into the standing pose. Subtract bob(pose,travel)*(1-settle)
    from the head y in local rig units. Settle near a whole stride for minimal drift.
    """
    settle = min(1.0, max(0.0, settle)) if pose in STRIDE else 0.0
    if settle == 1.0:
        pose = "stand"
    d = Art(c)
    if travel is not None and pose in STRIDE:
        phase = (travel / STRIDE[pose]) % 1.0
    t = phase * 2 * pi
    lift = bob(pose, travel) * (1 - settle) if travel is not None else 0.0
    leg(d, mom, 1, pose, t, lift, settle)
    leg(d, mom, -1, pose, t, lift, settle)
    arm(d, mom, 1, pose, t, farhand, "fist" if pose == "run" else "none", settle)
    c.save()
    lean = _lean(pose, t) * (1 - settle)
    if lean:
        c.translate(lean * 70, 0)
        c.skew(-lean, 0)
    torso(d, mom, pose, t)
    c.restore()
    arm(d, mom, -1, pose, t, hand, prop or "none", settle)


if __name__ == "__main__":
    import heads

    s = skia.Surface(1680, 760)
    c = s.getCanvas()
    c.clear(color("f6d9bd"))
    for j, pose in enumerate(("run", "walk")):
        d = Art(c)
        y = 370 + j * 380
        d.line((0, y), (1680, y))
        for i in range(9):
            travel = STRIDE[pose] * i / 8
            c.save()
            c.translate(101 + i * 184, y)
            c.scale(0.69, 0.69)
            c.translate(0, -385 - bob(pose, travel))
            body(c, j, pose, travel=travel)
            heads.head(c, j, "normal", 0.2, False, 1)
            c.restore()
    s.makeImageSnapshot().save("stride-review.png", skia.kPNG)
