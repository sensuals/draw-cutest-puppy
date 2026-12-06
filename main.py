#!/usr/bin/env python3
"""Draw the Cutest Puppy: one original puppy picture, drawn with code.

Pure standard library. Renders a chibi puppy (huge head, floppy ears, one
ear flipped up under a pastel bow, both front paws raised with toe beans
showing, tiny tongue out) with span-filled shapes at 2x, downsamples for
smooth edges, and writes /output/entry.png. Deterministic: no randomness,
no clock, no network.
"""

import math
import os
import struct
import zlib

S = 2            # supersampling factor
W = H = 1024     # final image size
CW, CH = W * S, H * S

# palette (warm, soft, readable at small sizes)
CREAM_TOP = (255, 243, 224)
PEACH_BOT = (255, 214, 178)
HALO = (255, 233, 201)
DOT = (255, 226, 190)
FUR = (246, 193, 119)        # golden puppy fur
FUR_LIGHT = (252, 219, 166)
CREAM = (255, 241, 214)      # muzzle / belly / paws
CARAMEL = (201, 138, 76)     # ears, tail
CARAMEL_DK = (166, 106, 54)
OUTLINE = (122, 79, 48)      # soft brown outline
INK = (58, 35, 32)           # eyes / nose
IRIS = (110, 66, 38)
PINK = (244, 143, 160)
PINK_SOFT = (250, 183, 190)
BOW = (142, 202, 230)
BOW_DK = (84, 143, 187)
LEAF = (120, 178, 110)
GOLD = (250, 200, 90)
WHITE = (255, 255, 255)

canvas = [bytearray(CW * 3) for _ in range(CH)]


def _span(y, x0, x1, color):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0:
        return
    canvas[y][x0 * 3:x1 * 3] = bytes(color) * (x1 - x0)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry) + 1
    for y in range(y0, y1):
        t = (y - cy) / ry
        if t < -1 or t > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx) + 1, color)


def ellipse_rot(cx, cy, rx, ry, deg, color):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    ext = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    ey = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    A = (c / rx) ** 2 + (s / ry) ** 2
    for y in range(int(cy - ey), int(cy + ey) + 1):
        dy = y - cy
        B = 2 * dy * c * s * (1 / rx ** 2 - 1 / ry ** 2)
        C = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        r = math.sqrt(disc)
        _span(y, int(cx + (-B - r) / (2 * A)), int(cx + (-B + r) / (2 * A)) + 1, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(y, int(nodes[i]), int(nodes[i + 1]) + 1, color)


def thick_line(x1, y1, x2, y2, width, color):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / (width / 3)))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) / 3))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + rx * math.cos(t), cy + ry * math.sin(t), width / 2, color)


def alpha_ellipse(cx, cy, rx, ry, color, alpha):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if y < 0 or y >= CH:
            continue
        t = (y - cy) / ry
        if t < -1 or t > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        row = canvas[y]
        for x in range(max(0, int(cx - dx)), min(CW, int(cx + dx) + 1)):
            i = x * 3
            row[i] = int(row[i] * (1 - alpha) + color[0] * alpha)
            row[i + 1] = int(row[i + 1] * (1 - alpha) + color[1] * alpha)
            row[i + 2] = int(row[i + 2] * (1 - alpha) + color[2] * alpha)


def outlined_ellipse(cx, cy, rx, ry, color, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, OUTLINE)
    ellipse(cx, cy, rx, ry, color)


def outlined_rot(cx, cy, rx, ry, deg, color, ow=7):
    ellipse_rot(cx, cy, rx + ow, ry + ow, deg, OUTLINE)
    ellipse_rot(cx, cy, rx, ry, deg, color)


def star(cx, cy, r, color):
    pts = []
    for i in range(8):
        ang = math.radians(i * 45)
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color)


def heart(cx, cy, s, color):
    circle(cx - s * 0.52, cy - s * 0.18, s * 0.56, color)
    circle(cx + s * 0.52, cy - s * 0.18, s * 0.56, color)
    polygon([(cx - s, cy - s * 0.05), (cx + s, cy - s * 0.05),
             (cx, cy + s * 1.15)], color)


def flower(cx, cy, petal, center):
    for i in range(5):
        ang = math.radians(i * 72 - 90)
        circle(cx + 16 * math.cos(ang), cy + 16 * math.sin(ang), 13, petal)
    circle(cx, cy, 10, center)


def background():
    for y in range(CH):
        t = y / CH
        col = tuple(int(CREAM_TOP[i] + (PEACH_BOT[i] - CREAM_TOP[i]) * t) for i in range(3))
        _span(y, 0, CW, col)
    ellipse(512, 430, 400, 370, HALO)
    ellipse(512, 430, 330, 305, (255, 238, 210))
    for i in range(46):
        x = (i * 173) % 1024
        y = (i * 269) % 1024
        if math.hypot(x - 512, y - 430) > 360:
            circle(x, y, 7, DOT)
    alpha_ellipse(512, 905, 310, 42, (196, 138, 84), 0.35)
    for sx, sy, sr in ((150, 210, 20), (880, 180, 16), (905, 420, 13), (105, 470, 12)):
        star(sx, sy, sr, GOLD)


