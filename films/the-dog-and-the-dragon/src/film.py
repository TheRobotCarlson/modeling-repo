"""Shot choreography. Position tracks run at 30 fps. Each held pose is a separate drawing."""

import math, json
from math import sin, cos, pi, sqrt, exp
import numpy as np
import cv2 as cv
from cels import (
    clamp,
    ease,
    smooth,
    sheet,
    shadow,
    cel,
    body,
    pin,
    stage,
    light,
    tone,
    cycle,
    pose,
    camera,
    pebbles,
    wet,
    card,
    AA,
    rain,
    write_in_dirt,
    rope,
    wheel,
    surface,
    splash,
)

plan = json.load(open("build/plan.json"))
S = plan["shots"]
FPS = plan["fps"]
F = plan["F"]
start = {s["k"]: s["a"] / FPS for s in S}
sun = (0.94, 0.99, 1.02)
amber = (0.78, 0.90, 1.03)
night = (0.74, 0.50, 0.39)
# Pin each wingbeat at the dragon's snout so the body doesn't bob with its wings.
snout = (0.595, 0.56, 0.5, 0.375, 0.244, 0.211, 0.145, 0.143, 0.139, 0.178, 0.509, 0.565)


def dragon(b, t, x, y, w=640, flip=False):
    f = cycle(t, 8.45, range(12))
    a = sheet("soar")[f][0]
    sc = w / (a.shape[1] + (35 if f == 0 else 20 if f == 1 else 0))
    cel(
        b,
        "soar",
        f,
        x,
        y + 14 * sin(2 * pi * t * 0.704),
        sc,
        (0.02 if flip else 0.98, snout[f]),
        flipped=flip,
    )


def gallop(b, t, x, y, sc, kind="gallop", rate=19.8, flip=False, col=None):
    # The body's center of mass rises during suspension, then dips with the planted forepaw.
    f = cycle(t, rate, range(12))
    u = (t * rate) % 12
    lift = max(0, cos((u - 1.8) * pi / 5)) ** 1.3
    if kind == "harnessrun":
        lift = max(0, cos((u - 0.02) * pi / 5.4)) ** 1.3
    shadow(b, x, y, 192 * sc, 21 * sc, 0.43 - 0.18 * lift)
    cel(b, kind, f, x, y - sc * (44 * lift), sc, flipped=flip, tint=col)


def look(b, t, x, y, sc, style=0, flip=False):
    choices = [
        [0, 0, 0, 1, 2, 2, 2, 3, 3, 4, 4, 3, 2, 2, 1, 0, 0, 1, 2, 2, 2, 2, 1, 0],
        [2, 2, 2, 3, 3, 4, 4, 5, 5, 4, 3, 3, 3, 4, 5, 4, 4, 3, 3, 3, 3, 2, 2, 1],
        [0, 0, 0, 1, 0, 0, 0, 0, 1, 2, 2, 2, 2, 1, 0, 0],
    ]
    f = cycle(t, 6.9, choices[style])
    body(b, "watch", f, x + 2 * sc * sin(3 * t), y, sc, flip)


def turn(b, t, x, y, scale, k=None, col=None):
    f = (
        cycle(
            t,
            6.4,
            [
                0,
                1,
                2,
                3,
                3,
                4,
                3,
                2,
                1,
                1,
                2,
                2,
                2,
                3,
                4,
                4,
                5,
                6,
                7,
                8,
                9,
                9,
                10,
                11,
                10,
                9,
                8,
                7,
                6,
                5,
                4,
                3,
                2,
                1,
            ],
        )
        if k is None
        else k
    )
    body(b, "turn", f, x, y, scale, False, col)


def howl(b, t, x, y, sc):
    f = cycle(t, 8, [0, 1, 1, 2, 1, 2, 3, 3, 3, 3, 2, 1, 3, 3, 3, 3, 2, 1, 0, 4, 4, 4, 5, 5, 5, 0, 0, 1])
    body(b, "howl", f, x, y, sc)


def pack(b, t, y=586, sc=1.0, mid=809, mood="laugh", col=None):
    for i in [1, 0, 2]:
        x = mid + (i - 1) * 242 * sc
        a = t - i * 0.18
        mode = {
            "laugh": [1, 2, 3, 3, 2, 1, 2, 2, 3, 3, 2, 1, 1, 2, 3, 3, 3, 2, 1, 1, 2, 3],
            "read": [0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 2, 1, 0, 0, 0],
            "talk": [0, 1, 1, 1, 2, 1, 2, 2, 1, 1, 0, 1, 1, 2, 3, 2, 1, 1],
        }[mood]
        f = cycle(a, 6.9 + 1.18 * i, mode) if a >= 0 else 0
        size = sc * [0.98, 1.12, 0.96][i]
        body(b, "judges", 4 * i + f, x, y + [0, -24, 24][i] * sc, size, False, col)


def slink(t, p, loc, scale=1.05):
    b = stage(loc, 1.38, 0.99 - 0.97 * p, 0.79)
    x = 1010 - 760 * smooth(p)
    body(b, "walk", cycle(t, 11.4, range(12)), x, 602, scale, True)
    return b


