#!/usr/bin/env python3
"""Draw the Cutest Puppy: one original puppy picture, drawn with code.

Pure standard library. Renders a chibi puppy (huge head filling the frame
with a curious head tilt, cream blaze and a solid caramel eye patch,
soft shaded fur and gradient irises with sparkle highlights, one ear
flipped up with a big teal bow, both paws holding one big heart up to
the viewer with the near paw oversized toward the viewer, an open happy
smile with the tongue resting inside, sitting body with readable feet and a tail
curling up beside it) over a soft mint vignetted backdrop, with
span-filled shapes at 2x, downsamples for smooth edges, and writes
/output/entry.png. Deterministic: no randomness, no clock, no network.
"""

import math
import os
import struct
import sys
import zlib

S = 2            # supersampling factor
W = H = 1024     # final image size
CW, CH = W * S, H * S

# palette (soft mint backdrop so the warm golden fur pops at small sizes;
# mint is the complement of the pink heart, so both read instantly)
MINT_TOP = (196, 238, 214)
MINT_BOT = (138, 214, 182)
HALO = (255, 250, 222)
DOT = (232, 250, 238)
FUR = (248, 196, 116)        # golden puppy fur
FUR_LIGHT = (252, 219, 166)
FUR_SHADOW = (224, 164, 88)  # cheek tuft strokes, haunch creases
CREAM = (255, 243, 216)      # muzzle / belly / paws / blaze
SPOT = (186, 112, 52)        # solid caramel eye patch
CARAMEL = (196, 126, 62)     # ears, tail
CARAMEL_DK = (156, 94, 44)
OUTLINE = (110, 66, 36)      # deeper brown outline for contrast
INK = (52, 30, 28)           # eyes / nose
IRIS = (110, 66, 38)
IRIS_LIGHT = (160, 102, 56)  # upper iris gradient step
MOUTH = (98, 46, 42)         # open smile interior
TONGUE = (246, 140, 156)
TONGUE_DK = (214, 110, 128)
PINK = (242, 128, 148)
PINK_SOFT = (250, 183, 190)
BOW = (16, 172, 184)         # saturated teal: pops against gold fur and pink heart
BOW_DK = (8, 118, 134)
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


def alpha_rot(cx, cy, rx, ry, deg, color, alpha):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    th = math.radians(deg)
    c, s = math.cos(th), math.sin(th)
    ey = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    A = (c / rx) ** 2 + (s / ry) ** 2
    keep = 1 - alpha
    for y in range(int(cy - ey), int(cy + ey) + 1):
        if y < 0 or y >= CH:
            continue
        dy = y - cy
        B = 2 * dy * c * s * (1 / rx ** 2 - 1 / ry ** 2)
        C = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
        disc = B * B - 4 * A * C
        if disc < 0:
            continue
        r = math.sqrt(disc)
        row = canvas[y]
        for x in range(max(0, int(cx + (-B - r) / (2 * A))),
                       min(CW, int(cx + (-B + r) / (2 * A)) + 1)):
            i = x * 3
            row[i] = int(row[i] * keep + color[0] * alpha)
            row[i + 1] = int(row[i + 1] * keep + color[1] * alpha)
            row[i + 2] = int(row[i + 2] * keep + color[2] * alpha)


def outlined_ellipse(cx, cy, rx, ry, color, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, OUTLINE)
    ellipse(cx, cy, rx, ry, color)


def outlined_rot(cx, cy, rx, ry, deg, color, ow=7):
    ellipse_rot(cx, cy, rx + ow, ry + ow, deg, OUTLINE)
    ellipse_rot(cx, cy, rx, ry, deg, color)


# curious head tilt: every face feature is rigidly rotated about the head
# centre by TILT degrees, so the eye line, blaze, muzzle and tongue all
# lean together and the tilt reads even at 256px
HCX, HCY = 512, 478
TILT = -7.0
_TC, _TS = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))


def R(x, y):
    dx, dy = x - HCX, y - HCY
    return (HCX + dx * _TC - dy * _TS, HCY + dx * _TS + dy * _TC)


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


