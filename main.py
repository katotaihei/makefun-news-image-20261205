#!/usr/bin/env python3
"""Draw the front page of THE WORLD TODAY for Saturday, 5 December 2026.

Pure standard library: the picture is rasterised into a byte buffer and
written out as a PNG with zlib. No network, no files read, no timestamps,
so two runs write identical bytes.

The page is an information-dense newspaper front page: a big date in the
masthead, three drawn scenes for the day's biggest stories, a world map
with numbered story markers, and 33 dated short briefs with their sources.
"""

import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
PAPER = (247, 243, 232)
INK = (26, 26, 26)
NAVY = (22, 50, 79)
RED = (163, 22, 33)
GREY = (112, 109, 100)
LIGHT_GREY = (200, 196, 186)
SKY = (196, 214, 226)
SEA = (203, 224, 236)
LAND = (233, 219, 190)
LAND_EDGE = (138, 122, 90)
ORANGE = (222, 122, 32)
YELLOW = (240, 196, 64)
DARK = (52, 52, 56)
SMOKE = (150, 148, 142)
GREEN = (46, 110, 70)
WHITE = (255, 255, 255)

# ------------------------------------------------------- single-stroke font
# Grid: x 0..4, y 0..6 cap height, y 6 baseline, y 8 descender bottom.
# Each glyph is strokes separated by "|", points are "x,y" pairs.
FONT = {
    'A': "0,6 2,0 4,6|1,3 3,3",
    'B': "0,0 0,6|0,0 3,0 4,1 4,2 3,3 0,3|0,3 3,3 4,4 4,5 3,6 0,6",
    'C': "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5",
    'D': "0,0 0,6 3,6 4,5 4,1 3,0 0,0",
    'E': "0,0 0,6 4,6|0,0 4,0|0,3 3,3",
    'F': "0,0 0,6|0,0 4,0|0,3 3,3",
    'G': "4,1 3,0 1,0 0,1 0,5 1,6 3,6 4,5 4,3|4,3 2,3",
    'H': "0,0 0,6|4,0 4,6|0,3 4,3",
    'I': "2,0 2,6|1,0 3,0|1,6 3,6",
    'J': "3,0 3,6 2,6 1,5 1,4|2,0 4,0",
    'K': "0,0 0,6|4,0 0,3 4,6",
    'L': "0,0 0,6 4,6",
    'M': "0,6 0,0 2,3 4,0 4,6",
    'N': "0,6 0,0 4,6 4,0",
    'O': "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    'P': "0,6 0,0 3,0 4,1 4,2 3,3 0,3",
    'Q': "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0|3,4 4,6",
    'R': "0,6 0,0 3,0 4,1 4,2 3,3 0,3|2,3 4,6",
    'S': "4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    'T': "0,0 4,0|2,0 2,6",
    'U': "0,0 0,5 1,6 3,6 4,5 4,0",
    'V': "0,0 2,6 4,0",
    'W': "0,0 1,6 2,3 3,6 4,0",
    'X': "0,0 4,6|4,0 0,6",
    'Y': "0,0 2,3 4,0|2,3 2,6",
    'Z': "0,0 4,0 0,6 4,6",
    'a': "1,3 1,5 2,6 3,6 4,5 4,3 3,2 2,2 1,3|4,2 4,6",
    'b': "0,0 0,6|0,3 1,2 3,2 4,3 4,5 3,6 1,6 0,5",
    'c': "4,3 3,2 2,2 1,3 1,5 2,6 3,6 4,5",
    'd': "4,0 4,6|0,3 1,2 3,2 4,3 4,5 3,6 1,6 0,5",
    'e': "4,3 3,2 1,2 0,3 0,5 1,6 3,6 4,5|0,4 4,4",
    'f': "3,1 2,0 1,1 1,2 2,2 2,6|0,3 3,3",
    'g': "4,2 3,2 1,2 0,3 0,5 1,6 3,6 4,5 4,6 3,8 1,8 0,7",
    'h': "0,0 0,6|0,3 1,2 3,2 4,3 4,6",
    'i': "2,2 2,6|2,0 2,0",
    'j': "3,2 3,6 2,8 1,8 0,7|3,0 3,0",
    'k': "0,0 0,6|4,2 0,4 4,6",
    'l': "2,0 2,6",
    'm': "0,2 0,6|0,2 1,2 2,3 2,6|2,3 3,2 4,3 4,6",
    'n': "0,6 0,2 1,2 3,2 4,3 4,6",
    'o': "1,2 3,2 4,3 4,5 3,6 1,6 0,5 0,3 1,2",
    'p': "0,2 0,8|0,4 1,3 2,2 3,2 4,3 4,5 3,6 1,6 0,5",
    'q': "4,2 4,8|0,3 1,2 2,2 3,3 4,3 4,5 3,6 1,6 0,5",
    'r': "0,6 0,2 1,2 2,3 3,2 4,2",
    's': "4,3 3,2 1,2 0,3 1,4 3,4 4,5 3,6 1,6 0,5",
    't': "2,0 2,6 3,6|0,3 3,3",
    'u': "0,2 0,5 1,6 3,6 4,5 4,2",
    'v': "0,2 2,6 4,2",
    'w': "0,2 1,6 2,4 3,6 4,2",
    'x': "0,2 4,6|4,2 0,6",
    'y': "0,2 2,5 4,2|2,5 2,8 1,8 0,7",
    'z': "0,2 4,2 0,6 4,6",
    '0': "1,0 3,0 4,1 4,5 3,6 1,6 0,5 0,1 1,0",
    '1': "1,1 2,0 2,6|1,6 3,6",
    '2': "0,1 1,0 3,0 4,1 4,3 0,6 4,6",
    '3': "1,0 3,0 4,1 4,2 3,3 4,4 4,5 3,6 1,6",
    '4': "0,0 0,3 4,3|3,0 3,6",
    '5': "4,0 0,0 0,3 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    '6': "4,1 3,0 1,0 0,2 0,5 1,6 3,6 4,5 4,3 3,2 1,2 0,3",
    '7': "0,0 4,0 2,6",
    '8': "1,0 3,0 4,1 4,2 3,3 1,3 0,2 0,1 1,0|1,3 3,3 4,4 4,5 3,6 1,6 0,5 0,4 1,3",
    '9': "0,5 0,2 1,0 3,0 4,1 4,5 3,6 1,6 0,5|1,3 3,3",
    ' ': "",
    '.': "2,6 2,6",
    ',': "2,6 2,7 1,8",
    ';': "2,3 2,3|2,6 2,7 1,8",
    "'": "2,0 2,2",
    '"': "1,0 1,2|3,0 3,2",
    '!': "2,0 2,4|2,6 2,6",
    '?': "0,1 1,0 3,0 4,1 4,2 3,3 2,4|2,6 2,6",
    '-': "0,3 4,3",
    '(': "3,0 2,1 1,3 2,5 3,6",
    ')': "1,0 2,1 3,3 2,5 1,6",
    '/': "4,0 0,6",
    '%': "0,0 1,0 1,1 0,1 0,0|4,6 3,6 3,5 4,5 4,6|4,0 0,6",
    '$': "2,0 2,6|4,1 3,0 1,0 0,1 0,2 1,3 3,3 4,4 4,5 3,6 1,6 0,5",
    '+': "2,1 2,5|0,3 4,3",
    '=': "0,2 4,2|0,4 4,4",
    '*': "2,0 2,6|0,1 4,5|4,1 0,5",
    '#': "1,0 1,6|3,0 3,6|0,2 4,2|0,4 4,4",
    ':': "2,2 2,2|2,5 2,5",
    '<': "4,0 0,3 4,6",
    '>': "0,0 4,3 0,6",
    '_': "0,6 4,6",
    '[': "3,0 1,0 1,6 3,6",
    ']': "1,0 3,0 3,6 1,6",
    '~': "0,3 1,2 2,3 3,4 4,3",
}