def pasture(n, t, p, d):
    u = smooth(p)
    if n == "title":
        b = stage("hills1", 1.04 + 0.075 * p, 0.56, 0.34)
        dragon(b, t, 370 + 1240 * p, 585 + 26 * sin(p * pi), 299)
        turn(b, t, 307, 657, 0.56)
        b = tone(b, 0.80, 0.69, 0.62)
        card(b, "title", ease(t / 0.88) * ease((d - t) / 0.55), -27 + int(17 * (1 - ease(t / 1.4))))
        return b
    if n == "sky":
        b = stage("land1", 1.36, 0.06 + 0.91 * p, 0.43)
        dragon(b, t, 510 + 751 * u, 387 - 108 * p, 481 + 621 * u)
        return b
    if n == "hill":
        b = stage("hills1", 1.04, 0.3, 0.4)
        turn(
            b,
            t,
            355,
            668,
            0.79,
            pose(
                p, [0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 8, 7, 6, 5, 4, 4, 3, 3, 2, 1, 1, 2, 4, 5, 6, 8, 9, 10, 11]
            ),
        )
        dragon(b, t, 197 + 1660 * p, 165 + 29 * sin(p * pi), 559)
        return camera(b, 1 + 0.09 * u, 0.39, 0.61)
    if n == "awe":
        if p < 0.6:
            b = stage("stage1", 1.3, 0.28, 0.67)
            look(b, t, 579, 674, 1.12, 1)
            return camera(b, 1.025 + 0.22 * u, 0.4, 0.4)
        b = stage("hills1", 1.21, 0.95 - 0.64 * (p - 0.6), 0.33)
        turn(b, t, 408, 713, 1.09)
        dragon(b, t, 1200 - 950 * (p - 0.6) / 0.4, 170, 510, True)
        return b
    if n == "boast":
        b = stage("land1", 1.47, 0.98 - 0.97 * p, 0.77 - 0.51 * p)
        dragon(b, t, 1081 - 1370 * p, 306 - 112 * sin(pi * p) + 150 * p, 737 + 890 * u, True)
        return b
    if n == "small":
        b = stage("hills4", 1.08, 0.53, 0.57)
        look(b, t, 453, 600, 0.6)
        for i in range(2):
            x = (1925 + i * 488) - 704 * t
            if -256 < x < 1540:
                f = cycle(t + i * 0.09, 14.7, range(8))
                body(b, "herd", f, x, 653 - 30 * max(0, sin(11.55 * t + i)), 1.46, True)
        return camera(b, 1 + 0.17 * p, 0.38, 0.64)
    if n in ["jog", "home"]:
        v = p if n == "home" else min(1, p / 0.51) if p < 0.51 else (p - 0.51) / 0.49
        near = n == "jog" and p >= 0.51
        b = stage(
            "land2" if near or n == "home" else "hills4", 1.82 if near else 1.49, 0.02 + 0.96 * v, 0.8
        )
        x = 382 + 437 * v if near else (-154 + 1560 * v if n == "home" else 0 + 1146 * v)
        gallop(b, t, x, 629 if near else 583, 1.61 if near else 0.8, rate=17.1)
        return b
    if n == "resolve":
        b = stage("stage1", 1.45, 0.4, 0.63)
        f = pose(p, [0, 0, 1, 1, 0, 0, 2, 2, 3, 3, 4, 5, 4, 3, 3, 2, 2, 2, 1, 0, 0, 1, 2, 2, 3, 4, 4, 3, 3])
        body(b, "watch", f, 628, 678, 1.18)
        return camera(b, 1 + 0.28 * u, 0.5, 0.37)
    if n == "dream":
        b = stage("hills2", 1.03, 0.34, 0.6)
        dragon(b, t, 328 + 1040 * u, 208 - 128 * p, 590 - 274 * u)
        turn(b, t, 374, 670, 0.84, col=amber)
        return b
    if n == "dusk":
        q = ease((p - 0.08) / 0.31)
        r = ease((p - 0.61) / 0.37)
        b = stage("hills2")
        if q > 0:
            b = cv.addWeighted(b, 1 - q, stage("hills3"), q, 0)
        if r > 0:
            b = cv.addWeighted(b, 1 - r, stage("hills1"), r, 0)
        col = np.array(amber) * (1 - q) + np.array(night) * q
        turn(b, t * 0.82, 374, 667, 0.84, col=tuple(col * (1 - r) + r))
        return camera(b, 1 + 0.165 * u, 0.41, 0.74)
    if n in ("herd", "idle"):
        b = stage("hills4", 1.63, 0.01 + 0.98 * p, 0.76)
        if n == "idle":
            look(b, t, 972 - 614 * p, 529, 0.52, 2)
        for i in range(7):
            x = -100 + ((t * 457 - i * 199 + 800) % 1970) - 205
            sc = 0.57 + 0.09 * (i % 3)
            f = cycle(t + i * 0.07, 8.65, [8, 9, 10, 11, 10, 9])
            y = 528 + i % 3 * 34
            shadow(b, x, y, 162 * sc, 15)
            cel(b, "herd", f, x, y - 22 * max(0, sin(9.06 * (t + i * 0.07) + 1.5)), sc)
        f = cycle(t, 14.7, range(8))
        x = 154 + 820 * p if n == "herd" else -199 + 1810 * p
        shadow(b, x, 659, 205, 22)
        cel(b, "herd", f, x, 655 - 49 * max(0, cos(11.55 * t - 0.14)), 1.21)
        return b
    if n == "alone":
        return slink(t, p, "hills4", 0.86)
    if n == "plan":
        b = stage("stage3", 1.36, 0.2 + 0.65 * p, 0.6)
        if p < 0.51:
            gallop(b, t, 172 + 1020 * p, 583, 0.95, rate=16)
        else:
            f = cycle(t, 6, [0, 1, 2, 3, 4, 5, 4, 3, 2, 3, 4, 5, 5, 6, 7, 7, 6, 0])
            body(b, "obey", f, 692, 594, 0.99)
        return b
    if n == "three":
        if p < 0.41:
            b = stage("stage2", 1.3, 0.36, 0.91)
            f = cycle(t, 5.6, [0, 1, 1, 2, 3, 4, 3, 2, 1, 0])
            body(b, "jewels", f, 626, 603, 1.05)
        else:
            b = stage("stage3", 1.33, 0.7, 0.63)
            howl(b, t, 602, 609, 0.93)
        return camera(b, 1 + 0.14 * u)
    if n == "third":
        b = stage("land1", 1.57, 0.03 + 0.94 * p, 0.55)
        f = cycle(t, 11, [0, 1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2, 1])
        cel(b, "flymore", f, 84 + 1185 * p, 446 - 230 * u + 21 * sin(t * 4), 1.15 + 0.23 * p, (0.5, 0.52))
        return b
    raise KeyError(n)


