#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry: a hand-coded illustration of a tiny
orange kitten, drawn pixel by pixel with the standard library only.

The scene is rendered at twice the final size and box-downsampled, which
gives soft anti-aliased edges without any image library.  Everything is
deterministic: same code, same PNG bytes, every run.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024           # final size required by the gate
CW = CH = W * SS       # canvas size while drawing

# palette -----------------------------------------------------------------
CREAM = (255, 243, 222)
PEACH = (255, 214, 178)
ROSE = (250, 183, 168)
SKY = (183, 226, 232)
MINT = (178, 224, 196)
GRASS = (140, 205, 150)
GRASS_D = (104, 183, 124)
ORANGE = (247, 154, 62)
ORANGE_L = (255, 184, 96)
ORANGE_D = (224, 112, 38)
CREAM_FUR = (255, 240, 214)
PINK = (248, 150, 164)
PINK_D = (232, 104, 128)
BROWN = (94, 58, 40)
EYE = (38, 110, 118)
EYE_L = (96, 196, 190)
WHITE = (255, 255, 255)
YARN = (240, 110, 140)
YARN_D = (205, 72, 108)
GOLD = (252, 199, 84)

canvas = bytearray(CW * CH * 3)


def blend(x, y, color, alpha):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        if alpha >= 1.0:
            canvas[i], canvas[i + 1], canvas[i + 2] = color
        elif alpha > 0.0:
            keep = 1.0 - alpha
            canvas[i] = int(canvas[i] * keep + color[0] * alpha)
            canvas[i + 1] = int(canvas[i + 1] * keep + color[1] * alpha)
            canvas[i + 2] = int(canvas[i + 2] * keep + color[2] * alpha)


def mix(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t) for k in range(3))


def background():
    """Warm sunrise gradient with a soft glow behind the kitten."""
    for y in range(CH):
        t = y / CH
        if t < 0.62:
            row = mix(SKY, CREAM, t / 0.62)
        else:
            row = mix(CREAM, PEACH, (t - 0.62) / 0.38)
        # gentle banding keeps the PNG small and the look illustrative
        row = tuple((v // 4) * 4 for v in row)
        start = y * CW * 3
        canvas[start:start + CW * 3] = bytes(row) * CW
    # sun glow, upper left
    ellipse(250, 210, 215, 215, (255, 238, 190), 0.30)
    ellipse(250, 210, 150, 150, (255, 244, 205), 0.40)
    ellipse(250, 210, 105, 105, GOLD, 0.85)
    ellipse(250, 210, 88, 88, (255, 222, 130), 1.0)


def ellipse(cx, cy, rx, ry, color, alpha=1.0, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    reach = max(rx, ry) + 2
    x0, x1 = int(cx - reach), int(cx + reach) + 1
    y0, y1 = int(cy - reach), int(cy + reach) + 1
    if not rot:
        for y in range(max(0, y0), min(CH, y1)):
            dy = (y - cy) / ry
            if abs(dy) >= 1.0:
                continue
            span = rx * math.sqrt(1.0 - dy * dy)
            xa, xb = max(0, int(cx - span)), min(CW, int(cx + span) + 1)
            if alpha >= 1.0:
                i = (y * CW + xa) * 3
                canvas[i:i + (xb - xa) * 3] = bytes(color) * (xb - xa)
            else:
                for x in range(xa, xb):
                    blend(x, y, color, alpha)
        return
    cosr, sinr = math.cos(rot), math.sin(rot)
    for y in range(max(0, y0), min(CH, y1)):
        dy = y - cy
        for x in range(max(0, x0), min(CW, x1)):
            dx = x - cx
            if rot:
                u = dx * cosr + dy * sinr
                v = -dx * sinr + dy * cosr
            else:
                u, v = dx, dy
            if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(CW, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


def capsule(x1, y1, x2, y2, radius, color, alpha=1.0):
    x1, y1, x2, y2, r = x1 * SS, y1 * SS, x2 * SS, y2 * SS, radius * SS
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, int(min(y1, y2) - r - 1)), min(CH, int(max(y1, y2) + r + 2))):
        for x in range(max(0, int(min(x1, x2) - r - 1)), min(CW, int(max(x1, x2) + r + 2))):
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / length2))
            px, py = x1 + t * dx, y1 + t * dy
            if (x - px) ** 2 + (y - py) ** 2 <= r * r:
                blend(x, y, color, alpha)


