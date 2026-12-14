"""Cel extraction, inking and compositing utilities. The frame is a 1280 by 720 stage."""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import cv2 as cv, numpy as np, math
from PIL import ImageFont, ImageDraw, Image
from math import sin, cos, pi, exp, sqrt
from functools import lru_cache

cv.setNumThreads(1)
W, H = 1280, 720
AA = cv.LINE_AA


def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, p):
    return a + (b - a) * p


def smooth(x):
    return 0.68 * x + 0.32 * ease(x)


@lru_cache(12)
def plate(name):
    f = name[:-1]
    n = int(name[-1]) - 1
    big = cv.imread("cels/" + f + ".webp")
    h, w = big.shape[:2]
    w //= 2
    h //= 2
    x = (n % 2) * w
    y = (n // 2) * h
    p = big[y + 4 : y + h - 3, x + 5 : x + w - 5]
    return cv.resize(p, (2 * W, 2 * H), interpolation=cv.INTER_CUBIC)


# Components are ordered across each row. The plate and cake in the supper
# sequence are deliberately separate silhouettes, so use the grid there.
COLS = dict(soar=3, watch=3, howl=3, dig=3, fly=2, winch=1, props=3, paw=2)


@lru_cache(48)
def sheet(name):
    rgba = cv.imread("cels/" + name + ".webp", cv.IMREAD_UNCHANGED)
    a = rgba[:, :, 3]
    h, w = a.shape
    if name == "feast":
        boxes = []
        for i in range(8):
            left, top = round(w * (i % 4) / 4), round(h * (i // 4) / 2)
            row = a[top : top + h // 2, left : left + w // 4]
            x, y, sw, sh = cv.boundingRect(np.uint8(row > 90))
            boxes.append((x + left, y + top, sw, sh))
    else:
        _, _, stats, _ = cv.connectedComponentsWithStats(np.uint8(a > 90))
        boxes = [(int(x), int(y), int(w), int(h)) for x, y, w, h, m in stats[1:] if m > 3700]
        c = COLS.get(name, 4)
        boxes.sort(key=lambda v: v[1] + v[3] * 0.5)
        boxes = [q for i in range(0, len(boxes), c) for q in sorted(boxes[i : i + c])]
    frames = []
    for x, y, sw, sh in boxes:
        x0, y0 = max(0, x - 3), max(0, y - 3)
        spr = rgba[y0 : y + sh + 3, x0 : x + sw + 3].copy()
        floor = 72 if name == "dive" else 7
        spr[:, :, 3] = np.clip((spr[:, :, 3].astype("f") - floor) * 255 / (255 - floor), 0, 255).astype(
            "uint8"
        )
        frames.append((spr, x0, y0))
    return frames


def blend(b, img, x, y, k=1):
    x, y = round(x), round(y)
    i = max(x, 0)
    j = max(y, 0)
    u = min(W, x + img.shape[1])
    v = min(H, y + img.shape[0])
    if i >= u or j >= v or k <= 0:
        return
    region = b[j:v, i:u]
    piece = img[j - y : v - y, i - x : u - x]
    a = cv.cvtColor(piece[:, :, 3], cv.COLOR_GRAY2BGR)
    if k < 1:
        a = cv.convertScaleAbs(a, alpha=k)
    cv.add(
        cv.multiply(region, cv.bitwise_not(a), scale=1 / 255),
        cv.multiply(piece[:, :, :3], a, scale=1 / 255),
        dst=region,
    )


def cel(b, n, f, x, y, sc, anchor=(0.5, 1.0), flipped=False, tint=None, alpha=1):
    spr, x0, y0 = sheet(n)[f]
    nw = max(1, round(spr.shape[1] * sc))
    nh = max(1, round(spr.shape[0] * sc))
    img = cv.resize(spr, (nw, nh), interpolation=(cv.INTER_AREA if sc < 0.78 else cv.INTER_LINEAR))
    if flipped:
        img = cv.flip(img, 1)
    if tint is not None:
        img = cv.transform(img, np.diag([*tint, 1.0]))
    if anchor[0] > 1:
        pt = ((anchor[0] - x0) / spr.shape[1], (anchor[1] - y0) / spr.shape[0])
    else:
        pt = anchor
    blend(b, img, x - nw * pt[0], y - nh * pt[1], alpha)


def shadow(b, x, y, w, h, d=0.38):
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)
    mask = spot(w, h)
    u = max(0, x - w)
    v = max(0, y - h)
    a = min(W, x + w)
    c = min(H, y + h)
    if a <= u or c <= v:
        return
    region = b[v:c, u:a]
    a1 = mask[v - y + h : c - y + h, u - x + w : a - x + w]
    cv.multiply(
        region,
        cv.cvtColor(255 - cv.convertScaleAbs(a1, alpha=d), cv.COLOR_GRAY2BGR),
        dst=region,
        scale=1 / 255,
    )


@lru_cache(80)
def spot(w, h):
    return np.round(
        np.exp(-3.5 * (np.linspace(-1, 1, 2 * w)[None, :] ** 2 + np.linspace(-1, 1, 2 * h)[:, None] ** 2))
        * 255
    ).astype(np.uint8)


def light(b, x, y, w, h, col, fac):
    if fac < 0.001:
        return
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)
    u = max(0, x - w)
    v = max(0, y - h)
    a = min(W, x + w)
    c = min(H, y + h)
    if a <= u or c <= v:
        return
    mask = spot(w, h)[v - y + h : c - y + h, u - x + w : a - x + w]
    reg = b[v:c, u:a]
    cv.add(reg, cv.transform(mask, np.array([[k * fac / 255] for k in col], dtype="float32")), reg)


def rope(b, p1, p2, r=5, offset=0):
    x, y = p1
    a, c = p2
    length = math.hypot(a - x, c - y)
    if length < 1:
        return
    u, v = (a - x) / length, (c - y) / length
    for d, col in [(r * 2 + 3, (29, 43, 65)), (r * 2, (69, 119, 167)), (r, (115, 175, 218))]:
        cv.line(b, (round(x), round(y)), (round(a), round(c)), col, d, AA)
    for q in np.arange(offset % (r * 2), length - r, 2 * r):
        xx = x + u * q
        yy = y + v * q
        cv.line(
            b,
            (round(xx - r * v), round(yy + r * u)),
            (round(xx + r * v + u * r), round(yy - r * u + v * r)),
            (49, 87, 126),
            1,
            AA,
        )


def stroke_paths(words):
    # Uneven block capitals cut by paw into bare ground
    pat = {
        "A": [[(-1, 99), (35, 0), (65, 101)], [(11, 62), (49, 60)]],
        "R": [[(3, 100), (5, 1), (39, 2), (58, 14), (60, 31), (44, 46), (8, 51), (62, 99)]],
        "M": [[(1, 99), (0, 5), (35, 58), (68, 0), (67, 100)]],
        "O": [
            [
                (30, 0),
                (12, 7),
                (2, 32),
                (2, 72),
                (15, 95),
                (38, 99),
                (55, 89),
                (64, 69),
                (61, 20),
                (47, 3),
                (30, 0),
            ]
        ],
        "W": [[(0, 0), (11, 97), (34, 43), (54, 100), (73, 0)]],
        "L": [[(7, 0), (3, 101), (61, 98)]],
        "E": [[(63, 0), (4, 3), (2, 99), (63, 98)], [(0, 50), (50, 49)]],
        "S": [
            [
                (57, 9),
                (36, 0),
                (13, 4),
                (4, 17),
                (5, 33),
                (15, 44),
                (52, 58),
                (60, 72),
                (55, 88),
                (35, 98),
                (14, 96),
                (3, 88),
            ]
        ],
        "B": [
            [
                (3, 100),
                (3, 0),
                (35, 1),
                (53, 11),
                (53, 30),
                (41, 45),
                (6, 48),
                (39, 49),
                (58, 62),
                (59, 81),
                (48, 95),
                (3, 100),
            ]
        ],
        "N": [[(0, 99), (2, 2), (63, 99), (65, 0)]],
        "F": [[(2, 100), (3, 1), (61, 0)], [(7, 49), (48, 48)]],
        "X": [[(0, 0), (62, 100)], [(58, 1), (1, 101)]],
        "I": [[(6, 4), (61, 0)], [(34, 7), (32, 98)], [(3, 100), (59, 98)]],
    }
    rng = np.random.default_rng(17)
    paths = []
    for word, x0, y0, sc in words:
        x = x0 - ((len(word) * 86 - 20) * sc / 2)
        for i, c in enumerate(word):
            theta = rng.uniform(-0.09, 0.09)
            yb = y0 + rng.uniform(-4, 4)
            for points in pat.get(c, []):
                pts = []
                for a, k in zip(points[:-1], points[1:]):
                    for ex, ey in np.linspace(a, k, max(2, int(math.dist(a, k) * sc / 3)), endpoint=False):
                        pts.append(
                            [
                                round(x + (ex + theta * ey) * sc + rng.normal() * 0.83),
                                round(yb + (ey - theta * ex) * sc + rng.normal() * 0.73),
                            ]
                        )
                paths.append(np.int32(pts))
            x += sc * (85 if c != " " else 63)
    return paths


lettersets = {
    "names": stroke_paths([("MOSS", 608, 151, 0.94), ("REX", 636, 297, 0.94), ("FERN", 658, 436, 0.94)]),
    "lower": stroke_paths([("LOWER", 643, 166, 1.54), ("ME", 649, 399, 1.39)]),
}


def write_in_dirt(b, n, p, xshift, yshift, z, t):
    active = lettersets["names" if n != "lower" else n]
    end = sum(map(len, active))
    amount = int(end * (1 if n == "wash" else clamp((p - 0.035) * 1.33)))
    fac = 1 - ease(p / 0.88) if n == "wash" else 1.0
    if not fac:
        return
    layer = b.copy()
    pt = None
    for line in active:
        if amount < 1:
            break
        take = line[:amount]
        arr = np.int32(take * z - [xshift, yshift])
        amount -= len(line)
        pt = arr[-1]
        w = 9 if n == "lower" else 6
        for add, col, r in [
            ((2, 5), (123, 169, 205), w + 2),
            ((0, 0), (36, 60, 90), w + 2),
            ((-1, 2), (24, 40, 61), w - 3),
        ]:
            cv.polylines(layer, [np.int32(arr + add)], False, col, r, AA)
        for j, (x, y) in enumerate(arr[::5]):
            cv.circle(
                layer,
                (x + int(10 * cos(1.74 * j)), y + (10 if j % 2 == 1 else -10)),
                1 + (j % 2),
                (41, 76, 112),
                -1,
                AA,
            )
    cv.addWeighted(layer, 0.87 * fac, b, 1 - 0.87 * fac, 0, dst=b)
    return pt


def rain(b, t, strength=1, interior=False):
    if strength <= 0:
        return
    if interior:
        for k in range(8):
            x, y = round(W * (0.09 + k * 0.1193)), int((-66 + ((t * 0.63 + k * 0.326) % 1) ** 2 * 649))
            cv.line(b, (x, y), (x - 1, y + 7), (162, 145, 120), 2, AA)
            if y > 445:
                cv.ellipse(
                    b, (x, 593), ((y - 445) // 4, (y - 445) // 16), 0, 0, 360, (139, 126, 103), 1, AA
                )
        return
    overlay = b.copy()
    for i in range(round(313 * strength)):
        speed = 580 + (i * 733) % 529
        y = int((t * speed + i * 629.2) % 790) - 35
        x = int((i * 127.2 - y * 0.245 + i * i * 0.79) % 1310) - 20
        ln = 8 + int(speed * 0.024)
        cv.line(overlay, (x, y), (x - ln // 4, y + ln), (248, 227, 207), 1 + (i % 6 == 0), AA)
    for i in range(int(31 * strength)):
        phase = (t * 1.9 + i * 0.613) % 1
        x = int((i * 83.15) % 1280)
        y = int(573 + (i * 317.86) % 150)
        cv.ellipse(
            overlay, (x, y), (int(2 + 21 * phase), int(1 + 4.1 * phase)), 0, 0, 148, (225, 217, 190), 1, AA
        )
        cv.ellipse(
            overlay,
            (x, y),
            (int(2 + 21 * phase), int(1 + 4.1 * phase)),
            0,
            195,
            300,
            (205, 192, 186),
            1,
            AA,
        )
    cv.addWeighted(overlay, 0.29, b, 0.71, 0, b)


@lru_cache(None)
def titleplate(style):
    k = 2
    img = Image.new("RGBA", (W * k, H * k))
    d = ImageDraw.Draw(img)
    base = "fonts/CormorantGaramond_"
    ivory = "#fff4d5"
    gold = "#f3ce84"

    def text(y, txt, size, weight="700Bold", fill=ivory, tracking=0):
        font = ImageFont.truetype(base + weight + ".ttf", k * size)
        if not tracking:
            d.text((640 * k, y * k), txt, font=font, fill=fill, anchor="mm")
        else:
            x = (1280 * k - sum(font.getlength(c) for c in txt) - (len(txt) - 1) * tracking * k) / 2
            for c in txt:
                d.text((x, k * y), c, font=font, fill=fill, anchor="lm")
                x += font.getlength(c) + k * tracking

    def deco(x1, x2, y):
        d.line([(x1 * k, y * k), (x2 * k, y * k)], fill=gold, width=k * 1)
        x = x1 if x1 < 640 else x2
        d.polygon(
            [(x * k, (y - 4) * k), ((x + 4) * k, y * k), (x * k, (y + 4) * k), ((x - 4) * k, y * k)],
            fill=gold,
        )

    if style == "title":
        text(160, "The Dog", 134)
        text(281, "and the", 56, "700Bold_Italic", gold)
        deco(426, 535, 282)
        deco(745, 854, 282)
        text(379, "Dragon", 148)
        text(530, "A STORY BY BRANDON SANDERSON", 26, "700Bold", ivory, 3)
    elif style == "end":
        text(331, "The End", 132, "700Bold_Italic")
        deco(488, 618, 429)
        deco(662, 792, 429)
    ar = cv.cvtColor(np.array(img), cv.COLOR_RGBA2BGRA)
    ar = cv.resize(ar, (W, H), interpolation=cv.INTER_AREA)
    sh = np.zeros_like(ar)
    sh[:, :, :3] = (24, 15, 8)
    sh[:, :, 3] = cv.GaussianBlur(ar[:, :, 3], (0, 0), 4.6)
    return ar, sh


def stage(name, scale=1, pan=0.5, tilt=0.5):
    # Subpixel tracking across a double-resolution painted set.
    a = plate(name)
    q = 2 / scale
    mat = np.float32([[q, 0, (2 - q) * W * pan], [0, q, (2 - q) * H * tilt]])
    return cv.warpAffine(
        a, mat, (W, H), flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP, borderMode=cv.BORDER_REPLICATE
    )


def camera(b, scale, px=0.5, py=0.5):
    if scale <= 1.0001:
        return b
    return cv.warpAffine(
        b,
        np.float32([[scale, 0, (1 - scale) * W * px], [0, scale, (1 - scale) * H * py]]),
        (W, H),
        flags=cv.INTER_LINEAR,
        borderMode=cv.BORDER_REPLICATE,
    )


def tone(b, blue, green, red):
    return cv.transform(b, np.diag((blue, green, red)))


def cycle(t, rate, keys):
    return keys[math.floor(t * rate) % len(keys)]


def pose(p, keys):
    return keys[min(len(keys) - 1, int(clamp(p) * len(keys)))]


def body(b, name, f, x, y, scale, flip=False, col=None, opacity=1):
    im = sheet(name)[f][0]
    shadow(b, x, y - 3, im.shape[1] * 0.64 * scale, max(11, 22 * scale), 0.5 * opacity)
    cel(b, name, f, x, y, scale, flipped=flip, tint=col, alpha=opacity)


def pin(b, name, f, at, scale, point=(0.5, 0), end=None, col=None):
    if end:
        rope(b, end, at, max(3, int(5 * scale)), at[1])
    cel(b, name, f, *at, scale, anchor=point, tint=col)


def wheel(b, x, y, r, angle):
    spr = sheet("props")[2][0]
    h, w = spr.shape[:2]
    m = cv.getRotationMatrix2D((w / 2, h / 2), angle, r * 2 / w)
    m[:, 2] += [r - w / 2, r - h / 2]
    blend(b, cv.warpAffine(spr, m, (2 * r, 2 * r)), x - r, y - r)


def card(b, style, op, y=0):
    ar, sh = titleplate(style)
    blend(b, sh, 1, y + 3, 0.9 * op)
    blend(b, ar, 0, y, op)


def pebbles(b, x, y, count, s=1, t=None, extent=235):
    # Multicolored beans, scattered on the ground or falling from the harvest.
    colors = [
        (61, 119, 204),
        (76, 87, 174),
        (81, 162, 137),
        (95, 181, 227),
        (153, 101, 150),
        (125, 177, 210),
    ]
    for j in range(count):
        u = (j * 0.831749 + 0.034 * cos(j * 41)) % 1
        v = (j * 0.37019 + 0.101 * sin(j * 327)) % 1
        a = (u - 0.5) * 2 * extent * s
        c = sqrt(1 - (u * 2 - 1) ** 2)
        px = x + a
        py = y + (v - 0.5) * 64 * s * c
        if t is not None:
            g = clamp((t - j * 0.009) / 0.88)
            if g <= 0:
                continue
            px = x + a * g
            py -= s * 260 * 4 * g * (1 - g)
        w = round((8 + j % 4) * s)
        h = max(3, round(6 * s))
        pt = round(px), round(py)
        cv.ellipse(b, pt, (w + 1, h + 1), j * 671 % 180, 0, 360, (32, 51, 79), -1, AA)
        cv.ellipse(b, pt, (w, h), j * 671 % 180, 0, 360, colors[(j + int(7 * sin(j * 6))) % 6], -1, AA)
        cv.circle(b, (pt[0] - 2, pt[1] - 2), 1, (148, 204, 236), -1, AA)


def wet(b, t, x, y, v):
    for i in range(30):
        a = (0.62 * t + i * 0.6893) % 1
        if t < 0 or a > t * 1.91:
            continue
        l = 1 + int(i % 2)
        px = round(x + (10 + 1.8 * (i % 9)) * a * v + sin(i * 32) * (3 + 12 * a))
        py = round(y + 9 * a + 306 * a * a)
        if py < 620:
            cv.line(b, (px, py), (px + 1, py + int(4 + 6 * a)), (222, 198, 141), l, AA)
            cv.circle(b, (px, py), 1, (254, 246, 219), -1, AA)


def surface(b, t, y, strength=1):
    layer = b.copy()
    pts = np.int32(
        [
            (x, y + strength * (6 * sin(x / 42 + t * 5) + 3 * cos(x / 23 - t * 3)))
            for x in range(-4, 1294, 5)
        ]
    )
    cv.fillPoly(layer, [np.vstack([pts, np.int32([(1290, 730), (-5, 730)])])], (67, 58, 27), AA)
    for i in range(36):
        x = (i * 311.88 + 32 * sin(2 * t + i)) % 1380 - 50
        y1 = y + 6 + i * 83.7 % 210 + 7 * sin(t * 3 + i)
        cv.ellipse(
            layer,
            (round(x), round(y1)),
            (int(20 + 16 * (1 + sin(t + i))), 2),
            0,
            0,
            180,
            (153, 135, 86),
            2,
            AA,
        )
    cv.polylines(layer, [pts], False, (197, 183, 118), 3, AA)
    cv.addWeighted(layer, 0.86, b, 0.14, 0, b)
    for j in range(5):
        q = (t * 0.77 + j * 0.215) % 1
        cv.ellipse(b, (639, round(y + 12)), (int(360 * q), int(32 * q)), 0, 30, 161, (141, 120, 76), 2, AA)


def splash(b, p, y):
    for i in range(37):
        a = (p - 0.03 * (i % 7)) * 1.4
        if not 0 < a < 1:
            continue
        x = 640 + (-1) ** i * (54 + a * ((317 * i) % 368 + 35))
        h = 4 * (a - a * a) * (61 + (i * 137) % 138)
        cv.ellipse(
            b,
            (round(x), round(y - h)),
            (2 + i % 4, 3 + i % 10),
            25 * (-1) ** i,
            0,
            360,
            (196, 174, 117),
            -1,
            AA,
        )