def dig(b, t, p):
    order = [0, 1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 0, 0, 5, 5]
    f = cycle(t, 8.7, order)
    x = 304 + p * 560
    for i in range(4):
        m = 421 + 155 * i
        cv.ellipse(b, (m, 602), (57, 12), 0, 0, 360, (22, 43, 65), -1, AA)
        if x > m - 119:
            pebbles(b, m, 602, 4, 0.87, extent=31)
    body(b, "dig", f, x, 610, 0.94)
    # Clods leave the ground on the paw's backswing, with ballistic trajectories.
    for j in range(9):
        a = (t * 2.15 - j * 0.089) % 1
        xx = x + 121 - a * (172 + (j * 64) % 119)
        yy = 599 - 4 * a * (1 - a) * (25 + j * 8)
        cv.ellipse(
            b,
            (int(xx), int(yy)),
            (3 + j % 5, 3 + j % 3),
            j * 13,
            0,
            360,
            (29, 46 + 6 * j, 87 + 6 * j),
            -1,
            AA,
        )


def water(b, t, p):
    keys = [0, 0, 1, 2, 3, 3, 4, 5, 6, 7, 7, 7, 6, 5, 4, 3, 2, 1, 0]
    f = cycle(t, 6.82, keys)
    x = 352 + 325 * ease((p - 0.39) / 0.21)
    # Register the paws while the watering can rotates around its handle.
    im = sheet("can")[f][0]
    sc = 1.16
    w = im.shape[1] * sc
    h = im.shape[0] * sc
    tip = [0.638, 0.589, 0.539, 0.566, 0.635, 0.76, 0.888, 0.906][f]
    tx = x + w * 0.73
    ty = 585 - h * (1 - tip)
    for i in range(2):
        body(b, "bean", 0, 690 + i * 320, 618, 0.72)
    shadow(b, x + 76, 585, 293, 21)
    cel(b, "can", f, x, 585, sc, (0.25, 1))
    if f >= 4:
        for j in range(6):
            x0 = tx + 2 * j - 5
            y0 = ty
            arr = []
            for k in range(18):
                v = k / 17
                arr.append(
                    (x0 + (32 + (j - 2.5) * 15) * v + 3 * sin(t * 30 + k), y0 + (616 - y0) * v**1.47)
                )
            cv.polylines(b, [np.int32(arr)], False, (204, 173, 112), 1, AA)
        wet(b, t, tx, ty, 2)
        for k in range(7):
            a = (t * 3.6 + 0.72 * k) % 1
            xx = int(tx + 31 + 64 * (k % 2 - 0.5) * a)
            yy = int(611 - 87 * a * (1 - a))
            cv.circle(b, (xx, yy), 2, (234, 223, 183), -1, AA)


def shoot(b, t, p):
    for j in range(4):
        sc = [0.67, 0.94, 0.78, 0.62][j]
        u = clamp(1.32 * p - j * 0.068)
        f = pose(u, [0, 0, 1, 2, 3, 4, 5, 6, 7])
        x = [216, 528, 844, 1114][j]
        y = [531, 608, 552, 601][j]
        shadow(b, x, y, 120, 14)
        cel(b, "bean", f, x + 3 * sin(t * 3 + j), y, sc * (0.18 + 0.82 * ease(3 * u)))
        if u > 0.86:
            pebbles(b, x, y, 12, 0.74, (u - 0.86) * 8, 108)


def lesson(b, t, x, y, sc, raising=False):
    a = [0, 1, 2, 3, 2, 1, 2, 3, 0, 1, 0, 2, 3, 2, 1, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 3, 2, 1]
    if raising:
        a = [3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 5, 5, 4, 7, 7, 3, 2, 1, 2, 2]
    f = cycle(t, 6.45, a)
    body(b, "girl", f, x, y, sc)


def child(b, t, x, y, sc):
    f = cycle(t, 5.28, [0, 0, 1, 1, 2, 3, 4, 5, 4, 5, 6, 7, 6, 6, 7, 1, 2, 3, 3, 4, 3, 2, 1, 0])
    body(b, "baby", f, x, y, sc)


def paws(b, t, x, y, sc):
    f = cycle(t, 6.1, [0, 1, 2, 3, 4, 5, 3, 4, 5, 5, 5, 4, 5, 6, 6, 7, 7, 6, 0])
    body(b, "obey", f, x, y, sc)


def writing(t, p, mode):
    # Crop to bare earth. The paw follows the exact end of each rendered pen stroke.
    b = stage("dawn3", 1.42, 0.6, 0.28)
    if mode == "wash":
        b = tone(b, 0.92, 0.69, 0.61)
    pt = write_in_dirt(b, mode, p, 0, 0, 1.0, t)
    if mode == "wash":
        rain(b, t, 0.59 + 0.56 * p)
    elif pt is not None:
        exit = ease((p - 0.765) / 0.215)
        x, y = pt
        y += round(474 * exit)
        f = cycle(t, 6.45, [0, 0, 1, 0, 1, 1, 0, 0])
        sc = 1.26
        shadow(b, x + 9, y + 112, 154, 153, 0.33)
        cel(b, "paw", f, x, y - 14, sc, (0.5, 0))
    return camera(b, 1 + 0.07 * p)