def curve(points, radius, color, alpha=1.0):
    """Thick smooth stroke through control points (Catmull-Rom)."""
    pts = [points[0]] + list(points) + [points[-1]]
    samples = []
    for i in range(len(pts) - 3):
        p0, p1, p2, p3 = pts[i:i + 4]
        for step in range(12):
            t = step / 12
            t2, t3 = t * t, t * t * t
            samples.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in range(2)))
    samples.append(points[-1])
    for a, b in zip(samples, samples[1:]):
        capsule(a[0], a[1], b[0], b[1], radius, color, alpha)


def heart(cx, cy, size, color, alpha=1.0):
    ellipse(cx - size * 0.42, cy - size * 0.25, size * 0.48, size * 0.48, color, alpha)
    ellipse(cx + size * 0.42, cy - size * 0.25, size * 0.48, size * 0.48, color, alpha)
    polygon([(cx - size * 0.86, cy - size * 0.05), (cx + size * 0.86, cy - size * 0.05),
             (cx, cy + size * 1.05)], color, alpha)


def flower(cx, cy, size, petal, centre=GOLD):
    for k in range(6):
        ang = k * math.pi / 3
        ellipse(cx + math.cos(ang) * size * 0.72, cy + math.sin(ang) * size * 0.72,
                size * 0.55, size * 0.55, petal)
    ellipse(cx, cy, size * 0.42, size * 0.42, centre)


def scenery():
    # rolling hills and a meadow the kitten sits in
    ellipse(140, 900, 560, 300, MINT)
    ellipse(920, 920, 560, 320, mix(MINT, GRASS, 0.45))
    ellipse(512, 1080, 760, 330, GRASS)
    ellipse(512, 1120, 760, 300, GRASS_D, 0.35)
    # soft clouds
    for cx, cy, s in [(760, 150, 1.0), (880, 210, 0.7), (120, 420, 0.6)]:
        for dx, dy, r in [(-70, 10, 46), (0, -18, 62), (72, 8, 50), (0, 16, 58)]:
            ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.62 * s, WHITE, 0.85)
    # scattered blossoms and grass tufts (fixed positions, deterministic)
    blooms = [(96, 838, PINK), (176, 918, WHITE), (884, 852, PINK),
              (948, 940, (196, 168, 240)), (70, 958, GOLD), (820, 966, WHITE),
              (250, 982, PINK), (700, 990, GOLD)]
    for x, y, c in blooms:
        flower(x, y, 17, c)
    for x, y in [(140, 884), (300, 950), (760, 920), (910, 900), (620, 978), (420, 990)]:
        for lean in (-14, 0, 14):
            curve([(x, y), (x + lean * 0.4, y - 26), (x + lean, y - 44)], 4, GRASS_D)
    # floating hearts: the charm, kept small so the cat stays the subject
    heart(168, 300, 26, PINK, 0.9)
    heart(862, 356, 32, PINK_D, 0.85)
    heart(806, 268, 18, PINK, 0.8)


