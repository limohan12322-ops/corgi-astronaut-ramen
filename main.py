#!/usr/bin/env python3
"""Corgi astronaut slurping ramen in zero gravity.

Original procedural illustration, pure Python standard library, no network,
no input files, fully deterministic: every run writes byte-identical PNGs
(image.png / output.png / result.png, 1024x768) into MAKEFUN_OUTPUT_DIR
(default /output, falling back to the current directory).
"""
import math
import os
import struct
import zlib

W, H = 1024, 768
S = 2  # supersampling factor for smooth edges
IW, IH = W * S, H * S
px = bytearray(IW * IH * 3)

# palette
INK = (24, 26, 54)
SPACE_TOP = (10, 12, 44)
SPACE_BOT = (46, 24, 84)
NEBULA_A = (88, 44, 128)
NEBULA_B = (30, 80, 130)
STAR = (255, 246, 214)
EARTH = (34, 128, 196)
EARTH_DEEP = (22, 92, 160)
LAND = (72, 190, 130)
CLOUD = (235, 246, 255)
ORANGE = (232, 138, 52)
ORANGE_D = (196, 104, 34)
CREAM = (255, 244, 224)
PINK = (248, 168, 178)
SUIT = (242, 245, 250)
SUIT_SH = (196, 206, 224)
SUIT_DK = (140, 152, 178)
RED = (214, 52, 60)
TEAL = (32, 178, 170)
GOLD = (250, 196, 64)
NOODLE = (252, 214, 110)
NOODLE_D = (232, 178, 74)
BROTH = (238, 140, 52)
BOWL = (178, 34, 48)
BOWL_D = (128, 22, 38)
BROWN = (122, 76, 40)
GLASS = (170, 220, 250)


def _span(y, x0, x1, color, alpha=1.0):
    if y < 0 or y >= IH:
        return
    x0 = max(0, x0)
    x1 = min(IW - 1, x1)
    if x1 < x0:
        return
    i = (y * IW + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        px[i:i + n * 3] = bytes(color) * n
    else:
        r, g, b = color
        ia = 1.0 - alpha
        for k in range(i, i + n * 3, 3):
            px[k] = int(px[k] * ia + r * alpha)
            px[k + 1] = int(px[k + 1] * ia + g * alpha)
            px[k + 2] = int(px[k + 2] * ia + b * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(int(y0 * S), int(y1 * S) + 1):
        _span(y, int(x0 * S), int(x1 * S), color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def polygon(pts, color, alpha=1.0):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), color, alpha)


def stamp(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist * S / max(1.0, width * S * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        stamp(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color, alpha)


def polyline(pts, width, color, alpha=1.0):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], width, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0, rot=0.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) * S / 3))
    pts = []
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                    cy + x * math.sin(rot) + y * math.cos(rot)))
    polyline(pts, width, color, alpha)


def bezier(p0, p1, p2, p3, width, color, alpha=1.0):
    pts = []
    for i in range(61):
        t = i / 60
        mt = 1 - t
        pts.append((
            mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0]
            + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
            mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1]
            + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]))
    polyline(pts, width, color, alpha)


def sparkle(cx, cy, r, color):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], color)


class Rng:
    def __init__(self, seed):
        self.s = seed

    def next(self):
        self.s = (self.s * 1103515245 + 12345) & 0x7FFFFFFF
        return self.s / 0x7FFFFFFF