def garden(n, t, p, d):
    u = smooth(p)
    if n == "seeds":
        b = stage("stage2", 1.13, 0.5, 0.78)
        if p < 0.51:
            body(b, "props", 4, 893, 596, 0.69)
            pebbles(b, 821, 607, 58, 0.98, extent=212)
            paws(b, t, 437, 597, 0.89)
        else:
            body(b, "props", 5, 892, 583, 0.93)
            pebbles(b, 824, 594, 53, 1.15, extent=206)
            f = cycle(t, 5.2, [0, 1, 2, 3, 2, 0, 0, 0, 1, 2, 3, 4, 3, 2, 1, 0])
            body(b, "dig", f, 432, 601, 0.98)
        return camera(b, 1 + 0.25 * u, 0.58, 0.67)
    if n == "plant":
        b = stage("stage2", 1.27, 0.55, 0.87)
        dig(b, t, u)
        return camera(b, 1.05 + 0.12 * p, 0.28 + 0.42 * p, 0.79)
    if n == "water":
        b = stage("stage2", 1.22, 0.56, 0.74)
        water(b, t, p)
        return camera(b, 1 + 0.087 * p, 0.49, 0.71)
    if n == "sprout":
        b = stage("stage2", 1.13 + 0.08 * u, 0.64, 0.74)
        shoot(b, t, p)
        if p > 0.49:
            gallop(b, t, -125 + (p - 0.49) * 3200, 660, 0.83, rate=15.8)
        return b
    if n == "roll":
        b = stage("stage2", 1.29, 0.74, 0.88)
        body(b, "props", 4, 1061, 513, 0.6)
        pebbles(b, 588, 570, 174, 1.17, extent=364)
        if p < 0.24:
            gallop(b, t, -36 + 1840 * p, 574, 0.89)
        else:
            a = clamp((p - 0.24) / 0.76)
            f = cycle(t - 0.24 * d, 6.8, [0, 1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2, 1, 0])
            body(b, "roll", f, 437 + 151 * (1 - cos(a * 3.4 * pi)), 578, 1.06)
            pebbles(b, 600, 590, 37, 0.95, ((t - 0.24 * d) % 1.32), 285)
        return camera(b, 1 + 0.125 * p, 0.58, 0.73)
    if n in ("show", "proud"):
        b = stage("stage3", 1.33, 0.46, 0.72)
        if n == "show":
            f = pose(p, [0, 1, 2, 3, 3, 2, 1, 2, 4, 4, 2, 1, 2, 3, 3, 4, 4, 1])
            body(b, "jewels", f, 541, 609, 1.17)
        else:
            f = pose(p, [1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 2, 1])
            body(b, "jewels", f, 606, 699, 1.51)
        return camera(b, 1 + 0.084 * u, 0.48, 0.49)
    if n in ("mock1", "answer1", "read", "answer2", "laugh2", "mock3", "answer3", "laugh3"):
        barn = n.endswith("3")
        wide = n in ("mock1", "read", "laugh2", "mock3", "laugh3")
        platekey = "rooms1" if barn else "stage3"
        b = stage(platekey, 1.13 if wide else 1.44, 0.5, 0.76)
        mood = "talk" if n.startswith("answer") else "read" if n == "read" else "laugh"
        if wide:
            pack(b, t, 567, 0.97, 842, mood, amber if barn else None)
            if n == "mock1":
                f = pose(p, [3, 2, 1, 4, 1, 5, 5, 5, 6, 7, 7, 7])
                body(b, "jewels", f, 284, 607, 0.78)
            elif barn:
                f = (
                    pose(p, [0, 1, 1, 2, 2, 1, 2, 2, 3, 2, 3])
                    if n == "mock3"
                    else pose(p, [3, 4, 5, 5, 6, 7, 6, 7, 7])
                )
                body(b, "grief", f, 279, 624, 0.92, False, amber)
            else:
                if n == "read":
                    paws(b, t, 258, 584, 0.69)
                    write_in_dirt(b, "names", 1, -279, -496, 0.28, t)
                else:
                    look(b, t, 241, 590, 0.65, 2)
        else:
            pack(b, t, 645, 1.38, 635, mood, amber if barn else None)
        return camera(b, 1 + 0.095 * u, 0.46, 0.44)
    if n == "slump":
        return slink(t, p, "stage3", 1.12)
    if n == "rebound":
        b = stage("hills4", 1.38, 0.39, 0.8)
        if p < 0.49:
            look(b, t, 571, 599, 0.83)
        else:
            howl(b, t - 0.49 * d, 587, 616, 1.05)
        return camera(b, 1 + 0.19 * p, 0.51, 0.47)
    if n in ("toddle", "play", "howl"):
        b = stage("stage3", 1.1, 0.51, 0.7)
        if n == "toddle":
            child(b, t, 887, 578, 1.03)
            if p < 0.53:
                gallop(b, t, -170 + 1185 * p, 607, 0.84)
            else:
                look(b, t, 462, 617, 0.74)
        elif n == "play":
            child(b, t + 1.38, 873, 628, 1.22)
            paws(b, t, 443, 630, 1.05)
        else:
            if p < 0.5:
                child(b, t, 909, 608, 1.1)
                howl(b, t, 420, 620, 0.81)
            else:
                b = stage("hills4", 1.42, 0.56, 0.86)
                howl(b, t + 1, 570, 679, 1.23)
        return camera(b, 1 + 0.123 * u, 0.52, 0.56)
    if n in ("lesson", "learn"):
        b = stage("stage3", 1.19, 0.41, 0.64)
        lesson(b, t, 828, 603, 1.32, n == "learn")
        if n == "lesson":
            if p < 0.28:
                gallop(b, t, -120 + 1710 * p, 622, 0.86)
            else:
                turn(b, t - 0.28 * d, 369, 627, 0.95)
        else:
            paws(b, t, 391, 639, 0.91)
        return camera(b, 1 + 0.26 * u, 0.54 if n == "lesson" else 0.6, 0.67)
    if n == "trace":
        b = stage("rooms2", 1.21, 0.32, 0.83)
        paws(b, t, 567, 599, 1.28)
        for j in range(5):
            a = clamp((t - 0.44 * j) * 3.5)
            x = int(648 + 38 * j)
            if a:
                cv.line(b, (x, 587), (round(x + 18 * a), round(587 + 27 * a)), (31, 70, 106), 4, AA)
        return camera(b, 1 + 0.29 * u, 0.56, 0.76)
    if n in ("names", "rain"):
        return writing(t, 0.86 * p, "names" if n == "names" else "wash")
    raise KeyError(n)