def kitten():
    cx = 512
    # ground shadow
    ellipse(cx, 918, 300, 52, (70, 120, 80), 0.35)
    ellipse(cx, 912, 240, 40, (70, 120, 80), 0.30)

    # tail curling round the right side, striped, cream tip
    curve([(660, 850), (820, 860), (900, 780), (880, 680), (812, 636)], 46, ORANGE)
    curve([(660, 850), (820, 860), (900, 780), (880, 680), (812, 636)], 34, ORANGE_L)
    for x, y in [(848, 812), (884, 730), (842, 652)]:
        capsule(x - 26, y + 18, x + 24, y - 20, 13, ORANGE_D, 0.75)
    ellipse(820, 644, 30, 27, CREAM_FUR, 0.9)

    # body: a round sitting loaf
    ellipse(cx, 760, 218, 190, ORANGE)
    ellipse(cx, 742, 200, 176, ORANGE_L)
    # cream chest bib
    ellipse(cx, 792, 118, 132, CREAM_FUR)
    ellipse(cx, 768, 96, 112, WHITE, 0.55)
    # haunches and front legs
    ellipse(cx - 188, 856, 96, 74, ORANGE)
    ellipse(cx + 188, 856, 96, 74, ORANGE)
    ellipse(cx - 86, 838, 52, 92, ORANGE_L)
    ellipse(cx + 86, 838, 52, 92, ORANGE_L)
    # paws with toe beans
    for side in (-1, 1):
        ellipse(cx + side * 92, 918, 66, 38, CREAM_FUR)
        for toe in (-30, 0, 30):
            capsule(cx + side * 92 + toe, 900, cx + side * 92 + toe, 922, 4, PINK_D, 0.65)
        ellipse(cx + side * 212, 904, 58, 34, CREAM_FUR)
    # body stripes
    for side in (-1, 1):
        for i, y in enumerate((700, 756, 812)):
            curve([(cx + side * 196, y), (cx + side * 158, y + 14),
                   (cx + side * 128, y + 6)], 10 - i, ORANGE_D, 0.55)

    # ears behind the head
    for side in (-1, 1):
        polygon([(cx + side * 88, 336), (cx + side * 224, 168), (cx + side * 288, 360)],
                ORANGE)
        polygon([(cx + side * 118, 326), (cx + side * 218, 206), (cx + side * 260, 342)],
                ORANGE_L)
        polygon([(cx + side * 146, 318), (cx + side * 212, 240), (cx + side * 238, 332)],
                PINK)

    # head: big and round, the whole point of the picture
    ellipse(cx, 452, 262, 228, ORANGE)
    ellipse(cx, 438, 248, 214, ORANGE_L)
    # cheek fluff
    for side in (-1, 1):
        polygon([(cx + side * 238, 470), (cx + side * 306, 528), (cx + side * 226, 548)],
                ORANGE_L)
        polygon([(cx + side * 230, 548), (cx + side * 292, 606), (cx + side * 208, 612)],
                ORANGE_L)
    # forehead stripes
    for dx, tilt in [(-92, -18), (-34, -6), (34, 6), (92, 18)]:
        curve([(cx + dx, 266), (cx + dx + tilt * 0.4, 302), (cx + dx + tilt, 330)],
              11, ORANGE_D, 0.75)
    for side in (-1, 1):
        curve([(cx + side * 238, 420), (cx + side * 196, 436), (cx + side * 168, 432)],
              11, ORANGE_D, 0.6)

    # cream muzzle
    ellipse(cx, 566, 132, 92, CREAM_FUR)
    ellipse(cx, 552, 112, 78, WHITE, 0.5)

    # huge eyes, looking up at the viewer
    for side in (-1, 1):
        ex = cx + side * 112
        ellipse(ex, 452, 62, 74, WHITE)
        ellipse(ex, 456, 54, 66, EYE)
        ellipse(ex, 438, 40, 48, EYE_L, 0.85)
        ellipse(ex, 466, 27, 36, (16, 34, 40))
        ellipse(ex - 18, 424, 17, 21, WHITE)
        ellipse(ex + 20, 486, 9, 11, WHITE, 0.95)
        # upper lash line
        curve([(ex - 58, 428), (ex - 20, 388), (ex + 34, 386), (ex + 60, 420)],
              7, BROWN)
        curve([(ex + side * 56, 414), (ex + side * 78, 398)], 7, BROWN)

    # blush
    ellipse(cx - 188, 548, 52, 30, PINK, 0.55, rot=0.25)
    ellipse(cx + 188, 548, 52, 30, PINK, 0.55, rot=-0.25)

    # tiny nose and a small open smile
    polygon([(cx - 26, 528), (cx + 26, 528), (cx, 558)], PINK_D)
    ellipse(cx - 9, 534, 9, 6, (255, 196, 205))
    ellipse(cx, 592, 30, 24, (150, 62, 72))
    ellipse(cx, 602, 20, 13, PINK)
    curve([(cx - 34, 566), (cx - 12, 580), (cx, 578)], 6, BROWN)
    curve([(cx + 34, 566), (cx + 12, 580), (cx, 578)], 6, BROWN)

    # whiskers
    for side in (-1, 1):
        for dy, lift in [(-16, -22), (4, -4), (24, 16)]:
            curve([(cx + side * 96, 548 + dy), (cx + side * 196, 540 + dy + lift * 0.5),
                   (cx + side * 292, 536 + dy + lift)], 3, WHITE, 0.75)

    # a bow on one ear, for the photo-contest finish
    bx, by = cx + 204, 252
    polygon([(bx, by), (bx + 78, by - 44), (bx + 84, by + 40)], YARN)
    polygon([(bx, by), (bx - 70, by - 50), (bx - 80, by + 34)], YARN)
    polygon([(bx, by), (bx + 62, by - 32), (bx + 66, by + 28)], YARN_D, 0.45)
    ellipse(bx, by, 24, 24, YARN_D)
    ellipse(bx - 6, by - 7, 9, 9, PINK)