def background():
    for y in range(IH):
        t = y / IH
        c = tuple(int(SPACE_TOP[i] + (SPACE_BOT[i] - SPACE_TOP[i]) * t)
                  for i in range(3))
        _span(y, 0, IW - 1, c)
    for cx, cy, rx, ry, col, a in ((820, 180, 300, 150, NEBULA_A, 0.30),
                                    (150, 120, 260, 130, NEBULA_B, 0.26),
                                    (600, 640, 340, 150, NEBULA_A, 0.20)):
        for f in (1.0, 0.82, 0.64, 0.46):
            ellipse(cx, cy, rx * f, ry * f, col, a * 0.55)
    rng = Rng(20261223)
    for _ in range(260):
        x, y = rng.next() * W, rng.next() * H
        r = 0.8 + rng.next() * 1.9
        circle(x, y, r, STAR, 0.45 + rng.next() * 0.55)
    for x, y, r in ((90, 90, 13), (930, 300, 11), (660, 90, 9),
                    (120, 430, 10), (905, 650, 12)):
        sparkle(x, y, r, (255, 240, 190))
    # ringed planet, top right
    arc(878, 118, 86, 24, math.pi * 0.95, math.pi * 2.05, 7, (196, 170, 230))
    circle(878, 118, 46, (150, 110, 205))
    ellipse(862, 102, 30, 16, (178, 144, 226))
    ellipse(892, 134, 26, 12, (126, 92, 182))
    arc(878, 118, 86, 24, -0.05 * math.pi, math.pi * 1.02, 7, (216, 196, 245))
    # Earth arc, bottom left
    circle(96, 916, 348, EARTH_DEEP)
    circle(96, 906, 348, EARTH)
    for cx, cy, rx, ry in ((10, 640, 90, 34), (170, 610, 80, 28),
                           (300, 680, 70, 30), (60, 730, 110, 36)):
        ellipse(cx, cy, rx, ry, LAND, 0.9)
    for cx, cy, rx, ry in ((120, 660, 120, 20), (280, 720, 100, 18),
                           (20, 700, 90, 16)):
        ellipse(cx, cy, rx, ry, CLOUD, 0.75)
    arc(96, 906, 348, 348, math.pi * 1.08, math.pi * 1.72, 6, (140, 225, 255))


