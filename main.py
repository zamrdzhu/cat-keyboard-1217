#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

One-frame picture, drawn entirely by code with the Python standard
library only (no Pillow, no fonts, no external assets): a huge orange
tabby sits squarely on a keyboard, one paw raised in a 'who, me?'
denial, the other still planted on glowing keys, a crooked halo over
its ears and a guilty sweat drop flying, while the monitor beside it
glows with the gibberish it just typed -- already stamped SENT!

A small supersampling rasterizer (scanline polygons, ellipses,
rounded rectangles, thick strokes and a 5x7 bitmap font) renders at
2x on a bytearray canvas, box-downsamples for smooth edges, and
encodes a PNG with zlib/struct. Fully deterministic: every run
writes byte-identical output.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)


def rgb(hexcode):
    return (int(hexcode[1:3], 16), int(hexcode[3:5], 16),
            int(hexcode[5:7], 16))


# ---------------------------------------------------------------- palette
NAVY_TOP = rgb("#14243e")
NAVY_BOT = rgb("#2c4a63")
DESK = rgb("#7a4a2b")
DESK_D = rgb("#5d3720")
BEZEL = rgb("#10151d")
SCREEN_T = rgb("#d9f4f6")
SCREEN_B = rgb("#93d3de")
PAPER = rgb("#fdfdf8")
INK = rgb("#1d2b45")
MAGENTA = rgb("#d92b6a")
RED = rgb("#e23b2e")
AMBER = rgb("#ffb020")
KEY = rgb("#d7dee8")
KEY_D = rgb("#aeb9c9")
BOARD = rgb("#232a36")
BOARD_D = rgb("#141a24")
ORANGE = rgb("#f59a3c")
ORANGE_D = rgb("#d97722")
STRIPE = rgb("#b85a14")
CREAM = rgb("#fff1dc")
PINK = rgb("#ff9db0")
PINK_D = rgb("#e56b84")
DARK = rgb("#33200f")
WHITE = rgb("#ffffff")
GOLD = rgb("#ffd23e")
TEAL = rgb("#1b7f8c")
SWEAT = rgb("#62c7e8")