def text_width(s, scale):
    return int(round(len(s) * 6 * scale))


def wrap_text(s, max_w, scale):
    lines = []
    cur = ""
    for word in s.split(" "):
        trial = (cur + " " + word).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.buf = bytearray(bytes(bg) * (w * h))

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i] = c[0]
            self.buf[i + 1] = c[1]
            self.buf[i + 2] = c[2]

    def fill_rect(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.buf[i] = c[0]
                self.buf[i + 1] = c[1]
                self.buf[i + 2] = c[2]

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def hline(self, x, y, w, c, t=1):
        self.fill_rect(x, y, w, t, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        x, y = x0, y0
        while True:
            if t <= 1:
                self.px(x, y, c)
            else:
                self.fill_rect(x - t // 2, y - t // 2, t, t, c)
            if x == x1 and y == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d <= r * r:
                        self.px(xx, yy, c)
                else:
                    if r * r - r <= d <= r * r:
                        self.px(xx, yy, c)

    def polygon(self, pts, c):
        # Scanline fill of a simple polygon.
        ys = [p[1] for p in pts]
        for y in range(min(ys), max(ys) + 1):
            nodes = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                xa = int(round(nodes[k]))
                xb = int(round(nodes[k + 1]))
                self.fill_rect(xa, y, xb - xa + 1, 1, c)

    def polyline(self, pts, c, t=1):
        for a, b in zip(pts, pts[1:]):
            self.line(a[0], a[1], b[0], b[1], c, t)

    def text(self, x, y, s, scale, c, weight=1):
        cx = x
        for ch in s:
            glyph = FONT.get(ch)
            if glyph is None:
                glyph = FONT['?']
            if glyph:
                for stroke in glyph.split("|"):
                    pts = [tuple(int(v) for v in p.split(",")) for p in stroke.split()]
                    if len(pts) == 1:
                        gx, gy = pts[0]
                        self.px(cx + round(gx * scale), y + round(gy * scale), c)
                        if weight > 1:
                            self.fill_rect(cx + round(gx * scale) - 1,
                                           y + round(gy * scale) - 1, 2, 2, c)
                    else:
                        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                            self.line(cx + round(ax * scale), y + round(ay * scale),
                                      cx + round(bx * scale), y + round(by * scale),
                                      c, weight)
            cx += int(round(6 * scale))
        return cx

    def text_centred(self, cx, y, s, scale, c, weight=1):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, c, weight)

    def text_right(self, x, y, s, scale, c, weight=1):
        self.text(x - text_width(s, scale), y, s, scale, c, weight)


# ---------------------------------------------------------------------- png
def write_png(path, canvas):
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw.extend(canvas.buf[y * stride:(y + 1) * stride])
    comp = zlib.compress(bytes(raw), 9)
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

# ------------------------------------------------------------- drawn scenes
def scene_sarov(cv, x, y, w, h):
    """Blast at the Sarov nuclear research centre, Russia."""
    cv.fill_rect(x, y, w, h, SKY)
    # distant hills
    cv.polygon([(x, y + h - 34), (x + 70, y + h - 58), (x + 150, y + h - 40),
                (x + 230, y + h - 62), (x + w, y + h - 38), (x + w, y + h),
                (x, y + h)], (176, 190, 178))
    # research buildings
    cv.fill_rect(x + 18, y + h - 74, 96, 40, (120, 116, 108))
    cv.fill_rect(x + 18, y + h - 84, 96, 10, (88, 84, 78))
    for wx in range(x + 28, x + 104, 16):
        cv.fill_rect(wx, y + h - 66, 9, 12, YELLOW)
    # cooling tower
    cv.polygon([(x + 138, y + h - 34), (x + 146, y + h - 96), (x + 168, y + h - 96),
                (x + 176, y + h - 34)], (104, 100, 94))
    cv.fill_rect(x + 144, y + h - 98, 26, 5, (88, 84, 78))
    # chimney
    cv.fill_rect(x + 196, y + h - 108, 12, 74, (96, 92, 86))
    cv.fill_rect(x + 193, y + h - 112, 18, 5, (80, 76, 70))
    # explosion burst over the tower
    bx, by = x + 252, y + 52
    for ang in range(0, 360, 18):
        import math
        r1 = 12
        r2 = 30 if ang % 36 == 0 else 20
        a = math.radians(ang)
        cv.line(bx + int(r1 * math.cos(a)), by + int(r1 * math.sin(a)),
                bx + int(r2 * math.cos(a)), by + int(r2 * math.sin(a)),
                ORANGE, 3)
    cv.circle(bx, by, 15, YELLOW)
    cv.circle(bx, by, 9, ORANGE)
    cv.circle(bx, by, 4, RED)
    # smoke puffs
    for sx, sy, sr in [(x + 226, y + 30, 13), (x + 244, y + 18, 15),
                       (x + 264, y + 30, 12), (x + 252, y + 8, 10)]:
        cv.circle(sx, sy, sr, SMOKE)
        cv.circle(sx - 3, sy - 3, sr - 6, (170, 168, 162))
    # ground
    cv.fill_rect(x, y + h - 34, w, 34, (74, 70, 64))
    cv.fill_rect(x, y + h - 34, w, 3, (58, 54, 48))


def scene_kyiv(cv, x, y, w, h):
    """Russian strike on the Oasis shopping centre, Kyiv."""
    cv.fill_rect(x, y, w, h, (214, 204, 188))
    # sky smoke column
    for sx, sy, sr in [(x + 210, y + 14, 16), (x + 226, y + 30, 20),
                       (x + 208, y + 48, 17), (x + 230, y + 66, 14)]:
        cv.circle(sx, sy, sr, SMOKE)
        cv.circle(sx - 4, sy - 4, sr - 7, (172, 170, 164))
    # shopping centre block
    cv.fill_rect(x + 24, y + h - 78, 220, 44, (146, 120, 96))
    cv.fill_rect(x + 24, y + h - 86, 220, 8, (110, 88, 70))
    # jagged broken roof
    cv.polygon([(x + 120, y + h - 86), (x + 140, y + h - 64), (x + 158, y + h - 86),
                (x + 178, y + h - 66), (x + 196, y + h - 86)], DARK)
    # shopfront windows, some dark
    for i, wx in enumerate(range(x + 34, x + 234, 26)):
        col = DARK if i in (2, 5) else YELLOW
        cv.fill_rect(wx, y + h - 70, 16, 22, col)
    # fire glow at the break
    cv.circle(x + 158, y + h - 70, 12, ORANGE)
    cv.circle(x + 158, y + h - 70, 6, YELLOW)
    # rubble at the base
    cv.polygon([(x + 30, y + h - 34), (x + 70, y + h - 52), (x + 110, y + h - 34)],
               (96, 90, 84))
    cv.polygon([(x + 150, y + h - 34), (x + 190, y + h - 50), (x + 228, y + h - 34)],
               (110, 104, 96))
    # a small Christmas tree, decorations scattered
    cv.polygon([(x + 258, y + h - 78), (x + 268, y + h - 108), (x + 278, y + h - 78)],
               GREEN)
    cv.fill_rect(x + 265, y + h - 78, 6, 8, (110, 88, 70))
    cv.circle(x + 264, y + h - 92, 2, RED)
    cv.circle(x + 272, y + h - 84, 2, YELLOW)
    # ground
    cv.fill_rect(x, y + h - 34, w, 34, (74, 70, 64))
    cv.fill_rect(x, y + h - 34, w, 3, (58, 54, 48))


def scene_train(cv, x, y, w, h):
    """Kim Jong Un's armoured train on its state visit to China."""
    cv.fill_rect(x, y, w, h, SKY)
    # mountains
    cv.polygon([(x, y + h - 60), (x + 80, y + h - 108), (x + 160, y + h - 60)],
               (150, 168, 178))
    cv.polygon([(x + 120, y + h - 60), (x + 210, y + h - 118), (x + 300, y + h - 60)],
               (168, 184, 192))
    cv.polygon([(x + 196, y + h - 104), (x + 210, y + h - 118), (x + 224, y + h - 104)],
               WHITE)
    # flags: China (red, stars) and North Korea (red-white-blue)
    cv.line(x + 40, y + 12, x + 40, y + 62, DARK, 2)
    cv.fill_rect(x + 40, y + 12, 34, 20, RED)
    cv.circle(x + 48, y + 20, 2, YELLOW)
    cv.circle(x + 56, y + 17, 1, YELLOW)
    cv.circle(x + 60, y + 22, 1, YELLOW)
    cv.circle(x + 55, y + 26, 1, YELLOW)
    cv.line(x + 268, y + 12, x + 268, y + 62, DARK, 2)
    cv.fill_rect(x + 268, y + 12, 34, 7, (36, 90, 168))
    cv.fill_rect(x + 268, y + 19, 34, 7, WHITE)
    cv.fill_rect(x + 268, y + 26, 34, 7, RED)
    cv.circle(x + 278, y + 22, 4, WHITE)
    cv.circle(x + 278, y + 22, 2, RED)
    # train body
    ty = y + h - 92
    cv.fill_rect(x + 30, ty, 260, 44, (38, 74, 52))
    cv.fill_rect(x + 30, ty, 260, 6, (28, 56, 40))
    # loco front
    cv.polygon([(x + 290, ty), (x + 306, ty + 10), (x + 306, ty + 44),
                (x + 290, ty + 44)], (28, 56, 40))
    cv.fill_rect(x + 292, ty + 12, 10, 12, YELLOW)
    # windows
    for wx in range(x + 44, x + 280, 30):
        cv.fill_rect(wx, ty + 12, 18, 14, YELLOW)
    # gold stripe and red star
    cv.fill_rect(x + 30, ty + 34, 260, 4, YELLOW)
    cv.circle(x + 160, ty + 22, 5, RED)
    # wheels and track
    for wx in range(x + 52, x + 300, 42):
        cv.circle(wx, ty + 50, 7, DARK)
        cv.circle(wx, ty + 50, 3, (150, 148, 142))
    cv.fill_rect(x + 10, ty + 60, w - 20, 3, DARK)
    cv.fill_rect(x + 10, ty + 68, w - 20, 3, DARK)
    for sx in range(x + 22, x + w - 10, 24):
        cv.fill_rect(sx, ty + 60, 6, 11, (110, 104, 96))
    # ground
    cv.fill_rect(x, y + h - 22, w, 22, (74, 70, 64))


# ------------------------------------------------------------------ world map
CONTINENTS = [
    # North America
    [(-168, 66), (-150, 70), (-135, 69), (-125, 71), (-115, 68), (-105, 68),
     (-95, 80), (-85, 73), (-80, 73), (-76, 62), (-65, 60), (-60, 55),
     (-55, 47), (-60, 45), (-65, 44), (-70, 42), (-74, 39), (-76, 35),
     (-80, 32), (-81, 26), (-84, 30), (-90, 21), (-94, 18), (-97, 16),
     (-92, 15), (-86, 12), (-83, 9), (-90, 14), (-97, 16), (-105, 20),
     (-110, 24), (-114, 28), (-120, 34), (-124, 40), (-124, 48), (-130, 55),
     (-140, 60), (-152, 58), (-162, 58), (-168, 66)],
    # Greenland
    [(-45, 60), (-40, 64), (-32, 68), (-22, 70), (-25, 76), (-32, 80),
     (-45, 80), (-55, 76), (-58, 70), (-54, 64), (-50, 61)],
    # South America
    [(-80, 10), (-77, 7), (-72, 11), (-64, 10), (-60, 8), (-52, 5),
     (-50, 0), (-44, -3), (-38, -5), (-35, -9), (-38, -15), (-40, -22),
     (-48, -28), (-52, -33), (-58, -38), (-65, -41), (-68, -50),
     (-69, -54), (-73, -50), (-73, -44), (-72, -37), (-70, -30),
     (-70, -23), (-77, -12), (-81, -6), (-81, 0), (-80, 5)],
    # Africa
    [(-17, 15), (-16, 20), (-15, 27), (-10, 31), (-6, 34), (-1, 35),
     (3, 37), (10, 37), (11, 34), (19, 32), (25, 32), (30, 31), (32, 31),
     (34, 28), (37, 22), (39, 18), (43, 12), (48, 11), (51, 11), (51, 10),
     (48, 4), (42, -1), (40, -5), (40, -10), (36, -18), (35, -22),
     (33, -26), (29, -30), (26, -34), (20, -35), (18, -33), (16, -29),
     (13, -18), (12, -13), (9, -4), (9, 4), (4, 6), (-4, 5), (-8, 5),
     (-13, 8), (-17, 12)],
    # Eurasia
    [(-10, 36), (-9, 38), (-9, 43), (-2, 44), (-1, 46), (0, 48), (2, 51),
     (4, 53), (7, 54), (8, 57), (10, 59), (12, 57), (18, 56), (21, 55),
     (21, 58), (24, 59), (28, 60), (30, 62), (30, 66), (32, 70), (40, 68),
     (48, 69), (55, 69), (62, 70), (68, 73), (75, 72), (80, 73), (90, 75),
     (100, 76), (110, 74), (120, 73), (130, 72), (140, 72), (150, 70),
     (160, 70), (170, 67), (178, 65), (178, 62), (170, 60), (163, 60),
     (160, 56), (158, 52), (156, 51), (150, 59), (142, 54), (142, 49),
     (141, 44), (140, 40), (135, 35), (132, 33), (130, 32), (127, 35),
     (126, 38), (122, 39), (121, 32), (120, 28), (116, 23), (110, 20),
     (109, 18), (108, 12), (105, 9), (103, 7), (100, 8), (98, 10),
     (97, 15), (94, 17), (92, 21), (89, 22), (87, 21), (84, 19), (80, 15),
     (80, 13), (77, 8), (75, 10), (73, 16), (72, 20), (70, 21), (68, 23),
     (66, 25), (62, 25), (58, 25), (57, 26), (54, 26), (52, 28), (50, 29),
     (48, 30), (44, 29), (42, 28), (40, 31), (39, 33), (36, 36), (35, 36),
     (33, 35), (30, 36), (28, 37), (27, 37), (26, 38), (23, 36), (22, 37),
     (20, 39), (19, 41), (18, 40), (15, 40), (12, 44), (10, 44), (8, 44),
     (6, 43), (3, 42), (0, 39), (-2, 37), (-6, 36), (-9, 36)],
    # Australia
    [(113, -22), (114, -28), (115, -32), (115, -35), (118, -35), (122, -34),
     (126, -32), (129, -32), (132, -32), (135, -35), (137, -35), (140, -38),
     (144, -38), (147, -39), (150, -37), (153, -32), (153, -27), (151, -24),
     (149, -20), (146, -19), (143, -15), (142, -11), (142, -14), (139, -17),
     (136, -15), (135, -12), (132, -12), (130, -13), (128, -14), (125, -14),
     (122, -17), (119, -20), (116, -21)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    # Japan
    [(130, 31), (132, 33), (134, 34), (137, 35), (139, 35), (140, 38),
     (141, 40), (142, 42), (144, 44), (142, 44), (140, 40), (138, 37),
     (136, 35), (133, 34), (131, 33)],
    # New Zealand
    [(167, -45), (169, -43), (172, -41), (174, -39), (176, -38), (178, -38),
     (175, -40), (173, -42), (170, -44), (167, -46)],
    # Indonesia islands (rough blobs)
    [(95, 5), (98, 3), (100, 0), (97, 2), (95, 4)],
    [(104, -6), (107, -7), (110, -7), (108, -8), (105, -8)],
    [(114, -8), (118, -9), (120, -10), (116, -10), (114, -9)],
    [(130, -3), (134, -4), (136, -5), (133, -6), (130, -5)],
    [(138, -4), (141, -5), (141, -8), (138, -8), (137, -5)],
]

# (lon, lat, brief number, label, label side: 1 = right, -1 = left, 0 = above)
MARKERS = [
    (43, 55, 1, "SAROV", 1),
    (31, 50, 2, "KYIV", 0),
    (116, 40, 4, "BEIJING", 1),
    (139, -4, 8, "WAMENA", 1),
    (77, 29, 10, "NEW DELHI", 1),
    (-112, 33, 5, "PHOENIX", -1),
    (-97, 31, 7, "FORT HOOD", 2),
    (2, 49, 19, "PARIS", -1),
]


def draw_map(cv, x, y, w, h):
    cv.fill_rect(x, y, w, h, SEA)
    cv.rect(x, y, w, h, INK, 1)
    # ocean labels
    cv.text(x + 120, y + h - 22, "ATLANTIC", 1.0, (110, 140, 160))
    cv.text(x + 640, y + 18, "PACIFIC", 1.0, (110, 140, 160))
    cv.text(x + 60, y + 14, "ARCTIC", 1.0, (110, 140, 160))
    for poly in CONTINENTS:
        pts = []
        for lon, lat in poly:
            px = x + int((lon + 180) / 360.0 * w)
            py = y + int((75 - lat) / 135.0 * h)
            pts.append((px, py))
        cv.polygon(pts, LAND)
        cv.polyline(pts + [pts[0]], LAND_EDGE, 1)
    for lon, lat, num, label, side in MARKERS:
        px = x + int((lon + 180) / 360.0 * w)
        py = y + int((75 - lat) / 135.0 * h)
        cv.circle(px, py, 8, RED)
        cv.circle(px, py, 8, WHITE, fill=False)
        ns = str(num)
        cv.text(px - text_width(ns, 1.0) // 2, py - 3, ns, 1.0, WHITE, 1)
        if side == 1:
            cv.text(px + 11, py - 3, label, 1.0, INK, 1)
        elif side == -1:
            cv.text_right(px - 11, py - 3, label, 1.0, INK, 1)
        elif side == 0:
            cv.text(px - text_width(label, 1.0) // 2, py - 17, label, 1.0, INK, 1)
        else:  # below the dot
            cv.text(px - text_width(label, 1.0) // 2, py + 11, label, 1.0, INK, 1)

# ----------------------------------------------------------- the day's briefs
# (headline, source line) — every story reported 4-5 December 2026.
BRIEFS = [
    ("Blast kills five at Russia's nuclear arms centre",
     "Dec 4 - AP, Al Jazeera"),
    ("Kyiv mall hit as Russian strikes enter third day",
     "Dec 4 - Reuters, AFP"),
    ("German embassy in Kyiv damaged in strikes",
     "Dec 4 - AFP, Reuters"),
    ("Kim ends first state visit to China",
     "Dec 4 - Reuters"),
    ("TSMC to invest $100bn more in the US",
     "Dec 4 - Reuters"),
    ("Nvidia chief to face House panel on Dec 10",
     "Dec 4 - Reuters"),
    ("Top court clears Fort Hood firing-squad execution",
     "Dec 4 - AP, USA TODAY"),
    ("Papua riots kill at least 62; 11,000 evacuated",
     "Dec 4 - Al Jazeera, Reuters"),
    ("Strongest El Nino on record to last into 2027",
     "Dec 4 - WMO, UN News"),
    ("India lifts repo rate to 6% to fight inflation",
     "Dec 4 - The Hindu, RBI"),
    ("US women stunned 1-0 by Jamaica in semi-final",
     "Dec 4 - Reuters"),
    ("Italy win first ODI, beating Nepal by 7 wickets",
     "Dec 4 - Reuters"),
    ("Bronze urges FIFA prize-money standard for women",
     "Dec 4 - Reuters"),
    ("Odermatt wins Beaver Creek downhill opener",
     "Dec 4 - Reuters"),
    ("Judge lets Trump close Kennedy Center, for now",
     "Dec 5 - AP"),
    ("Four Texas deputies hurt, suspect dead in standoff",
     "Dec 5 - AP"),
    ("Trump touts AI jobs in Arizona after Nvidia week",
     "Dec 5 - AP"),
    ("Flu surging across US as holidays gather pace",
     "Dec 5 - AP"),
    ("Europe leaders meet in Paris over shadow fleet",
     "Dec 4 - AFP"),
    ("Seoul cuts ex-president's term over drone flights",
     "Dec 4 - AFP"),
    ("Japan to scrap anime fund after heavy losses",
     "Dec 4 - AFP"),
    ("Carney unveils climate plan; Canada to miss goals",
     "Dec 4 - AFP"),
    ("King Charles welcomes launch of AI principles",
     "Dec 4 - AFP"),
    ("Abby Choi murder: ex-husband, in-laws convicted",
     "Dec 4 - AFP"),
    ("Trumps light National Christmas Tree",
     "Dec 4 - AP"),
    ("Judge halts ban on trans girls in school sports",
     "Dec 4 - AP"),
    ("Six 'human zoo' dead head home after 134 years",
     "Dec 4 - AP"),
    ("Gagan Narang to lead Indian Olympic Association",
     "Dec 5 - Jagran Josh"),
    ("Botswana cheetah has four cubs at Kuno, India",
     "Dec 5 - Jagran Josh"),
    ("Gukesh draws Game 7 in World Chess Championship",
     "Dec 5 - Jagran Josh"),
    ("Global equity funds draw $17.1bn in a week",
     "Dec 4 - Reuters, LSEG"),
    ("Russian oil discounts widen as India buys Saudi",
     "Dec 4 - Reuters"),
    ("Cuba condemns 'flagrant' airspace violation",
     "Dec 5 - Times of India"),
]

FEATURES = [
    ("BLAST AT RUSSIA'S NUCLEAR ARMS CENTRE",
     "Five killed at Sarov; officials say no radiation risk",
     "AP / Al Jazeera - Dec 4"),
    ("KYIV MALL HIT IN THIRD DAY OF STRIKES",
     "Four killed at the Oasis centre; German embassy damaged",
     "Reuters / AFP - Dec 4"),
    ("KIM ENDS FIRST STATE VISIT TO CHINA",
     "Armoured train home after talks with Xi in Beijing",
     "Reuters - Dec 4"),
]


# ------------------------------------------------------------------- layout
def draw_page(cv):
    cv.fill_rect(0, 0, W, H, PAPER)
    cv.rect(6, 6, W - 12, H - 12, INK, 2)
    cv.rect(12, 12, W - 24, H - 24, INK, 1)

    # --- masthead
    cv.text_centred(W // 2, 24, "THE WORLD TODAY", 6.0, NAVY, 3)
    cv.hline(20, 68, W - 40, INK, 2)
    cv.hline(20, 72, W - 40, INK, 1)
    cv.text(20, 80, "No. 340", 1.2, GREY)
    cv.text_centred(W // 2, 78, "SATURDAY, 5 DECEMBER 2026", 2.2, RED, 2)
    cv.text_right(W - 20, 80, "ONE DAY - ONE PAGE", 1.2, GREY)
    cv.hline(20, 106, W - 40, INK, 2)
    cv.hline(20, 110, W - 40, INK, 1)

    # --- three drawn scenes
    panel_w = 320
    panel_xs = [16, 352, 688]
    scenes = [scene_sarov, scene_kyiv, scene_train]
    for px, scene, (head, sub, src) in zip(panel_xs, scenes, FEATURES):
        cv.rect(px, 118, panel_w, 148, INK, 1)
        scene(cv, px + 1, 119, panel_w - 2, 146)
        lines = wrap_text(head, panel_w - 8, 1.5)
        yy = 274
        for ln in lines[:2]:
            cv.text(px + 4, yy, ln, 1.5, INK, 2)
            yy += 13
        cv.text(px + 4, yy + 1, sub, 1.0, INK, 1)
        cv.text(px + 4, yy + 12, src, 1.0, GREY, 1)

    # --- world map band
    cv.text(16, 336, "WHERE THE DAY HAPPENED", 1.5, NAVY, 2)
    cv.text_right(1008, 338,
                  "Dots mark the big stories - see their numbers below",
                  1.0, GREY)
    draw_map(cv, 16, 356, 992, 108)

    # --- briefs
    cv.hline(16, 476, 992, INK, 2)
    cv.text(16, 484, "THE DAY IN BRIEF", 1.8, NAVY, 2)
    cv.text_right(1008, 486, "33 STORIES - ALL REPORTED 4-5 DEC 2026",
                  1.2, GREY)
    col_xs = [16, 352, 688]
    row_h = 43
    top = 508
    for i, (head, src) in enumerate(BRIEFS):
        col = i // 11
        row = i % 11
        bx = col_xs[col]
        by = top + row * row_h
        num = str(i + 1)
        cv.fill_rect(bx, by, 18, 18, RED)
        cv.text(bx + 9 - text_width(num, 1.0) // 2, by + 5, num, 1.0, WHITE, 1)
        lines = wrap_text(head, 320 - 26, 1.5)
        yy = by
        for ln in lines[:2]:
            cv.text(bx + 26, yy, ln, 1.5, INK, 2)
            yy += 13
        cv.text(bx + 26, by + 28, src, 1.0, GREY, 1)

    # --- footer
    cv.hline(16, 986, 992, INK, 1)
    cv.text_centred(W // 2, 991,
                    "Sources: Reuters, AP, AFP, BBC, Al Jazeera, WMO, RBI, USA TODAY",
                    1.0, GREY)
    cv.text_centred(W // 2, 1001,
                    "Drawn by program - no photograph - Every story dated and sourced",
                    1.0, GREY)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "."
    os.makedirs(out_dir, exist_ok=True)
    cv = Canvas(W, H, PAPER)
    draw_page(cv)
    write_png(os.path.join(out_dir, "entry.png"), cv)


if __name__ == "__main__":
    main()