def corgi():
    # tether curling away to the left
    bezier((252, 520), (150, 470), (210, 360), (96, 330), 7, SUIT_DK)
    bezier((252, 520), (150, 470), (210, 360), (96, 330), 3, SUIT)
    # backpack
    rrect(212, 418, 308, 648, 26, INK)
    rrect(218, 424, 302, 642, 22, SUIT_SH)
    rrect(218, 424, 302, 486, 22, RED)
    rect(218, 470, 302, 486, RED)
    circle(260, 545, 26, SUIT_DK)
    circle(260, 545, 17, TEAL)
    line(238, 424, 206, 330, 6, SUIT_DK)
    circle(204, 324, 11, RED)
    circle(200, 320, 4, CREAM)
    # legs + boots (short corgi legs in suit trousers)
    line(332, 648, 282, 716, 62, INK)
    line(332, 648, 282, 716, 50, SUIT)
    line(466, 648, 536, 700, 62, INK)
    line(466, 648, 536, 700, 50, SUIT)
    ellipse(268, 728, 46, 24, INK)
    ellipse(268, 724, 42, 21, RED)
    ellipse(556, 712, 46, 24, INK)
    ellipse(556, 708, 42, 21, RED)
    rect(232, 724, 304, 736, INK)
    rect(520, 708, 592, 720, INK)
    # torso
    ellipse(402, 562, 172, 148, INK)
    ellipse(402, 558, 164, 141, SUIT)
    ellipse(402, 612, 150, 92, SUIT_SH, 0.55)
    arc(402, 558, 164, 141, math.pi * 0.15, math.pi * 0.85, 5, SUIT_SH)
    # belt + chest panel
    arc(402, 560, 158, 134, math.pi * 0.18, math.pi * 0.82, 16, TEAL)
    rrect(348, 492, 458, 578, 14, INK)
    rrect(353, 497, 453, 573, 11, (70, 84, 112))
    rrect(363, 507, 443, 533, 6, (24, 60, 66))
    polyline([(368, 524), (388, 512), (404, 522), (424, 510), (438, 518)],
             3.5, (90, 240, 200))
    for i, c in enumerate((RED, GOLD, TEAL)):
        circle(378 + i * 34, 554, 11, c)
        circle(374 + i * 34, 550, 3.5, CREAM)
    # mission patch
    circle(300, 516, 24, GOLD)
    circle(300, 516, 19, (30, 60, 130))
    sparkle(300, 514, 11, STAR)
    # left arm waving out
    line(282, 528, 196, 612, 58, INK)
    line(282, 528, 196, 612, 46, SUIT)
    arc(238, 568, 30, 30, 0, math.pi * 2, 9, RED)
    circle(184, 626, 34, INK)
    circle(184, 622, 30, SUIT)
    for dx in (-16, 0, 16):
        line(184 + dx, 600, 184 + dx, 622, 4, SUIT_DK)
    # right arm reaching to the chopsticks
    line(518, 524, 628, 466, 58, INK)
    line(518, 524, 628, 466, 46, SUIT)
    arc(574, 494, 30, 30, 0, math.pi * 2, 9, RED)
    # ears (inside helmet)
    for sgn in (-1, 1):
        bx = 402 + sgn * 96
        polygon([(bx - 52, 262), (bx + sgn * 6, 118), (bx + 58, 252)], INK)
        polygon([(bx - 44, 256), (bx + sgn * 4, 132), (bx + 50, 248)], ORANGE)
        polygon([(bx - 24, 244), (bx + sgn * 3, 158), (bx + 30, 240)], PINK)
    # head
    ellipse(402, 322, 154, 130, INK)
    ellipse(402, 318, 147, 124, ORANGE)
    ellipse(402, 250, 120, 62, (244, 164, 84), 0.7)
    # white blaze + muzzle
    polygon([(382, 208), (422, 208), (430, 330), (374, 330)], CREAM)
    ellipse(402, 382, 102, 72, CREAM)
    ellipse(316, 372, 44, 40, CREAM, 0.85)
    ellipse(488, 372, 44, 40, CREAM, 0.85)
    # cheek blush
    ellipse(296, 356, 26, 15, PINK, 0.65)
    ellipse(508, 356, 26, 15, PINK, 0.65)
    # happy closed-ish eyes looking right, with shine
    for ex in (340, 464):
        ellipse(ex, 318, 17, 23, INK)
        circle(ex + 6, 309, 6, (255, 255, 255))
        circle(ex - 5, 326, 3.5, (255, 255, 255))
    arc(340, 292, 26, 14, math.pi * 1.15, math.pi * 1.85, 6, ORANGE_D)
    arc(464, 292, 26, 14, math.pi * 1.15, math.pi * 1.85, 6, ORANGE_D)
    # nose + slurping mouth
    ellipse(402, 362, 26, 18, INK)
    ellipse(393, 355, 9, 5, (120, 126, 160))
    ellipse(414, 404, 30, 24, INK)
    ellipse(414, 412, 20, 13, (150, 44, 64))
    ellipse(414, 428, 17, 10, PINK)
    arc(372, 392, 22, 16, math.pi * 0.1, math.pi * 0.9, 5, ORANGE_D)
    # collar ring
    ellipse(402, 474, 114, 28, INK)
    ellipse(402, 470, 108, 24, SUIT_SH)
    ellipse(402, 466, 108, 20, SUIT)
    arc(402, 470, 108, 24, math.pi * 0.05, math.pi * 0.95, 8, RED)
    # glass helmet over everything above the collar
    circle(402, 306, 196, GLASS, 0.13)
    arc(402, 306, 196, 196, 0, math.pi * 2, 10, (210, 236, 252), 0.9)
    arc(402, 306, 196, 196, math.pi * 1.05, math.pi * 1.55, 16,
        (255, 255, 255), 0.75)
    arc(402, 306, 168, 168, math.pi * 1.12, math.pi * 1.42, 8,
        (255, 255, 255), 0.55)
    circle(560, 190, 10, (255, 255, 255), 0.8)