def shade_head():
    # soft 3D-style light over the fur: a smooth glow from the upper left
    # and a gentle shadow toward the chin, baked per pixel so no banding
    # steps appear. Runs after the head and cheeks are drawn, before the
    # patch, blaze and features, so only fur is shaded.
    cheeks = ((158, 602, 54), (176, 672, 56), (208, 728, 44),
              (866, 554, 54), (848, 624, 56), (816, 684, 44))
    x0, x1 = int(100 * S), int(925 * S)
    y0, y1 = int(130 * S), int(815 * S)
    # shade in 2x2 blocks: the canvas is supersampled 2x, so block-level
    # factors stay smooth after downsampling and run four times faster
    for y in range(y0, y1, 2):
        py = y / S
        for x in range(x0, x1, 2):
            px = x / S
            # inverse-rotate into head-local coordinates
            dx, dy = px - HCX, py - HCY
            lx = HCX + dx * _TC + dy * _TS
            ly = HCY - dx * _TS + dy * _TC
            inside = ((lx - 512) / 362) ** 2 + ((ly - 478) / 322) ** 2 <= 1.0
            if not inside:
                for fx, fy, fr in cheeks:
                    if (px - fx) ** 2 + (py - fy) ** 2 <= fr * fr:
                        inside = True
                        break
            if not inside:
                continue
            d2 = ((lx - 392) / 390) ** 2 + ((ly - 296) / 350) ** 2
            glow = 1.0 - d2
            if glow < 0:
                glow = 0.0
            bs = (ly - 548) / 252
            bs = 0.0 if bs < 0 else (1.0 if bs > 1 else bs)
            f = 1.0 + 0.14 * glow - 0.17 * bs * bs
            for yy in (y, y + 1):
                if yy >= CH:
                    continue
                row = canvas[yy]
                for xx in (x, x + 1):
                    i = xx * 3
                    row[i] = min(255, int(row[i] * f))
                    row[i + 1] = min(255, int(row[i + 1] * f))
                    row[i + 2] = min(255, int(row[i + 2] * f))


def tail():
    # tail curling up beside the body on the viewer's right: a tapered
    # curve whose base tucks behind the torso, ending in a cream tip,
    # so the anatomy reads instead of a stuck-on oval
    p0, p1, p2 = (752, 1012), (940, 1018), (966, 896)
    pts = []
    for i in range(25):
        t = i / 24
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y, 37 - 16 * t))
    for x, y, r in pts:
        circle(x, y, r + 7, OUTLINE)
    for x, y, r in pts:
        circle(x, y, r, CARAMEL)
    for x, y, r in pts:
        if y < 940:
            circle(x, y, r * 0.94, CREAM)


def background():
    # vertical mint gradient with a smooth radial vignette baked in:
    # corners deepen toward a rich teal-green so the face stays the hero
    cx, cy = CW / 2, CH / 2
    maxd2 = cx * cx + cy * cy
    dark = (52, 122, 102)
    for y in range(CH):
        t = y / CH
        br = MINT_TOP[0] + (MINT_BOT[0] - MINT_TOP[0]) * t
        bg_ = MINT_TOP[1] + (MINT_BOT[1] - MINT_TOP[1]) * t
        bb = MINT_TOP[2] + (MINT_BOT[2] - MINT_TOP[2]) * t
        dy2 = (y - cy) * (y - cy)
        row = canvas[y]
        for x in range(CW):
            d2 = ((x - cx) * (x - cx) + dy2) / maxd2
            v = d2 * d2 * 0.40
            i = x * 3
            row[i] = int(br + (dark[0] - br) * v)
            row[i + 1] = int(bg_ + (dark[1] - bg_) * v)
            row[i + 2] = int(bb + (dark[2] - bb) * v)
    # pale halo disc behind the head for instant silhouette separation
    ellipse(512, 440, 410, 378, HALO)
    ellipse(512, 440, 338, 310, (255, 254, 240))
    for i in range(30):
        x = (i * 173) % 1024
        y = (i * 269) % 1024
        if math.hypot(x - 512, y - 430) > 380:
            circle(x, y, 7, DOT)
    # soft ground shadow under the sitting body (no grass band)
    alpha_ellipse(512, 972, 330, 46, (38, 110, 88), 0.38)
    alpha_ellipse(512, 962, 240, 32, (38, 110, 88), 0.30)
    for sx, sy, sr in ((150, 210, 20), (905, 420, 13), (105, 470, 12)):
        star(sx, sy, sr, GOLD)
    # only three drifting petals, placed on open mint so none hides
    # behind an ear: decoration stays quiet behind the hero
    for px, py, pd in ((64, 262, 30), (958, 612, -25), (80, 852, 55)):
        ellipse_rot(px, py, 17, 9, pd, (255, 198, 186))