def props():
    # ball of yarn the kitten has been playing with, front left
    ellipse(238, 922, 96, 30, (70, 120, 80), 0.35)
    ellipse(238, 862, 84, 80, YARN)
    ellipse(214, 838, 52, 44, mix(YARN, WHITE, 0.28))
    for pts in [[(168, 820), (238, 862), (312, 816)],
                [(162, 872), (238, 900), (314, 866)],
                [(196, 792), (226, 862), (210, 932)],
                [(272, 794), (254, 864), (276, 928)],
                [(176, 916), (244, 884), (306, 912)]]:
        curve(pts, 7, YARN_D, 0.8)
    # loose strand wandering toward the paw
    curve([(312, 892), (372, 926), (424, 896), (452, 922)], 6, YARN)
    # a butterfly it has just noticed, upper right
    bx, by = 842, 470
    ellipse(bx - 34, by - 22, 38, 26, (168, 196, 248), 0.95, rot=-0.6)
    ellipse(bx + 34, by - 22, 38, 26, (168, 196, 248), 0.95, rot=0.6)
    ellipse(bx - 28, by + 20, 28, 20, PINK, 0.95, rot=0.5)
    ellipse(bx + 28, by + 20, 28, 20, PINK, 0.95, rot=-0.5)
    capsule(bx, by - 26, bx, by + 30, 7, BROWN)
    curve([(bx, by - 26), (bx - 18, by - 48), (bx - 34, by - 52)], 3, BROWN)
    ellipse(bx - 36, by - 52, 6, 6, BROWN)
    curve([(bx, by - 26), (bx + 18, by - 48), (bx + 34, by - 52)], 3, BROWN)
    ellipse(bx + 36, by - 52, 6, 6, BROWN)


def downsample():
    out = bytearray(W * H * 3)
    stride = CW * 3
    for y in range(H):
        top = y * SS * stride
        bot = top + stride
        base = y * W * 3
        for x in range(W):
            i = base + x * 3
            a = top + x * SS * 3
            b = bot + x * SS * 3
            out[i] = (canvas[a] + canvas[a + 3] + canvas[b] + canvas[b + 3]) // 4
            out[i + 1] = (canvas[a + 1] + canvas[a + 4] + canvas[b + 1] + canvas[b + 4]) // 4
            out[i + 2] = (canvas[a + 2] + canvas[a + 5] + canvas[b + 2] + canvas[b + 5]) // 4
    return bytes(out)


def write_png(path, pixels):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    scenery()
    kitten()
    props()
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, downsample())
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