def puppy():
    # ears first: left floppy, right flipped up
    outlined_rot(150, 470, 105, 230, 14, CARAMEL, 9)
    ellipse_rot(142, 500, 54, 150, 14, PINK_SOFT)
    outlined_rot(884, 300, 100, 170, -40, CARAMEL, 9)
    ellipse_rot(874, 310, 56, 112, -40, PINK_SOFT)

    # body hint at the bottom
    outlined_ellipse(512, 960, 300, 190, FUR, 9)
    ellipse(512, 985, 190, 130, CREAM)

    # head filling the frame
    outlined_ellipse(512, 478, 362, 322, FUR, 10)
    for fx, fy in ((168, 590), (190, 655), (856, 590), (834, 655)):
        circle(fx, fy, 50, FUR)
    # caramel spot over the left eye
    alpha_ellipse(368, 462, 108, 124, CARAMEL, 0.35)
    # cowlick
    for tx, ty, tr in ((464, 150, 30), (512, 134, 34), (560, 150, 30)):
        circle(tx, ty, tr, FUR)
    arc(512, 172, 68, 38, 200, 340, 10, CARAMEL_DK)
    alpha_ellipse(512, 738, 280, 54, CARAMEL, 0.10)

    # muzzle
    ellipse(512, 618, 178, 112, CREAM)
    ellipse(512, 576, 60, 43, INK)
    ellipse(494, 562, 17, 10, (150, 118, 110))
    arc(476, 618, 38, 28, 15, 165, 8, INK)
    arc(548, 618, 38, 28, 15, 165, 8, INK)
    outlined_ellipse(556, 678, 27, 37, PINK, 5)
    thick_line(556, 656, 556, 692, 5, (214, 110, 128))

    # eyes
    for ex in (366, 658):
        ellipse(ex, 478, 74, 92, INK)
        ellipse(ex, 502, 54, 60, IRIS)
        ellipse(ex, 486, 42, 54, INK)
        circle(ex - 22, 444, 22, WHITE)
        circle(ex + 20, 514, 10, WHITE)
        arc(ex, 468, 76, 94, 195, 345, 11, INK)
        thick_line(ex - 64, 430, ex - 84, 412, 8, INK)
        thick_line(ex + 64, 430, ex + 84, 412, 8, INK)
    arc(366, 382, 58, 31, 200, 335, 10, CARAMEL_DK)
    arc(658, 382, 58, 31, 205, 340, 10, CARAMEL_DK)

    # blush + floating hearts
    alpha_ellipse(268, 618, 70, 37, PINK, 0.55)
    alpha_ellipse(756, 618, 70, 37, PINK, 0.55)
    heart(96, 300, 19, PINK_SOFT)
    heart(934, 520, 16, PINK_SOFT)
    heart(110, 700, 13, PINK_SOFT)

    # blue bow on the flipped ear
    outlined_rot(742, 196, 54, 35, -16, BOW, 7)
    outlined_rot(850, 196, 54, 35, 16, BOW, 7)
    circle(796, 198, 22, BOW_DK)
    circle(796, 198, 17, BOW)
    for dx, dy in ((736, 192), (856, 192), (796, 198)):
        circle(dx, dy, 6, WHITE)

    # coral collar + heart tag along the bottom of the chin
    arc(512, 726, 215, 110, 18, 162, 40, OUTLINE)
    arc(512, 726, 215, 110, 18, 162, 30, (244, 114, 114))
    heart(512, 824, 24, OUTLINE)
    heart(512, 822, 20, GOLD)

    # both paws up at the lower corners, toe beans showing
    for px, flip in ((196, -1), (828, 1)):
        thick_line(px - flip * 30, 1010, px, 880, 76, OUTLINE)
        thick_line(px - flip * 30, 1010, px, 880, 62, FUR)
        outlined_ellipse(px, 838, 68, 74, CREAM, 8)
        ellipse(px, 858, 30, 23, PINK)
        for bx, by in ((px - 38, 812), (px, 800), (px + 38, 812)):
            circle(bx, by, 12, PINK)


def foreground():
    for gx in (150, 235, 800, 892):
        arc(gx, 968, 19, 26, 215, 325, 6, LEAF)
    flower(178, 918, PINK_SOFT, GOLD)
    flower(852, 928, (255, 214, 120), (240, 150, 90))
    flower(118, 852, (255, 255, 255), GOLD)


def downsample():
    out = []
    for y in range(H):
        r0, r1 = canvas[2 * y], canvas[2 * y + 1]
        row = bytearray(W * 3)
        for x in range(W):
            i, j = x * 6, x * 3
            row[j] = (r0[i] + r0[i + 3] + r1[i] + r1[i + 3]) >> 2
            row[j + 1] = (r0[i + 1] + r0[i + 4] + r1[i + 1] + r1[i + 4]) >> 2
            row[j + 2] = (r0[i + 2] + r0[i + 5] + r1[i + 2] + r1[i + 5]) >> 2
        out.append(bytes(row))
    return out


def write_png(rows, path):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    background()
    puppy()
    foreground()
    rows = downsample()
    os.makedirs("/output", exist_ok=True)
    write_png(rows, "/output/entry.png")


if __name__ == "__main__":
    main()