def puppy():
    # small sun with rays and a cloud: quiet scene dressing that stays
    # behind the two icons (bow and heart)
    star(104, 104, 62, (255, 196, 84))
    alpha_ellipse(104, 104, 46, 46, (255, 214, 110), 0.45)
    circle(104, 104, 34, (255, 206, 92))
    ellipse(856, 76, 66, 22, WHITE)
    ellipse(900, 65, 46, 18, WHITE)
    ellipse(812, 69, 40, 17, WHITE)

    # ears first, strongly asymmetric for the tilt: the low-side ear
    # (viewer left) droops lower and longer, the high-side ear flips up
    outlined_rot(142, 528, 105, 262, 18, CARAMEL, 9)
    ellipse_rot(134, 562, 54, 176, 18, PINK_SOFT)
    outlined_rot(892, 258, 98, 158, -52, CARAMEL, 9)
    ellipse_rot(882, 268, 54, 102, -52, PINK_SOFT)
    # soft shadow where the ears meet the head, plus a gentle inner-ear
    # shade so the ears read as folded forms rather than flat ovals
    ex, ey = R(248, 478)
    alpha_ellipse(ex, ey, 56, 142, CARAMEL_DK, 0.16)
    ex, ey = R(798, 402)
    alpha_ellipse(ex, ey, 52, 108, CARAMEL_DK, 0.14)
    alpha_rot(128, 650, 44, 90, 18, (214, 132, 140), 0.35)
    alpha_rot(138, 706, 72, 84, 18, CARAMEL_DK, 0.20)
    alpha_rot(924, 306, 62, 62, -52, CARAMEL_DK, 0.16)

    # sitting body: tail behind, torso, cream belly, the near forearm
    # tucked behind the right foot, two haunches set off by crease
    # lines, and forward-facing feet resting on the soft ground shadow
    tail()
    outlined_ellipse(512, 922, 308, 196, FUR, 9)
    ellipse(512, 952, 196, 138, CREAM)
    thick_line(702, 996, 644, 930, 102, OUTLINE)
    thick_line(702, 996, 644, 930, 86, FUR)
    outlined_ellipse(252, 940, 118, 96, FUR, 8)
    outlined_ellipse(772, 940, 118, 96, FUR, 8)
    arc(252, 944, 102, 80, -52, 52, 6, FUR_SHADOW)
    arc(772, 944, 102, 80, 128, 232, 6, FUR_SHADOW)
    alpha_ellipse(252, 982, 92, 38, CARAMEL_DK, 0.12)
    alpha_ellipse(772, 982, 92, 38, CARAMEL_DK, 0.12)
    # feet: soles facing the viewer in the same paw language as the
    # held-heart paws (three toe beans over a pad), angled slightly
    # outward, so the sitting pose reads at a glance
    outlined_rot(232, 966, 82, 50, -8, CREAM, 7)
    outlined_rot(798, 966, 82, 50, 8, CREAM, 7)
    ellipse(230, 980, 24, 14, PINK)
    ellipse(800, 980, 24, 14, PINK)
    for bx, by in ((200, 952), (232, 944), (264, 952),
                   (766, 952), (798, 944), (830, 952)):
        circle(bx, by, 8, PINK)

    # head filling the frame, silhouette itself tilted with the face
    outlined_rot(HCX, HCY, 362, 322, TILT, FUR, 10)
    # extra-fluffy cheeks: three scallops per side, low side dropped
    for fx, fy, fr in ((158, 602, 54), (176, 672, 56), (208, 728, 44),
                       (866, 554, 54), (848, 624, 56), (816, 684, 44)):
        circle(fx, fy, fr, FUR)
    shade_head()
    # solid caramel patch over the left eye: reads as a marking at a glance
    px, py = R(368, 458)
    ellipse_rot(px, py, 112, 128, TILT, SPOT)
    ellipse_rot(px, py, 96, 112, TILT, (196, 122, 58))
    # cream blaze down the forehead into the muzzle: instant face pattern
    for bx, by, brx, bry in ((512, 330, 52, 120), (512, 440, 66, 110),
                             (512, 540, 92, 90)):
        qx, qy = R(bx, by)
        ellipse_rot(qx, qy, brx, bry, TILT, CREAM)
    # cowlick, leaning with the tilt
    for tx, ty, tr in ((464, 150, 30), (512, 134, 34), (560, 150, 30)):
        qx, qy = R(tx, ty)
        circle(qx, qy, tr, FUR)
    qx, qy = R(512, 172)
    arc(qx, qy, 68, 38, 200 + TILT, 340 + TILT, 10, CARAMEL_DK)
    # soft fur tuft strokes on the cheeks: quiet craft detail at full
    # size that vanishes harmlessly at 256px
    arc(214, 656, 32, 22, 105, 255, 4, (236, 182, 106))
    arc(226, 706, 26, 17, 105, 255, 4, (236, 182, 106))
    arc(810, 608, 32, 22, -75, 75, 4, (236, 182, 106))
    arc(798, 658, 26, 17, -75, 75, 4, (236, 182, 106))
    qx, qy = R(512, 738)
    alpha_ellipse(qx, qy, 280, 54, CARAMEL_DK, 0.16)

    # muzzle, nose and mouth all rotated with the head; the open
    # smile is sized to stay readable at 256px: dark mouth, one tiny
    # tooth, tongue resting inside the lower half
    mx, my = R(512, 618)
    ellipse_rot(mx, my, 178, 112, TILT, CREAM)
    nx, ny = R(512, 576)
    ellipse_rot(nx, ny, 60, 43, TILT, INK)
    hx, hy = R(494, 562)
    ellipse_rot(hx, hy, 17, 10, TILT, (150, 118, 110))
    qx, qy = R(512, 662)
    ellipse_rot(qx, qy, 66, 47, TILT, MOUTH)
    qx, qy = R(512, 632)
    ellipse_rot(qx, qy, 70, 26, TILT, CREAM)
    qx, qy = R(486, 648)
    ellipse_rot(qx, qy, 13, 12, TILT, WHITE)
    qx, qy = R(512, 685)
    ellipse_rot(qx, qy, 38, 24, TILT, TONGUE)
    t1x, t1y = R(512, 668)
    t2x, t2y = R(512, 695)
    thick_line(t1x, t1y, t2x, t2y, 4, TONGUE_DK)
    qx, qy = R(512, 654)
    arc(qx, qy, 68, 47, 15 + TILT, 165 + TILT, 7, INK)
    c1x, c1y = R(446, 656)
    c2x, c2y = R(429, 639)
    thick_line(c1x, c1y, c2x, c2y, 6, INK)
    c1x, c1y = R(578, 656)
    c2x, c2y = R(595, 639)
    thick_line(c1x, c1y, c2x, c2y, 6, INK)

    # giant sparkle eyes with gradient irises, centres and shapes
    # rotated with the head so the eye line visibly slopes (low side
    # down, high side up)
    for ex in (366, 658):
        cx, cy = R(ex, 478)
        ellipse_rot(cx, cy, 74, 92, TILT, INK)
        ix, iy = R(ex, 502)
        ellipse_rot(ix, iy, 54, 60, TILT, IRIS)
        ix, iy = R(ex, 478)
        ellipse_rot(ix, iy, 46, 50, TILT, IRIS_LIGHT)
        jx, jy = R(ex, 490)
        ellipse_rot(jx, jy, 42, 54, TILT, INK)
        wx, wy = R(ex - 22, 444)
        circle(wx, wy, 22, WHITE)
        wx, wy = R(ex + 20, 514)
        circle(wx, wy, 10, WHITE)
        wx, wy = R(ex + 28, 432)
        star(wx, wy, 11, WHITE)
        gx, gy = R(ex - 8, 540)
        alpha_ellipse(gx, gy, 26, 14, (255, 210, 170), 0.22)
        lx, ly = R(ex, 468)
        arc(lx, ly, 76, 94, 195 + TILT, 345 + TILT, 11, INK)
        for ox1, oy1, ox2, oy2 in ((-64, 430, -84, 412), (64, 430, 84, 412)):
            ax1, ay1 = R(ex + ox1, oy1)
            ax2, ay2 = R(ex + ox2, oy2)
            thick_line(ax1, ay1, ax2, ay2, 8, INK)
    # asymmetric brows: high-side brow raised, low-side brow soft
    bx, by = R(366, 378)
    arc(bx, by, 58, 31, 200 + TILT, 335 + TILT, 10, CARAMEL_DK)
    bx, by = R(658, 362)
    arc(bx, by, 58, 31, 205 + TILT, 340 + TILT, 10, CARAMEL_DK)

    # blush follows the tilt; no floating hearts anywhere, so the one
    # held heart stays the only heart in the picture
    bx, by = R(268, 618)
    alpha_ellipse(bx, by, 72, 38, PINK, 0.68)
    bx, by = R(756, 618)
    alpha_ellipse(bx, by, 72, 38, PINK, 0.68)

    # iconic head element: a big saturated teal bow on the flipped ear,
    # tipped with the head tilt, with a soft shade under each loop so
    # it reads as ribbon rather than a flat sticker
    outlined_rot(712, 176, 102, 64, -30, BOW, 9)
    outlined_rot(888, 194, 102, 64, 4, BOW, 9)
    alpha_rot(716, 200, 84, 40, -30, BOW_DK, 0.38)
    alpha_rot(890, 218, 84, 40, 4, BOW_DK, 0.38)
    alpha_rot(700, 152, 70, 30, -30, WHITE, 0.20)
    alpha_rot(882, 172, 70, 30, 4, WHITE, 0.20)
    arc(758, 192, 27, 17, -55, 85, 5, BOW_DK)
    arc(850, 198, 27, 17, 95, 235, 5, BOW_DK)
    circle(802, 188, 37, BOW_DK)
    circle(802, 188, 30, BOW)
    for dx, dy in ((700, 164), (896, 188), (802, 188)):
        circle(dx, dy, 10, WHITE)

    # no collar here: the held heart is the chest feature, clean at small sizes

    # the heart, raised until its right lobe nearly touches the tongue:
    # the single gag focus of the picture, clean, with no flower or
    # small hearts competing with it
    heart(495, 834, 142, OUTLINE)
    heart(495, 830, 132, (240, 96, 122))
    ellipse(448, 782, 32, 18, (255, 188, 198))
    circle(470, 764, 9, (255, 214, 222))
    # far paw grips the heart's left edge, half on the heart, half off
    outlined_ellipse(368, 854, 62, 68, CREAM, 8)
    ellipse(362, 878, 28, 21, PINK)
    for bx, by in ((334, 830), (366, 818), (400, 830)):
        circle(bx, by, 11, PINK)
    # hero paw: ~1.5x the far paw, gripping the heart's lower-right
    # edge, its bottom reaching the frame's lower edge so it reads as
    # closest to the viewer; toe beans scaled up with it
    outlined_ellipse(628, 910, 94, 100, CREAM, 9)
    ellipse(636, 944, 44, 32, PINK)
    for bx, by in ((576, 874), (630, 858), (684, 874)):
        circle(bx, by, 17, PINK)


def foreground():
    # quiet foreground: one tiny grass tuft at the bottom-left corner
    # (the tail owns the bottom-right), nothing else competes with
    # the face, bow and heart
    arc(96, 1002, 20, 24, 215, 325, 6, LEAF)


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
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    write_png(rows, out)


if __name__ == "__main__":
    main()