# Flight and the rescue use the same hook. Registration marks are measured on each cel.
rings = {
    "flymore": [
        (0.438, 0.385),
        (0.447, 0.417),
        (0.45, 0.45),
        (0.422, 0.46),
        (0.428, 0.475),
        (0.469, 0.486),
        (0.477, 0.43),
        (0.49, 0.432),
    ],
    "grief": [
        (0.36, 0.36),
        (0.373, 0.36),
        (0.385, 0.35),
        (0.385, 0.31),
        (0.357, 0.42),
        (0.35, 0.4),
        (0.36, 0.34),
        (0.35, 0.26),
        (0.36, 0.39),
        (0.34, 0.43),
        (0.35, 0.41),
        (0.4, 0.4),
    ],
    "dive": [
        (0.41, 0.215),
        (0.43, 0.201),
        (0.46, 0.36),
        (0.47, 0.477),
        (0.486, 0.477),
        (0.48, 0.462),
        (0.476, 0.361),
        (0.48, 0.294),
    ],
    "rescue": [
        (0.32, 0.265),
        (0.35, 0.27),
        (0.339, 0.29),
        (0.34, 0.31),
        (0.346, 0.332),
        (0.35, 0.322),
        (0.36, 0.33),
        (0.358, 0.348),
    ],
}


def hang(b, name, f, x, y, sc, top=None, col=sun):
    pin(b, name, f, (x, y), sc, rings[name][f], top, col)


def ropeway(b, x, y, ax=597, bx=964, ay=67, r=39, sack=0.32, rest=556, kind=1):
    # Both sides of the line have a fixed total length, including while the dog swings.
    length = math.hypot(x - ax + r, y - ay)
    remote = ay + rest - length
    rope(b, (ax - r, ay), (x, y), 4, -length)
    rope(b, (ax, ay - r), (bx, ay - r), 4, length)
    rope(b, (bx + r, ay), (bx + r, remote), 4, length)
    for xx in (ax, bx):
        rope(b, (xx, ay), (xx, -10), 5)
        wheel(b, xx, ay, r + 3, math.degrees(length / r))
    pin(b, "props", kind, (bx + r, remote), sack, (0.5, 0.11), None, amber)


def hay(b, t, p, rev=False):
    x = 468 + 12 * sin(3 * t + 0.6)
    y = 413 - 272 * smooth(1 - p if rev else p)
    ropeway(b, x, y, 514, 858, 74, 46, 0.436, 448)
    shadow(b, x, 632, 205, 32, 0.17 + 0.25 * y / 440)
    pin(b, "props", 0, (x, y), 0.57, (0.496, 0.057), None, amber)


def tug(b, t):
    a = 0.5 - 0.5 * cos(4 * t)
    f = cycle(t, 6, [0, 1, 2, 3, 4, 4, 5, 6, 7, 0])
    x = 491 - 93 * a
    y = 612
    sc = 1.16
    h, w = sheet("ropepull")[f][0].shape[:2]
    pt = (
        x + 0.475 * w * sc,
        y - h * sc * (1 - [0.162, 0.157, 0.146, 0.133, 0.114, 0.156, 0.169, 0.175][f]),
    )
    rope(b, pt, (1002, -12), 6, -a * 73)
    body(b, "ropepull", f, x, y, sc, False, amber)


