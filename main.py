"""Draw the entry image: a golden retriever sitting proudly amid exploded
sofa-cushion fluff, pretending nothing happened.

Standard library only (no Pillow): shapes are rasterised on a 2x supersampled
canvas, box-downscaled for antialiasing, and encoded as a 1024x1024 PNG with
zlib/struct. Writes /output/entry.png.

Composition notes: the teal sofa anchors the middle band, the torn right
cushion explains where all the cream fluff came from, and the dog sits
front-centre with a sideways glance and a hand-lettered denial sign.
"""

import math
import os
import struct
import zlib

S = 2            # supersample factor
W = H = 1024
CW = W * S

# palette (editorial cartoon: warm wall, teal sofa, golden dog, cream fluff)
WALL_TOP = (247, 231, 205)
WALL_BOT = (238, 205, 164)
FLOOR = (176, 124, 84)
FLOOR_LINE = (150, 102, 66)
RUG = (196, 84, 74)
RUG_RING = (222, 158, 110)
SOFA = (43, 122, 128)
SOFA_DARK = (31, 94, 100)
SOFA_LIGHT = (66, 148, 152)
HOLE = (24, 52, 56)
FLUFF = (255, 250, 238)
FLUFF_SHADE = (226, 214, 192)
DOG = (232, 170, 82)
DOG_LIGHT = (247, 203, 128)
DOG_DARK = (196, 128, 52)
CREAM = (252, 234, 200)
INK = (52, 38, 30)
COLLAR = (196, 52, 52)
SIGN = (255, 252, 244)

canvas = bytearray(CW * CW * 3)