# ------------------------------------------------------------ raster core
def span(y, x0, x1, col):
    """Fill one supersampled row segment."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x, y, w, h, col):
    for yy in range(int(y * SS), int((y + h) * SS)):
        span(yy, int(x * SS), int((x + w) * SS) - 1, col)


def vgrad(x, y, w, h, top, bot):
    for yy in range(int(y * SS), int((y + h) * SS)):
        t = (yy / SS - y) / max(1.0, h)
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        span(yy, int(x * SS), int((x + w) * SS) - 1, col)


def ellipse(cx, cy, rx, ry, col):
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS)
    for yy in range(y0, y1 + 1):
        dy = (yy / SS - cy) / ry
        if abs(dy) >= 1.0:
            continue
        dx = rx * math.sqrt(1.0 - dy * dy)
        span(yy, int((cx - dx) * SS), int((cx + dx) * SS), col)


def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def poly(points, col):
    """Scanline polygon fill; points in logical coordinates."""
    ys = [p[1] for p in points]
    y0, y1 = int(min(ys) * SS), int(max(ys) * SS)
    n = len(points)
    for yy in range(y0, y1 + 1):
        y = yy / SS
        nodes = []
        for i in range(n):
            x1, yy1 = points[i]
            x2, yy2 = points[(i + 1) % n]
            if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                nodes.append(x1 + (y - yy1) * (x2 - x1) / (yy2 - yy1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            span(yy, int(nodes[i] * SS), int(nodes[i + 1] * SS), col)


def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)


def stroke(points, width, col):
    """Thick polyline: stamp circles along every segment."""
    r = width / 2.0
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for s in range(steps + 1):
            t = s / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col)


def arc(cx, cy, rx, ry, a0, a1, width, col, rot=0.0):
    steps = max(8, int(abs(a1 - a0) * 40))
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    stroke(pts, width, col)


def rot_rect(cx, cy, w, h, ang, col):
    cr, sr = math.cos(ang), math.sin(ang)
    pts = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                   (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + dx * cr - dy * sr, cy + dx * sr + dy * cr))
    poly(pts, col)
    return pts


# ------------------------------------------------------------- bitmap font
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "01010", "00100", "00100", "00100", "01010", "10001"),
    "Y": ("10001", "01010", "00100", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    ";": ("00000", "00100", "00100", "00000", "00100", "00100", "01000"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00110", "00110"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "[": ("00111", "00100", "00100", "00100", "00100", "00100", "00111"),
    "]": ("11100", "00100", "00100", "00100", "00100", "00100", "11100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    " ": ("00000",) * 7,
}


def text(x, y, s, scale, col):
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT["?"])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    rect(cx + col_i * scale, y + row_i * scale,
                         scale, scale, col)
        cx += 6 * scale
    return cx - x


def text_w(s, scale):
    return len(s) * 6 * scale - scale


# ------------------------------------------------------------------- scene
def draw_room():
    vgrad(0, 0, W, H, NAVY_TOP, NAVY_BOT)
    # soft wall glow behind the monitor
    ellipse(730, 280, 360, 300, rgb("#35597a"))
    ellipse(730, 280, 300, 245, rgb("#3d6584"))
    # desk
    rect(0, 742, W, H - 742, DESK)
    rect(0, 742, W, 14, rgb("#96603a"))
    for i in range(6):
        stroke([(0, 800 + i * 42), (W, 786 + i * 42)], 4, DESK_D)


def draw_monitor():
    # stand
    poly([(690, 500), (790, 500), (820, 760), (660, 760)], BEZEL)
    ellipse(740, 762, 150, 24, BEZEL)
    # bezel + screen, upper right so the face stays clear
    rrect(462, 48, 522, 472, 26, rgb("#060a10"))
    rrect(470, 56, 506, 456, 22, BEZEL)
    vgrad(492, 78, 462, 412, SCREEN_T, SCREEN_B)
    # window bar
    rect(492, 78, 462, 44, TEAL)
    for i, c in enumerate((RED, AMBER, rgb("#3ecf6e"))):
        circle(522 + i * 38, 100, 11, c)
    # the document the cat "wrote"
    rrect(516, 142, 414, 322, 10, PAPER)
    lines = [
        ("ASDFGHJKL;;;", INK),
        ("QWERTYUIOP[[", INK),
        ("ZXCVBNM,,,///", MAGENTA),
        (";;;####====;", INK),
        ("ASDASDASD???", MAGENTA),
    ]
    y = 162
    for s, col in lines:
        text(548, y, s, 5, col)
        y += 56
    # red squiggle spell-check underlines
    for yy in (208, 320):
        pts = [(548 + i * 16, yy + (6 if i % 2 else -6))
               for i in range(22)]
        stroke(pts, 5, RED)
    # blinking cursor after the last line
    rect(548, 428, 22, 30, MAGENTA)
    # the crime is already sent: a crooked red stamp
    rot_rect(838, 428, 196, 66, -0.16, WHITE)
    rot_rect(838, 428, 184, 54, -0.16, RED)
    rot_rect(838, 428, 168, 40, -0.16, WHITE)
    text(838 - text_w("SENT!", 5) // 2, 428 - 17, "SENT!", 5, RED)
    # alarm badge on the bezel corner
    circle(952, 74, 34, RED)
    circle(952, 74, 34 - 5, rgb("#f0564a"))
    text(952 - text_w("!", 6) // 2, 74 - 21, "!", 6, WHITE)


def draw_keyboard():
    # perspective board across the whole bottom
    poly([(86, 758), (938, 758), (1006, 1006), (18, 1006)], BOARD_D)
    poly([(96, 748), (928, 748), (994, 992), (30, 992)], BOARD)
    rows = [
        (766, 34, "QWERTYUIOP"),
        (812, 38, "ASDFGHJKL;"),
        (864, 42, "ZXCVBNM,./"),
    ]
    for ri, (y, kh, letters) in enumerate(rows):
        # board edges widen as rows come toward the viewer
        t = (y - 748) / 244.0
        x_lo = 96 - 66 * t + 18
        x_hi = 928 + 66 * t - 18
        n = len(letters)
        kw = (x_hi - x_lo) / n
        for i, ch in enumerate(letters):
            kx = x_lo + i * kw + 5
            glow = (ri == 1 and i >= 7) or (ri == 2 and i >= 8)
            rrect(kx, y + 5, kw - 10, kh, 8, BOARD_D)
            rrect(kx, y, kw - 10, kh, 8, AMBER if glow else KEY)
            if not glow:
                text(kx + kw / 2 - 8, y + kh / 2 - 11, ch, 3, INK)
    # spacebar, half sat on
    rrect(300, 930, 424, 46, 12, BOARD_D)
    rrect(300, 924, 424, 46, 12, KEY_D)
    rrect(60, 924, 180, 46, 12, KEY)
    rrect(784, 924, 180, 46, 12, AMBER)
    text(784 + 90 - text_w("ENTER", 3) // 2, 924 + 12, "ENTER", 3, INK)


def outlined_ellipse(cx, cy, rx, ry, col, outline=DARK, w=7):
    ellipse(cx, cy, rx + w, ry + w, outline)
    ellipse(cx, cy, rx, ry, col)


def draw_cat():
    # tail first: curls along the board, tip parked on ENTER
    tail = [(560, 800), (690, 850), (800, 878), (880, 900), (920, 922)]
    stroke(tail, 58, DARK)
    stroke(tail, 44, ORANGE)
    for p in ((700, 852), (790, 876), (862, 898)):
        stroke([(p[0] - 8, p[1] - 20), (p[0] + 8, p[1] + 20)], 13, STRIPE)
    circle(924, 926, 30, DARK)
    circle(924, 926, 23, ORANGE_D)

    # body, sitting squarely on the keys
    outlined_ellipse(372, 716, 216, 212, ORANGE, w=8)
    ellipse(372, 784, 136, 132, CREAM)          # belly
    for sx, sy in ((196, 640), (178, 716), (548, 640), (566, 716)):
        stroke([(sx, sy), (sx + (34 if sx < 372 else -34), sy + 26)],
               16, STRIPE)
    # haunches spilling over the board edge
    outlined_ellipse(202, 902, 92, 66, ORANGE)
    outlined_ellipse(542, 902, 92, 66, ORANGE)
    for fx in (160, 202, 244, 500, 542, 584):
        stroke([(fx, 936), (fx, 962)], 7, DARK)

    # raised paw: the universal 'who, me?' stop gesture
    stroke([(226, 700), (150, 596)], 96, DARK)
    stroke([(226, 700), (150, 596)], 80, ORANGE)
    outlined_ellipse(138, 548, 72, 84, ORANGE)
    ellipse(138, 574, 40, 46, CREAM)
    for tx, ty in ((92, 486), (138, 472), (184, 486)):
        outlined_ellipse(tx, ty, 24, 30, ORANGE)
        ellipse(tx, ty + 6, 12, 15, PINK)
    ellipse(138, 580, 26, 30, PINK)             # main pad
    ellipse(138, 580, 26, 30, PINK_D)

    # planted paw: still on the glowing keys, mid-crime
    stroke([(520, 720), (664, 822)], 104, DARK)
    stroke([(520, 720), (664, 822)], 88, ORANGE)
    for p in ((578, 762), (622, 796)):
        stroke([(p[0] - 26, p[1] - 8), (p[0] + 20, p[1] + 22)], 14, STRIPE)
    outlined_ellipse(716, 866, 104, 64, ORANGE, w=8)
    for tx in (648, 700, 752, 800):
        outlined_ellipse(tx, 916, 30, 26, ORANGE)
        ellipse(tx, 924, 14, 11, PINK)
    # keycaps popping off around the planted paw
    for kx, ky, ang, ch in ((836, 736, 0.4, "A"), (918, 792, -0.3, ";"),
                            (758, 682, 0.2, "#")):
        rot_rect(kx, ky, 58, 58, ang, BOARD_D)
        rot_rect(kx, ky - 5, 52, 52, ang, KEY)
        text(kx - 8, ky - 16, ch, 4, MAGENTA)
    arc(716, 866, 150, 104, -2.5, -0.7, 9, AMBER)
    arc(716, 866, 186, 132, -2.4, -0.8, 7, WHITE)

    # ears (slightly back, caught)
    poly([(196, 330), (172, 150), (330, 238)], DARK)
    poly([(204, 318), (188, 176), (316, 244)], ORANGE)
    poly([(222, 300), (210, 206), (292, 252)], PINK)
    poly([(548, 330), (576, 150), (416, 238)], DARK)
    poly([(540, 318), (560, 176), (430, 244)], ORANGE)
    poly([(522, 300), (538, 206), (454, 252)], PINK)

    # head
    outlined_ellipse(372, 420, 222, 198, ORANGE, w=8)
    # forehead stripes
    for sx in (300, 372, 444):
        stroke([(sx, 238), (sx + (372 - sx) // 6, 292)], 17, STRIPE)
    for sx, sy, ex in ((168, 430, 226), (176, 492, 232),
                       (576, 430, 518), (568, 492, 512)):
        stroke([(sx, sy), (ex, sy + 10)], 15, STRIPE)
    # muzzle
    ellipse(372, 522, 118, 78, CREAM)
    ellipse(306, 556, 52, 34, rgb("#ffc4a3"))   # blush
    ellipse(438, 556, 52, 34, rgb("#ffc4a3"))
    # nose + tiny denying mouth (small flat wobble, off to one side)
    poly([(348, 492), (396, 492), (372, 520)], PINK_D)
    stroke([(372, 520), (372, 536)], 7, DARK)
    pts = [(372 + i * 9, 544 + (7 if i % 2 else -7)) for i in range(6)]
    stroke(pts, 8, DARK)
    # whiskers
    for wy, tilt in ((500, -16), (532, 4), (562, 24)):
        stroke([(282, wy), (150, wy + tilt)], 6, WHITE)
        stroke([(462, wy), (594, wy + tilt)], 6, WHITE)

    # huge innocent eyes, pupils slid up toward the screen
    for ex in (282, 462):
        outlined_ellipse(ex, 408, 56, 68, WHITE, w=6)
        circle(ex + 20, 384, 27, DARK)
        circle(ex + 29, 374, 10, WHITE)
        circle(ex + 8, 398, 5, WHITE)
    # brows raised as high as they go
    arc(282, 330, 58, 30, math.pi * 1.08, math.pi * 1.92, 13, DARK)
    arc(462, 330, 58, 30, math.pi * 1.08, math.pi * 1.92, 13, DARK)

    # crooked halo: innocence, allegedly
    arc(352, 128, 126, 30, 0, math.tau, 17, rgb("#c9930a"), rot=-0.14)
    arc(352, 124, 126, 30, 0, math.tau, 11, GOLD, rot=-0.14)
    # one guilty sweat drop escaping, clear of the screen
    poly([(118, 238), (94, 302), (142, 302)], SWEAT)
    circle(118, 302, 25, SWEAT)
    circle(109, 296, 7, WHITE)
    arc(118, 286, 60, 48, 2.4, 3.9, 7, SWEAT)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * CW * 3
        r1 = (2 * y + 1) * CW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (canvas[i0] + canvas[i0 + 3] +
                      canvas[i1] + canvas[i1 + 3]) >> 2
            out[j + 1] = (canvas[i0 + 1] + canvas[i0 + 4] +
                          canvas[i1 + 1] + canvas[i1 + 4]) >> 2
            out[j + 2] = (canvas[i0 + 2] + canvas[i0 + 5] +
                          canvas[i1 + 2] + canvas[i1 + 5]) >> 2
    return bytes(out)


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    draw_room()
    draw_monitor()
    draw_keyboard()
    draw_cat()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    print("wrote entry.png", W, "x", H, size, "bytes")


if __name__ == "__main__":
    main()