def hayloft(n, t, p, d):
    if n in ("mock3", "answer3", "laugh3"):
        return garden(n, t, p, d)
    u = smooth(p)
    if n == "hope":
        b = stage("stage4", 1.12, 0.4, 0.56)
        if p < 0.45:
            look(b, t, 417, 579, 0.69)
        else:
            gallop(b, t, 431 + 1745 * (p - 0.45), 595, 0.75, rate=18.5, col=amber)
        return b
    if n in ("barn", "bales", "balance"):
        b = stage("land4" if n == "bales" else "rooms1", 1.07, 0.53, 0.65)
        hay(b, t, p, n == "balance")
        if n == "barn":
            turn(b, t, 152, 636, 0.59, col=amber)
        if n == "balance":
            turn(b, t, 144, 631, 0.77, col=amber)
        if n == "bales":
            return camera(b, 1.23 + 0.17 * p, 0.32, 0.68 - 0.54 * p)
        return camera(b, 1 + 0.1 * p, 0.56, 0.24)
    if n == "pull":
        b = stage("rooms1", 1.4, 0.45, 0.63)
        tug(b, t)
        return camera(b, 1 + 0.1 * u, 0.56, 0.37)
    if n == "harness":
        if p < 0.52:
            b = stage("rooms1", 1.4, 0.15, 0.7)
            f = cycle(t, 5.9, [3, 2, 3, 3, 2, 1, 1, 0, 0, 1, 2, 1, 0, 0, 1, 2])
            body(b, "grief", f, 545, 649, 1.62, False, amber)
            return camera(b, 1 + 0.18 * p, 0.4, 0.45)
        b = stage("rooms1", 1.39, 0.53, 0.44)
        x = 824 + 66 * sin(t * 2.67)
        y = 176 + 28 * sin(4 * t)
        rope(b, (817, -5), (x, y), 6, y)
        pin(b, "props", 1, (x, y), 0.88, (0.49, 0.1), None, amber)
        turn(b, t, 336, 644, 0.92, col=amber)
        return b
    if n == "loft":
        b = stage("land4")
        if p < 0.39:
            # Low viewpoint. The farm dogs run into the barn.
            b = stage("stage4", 1.34, 0.98 - 0.96 * (p / 0.39), 0.73)
            for i in range(3):
                x = 1370 + i * 284 - t * 629
                f = cycle(t + 0.12 * i, 13, range(8))
                y = 516 + 68 * i
                if -262 < x < 1480:
                    shadow(b, x, y, 186, 22)
                    cel(
                        b,
                        "herd",
                        f,
                        x,
                        y - 34 * max(0, cos(10.21 * (t + 0.12 * i))),
                        0.89 + i * 0.14,
                        flipped=True,
                        tint=(amber, (0.61, 0.7, 0.79), (0.67, 0.79, 0.91))[i],
                    )
            return b
        q = clamp((p - 0.39) / 0.61)
        if q < 0.73:
            f = cycle(t, 5, [2, 3, 2, 1, 0, 1, 2, 1, 0, 1, 2, 3])
            x = 152 + 126 * ease(q / 0.75)
            y = 181 + 7 * sin(t * 3.2)
            ropeway(b, x, y, 604, 998, 49, 31, 0.27, 555)
            hang(b, "grief", f, x, y, 0.60, None, amber)
        else:
            z = (q - 0.73) / 0.27
            f = pose(z, [1, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1, 0])
            x = 278 + 304 * z
            y = 180 - 297 * z * (1 - z) + 47 * z
            ropeway(b, x, y, 604, 998, 49, 31, 0.27, 555)
            hang(b, "flymore", f, x, y, 0.64, None, amber)
        return b
    if n == "flight":
        b = stage("land4")
        x = 578 + 100 * exp(-0.37 * t) * sin(t * 2.87)
        y = 227 + 176 * u + 6 * sin(t * 4)
        ropeway(b, x, y, 604, 998, 49, 31, 0.27, 555)
        shadow(b, x, 622, 142, 14, 0.028 + 0.15 * u)
        f = cycle(t, 11.62, [0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 2, 1])
        hang(b, "flymore", f, x, y, 0.64, None, amber)
        return camera(b, 1 + 0.24 * u, 0.43, 0.47)
    if n == "glide":
        if p < 0.36:
            b = stage("land4", 1.75, 0.46, 0.27 + 0.9 * p)
            x = 564 + 127 * sin(t * 2.7)
            y = 262 + 300 * p
            f = cycle(t, 11.7, [0, 1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2, 1])
            hang(b, "flymore", f, x, y, 1.51, (646, -80), amber)
            return b
        q = (p - 0.36) / 0.64
        b = stage("land1", 1.48, 0.03 + 0.95 * q, 0.45)
        dragon(b, t, 167 + 1259 * q, 175 - 67 * q, 403)
        f = cycle(t, 10.84, [0, 1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2, 1])
        cel(b, "flymore", f, 315 + 663 * q, 448 + 27 * sin(3.1 * t) - 65 * q, 1.36, (0.5, 0.5))
        return b
    if n == "land":
        b = stage("rooms1", 1.27, 0.52, 0.77)
        x = 557 + 42 * sin(3.76 * t) * exp(-1.92 * t)
        shadow(b, x, 613, 209, 27, 0.19 + 0.28 * ease(t))
        if t < 1.06:
            y = 229 + 184 * ease(t / 1.06)
            f = cycle(t, 9, [3, 2, 1, 0, 1, 2, 3, 4, 5, 6, 7])
            hang(b, "flymore", f, x, y, 1.02, (616, -60), amber)
        else:
            f = cycle(t, 5.37, [0, 1, 0, 1, 2, 3, 2, 1, 1, 0, 0, 1, 2, 1])
            h, w = sheet("grief")[f][0].shape[:2]
            z = 1.11
            j, k = rings["grief"][f]
            rope(b, (616, -20), (x + (j - 0.5) * w * z, 614 - (1 - k) * h * z), 5)
            cel(b, "grief", f, x, 614, z, tint=amber)
        return camera(b, 1 + 0.23 * u, 0.47, 0.63)
    if n in ("lost", "down", "startle"):
        b = stage("stage4", 1.38, 0.18, 0.72)
        if n == "lost":
            seq = [1, 2, 1, 2, 2, 3, 3, 2, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 7, 7]
        elif n == "down":
            seq = [6, 6, 5, 5, 5, 6, 6, 7, 7, 7, 6, 6, 6, 7, 7, 7]
        else:
            seq = [7, 7, 8, 9, 10, 9, 8, 9, 10, 11, 11]
        f = pose(p, seq)
        body(b, "grief", f, 541, 590, 1.06 if n == "lost" else 1.54, False, (0.79, 0.77, 0.82))
        return camera(b, 1 + 0.19 * (1 - u if n == "startle" else u), 0.39, 0.54)
    if n == "rush":
        if p < 0.44:
            b = stage("stage4", 1.61, 0.01 + 0.98 * p / 0.44, 0.76)
            gallop(b, t, 50 + 2912 * p, 620, 1.03, "harnessrun", 21.57, col=amber)
        else:
            b = stage("rooms2", 1.97, 0.04 + 0.90 * (p - 0.44) / 0.56, 0.82)
            gallop(b, t, 310 + 973 * (p - 0.44), 636, 1.47, "harnessrun", 22.3, col=(0.98, 0.95, 0.92))
        return b
    raise KeyError(n)