def put(x, y, color):
    if 0 <= x < CW and 0 <= y < CW:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(color) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CW, y1)):
        i = (y * CW + max(0, x0)) * 3
        canvas[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        if not 0 <= y < CW:
            continue
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        half = rx * math.sqrt(1 - t * t)
        x0, x1 = int(cx - half), int(cx + half)
        row = bytes(color) * max(0, x1 - x0)
        i = (y * CW + max(0, x0)) * 3
        canvas[i:i + len(row)] = row


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        if not 0 <= y < CW:
            continue
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for a, b in zip(nodes[::2], nodes[1::2]):
            x0, x1 = int(a), int(b)
            row = bytes(color) * max(0, x1 - x0)
            i = (y * CW + max(0, x0)) * 3
            canvas[i:i + len(row)] = row


def thick_line(x0, y0, x1, y1, width, color):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def fluff(cx, cy, r):
    """One puff of cushion stuffing: shaded outline puffs under a cream core."""
    for dx, dy, rr in ((-0.55, 0.18, 0.62), (0.55, 0.18, 0.62), (0, -0.42, 0.7),
                       (-0.3, -0.15, 0.66), (0.32, -0.12, 0.66), (0, 0.28, 0.72)):
        circle(cx + dx * r, cy + dy * r + r * 0.07, rr * r, FLUFF_SHADE)
    for dx, dy, rr in ((-0.55, 0.12, 0.58), (0.55, 0.12, 0.58), (0, -0.48, 0.66),
                       (-0.3, -0.2, 0.62), (0.32, -0.18, 0.62), (0, 0.22, 0.68)):
        circle(cx + dx * r, cy + dy * r, rr * r, FLUFF)


FONT = {
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "'": ["00100", "00100", "01000", "00000", "00000", "00000", "00000"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    " ": ["00000"] * 7,
}


def text(x, y, s, scale, color):
    for ch in s:
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale, y + (gy + 1) * scale, color)
        x += 6 * scale


def draw():
    # wall gradient + floor
    for y in range(700):
        t = y / 700
        c = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t) for i in range(3))
        rect(0, y, W, y + 1, c)
    rect(0, 700, W, H, FLOOR)
    for i in range(6):
        rect(0, 730 + i * 52, W, 734 + i * 52, FLOOR_LINE)
    # picture frame on the wall, slightly crooked after the "incident"
    polygon([(120, 92), (330, 74), (342, 244), (132, 262)], INK)
    polygon([(136, 106), (316, 90), (326, 230), (146, 246)], (250, 243, 226))
    circle(228, 158, 34, (240, 190, 90))
    polygon([(146, 246), (220, 180), (272, 222), (326, 230)], (120, 160, 110))
    # rug
    ellipse(512, 892, 452, 108, RUG)
    ellipse(512, 892, 398, 88, RUG_RING)
    ellipse(512, 892, 344, 68, RUG)

    # sofa: back, arms, base, legs
    rounded_rect(112, 330, 912, 640, 56, SOFA_DARK)
    rounded_rect(132, 350, 892, 620, 48, SOFA)
    rounded_rect(96, 470, 232, 742, 52, SOFA_DARK)     # left arm
    rounded_rect(792, 470, 928, 742, 52, SOFA_DARK)    # right arm
    rounded_rect(116, 488, 214, 724, 44, SOFA_LIGHT)
    rounded_rect(810, 488, 908, 724, 44, SOFA_LIGHT)
    rect(150, 742, 182, 792, INK)
    rect(842, 742, 874, 792, INK)
    # back cushions
    rounded_rect(238, 378, 500, 586, 40, SOFA_LIGHT)
    rounded_rect(524, 378, 786, 586, 40, SOFA_LIGHT)
    # seat cushions: left intact, right exploded
    rounded_rect(232, 586, 506, 712, 34, SOFA)
    rounded_rect(518, 586, 792, 712, 34, SOFA)
    # torn hole in the right seat cushion with jagged edges
    polygon([(560, 612), (620, 596), (668, 626), (724, 604), (762, 648),
             (716, 678), (740, 700), (652, 706), (596, 682), (548, 668)], HOLE)
    # stuffing bursting out of the hole
    fluff(650, 612, 86)
    fluff(566, 650, 58)
    fluff(742, 646, 62)
    fluff(656, 556, 52)
    # airborne puffs with motion arcs
    for cx, cy, r in ((452, 470, 40), (836, 430, 46), (762, 330, 34),
                      (300, 540, 30), (884, 580, 36), (180, 392, 28)):
        fluff(cx, cy, r)
    for x0, y0, x1, y1 in ((500, 520, 470, 492), (800, 486, 824, 462),
                           (716, 372, 740, 350), (852, 626, 876, 606)):
        thick_line(x0, y0, x1, y1, 7, FLUFF_SHADE)

    # soft contact shadow grounding the dog on the rug
    ellipse(470, 946, 240, 34, (168, 70, 62))
    ellipse(470, 944, 196, 26, (150, 60, 54))

    # ---- the dog, sitting proudly in front of the sofa, chest out ----
    dx = 470  # dog centre x
    # tail sweeping out to the right, very pleased with itself
    for i in range(26):
        t = i / 25
        circle(dx + 118 + 150 * t, 884 - 66 * math.sin(t * math.pi * 0.85),
               30 - 12 * t, DOG_DARK if i % 2 else DOG)
    # haunches + body
    ellipse(dx - 108, 842, 78, 92, DOG_DARK)
    ellipse(dx + 108, 842, 78, 92, DOG_DARK)
    ellipse(dx, 758, 128, 168, DOG)
    ellipse(dx, 786, 88, 128, CREAM)                    # proud chest
    # front legs straight down, paws planted
    rounded_rect(dx - 78, 800, dx - 26, 930, 24, DOG)
    rounded_rect(dx + 26, 800, dx + 78, 930, 24, DOG)
    ellipse(dx - 52, 938, 42, 22, DOG_LIGHT)
    ellipse(dx + 52, 938, 42, 22, DOG_LIGHT)
    for px in (dx - 66, dx - 52, dx - 38, dx + 38, dx + 52, dx + 66):
        thick_line(px, 928, px, 946, 5, DOG_DARK)
    # hind paws peeking out
    ellipse(dx - 150, 936, 48, 24, DOG_LIGHT)
    ellipse(dx + 150, 936, 48, 24, DOG_LIGHT)
    # collar
    polygon([(dx - 84, 618), (dx + 84, 618), (dx + 70, 656), (dx - 70, 656)], COLLAR)
    circle(dx, 664, 15, (240, 196, 80))
    # head held high
    ellipse(dx - 104, 500, 42, 96, DOG_DARK)            # floppy ears
    ellipse(dx + 104, 500, 42, 96, DOG_DARK)
    circle(dx, 492, 112, DOG)
    ellipse(dx, 548, 62, 48, CREAM)                     # muzzle
    ellipse(dx, 522, 26, 19, INK)                       # nose
    thick_line(dx, 540, dx, 556, 6, INK)
    # smug little smile, curving up on one side
    for i in range(17):
        t = i / 16
        circle(dx - 34 + 68 * t, 556 + 16 * math.sin(t * math.pi) - 8 * t, 5, INK)
    # eyes glancing sideways, the picture of innocence
    for ex in (dx - 48, dx + 48):
        ellipse(ex, 478, 17, 20, (255, 255, 255))
        circle(ex + 8, 480, 9, INK)
        circle(ex + 11, 476, 3, (255, 255, 255))
    # raised eyebrows
    thick_line(dx - 72, 438, dx - 28, 428, 9, DOG_DARK)
    thick_line(dx + 28, 428, dx + 72, 438, 9, DOG_DARK)
    # rosy cheeks: caught, and absolutely not sorry
    ellipse(dx - 82, 530, 22, 13, (238, 150, 120))
    ellipse(dx + 82, 530, 22, 13, (238, 150, 120))
    # tiny stray fibres still drifting down around the scene
    for cx, cy, r in ((392, 330, 14), (660, 286, 12), (872, 250, 15),
                      (236, 660, 13), (918, 700, 12)):
        fluff(cx, cy, r)
    # a tell-tale tuft of stuffing on top of the head
    fluff(dx + 34, 382, 34)
    fluff(dx - 88, 640, 26)                             # and one on the shoulder

    # fluff drifts on the rug and floor
    for cx, cy, r in ((196, 856, 64), (812, 862, 72), (688, 928, 52),
                      (262, 950, 46), (920, 956, 44), (96, 962, 40),
                      (612, 836, 40), (330, 820, 36)):
        fluff(cx, cy, r)

    # the sign: a plain denial, propped against the rug
    polygon([(742, 760), (962, 742), (972, 848), (752, 866)], INK)
    polygon([(754, 772), (950, 756), (958, 836), (762, 852)], SIGN)
    text(776, 782, "WASN'T", 5, INK)
    text(806, 822, "ME", 5, INK)


def encode_png():
    # box-downscale the supersampled canvas
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for ddx in range(S):
                    i = base + ddx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            n = S * S
            raw += bytes((r // n, g // n, b // n))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    os.makedirs("/output", exist_ok=True)
    with open("/output/entry.png", "wb") as f:
        f.write(encode_png())


if __name__ == "__main__":
    main()
