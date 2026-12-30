"""Original expressive cel animation heads. Facing right. Caller transforms canvas."""

import skia
from functools import lru_cache

INK = "302339"


@lru_cache(512)
def paint(col, w=0):
    a = skia.Paint(Color=int("ff" + col, 16), AntiAlias=True)
    if w:
        a.setStyle(skia.Paint.kStroke_Style)
        a.setStrokeWidth(w)
        a.setStrokeCap(skia.Paint.kRound_Cap)
        a.setStrokeJoin(skia.Paint.kRound_Join)
    return a


@lru_cache(2048)
def shape(pts):
    p = skia.Path()
    p.moveTo(*pts[0])
    for t in pts[1:]:
        if len(t) == 2:
            p.lineTo(*t)
        elif len(t) == 4:
            p.quadTo(*t)
        else:
            p.cubicTo(*t)
    return p


def head(c, mom=False, mood="normal", mouth=0, blink=False, gaze=1, shape_hint=None):
    def art(fill, stroke, w, *pts):
        p = shape(pts)
        if fill:
            c.drawPath(p, paint(fill))
        if stroke:
            c.drawPath(p, paint(stroke, w))
        return p

    def line(col, w, *pts):
        return art(None, col, w, *pts)

    def fill(col, *pts):
        return art(col, None, 0, *pts)

    def oval(x, y, rx, ry, col, outline=None, w=2):
        r = skia.Rect.MakeXYWH(x - rx, y - ry, rx * 2, ry * 2)
        if col:
            c.drawOval(r, paint(col))
        if outline:
            c.drawOval(r, paint(outline, w))

    skin = "cb8058" if mom else "e9a16d"
    lit = "dc9267" if mom else "f3ae7a"
    shade = "a95b48" if mom else "c77854"
    dark = "8e493c" if mom else "a65742"
    hair = "30273e" if mom else "25253b"
    hl = "534159" if mom else "44415c"
    gold = "f8be54"
    shock = mood in ("panic", "shocked", "surprise", "scared")
    panic = mood in ("panic", "scared")
    anger = mood in ("angry", "annoyed", "mad")
    narrow = mood in ("annoyed", "suspicious", "smug")
    pleased = mood in ("smug", "smile", "happy", "laugh")
    plea = mood in ("pleading", "sad", "worried")
    happy = mood in ("smile", "happy", "laugh")
    # Hair behind ear and jawline
    if mom:
        art(
            hair,
            INK,
            4,
            (-80, -30),
            (-124, -38, -107, -103, -64, -95),
            (-33, -92, -29, -62, -41, -38),
            (-80, -30),
        )
        line(hl, 4, (-97, -68), (-90, -91, -66, -88))
        line(hl, 2, (-99, -56), (-90, -81, -57, -79))
        line("c75548", 5, (-85, -41), (-76, -67, -51, -72))
        art(
            hair,
            INK,
            4,
            (-51, 47),
            (-94, 23, -88, -74, -27, -81),
            (35, -89, 68, -60, 61, -14),
            (30, 12),
            (-51, 47),
        )
    else:
        art(
            hair,
            INK,
            4,
            (-39, 52),
            (-67, 36, -80, 5, -74, -36),
            (-69, -78, -31, -89, 7, -79),
            (47, -85, 72, -55, 59, -10),
            (-39, 52),
        )
    # The far cheek follows the orbit down into the jaw in a single sweep.
    contour = (
        (-57, 22),
        (-67, -30, -43, -66, 4, -68),
        (37, -70, 58, -47, 61, -20),
        (65, 23, 61, 67, 17, 77),
        (-5, 80, -42, 65, -51, 35),
        (-57, 22),
    )
    p = fill(skin, *contour)
    c.save()
    c.clipPath(p, True)
    fill(
        lit,
        (-35, -33),
        (-29, -47, 26, -61, 65, -33),
        (81, 5, 78, 32, 59, 43),
        (30, 68, 2, 70, -24, 45),
        (-43, 28, -42, -8, -35, -33),
    )
    fill(
        shade,
        (-71, -38),
        (-21, -69, 45, -53, 66, -35),
        (63, -25),
        (51, -25, 46, -31, 41, -35),
        (29, -25, -14, -28, -32, -10),
        (-35, 15, -50, 46, 4, 76),
        (-56, 65),
        (-73, -24),
    )
    oval(-13, 24, 15, 6, "d77e5c" if not mom else "c97959")
    line("ffc18d" if not mom else "eba070", 2, (-23, 20), (-13, 19))
    c.restore()
    line(INK, 4, *contour)
    # Ear
    art(
        skin,
        INK,
        3.7,
        (-47, 10),
        (-64, -11, -84, 6, -68, 26),
        (-63, 32, -54, 35, -49, 33),
    )
    fill(shade, (-62, 24), (-76, 11, -62, 3, -54, 14), (-61, 13, -62, 18, -62, 24))
    line(dark, 2, (-66, 14), (-63, 8, -57, 11, -55, 15), (-62, 15, -58, 21, -57, 21))
    if mom:
        oval(-58, 32, 5, 5, gold, INK, 2.2)
        line(INK, 3, (-58, 37), (-58, 42))
        art(
            gold,
            INK,
            2,
            (-58, 39),
            (-56, 39, -49, 45, -49, 51),
            (-54, 54, -63, 54, -67, 51),
            (-65, 44, -58, 39),
        )
        line("ffeca8", 2, (-61, 48), (-58, 44))
        oval(-58, 55, 3, 3, "fff1bd", INK, 1.6)
        # Bangs parted off-center
        art(
            hair,
            INK,
            3.6,
            (-53, 6),
            (-60, -18, -74, -20, -63, -43),
            (-43, -90, 31, -92, 56, -49),
            (61, -41, 62, -34, 60, -31),
            (50, -27, 33, -32, 25, -45),
            (13, -26, -19, -28, -35, -16),
            (-40, -11, -40, 0, -41, 5),
            (-53, 6),
        )
        line(hl, 4, (-51, -35), (-42, -58, -9, -64, 10, -60))
        line(hl, 2.4, (-39, -34), (-20, -49, 3, -41, 17, -55))
        line(hl, 3, (25, -61), (44, -57, 47, -42, 54, -42))
        line("99909a", 1.4, (-48, -29), (-41, -38, -35, -41, -31, -42))
        oval(22, -23, 4.9, 5.5, "aa2036")
        oval(21, -25, 1.5, 1.5, "ef6360")
    else:
        art(
            hair,
            INK,
            4,
            (-54, 6),
            (-61, -8, -66, -23, -60, -37),
            (-69, -35, -79, -31, -82, -27),
            (-82, -39, -72, -55, -61, -60),
            (-67, -62, -72, -61, -76, -61),
            (-69, -75, -53, -82, -34, -80),
            (-38, -87, -36, -92, -33, -97),
            (-13, -88, 0, -94, 23, -98),
            (44, -102, 49, -94, 48, -89),
            (43, -89, 39, -85, 38, -84),
            (73, -94, 85, -59, 60, -39),
            (53, -34, 42, -34, 36, -35),
            (42, -39, 42, -44, 41, -48),
            (32, -37, 9, -30, -12, -33),
            (-7, -35, -4, -39, -2, -42),
            (-27, -33, -42, -31, -42, 4),
            (-54, 6),
        )
        line(hl, 5, (-53, -59), (-28, -85, 5, -68, 28, -86))
        line(hl, 3, (-20, -52), (16, -58, 32, -79, 57, -74))
        line(hl, 2.5, (-55, -45), (-48, -39, -48, -33, -49, -25))
        line(hl, 3, (57, -49), (63, -53, 64, -57, 64, -59))
        for x, y in [
            (-40, 40),
            (-34, 44),
            (-28, 50),
            (-19, 56),
            (0, 68),
            (7, 70),
            (14, 70),
            (22, 69),
            (29, 66),
        ]:
            line("b86d52", 1.8, (x, y), (x + 2, y + 3))
    # Eyes. Local coordinates mirror the far eye so the inner corner is +x
    for far in [False, True]:
        x, y = (42, -1) if far else (-4, 1)
        c.save()
        c.translate(x, y)
        c.scale(-0.76 if far else 1, 1)
        ht = 17 if shock else 12
        if narrow:
            ht = 7 if far or mood != "suspicious" else 12
        if happy:
            ht = 10
        if anger:
            ht = 10 if mood == "angry" else 7
        dy = 5 if anger else -3 if plea else 0
        if blink:
            line(INK, 4, (-21, -1), (-10, 7, 9, 6, 20, 0))
            if mom:
                line(INK, 2, (-14, 3), (-21, 7))
        else:
            eyepath = (
                (-21, 1),
                (-17, -ht * 1.1, 9, -ht * 1.6, 20, dy),
                (16, ht * 1.3, -6, ht * 1.45, -21, 1),
            )
            ep = fill("fff3db", *eyepath)
            c.save()
            c.clipPath(ep, True)
            gx = max(-1, min(1, gaze)) * (-9 if far else 9)
            gy = 0 if shock else -1
            rad = 6.4 if panic else 8 if shock else 9
            oval(gx, gy, rad, rad + 1, "523237", INK, 1.9)
            oval(gx, gy - 2, rad * 0.76, rad * 0.85, INK)
            oval(gx + (-3 if far else 3), gy - 4, 2.5, 2.5, "fff8eb")
            oval(gx + (2 if far else -2), gy + 4, 1.3, 1.3, "ffe5aa")
            c.restore()
            line(INK, 2.6, *eyepath)
            line(INK, 4 if mom else 3.5, *eyepath[:2])
            if mom:
                fill(INK, (-15, -6), (-27, -6), (-20, 3), (-15, -6))
                line(INK, 2, (-15, -5), (-20, -11))
            if shock or anger or mom:
                line(dark, 1.7, (-13, ht + 3), (-8, ht + 6, 1, ht + 5, 3, ht + 4))
        # eyebrow contour
        l, r = -17, -17
        if shock:
            l, r = -22, -26
        elif anger:
            l, r = -22, -8
        elif plea:
            l, r = -13, -24
        elif mood in ("smug", "suspicious"):
            l, r = (-14, -11) if far else (-22, -20)
        elif happy:
            l, r = -19, -17
        l -= 1 if not far else 0
        fill(
            INK,
            (-24, l + 3),
            (-20, l - 6, -6, (r + l) / 2 - 8, 15, r - 3),
            (22, r - 2, 21, r + 4, 15, r + 3),
            (-6, (r + l) / 2 - 2, -12, l - 3, -24, l + 3),
        )
        c.restore()
    # Bridge at the inner canthus, one inked tip and a soft cast shadow.
    fill(
        shade,
        (17, 6),
        (20, 12, 18, 18, 15, 21),
        (17, 27, 28, 29, 34, 22),
        (27, 19, 24, 13, 22, 6),
    )
    fill(
        lit,
        (18, 17),
        (21, 13, 20, 10, 21, 6),
        (23, 14, 34, 16, 33, 20),
        (32, 24, 22, 23, 17, 21),
    )
    line(
        "6c3939" if mom else "844438",
        2.6,
        (22, 6),
        (23, 12, 28, 14, 32, 17),
        (36, 21, 32, 23, 26, 23),
    )
    line(dark, 2.1, (16, 21), (18, 20, 20, 21, 21, 22))
    line("ffbc82" if mom else "ffd298", 2.3, (25, 17), (28, 19))
    if mom:
        oval(17, 18, 2.8, 2.8, gold, "9f563c", 1.2)
    # Articulation
    c.save()
    c.translate(20, 45 if not panic else 43)
    a = max(0, min(1, mouth))
    if shape_hint == "round":
        w, h = 6 + a * 5, 7 + a * 8
        oval(2, 0, w, h, "552235", INK, 2.9)
        oval(2, h * 0.53, w * 0.57, h * 0.23, "d65861")
    elif shape_hint == "teeth":
        w = 14 + 6 * a
        k = -4 if pleased else 2 if anger else 0
        art(
            "fff4de",
            INK,
            2.7,
            (-w, k),
            (-w + 1, -8, w - 3, -9, w, k - 2),
            (w - 2, 7, -w + 3, 8, -w, k),
        )
        line("a47b70", 1.3, (-w + 3, k), (-5, 1, 7, 1, w - 3, k - 2))
    elif shape_hint == "closed" or (a < 0.075 and shape_hint != "wide"):
        if shock and shape_hint != "closed":
            oval(0, 0, 6, 8, "642b36", INK, 3)
        elif pleased:
            line(INK, 3.8, (-18, -3), (-7, 6, 7, 4, 18, -8))
            line(dark, 1.9, (15, -9), (20, -8, 20, -5))
        elif plea or anger:
            line(INK, 3.4, (-15, 3), (-10, -5, 4, -6, 15, 0))
        else:
            line(INK, 3.6, (-13, -1), (-8, 2, 4, 2, 14, -2))
        if mom:
            line("ad4b43", 2.7, (-5, 5), (2, 6, 6, 4))
    else:
        h = 3 + a * (17 if panic else 13)
        w = 11 if a < 0.28 else 22 if happy or panic else 18
        if shape_hint == "wide":
            w = 21 + a * 4
            h = 8 + a * (9 if panic else 6)
        side = -7 if pleased else 3 if anger else -2
        pts = (
            (-w, side),
            (-w * 0.75, -h, w * 0.6, -h, w, side - 2),
            (w * 0.9, h * 1.42, -w * 0.85, h * 1.52, -w, side),
        )
        if pleased:
            pts = (
                (-w, side),
                (-w * 0.45, side + 1, w * 0.56, side - 1, w, side - 2),
                (w * 0.8, h * 1.48, -w * 0.7, h * 1.45, -w, side),
            )
        mp = fill("602339", *pts)
        c.save()
        c.clipPath(mp, True)
        oval(-3, h + 1, 14, h * 0.57, "ec7872")
        fill(
            "fff0d9",
            (-w, -23),
            (w, -23),
            (w, side),
            (8, side + 4, -9, side + 4, -w, side),
        )
        c.restore()
        line(INK, 2.7, *pts)
    c.restore()
    if panic:
        art(
            "91deeb",
            INK,
            1.8,
            (-34, -13),
            (-28, 1, -25, 10, -33, 10),
            (-41, 10, -39, 1, -34, -13),
        )
        line("fff8ec", 1.7, (-35, 3), (-35, 6))


if __name__ == "__main__":
    s = skia.Surface(1200, 800)
    c = s.getCanvas()
    c.clear(0xFFFFE6C3)
    for j in range(4):
        for i in range(6):
            c.save()
            c.translate(110 + 200 * i, 106 + 200 * j)
            head(
                c,
                j % 2,
                [
                    "normal",
                    "angry",
                    "smile",
                    "smug",
                    "panic",
                    "pleading",
                    "annoyed",
                    "suspicious",
                    "shocked",
                    "normal",
                    "smile",
                    "panic",
                ][i + (j // 2) * 6],
                [0, 0.8, 0.9, 0, 0.75, 0, 0.15, 0.2, 0, 0.6, 0, 0.9][i + (j // 2) * 6],
                (j >= 2 and i == 4),
                1 if i % 2 == 0 else -0.5,
            )
            c.restore()
    s.makeImageSnapshot().save("face-sheet.png", skia.kPNG)