def windlass(b, t, mode, p):
    # Composite in depth order: winch, suspended load, front rim, then the foreground.
    sc = 0.482
    cx = 612
    base = 635
    shadow(b, cx, base - 12, 382, 43, 0.5)
    cel(b, "winch", 0, cx, base, sc)
    rope(b, (587, 155), (587, 209), 7, 7 * t)
    for i in range(6):
        rope(b, (565 + i * 8, 161), (565 + i * 8, 207), 3, 73 * t)
    mask = b.copy()
    if mode in ["well", "peer"]:
        a = 0.18 * sin(t * 2.43)
        x = 586 + 98 * sin(a)
        y = 181 + 98 * cos(a)
        rope(b, (586, 198), (x, y), 4, 2 * sin(t))
        pin(b, "props", 3, (x, y), 0.212, (0.5, 0.05))
        farmer(b, t, True)
    elif mode == "hook":
        f = cycle(t, 5.24, [1, 2, 3, 2, 1, 0, 1, 2, 3, 3, 2])
        z = 0.60
        im = sheet("grief")[f][0]
        x = 420
        y = 378
        j, k = rings["grief"][f]
        rope(b, (586, 194), (x + (j - 0.5) * im.shape[1] * z, y - (1 - k) * im.shape[0] * z), 4)
        cel(b, "grief", f, x, y, z, tint=(1, 0.96, 0.93))
        farmer(b, t)
    elif mode == "jump":
        x = 416 + 181 * ease(p * 1.53)
        y = 277 - 82 * sin(pi * p) + 301 * p**3
        f = pose(p, [1, 2, 3, 4, 5, 6, 7, 6, 5, 4, 3, 3, 4, 5, 6, 7])
        hang(b, "dive", f, x, y, 0.53, (586, 194), (0.91, 0.88, 0.86))
        b[374:640, 371:812] = mask[374:640, 371:812]
        farmer(b, t)
    elif mode == "saved":
        x = 576 + 12 * sin(t * 2.6)
        y = 370 - 124 * ease(p / 0.56)
        f = pose(p, [1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 4, 3, 4, 5, 6, 7, 7, 6, 5])
        hang(b, "rescue", f, x, y, 0.54, (586, 195))
        b[374:620, 407:804] = mask[374:620, 407:804]
        farmer(b, t * 0.77)
    if mode == "well":
        if p < 0.61:
            gallop(b, t, -112 + 649 * p, 624, 0.61, "harnessrun", 19.7, col=(1, 0.93, 0.86))
        else:
            body(
                b,
                "grief",
                cycle(t, 6.2, [3, 2, 1, 2, 3, 2, 10, 9, 10]),
                277,
                619,
                0.67,
                False,
                (1, 0.93, 0.86),
            )


def farmer(b, t, waiting=False):
    # Register each reach by the boots and land the open palm on the wood grip.
    # The anxious reach and the grip use distinct exposure sheets.
    f = (
        cycle(t, 3.2, [0, 0, 1, 1, 2, 2, 7, 2, 1, 1, 0, 0, 0, 1, 2, 7])
        if waiting
        else cycle(t, 4.6, [2, 2, 7, 7, 2, 7, 7, 2])
    )
    z = 1.416
    x = 1166
    foot = [0.485, 0.71, 0.67, 0.69, 0.54, 0.58, 0.60, 0.663][f]
    im = sheet("farmer")[f][0]
    shadow(b, x, 609, 115, 22)
    cel(b, "farmer", f, x, 609, z, (foot, 1), tint=(0.98, 0.92, 0.91))


def shaft(t, p, down=True):
    b = stage("dawn4", 1.63, 0.49 + 0.051 * sin(t * 1.7), p if down else 1 - p)
    b = tone(b, 0.91, 0.89, 0.77)
    light(b, 588, 51, 504, 565, (52, 49, 33), 0.62)
    return b


