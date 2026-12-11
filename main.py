#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. (v2).

Draws a single 1024x1024 PNG: a giant chili pepper inside a cold blue
fridge at 3 a.m. breathing a small flame to toast a marshmallow on a
stick, while two more marshmallows wait their turn. Pure standard
library, deterministic, no network, no text in the image.
"""

import math
import os
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
PIX = bytearray(W * H * 3)


def S(v):
    return v * SS


def span(y, x0, x1, col, alpha=255):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        PIX[base:base + n * 3] = bytes(col) * n
    else:
        a = alpha / 255.0
        ia = 1.0 - a
        r, g, b = col
        for i in range(base, base + n * 3, 3):
            PIX[i] = int(PIX[i] * ia + r * a)
            PIX[i + 1] = int(PIX[i + 1] * ia + g * a)
            PIX[i + 2] = int(PIX[i + 2] * ia + b * a)


def rect(x0, y0, x1, y1, col, alpha=255):
    for y in range(int(S(y0)), int(S(y1)) + 1):
        span(y, S(x0), S(x1), col, alpha)


def ellipse(cx, cy, rx, ry, col, alpha=255, rot=0.0):
    cx, cy, rx, ry = S(cx), S(cy), S(rx), S(ry)
    if rot == 0.0:
        for dy in range(-int(ry), int(ry) + 1):
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = rx * math.sqrt(t)
            span(int(cy + dy), cx - dx, cx + dx, col, alpha)
        return
    c = math.cos(rot)
    s = math.sin(rot)
    ext = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    exty = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    for yi in range(int(cy - exty), int(cy + exty) + 1):
        dy = yi - cy
        # solve ((x c + dy s)/rx)^2 + ((-x s + dy c)/ry)^2 = 1 for x
        A = (c / rx) ** 2 + (s / ry) ** 2
        B = 2.0 * dy * c * s * (1.0 / rx ** 2 - 1.0 / ry ** 2)
        C = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1.0
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        root = math.sqrt(disc)
        xa = cx + (-B - root) / (2 * A)
        xb = cx + (-B + root) / (2 * A)
        span(yi, xa, xb, col, alpha)


def polygon(points, col, alpha=255):
    pts = [(S(x), S(y)) for x, y in points]
    ys = [p[1] for p in pts]
    for yi in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if y1 == y2:
                continue
            if (y1 <= yi < y2) or (y2 <= yi < y1):
                xs.append(x1 + (yi - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yi, xs[i], xs[i + 1], col, alpha)


def capsule(x1, y1, x2, y2, width, col, alpha=255):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], col, alpha)
    ellipse(x1, y1, width / 2, width / 2, col, alpha)
    ellipse(x2, y2, width / 2, width / 2, col, alpha)


def rrect(x0, y0, x1, y1, r, col, alpha=255):
    rect(x0 + r, y0, x1 - r, y1, col, alpha)
    rect(x0, y0 + r, x1, y1 - r, col, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, col, alpha)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


INK = (24, 32, 52)


def bezier(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def eye(cx, cy, r, look_x, look_y, happy=False):
    ellipse(cx, cy, r, r * 1.15, (255, 255, 255))
    ellipse(cx, cy, r, r * 1.15, INK, alpha=0)
    if happy:
        capsule(cx - r * 0.55, cy + r * 0.25, cx, cy - r * 0.35, 7, INK)
        capsule(cx, cy - r * 0.35, cx + r * 0.55, cy + r * 0.25, 7, INK)
        return
    ellipse(cx + look_x, cy + look_y, r * 0.42, r * 0.5, INK)
    ellipse(cx + look_x - r * 0.14, cy + look_y - r * 0.18,
            r * 0.13, r * 0.13, (255, 255, 255))


def marshmallow(cx, cy, w, h, body, shade, mood):
    # soft cylinder: outline pass, body, top cap, side shade
    ellipse(cx, cy, w / 2 + 7, h / 2 + 7, INK)
    ellipse(cx, cy, w / 2, h / 2, body)
    ellipse(cx, cy - h * 0.30, w * 0.40, h * 0.20, shade)
    ellipse(cx - w * 0.24, cy + h * 0.10, w * 0.13, h * 0.30,
            (255, 255, 255), alpha=110)
    if mood == "bliss":
        eye(cx - w * 0.18, cy - h * 0.02, 13, 0, 0, happy=True)
        eye(cx + w * 0.18, cy - h * 0.02, 13, 0, 0, happy=True)
        ellipse(cx, cy + h * 0.20, 15, 11, (122, 62, 32))
        ellipse(cx, cy + h * 0.24, 9, 6, (238, 120, 110))
    elif mood == "proud":
        capsule(cx - w * 0.34, cy - h * 0.06, cx + w * 0.34,
                cy - h * 0.06, 9, INK)
        rrect(cx - w * 0.36, cy - h * 0.20, cx - w * 0.04,
              cy + h * 0.08, 12, INK)
        rrect(cx + w * 0.04, cy - h * 0.20, cx + w * 0.36,
              cy + h * 0.08, 12, INK)
        capsule(cx - 16, cy + h * 0.28, cx + 18, cy + h * 0.22, 7, INK)
    else:  # nervous
        eye(cx - w * 0.17, cy - h * 0.05, 12, 5, -2)
        eye(cx + w * 0.17, cy - h * 0.05, 12, 5, -2)
        capsule(cx - 14, cy + h * 0.24, cx - 4, cy + h * 0.17, 6, INK)
        capsule(cx - 4, cy + h * 0.17, cx + 6, cy + h * 0.24, 6, INK)
        capsule(cx + 6, cy + h * 0.24, cx + 15, cy + h * 0.17, 6, INK)
    ellipse(cx - w * 0.34, cy + h * 0.16, 13, 8, (250, 150, 140), alpha=170)
    ellipse(cx + w * 0.34, cy + h * 0.16, 13, 8, (250, 150, 140), alpha=170)


def scene():
    # ---- fridge interior: cold blue gradient, walls, shelves ----
    top, bot = (16, 34, 66), (38, 74, 116)
    for y in range(1024):
        rect(0, y, 1024, y + 1, lerp(top, bot, y / 1024))
    rect(0, 0, 54, 1024, (12, 26, 52))
    rect(970, 0, 1024, 1024, (12, 26, 52))
    rect(54, 0, 66, 1024, (86, 140, 190), alpha=120)
    rect(958, 0, 970, 1024, (86, 140, 190), alpha=120)
    # faint back-shelf silhouettes
    dim = (30, 58, 96)
    rrect(96, 120, 196, 300, 14, dim)
    polygon([(96, 120), (146, 74), (196, 120)], dim)
    rrect(820, 150, 902, 300, 16, dim)
    rrect(838, 122, 884, 154, 8, dim)
    ellipse(250, 262, 44, 40, dim)
    ellipse(770, 268, 38, 34, dim)
    rect(66, 300, 958, 314, (120, 180, 225))
    rect(66, 314, 958, 330, (24, 48, 84))
    # little wall clock, hands at three, no numerals
    ellipse(872, 96, 52, 52, INK)
    ellipse(872, 96, 45, 45, (232, 240, 248))
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        capsule(872 + 36 * math.sin(a), 96 - 36 * math.cos(a),
                872 + 41 * math.sin(a), 96 - 41 * math.cos(a), 4, INK)
    capsule(872, 96, 872, 66, 7, INK)
    capsule(872, 96, 900, 96, 7, (214, 48, 42))
    ellipse(872, 96, 6, 6, INK)
    # fridge bulb + cold cone
    ellipse(512, 44, 30, 22, (255, 244, 190))
    ellipse(512, 44, 52, 34, (255, 240, 170), alpha=60)
    polygon([(470, 58), (554, 58), (880, 800), (144, 800)],
            (190, 220, 250), alpha=26)
    # main shelf the cast stands on
    rect(66, 796, 958, 812, (140, 196, 238))
    rect(66, 812, 958, 900, (26, 54, 94))
    rect(66, 900, 958, 914, (110, 168, 216))
    rect(66, 914, 958, 1024, (18, 40, 74))
    rrect(330, 936, 694, 972, 18, (12, 28, 56))
    eye(452, 954, 11, 4, -3)
    eye(572, 954, 11, 4, -3)

    # warm glow where the flame will be
    for i in range(10, 0, -1):
        ellipse(660, 540, 34 * i, 27 * i, (255, 166, 66), alpha=7)

    # ground shadows
    ellipse(360, 800, 230, 30, (10, 24, 48), alpha=150)
    ellipse(800, 800, 190, 26, (10, 24, 48), alpha=150)

    # ---- the giant chili: curved tapered body of overlapping discs ----
    spine = ((322, 330), (250, 620), (540, 782))
    steps = 46
    for pass_i, grow, col in ((0, 9, INK), (1, 0, (216, 40, 34))):
        for i in range(steps + 1):
            t = i / steps
            cx, cy = bezier(*spine, t)
            r = 148 * (1 - t) ** 0.72 + 16
            ellipse(cx, cy, r + grow, (r + grow) * 1.04, col)
    # glossy highlight down the left flank
    for i in range(steps + 1):
        t = i / steps
        cx, cy = bezier(*spine, t)
        r = 148 * (1 - t) ** 0.72 + 16
        if r > 42:
            ellipse(cx - r * 0.52, cy - r * 0.18, r * 0.20, r * 0.34,
                    (255, 150, 128), alpha=46, rot=0.35)
    # belly shading
    for i in range(steps + 1):
        t = i / steps
        cx, cy = bezier(*spine, t)
        r = 148 * (1 - t) ** 0.72 + 16
        if r > 60:
            ellipse(cx + r * 0.55, cy + r * 0.30, r * 0.26, r * 0.30,
                    (150, 18, 22), alpha=90, rot=0.35)
    # green calyx + stem
    for dx, dy, rot in ((-70, -118, -0.7), (-24, -140, -0.25),
                        (30, -138, 0.25), (76, -112, 0.7)):
        ellipse(322 + dx, 330 + dy, 58, 26, INK, rot=rot)
        ellipse(322 + dx, 330 + dy, 50, 19, (46, 160, 74), rot=rot)
    capsule(322, 214, 372, 138, 34, INK)
    capsule(322, 214, 372, 138, 24, (58, 176, 84))
    capsule(372, 138, 404, 128, 20, (58, 176, 84))

    # chili face: puffed cheeks, eyes locked on the marshmallow
    ellipse(392, 452, 62, 52, (238, 84, 62))
    ellipse(268, 470, 48, 42, (238, 84, 62))
    eye(306, 386, 34, 13, 9)
    eye(402, 378, 30, 12, 9)
    capsule(272, 330, 336, 318, 11, INK)
    capsule(372, 322, 428, 332, 11, INK)
    ellipse(238, 448, 20, 13, (250, 130, 110), alpha=180)
    # sweat drop of effort
    polygon([(196, 300), (216, 344), (176, 344)], (150, 210, 250))
    ellipse(196, 344, 20, 18, (150, 210, 250))

    # arm reaching out holding the stick
    capsule(420, 620, 588, 706, 40, INK)
    capsule(420, 620, 588, 706, 30, (216, 40, 34))
    ellipse(596, 710, 30, 26, (216, 40, 34))
    ellipse(596, 710, 30, 26, INK, alpha=0)

    # ---- stick + the marshmallow being toasted ----
    capsule(588, 716, 758, 566, 15, INK)
    capsule(588, 716, 758, 566, 9, (196, 144, 88))
    marshmallow(742, 536, 168, 150, (252, 214, 150), (214, 146, 78),
                "bliss")
    # toasted spots + a drip of goo
    for dx, dy, r in ((-46, -34, 13), (30, -48, 10), (52, 6, 9),
                      (-18, 34, 8)):
        ellipse(742 + dx, 536 + dy, r, r * 0.7, (176, 104, 48), alpha=200)
    polygon([(716, 606), (736, 606), (726, 650)], (252, 214, 150))
    ellipse(726, 650, 11, 13, (252, 214, 150))

    # ---- the flame breath: mouth to marshmallow, layered teardrops ----
    def flame(scale, col, alpha=255):
        mx, my = 452, 452
        tx, ty = 452 + 232 * scale, 452 + 80 * scale
        wdt = 66 * scale
        polygon([(mx, my - wdt * 0.42),
                 (mx + 90 * scale, my - wdt),
                 (mx + 168 * scale, my - wdt * 0.55),
                 (mx + 196 * scale, my - wdt * 0.12),
                 (tx, ty),
                 (mx + 190 * scale, my + wdt * 0.42),
                 (mx + 168 * scale, my + wdt * 0.75),
                 (mx + 84 * scale, my + wdt * 0.9),
                 (mx, my + wdt * 0.42)], col, alpha=alpha)
    flame(1.0, (244, 110, 30))
    flame(0.78, (250, 168, 40))
    flame(0.54, (252, 214, 92))
    flame(0.32, (255, 246, 200))
    # open blowing mouth over the flame root
    ellipse(448, 452, 34, 30, INK)
    ellipse(448, 452, 25, 22, (120, 24, 30))
    ellipse(448, 466, 15, 9, (238, 110, 110))
    # sparks + heat squiggles
    for x, y, r in ((560, 392, 8), (636, 428, 6), (596, 612, 7),
                    (676, 640, 5), (520, 540, 5)):
        ellipse(x, y, r, r, (255, 196, 80))
    for x, y in ((700, 404), (776, 428)):
        capsule(x, y, x - 12, y - 34, 7, (255, 190, 110), alpha=190)
        capsule(x - 12, y - 34, x + 4, y - 62, 7, (255, 190, 110),
                alpha=150)

    # ---- the queue: one done and proud, one pale and nervous ----
    marshmallow(884, 696, 128, 118, (222, 158, 92), (180, 112, 58),
                "proud")
    marshmallow(742, 718, 112, 104, (250, 246, 238), (226, 218, 204),
                "nervous")
    for dx in (-76, 76):
        capsule(742 + dx, 680, 742 + dx, 728, 6, (170, 210, 245),
                alpha=200)
    polygon([(812, 640), (828, 676), (796, 676)], (150, 210, 250))
    ellipse(812, 676, 16, 15, (150, 210, 250))
    # tiny plate of crumbs under the queue
    ellipse(814, 792, 150, 20, (210, 228, 244))
    ellipse(814, 788, 150, 20, (240, 248, 255))
    for x, y in ((730, 786), (800, 794), (884, 784)):
        ellipse(x, y, 9, 6, (196, 140, 82))


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            a = r0 + 6 * x
            b = r1 + 6 * x
            for c in range(3):
                out[o + 3 * x + c] = (PIX[a + c] + PIX[a + 3 + c] +
                                      PIX[b + c] + PIX[b + 3 + c]) // 4
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    stride = 1024 * 3
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2,
                                      0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    scene()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