def ramen():
    bx, by = 752, 478  # bowl centre
    # lifted noodle bundle + strands to the mouth (drawn before bowl rim)
    lift = (756, 368)
    mouth = (428, 402)
    for k in range(6):
        off = (k - 2.5) * 7
        pts = []
        for i in range(41):
            t = i / 40
            x = mouth[0] + (lift[0] - mouth[0]) * t
            y = mouth[1] + (lift[1] - mouth[1]) * t \
                + math.sin(t * math.pi) * 34 + math.sin(t * 22 + k * 1.7) * 5
            pts.append((x, y + off * math.sin(t * math.pi)))
        polyline(pts, 6.5, NOODLE_D)
        polyline([(x, y - 1.6) for x, y in pts], 3.6, NOODLE)
    for k in range(6):
        off = (k - 2.5) * 9
        pts = []
        for i in range(31):
            t = i / 30
            x = lift[0] + off + math.sin(t * 9 + k * 2.1) * 10 * t
            y = lift[1] + (by - 18 - lift[1]) * t
            pts.append((x, y))
        polyline(pts, 6.5, NOODLE_D)
        polyline([(x - 1.4, y) for x, y in pts], 3.6, NOODLE)
    # bowl body
    body = []
    for i in range(41):
        a = math.pi * i / 40
        body.append((bx + 142 * math.cos(a), by + 118 * math.sin(a)))
    polygon([(bx - 142, by)] + body + [(bx + 142, by)], INK)
    body = []
    for i in range(41):
        a = math.pi * i / 40
        body.append((bx + 134 * math.cos(a), by + 110 * math.sin(a)))
    polygon([(bx - 134, by)] + body + [(bx + 134, by)], BOWL)
    band = []
    for i in range(41):
        a = math.pi * (0.12 + 0.76 * i / 40)
        band.append((bx + 128 * math.cos(a), by + 104 * math.sin(a)))
    polyline(band, 12, GOLD)
    for i in range(7):
        a = math.pi * (0.2 + 0.6 * i / 6)
        circle(bx + 112 * math.cos(a), by + 92 * math.sin(a), 7, CREAM, 0.9)
    ellipse(bx, by + 112, 52, 12, BOWL_D)
    # broth + toppings
    ellipse(bx, by, 142, 40, INK)
    ellipse(bx, by - 2, 134, 35, BROTH)
    ellipse(bx - 30, by - 6, 84, 24, (248, 168, 76))
    for cx, cy, rx in ((bx - 70, by - 8, 34), (bx + 6, by - 14, 40),
                       (bx + 66, by - 6, 30)):
        arc(cx, cy, rx, 13, math.pi, math.pi * 2, 7, NOODLE)
        arc(cx, cy + 6, rx * 0.7, 9, math.pi, math.pi * 2, 6, NOODLE_D)
    # egg half
    ellipse(bx - 48, by - 18, 30, 20, CREAM)
    circle(bx - 48, by - 20, 12, GOLD)
    circle(bx - 52, by - 24, 4, (255, 230, 150))
    # narutomaki
    circle(bx + 88, by - 14, 20, CREAM)
    arc(bx + 88, by - 14, 12, 12, 0, math.pi * 3.4, 5, PINK)
    # spring onion bits in the bowl
    rng = Rng(777)
    for _ in range(16):
        x = bx - 110 + rng.next() * 220
        y = by - 26 + rng.next() * 34
        circle(x, y, 4.5, (84, 196, 96))
        circle(x, y, 2.2, (190, 240, 170))
    # chopsticks from glove to the lifted bundle
    line(640, 470, 772, 352, 10, INK)
    line(640, 470, 772, 352, 6, BROWN)
    line(652, 488, 786, 382, 10, INK)
    line(652, 488, 786, 382, 6, (150, 98, 54))
    # glove over chopstick ends
    circle(640, 472, 36, INK)
    circle(640, 468, 32, SUIT)
    for dx in (-14, 2, 18):
        line(640 + dx, 446, 640 + dx - 4, 470, 4, SUIT_DK)
    # floating broth droplets + onion rings (zero gravity)
    for x, y, r in ((596, 356, 13), (540, 300, 9), (872, 392, 11),
                    (918, 486, 8), (660, 262, 8), (500, 470, 10),
                    (856, 300, 7)):
        circle(x, y, r, BROTH, 0.92)
        circle(x - r * 0.35, y - r * 0.35, r * 0.32, (255, 224, 170))
    for x, y in ((576, 420), (902, 430), (700, 196)):
        arc(x, y, 11, 11, 0, math.pi * 2, 5, (84, 196, 96))
    # floating spoon
    line(896, 566, 952, 622, 9, SUIT_DK)
    ellipse(884, 552, 24, 17, SUIT_SH)
    ellipse(884, 550, 17, 11, (226, 234, 246))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * IW * 3
        r1 = (2 * y + 1) * IW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[j + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[j + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
    return bytes(out)


def png_bytes(rgb):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body
                + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    background()
    corgi()
    ramen()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        targets = [os.path.join(out_dir, n)
                   for n in ("image.png", "output.png", "result.png")]
        for path in targets:
            with open(path, "wb") as f:
                f.write(data)
            os.chmod(path, 0o644)
        print("wrote %s (%d bytes)" % (targets[0], len(data)))
    except OSError:
        with open("image.png", "wb") as f:
            f.write(data)
        print("wrote image.png (%d bytes)" % len(data))


if __name__ == "__main__":
    main()