def finale(n, t, p, d):
    u = smooth(p)
    if n in ("well", "hook", "jump", "saved"):
        b = stage("rooms2", 1.04, 0.55, 0.72)
        windlass(b, t, n, p)
        return camera(
            b, 1.0 + ({"well": 0.18, "hook": 0.21, "jump": 0.4, "saved": 0.52}[n]) * u, 0.478, 0.437
        )
    if n == "peer":
        b = stage("rooms2", 1.33, 0.46, 0.72)
        cel(b, "winch", 0, 1042, 957, 1.13)
        f = cycle(t, 5.72, [2, 3, 3, 2, 3, 2, 1, 2, 3, 3, 2, 3])
        body(b, "grief", f, 529, 378, 1.12, False, (0.94, 0.86, 0.80))
        # Cut from the rim to the sound below.
        if p >= 0.42:
            b = shaft(t, (p - 0.42) / 0.58)
            x = 641 + 47 * sin(t * 2.4)
            y = 8 + (p - 0.42) * 844
            rope(b, (630, -5), (x, y), 5, y)
            pin(b, "props", 3, (x, y), 0.34, (0.5, 0.048), None, (0.67, 0.59, 0.53))
            surface(b, t, round(920 - 339 * p))
        return camera(b, 1 + 0.12 * u, 0.54, 0.53)
    if n == "waterline":
        b = shaft(t, 0.97)
        surface(b, t, 399 + int(16 * sin(t * 3.6)), 1.6)
        for j in (0, 0.37, 0.63):
            splash(b, (t + j) % 1.67, 400)
        return camera(b, 1 + 0.38 * u, 0.53, 0.63)
    if n in ("still", "idea"):
        b = stage("rooms2", 1.58, 0.38, 0.68)
        cel(b, "winch", 0, 1374, 736, 0.93)
        order = (
            [3, 4, 5, 6, 6, 7, 6, 6, 7, 7, 6, 7]
            if n == "still"
            else [7, 7, 8, 9, 10, 9, 8, 9, 10, 11, 10, 9, 10]
        )
        body(b, "grief", pose(p, order), 414, 643, 1.53, False, (1, 0.92, 0.88))
        return camera(b, 1.09 + 0.12 * (u if n == "idea" else 1 - u), 0.45, 0.57)
    if n == "command":
        if p < 0.29:
            b = stage("rooms2", 1.57, 0.54, 0.86)
            paws(b, t, 571, 585, 1.25)
            return camera(b, 1 + 0.28 * p, 0.44, 0.66)
        return writing(t, (p - 0.29) / 0.71, "lower")
    if n == "lower":
        return camera(writing(t, 1, "lower"), 1 + 0.13 * u)
    if n == "descend":
        b = shaft(t, u)
        x = 579 + 79 * sin(t * 2.3)
        y = 3 + 392 * p
        f = cycle(t, 9.2, [0, 1, 2, 3, 4, 5, 4, 3, 2, 1])
        hang(b, "dive", f, x, y, 1.15, (646, -19), (0.96, 0.85, 0.77))
        return b
    if n == "dive":
        b = shaft(t, 0.95)
        if p < 0.47:
            a = ease(p / 0.39)
            f = pose(a, [0, 1, 2, 3, 4, 5, 6, 7])
            x = 494 + 82 * a
            y = 64 + 244 * a
            hang(b, "dive", f, x, y, 1.23, (615, -18), (0.89, 0.75, 0.68))
        else:
            a = ease((p - 0.47) / 0.53)
            f = pose(a, [0, 0, 1, 2, 3, 4, 5, 6, 7, 6])
            hang(b, "rescue", f, 534 + 39 * sin(4 * t), 417 - 285 * a, 1.13, (612, -12), (0.9, 0.77, 0.72))
        surface(b, t, int(454 - 10 * cos(t * 5) - 155 * exp(-(((p - 0.46) / 0.13) ** 2))), 1.35)
        splash(b, (p - 0.21) * 2.75, 427)
        return b
    if n == "rise":
        b = shaft(t, u, False)
        x = 551 + 45 * sin(3 * t)
        y = 391 - 345 * u
        f = cycle(t, 7.7, [0, 1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2, 2, 3, 4, 5, 6])
        col = tuple(np.array([0.84, 0.69, 0.61]) + u * np.array([0.16, 0.26, 0.3]))
        hang(b, "rescue", f, x, y, 1.33, (617, -37), col)
        wet(b, t, x + 206, y + 253, 0.05)
        if p < 0.43:
            surface(b, t, round(576 + p * 544))
        return b
    if n in ("dinner", "cake"):
        b = stage("rooms3", 1.04, 0.54, 0.68)
        if n == "dinner":
            order = [0, 0, 1, 1, 0, 0, 1, 2, 2, 1, 1, 0, 0, 1, 2, 2, 1, 0, 1, 2, 1, 0]
            f = pose(p, order)
            body(b, "props", 5, 198, 583, 0.56)
            body(b, "feast", f, 696, 632, 1.39, False, sun)
            return camera(b, 1 + 0.114 * u, 0.56, 0.58)
        b = stage("rooms3", 1.39, 0.38, 0.84)
        f = pose(p, [1, 2, 3, 2, 3, 3, 2, 3, 4, 5, 4, 5, 5, 4, 5, 6, 7, 6, 7, 7, 7])
        body(b, "feast", f, 629, 670, 1.72, False, sun)
        return camera(b, 1 + 0.11 * u, 0.49, 0.59)
    if n == "outside":
        b = tone(stage("stage4", 1.26, 0.52, 0.82), 0.81, 0.58, 0.45)
        f = pose(p, [0, 1, 1, 2, 3, 3, 4, 2, 1, 0, 0, 1, 2, 3, 4, 5, 6, 7, 6, 5, 6, 7])
        body(b, "cold", f, 553 + 1.8 * sin(43 * t), 605, 1.47, False, (0.83, 0.70, 0.61))
        rain(b, t, 1, True)
        return camera(b, 1 + 0.134 * u, 0.48, 0.63)
    if n in ("hearth", "sad", "wish", "failure", "end"):
        b = stage("rooms4", 1.06, 0.64, 0.56)
        fire = t + start[n]
        light(
            b,
            1064,
            331,
            393,
            355,
            (13, 46, 68),
            0.72 + 0.12 * sin(fire * 5) + 0.09 * sin(fire * 9) + 0.052 * sin(fire * 17),
        )
        if n == "hearth":
            order = [0, 1, 0, 1, 1, 2, 1, 2, 2, 3, 4, 3, 4, 5, 4, 5, 6, 5, 6, 7, 6, 7]
            body(b, "bed", pose(p, order), 513, 624, 1.27, False, (0.84, 0.95, 1))
            return camera(b, 1 + 0.115 * u, 0.47, 0.62)
        if n == "end":
            f = pose(p, [5, 6, 5, 6, 7, 7, 7, 7])
            body(b, "bed", f, 519, 631, 1.25, False, (0.8, 0.9, 0.99))
            b = tone(b, 1 - 0.62 * ease(p * 2.3), 1 - 0.65 * ease(p * 2.3), 1 - 0.66 * ease(p * 2.3))
            card(b, "end", ease(p / 0.34), round(12 * (1 - u)))
            return camera(b, 1 + 0.036 * p)
        if n == "sad":
            order = [0, 0, 1, 1, 2, 2, 3, 3, 2, 1, 2, 2, 3, 3]
        elif n == "wish":
            order = [2, 2, 1, 1, 0, 1, 0, 4, 4, 5, 4]
        else:
            order = [4, 4, 5, 4, 5, 5, 6, 6, 7, 7, 7, 7, 7]
        f = pose(p, order)
        a = (fire - start["sad"]) / (start["end"] - start["sad"])
        body(b, "sleep", f, 575, 646, 1.56, False, (0.86, 0.958, 1.015))
        return camera(b, 1.06 + 0.24 * a, 0.52, 0.69)
    raise KeyError(n)
