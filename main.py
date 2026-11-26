#!/usr/bin/env python3
"""The World in One Day - Wednesday 25 November 2026.

Draws a 1024x1024 newspaper-style poster of the six most consequential
world news stories of Wednesday 25 November 2026 and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output).

Pure Python 3 standard library only: no network, no third-party packages.
Deterministic: two runs write byte-identical files. After writing, the
program re-reads the file from disk and verifies its sha256.
"""

import hashlib
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is seven rows; each row is a 5-bit number,
# bit 4 is the leftmost column, bit 0 the rightmost.
# ---------------------------------------------------------------------------

FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (15, 16, 16, 16, 16, 16, 15),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (15, 16, 16, 23, 17, 17, 14),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (31, 4, 4, 4, 4, 4, 31),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 25, 21, 19, 19, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 20, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 19, 21, 25, 17, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (14, 16, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 2, 4, 4, 4),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 1, 14),
}

FONT.update({
    "a": (0, 0, 14, 1, 15, 17, 15),
    "b": (16, 16, 30, 17, 17, 17, 30),
    "c": (0, 0, 15, 16, 16, 16, 15),
    "d": (1, 1, 15, 17, 17, 17, 15),
    "e": (0, 0, 14, 17, 31, 16, 14),
    "f": (6, 9, 8, 30, 8, 8, 8),
    "g": (14, 16, 16, 14, 1, 17, 14),
    "h": (16, 16, 30, 17, 17, 17, 17),
    "i": (0, 4, 0, 12, 4, 4, 14),
    "j": (0, 2, 0, 6, 2, 2, 12),
    "k": (16, 16, 18, 20, 24, 20, 18),
    "l": (12, 4, 4, 4, 4, 4, 14),
    "m": (0, 0, 26, 21, 21, 21, 21),
    "n": (0, 0, 30, 17, 17, 17, 17),
    "o": (0, 0, 14, 17, 17, 17, 14),
    "p": (0, 0, 30, 17, 30, 16, 16),
    "q": (0, 15, 17, 17, 15, 1, 1),
    "r": (0, 0, 22, 25, 16, 16, 16),
    "s": (0, 0, 15, 16, 14, 1, 30),
    "t": (8, 8, 30, 8, 8, 8, 6),
    "u": (0, 0, 17, 17, 17, 19, 13),
    "v": (0, 0, 17, 17, 17, 10, 4),
    "w": (0, 0, 17, 21, 21, 21, 10),
    "x": (0, 0, 17, 10, 4, 10, 17),
    "y": (0, 17, 17, 17, 15, 2, 12),
    "z": (0, 0, 31, 2, 4, 8, 31),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 12, 8),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 12, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 2, 4, 0, 4),
    "-": (0, 0, 0, 14, 0, 0, 0),
    "(": (2, 4, 4, 4, 4, 4, 2),
    ")": (8, 4, 4, 4, 4, 4, 8),
    "/": (1, 1, 2, 2, 4, 4, 8),
    "%": (25, 26, 2, 4, 8, 22, 19),
    "&": (6, 18, 20, 8, 21, 18, 13),
    "+": (0, 4, 4, 31, 4, 4, 0),
    "=": (0, 0, 31, 0, 31, 0, 0),
    "*": (0, 10, 14, 31, 14, 10, 0),
    "$": (4, 15, 20, 14, 5, 30, 4),
    "#": (10, 10, 31, 10, 31, 10, 10),
    "@": (14, 17, 23, 21, 22, 16, 14),
    "_": (0, 0, 0, 0, 0, 0, 31),
    '"': (10, 10, 10, 0, 0, 0, 0),
    "'": (4, 4, 8, 0, 0, 0, 0),
})

# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------

PAPER = (246, 239, 221)
CARD = (255, 253, 246)
INK = (25, 25, 25)
RED = (166, 30, 30)
BLUE = (31, 78, 121)
TEAL = (14, 107, 107)
GOLD = (192, 138, 0)
GREY = (120, 116, 104)
LIGHT_BLUE = (214, 228, 240)
LIGHT_GREEN = (216, 232, 214)
SAND = (238, 224, 192)
LIGHT_ORANGE = (246, 220, 190)
NAVY = (18, 32, 64)
WHITE = (255, 255, 255)
YELLOW = (240, 196, 25)
ORANGE = (230, 126, 34)
FLAME = (243, 156, 18)

W = 1024
H = 1024


class Canvas:
    """A tiny RGB raster with filled shapes and bitmap text."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg[0] for _ in range(w * h))
        self.px = bytearray(w * h * 3)
        for i in range(w * h):
            self.px[3 * i] = bg[0]
            self.px[3 * i + 1] = bg[1]
            self.px[3 * i + 2] = bg[2]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = 3 * (y * self.w + x)
            self.px[i] = c[0]
            self.px[i + 1] = c[1]
            self.px[i + 2] = c[2]

    def rect(self, x, y, w, h, c):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, c)

    def hline(self, x, y, w, c):
        for xx in range(x, x + w):
            self.set(xx, y, c)

    def vline(self, x, y, h, c):
        for yy in range(y, y + h):
            self.set(x, yy, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                    self.set(xx, yy, c)

    def ring(self, cx, cy, r, c):
        for a in range(360):
            import math
            x = cx + int(r * math.cos(math.radians(a)))
            y = cy + int(r * math.sin(math.radians(a)))
            self.set(x, y, c)

    def triangle(self, p1, p2, p3, c):
        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        for yy in range(min(ys), max(ys) + 1):
            row = []
            for (ax, ay), (bx, by) in ((p1, p2), (p2, p3), (p3, p1)):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by) or yy == max(ys):
                    t = (yy - ay) / (by - ay)
                    row.append(int(ax + t * (bx - ax)))
            if len(row) >= 2:
                for xx in range(min(row), max(row) + 1):
                    self.set(xx, yy, c)

    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def text(self, text, x, y, scale, c):
        cx = x
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += 6 * scale
        return cx

    def text_centred(self, text, cx, y, scale, c):
        self.text(text, cx - self.text_width(text, scale) // 2, y, scale, c)

    def wrap(self, text, max_w, scale):
        """Greedy word wrap; returns a list of lines."""
        lines = []
        cur = ""
        for word in text.split(" "):
            trial = word if not cur else cur + " " + word
            if self.text_width(trial, scale) <= max_w:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def encode_png(cv):
    """Encode the canvas as a deterministic PNG (filter 0, level 9)."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Small drawn illustrations, one per story. Each draws inside the box
# (x, y, w, h) on the canvas.
# ---------------------------------------------------------------------------

def illo_tariffs(cv, x, y, w, h):
    cv.rect(x, y, w, h, LIGHT_BLUE)
    # sea
    cv.rect(x, y + h - 16, w, 16, BLUE)
    cv.hline(x + 8, y + h - 10, 40, WHITE)
    cv.hline(x + w - 60, y + h - 7, 46, WHITE)
    # hull
    cv.triangle((x + 30, y + h - 16), (x + w - 30, y + h - 16),
                (x + w - 44, y + h - 34), (58, 90, 120))
    cv.rect(x + 30, y + h - 34, w - 74, 18, (58, 90, 120))
    # containers
    cv.rect(x + 52, y + 12, 46, 20, RED)
    cv.rect(x + 104, y + 12, 46, 20, GOLD)
    cv.rect(x + 156, y + 12, 46, 20, TEAL)
    cv.rect(x + 78, y + 34, 46, 12, (90, 60, 30))
    # big percent sign
    cv.text("%", x + w - 92, y + 8, 4, RED)


def illo_kyiv(cv, x, y, w, h):
    cv.rect(x, y, w, h, (226, 224, 214))
    # skyline
    base = y + h - 12
    for bx, bw, bh in ((8, 34, 34), (48, 26, 48), (80, 40, 28),
                       (126, 30, 52), (162, 36, 36), (204, 28, 44),
                       (238, 34, 30), (278, 30, 50), (314, 36, 34),
                       (356, 30, 46), (392, 34, 30)):
        cv.rect(x + bx, base - bh, bw, bh, (70, 70, 78))
        for wy in range(base - bh + 6, base - 4, 12):
            cv.rect(x + bx + 6, wy, 5, 6, YELLOW)
    cv.rect(x, base, w, 12, (50, 50, 56))
    # explosion burst top right
    cx, cy = x + w - 70, y + 16
    cv.disc(cx, cy, 12, YELLOW)
    cv.disc(cx, cy, 6, ORANGE)
    for dx, dy in ((-26, -8), (24, -12), (-20, 14), (26, 10), (0, -24), (-6, 24)):
        cv.line(cx, cy, cx + dx, cy + dy, ORANGE)
    # falling missile trail
    cv.line(x + 30, y + 8, x + 90, y + 40, RED)
    cv.disc(x + 90, y + 40, 4, RED)


def illo_congo(cv, x, y, w, h):
    cv.rect(x, y, w, h, LIGHT_GREEN)
    # medical tent: red roof over white walls
    cv.triangle((x + 20, y + h - 30), (x + 150, y + h - 30),
                (x + 85, y + 10), (200, 60, 50))
    cv.rect(x + 34, y + h - 30, 102, 16, (240, 240, 235))
    cv.rect(x + 76, y + h - 14, 18, 14, INK)
    # cross badge
    cx, cy = x + w - 62, y + 30
    cv.disc(cx, cy, 24, WHITE)
    cv.rect(cx - 4, cy - 14, 8, 28, RED)
    cv.rect(cx - 14, cy - 4, 28, 8, RED)
    # shield
    cv.rect(x + w - 96, y + h - 30, 66, 22, TEAL)
    cv.text("UN", x + w - 82, y + h - 26, 2, WHITE)
    # ground
    cv.rect(x, y + h - 6, w, 6, (120, 150, 100))


def illo_nigeria(cv, x, y, w, h):
    cv.rect(x, y, w, h, SAND)
    # sun
    cv.disc(x + w - 46, y + 18, 13, GOLD)
    # huts
    for hx in (30, 150, 280):
        cv.rect(x + hx, y + 34, 66, 26, (150, 100, 55))
        cv.triangle((x + hx - 8, y + 36), (x + hx + 74, y + 36),
                    (x + hx + 33, y + 8), (120, 70, 35))
        cv.rect(x + hx + 26, y + 46, 14, 14, INK)
    # ground and warning sign
    cv.rect(x, y + h - 10, w, 10, (170, 130, 80))
    cv.triangle((x + w - 58, y + h - 12), (x + w - 14, y + h - 12),
                (x + w - 36, y + h - 44), YELLOW)
    cv.text("!", x + w - 40, y + h - 40, 2, INK)


def illo_egypt(cv, x, y, w, h):
    cv.rect(x, y, w, h, LIGHT_ORANGE)
    # road
    cv.rect(x, y + h - 18, w, 18, (90, 90, 96))
    cv.hline(x + 10, y + h - 9, 60, WHITE)
    cv.hline(x + 150, y + h - 9, 60, WHITE)
    cv.hline(x + 300, y + h - 9, 60, WHITE)
    # tanker truck
    cv.rect(x + 60, y + 22, 190, 26, (200, 200, 205))
    cv.disc(x + 60, y + 35, 13, (200, 200, 205))
    cv.disc(x + 250, y + 35, 13, (200, 200, 205))
    cv.rect(x + 258, y + 26, 52, 22, RED)
    cv.rect(x + 268, y + 30, 18, 8, LIGHT_BLUE)
    cv.disc(x + 92, y + 52, 9, INK)
    cv.disc(x + 210, y + 52, 9, INK)
    cv.disc(x + 286, y + 52, 9, INK)
    # flames
    cv.triangle((x + 330, y + 26), (x + 380, y + 26),
                (x + 355, y - 2), YELLOW)
    cv.triangle((x + 344, y + 26), (x + 368, y + 26),
                (x + 356, y + 6), ORANGE)
    cv.disc(x + 396, y + 30, 6, YELLOW)


def illo_space(cv, x, y, w, h):
    cv.rect(x, y, w, h, NAVY)
    # stars
    for sx, sy in ((20, 10), (60, 26), (120, 8), (180, 20), (250, 12),
                   (320, 24), (380, 10), (420, 30), (90, 44), (300, 44)):
        cv.disc(x + sx, y + sy, 2, WHITE)
    # planet
    cv.disc(x + 40, y + h - 22, 14, TEAL)
    cv.line(x + 20, y + h - 14, x + 60, y + h - 28, GOLD)
    # rocket
    rx = x + w // 2 - 10
    cv.rect(rx, y + 16, 20, 30, WHITE)
    cv.triangle((rx, y + 16), (rx + 20, y + 16), (rx + 10, y + 2), RED)
    cv.rect(rx - 8, y + 40, 8, 12, RED)
    cv.rect(rx + 20, y + 40, 8, 12, RED)
    cv.triangle((rx + 4, y + 46), (rx + 16, y + 46),
                (rx + 10, y + h - 8), ORANGE)
    cv.disc(rx + 10, y + 30, 5, LIGHT_BLUE)
    cv.disc(rx + 10, y + 30, 2, INK)


ILLOS = (illo_tariffs, illo_kyiv, illo_congo,
         illo_nigeria, illo_egypt, illo_space)

# ---------------------------------------------------------------------------
# The six stories: (kicker, headline, body, illustration)
# ---------------------------------------------------------------------------

STORIES = [
    ("TRADE - WASHINGTON",
     "US TARIFFS HIT 14 PARTNERS",
     "Washington proposed new tariffs on 14 partners, citing excess "
     "factory capacity. China faces the highest rate, 20%.",
     0),
    ("WAR IN UKRAINE - KYIV",
     "MISSILES STRIKE KYIV",
     "Russian missiles hit Kyiv late on Wednesday, the mayor said. "
     "An overnight attack cut power in five regions.",
     1),
    ("HEALTH - DR CONGO",
     "EBOLA TEAM RESCUED IN CONGO",
     "UN peacekeepers evacuated 10 health workers trapped by fighting "
     "in eastern Congo, as clashes disrupted the Ebola response.",
     2),
    ("SECURITY - NIGERIA",
     "AT LEAST 30 KILLED IN NIGERIA",
     "Suspected militants killed at least 30 people and burned homes "
     "in villages in Niger state, residents said.",
     3),
    ("DISASTER - EGYPT",
     "TANKER FIRE KILLS 31 IN CAIRO",
     "A fuel tanker overturned and caught fire on the Ring Road in "
     "Giza, killing at least 31 people and injuring 21.",
     4),
    ("SPACE - CHINA",
     "PAKISTAN'S FIRST ASTRONAUT FLIES",
     "China launched Shenzhou-24 with Pakistan's first astronaut, "
     "Muhammad Zeeshan Ali, and two Chinese crewmates. It docked with "
     "Tiangong hours later.",
     5),
]


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------

def build():
    cv = Canvas(W, H, PAPER)
    # outer frame
    cv.rect(0, 0, W, 6, INK)
    cv.rect(0, H - 6, W, 6, INK)
    cv.rect(0, 0, 6, H, INK)
    cv.rect(W - 6, 0, 6, H, INK)

    # masthead
    cv.text_centred("THE WORLD IN ONE DAY", W // 2, 26, 6, INK)
    cv.hline(60, 84, W - 120, INK)
    cv.hline(60, 88, W - 120, INK)

    # date band
    cv.rect(60, 100, W - 120, 44, RED)
    cv.text_centred("WEDNESDAY 25 NOVEMBER 2026", W // 2, 112, 3, WHITE)

    # standfirst
    cv.text_centred("Six stories that shaped the day, from every corner "
                    "of the globe.", W // 2, 156, 2, GREY)

    # story cards: 2 columns x 3 rows
    cw, chh = 480, 250
    gap = 16
    x0, y0 = 24, 176
    for i, (kicker, headline, body, illo_idx) in enumerate(STORIES):
        col = i % 2
        row = i // 2
        cx = x0 + col * (cw + gap)
        cy = y0 + row * (chh + 12)
        cv.rect(cx, cy, cw, chh, CARD)
        # card border
        cv.hline(cx, cy, cw, INK)
        cv.hline(cx, cy + chh - 1, cw, INK)
        cv.vline(cx, cy, chh, INK)
        cv.vline(cx + cw - 1, cy, chh, INK)
        # kicker
        cv.text(kicker, cx + 14, cy + 12, 2, RED)
        # illustration strip
        ILLOS[illo_idx](cv, cx + 14, cy + 32, cw - 28, 70)
        # headline
        hy = cy + 110
        for line in cv.wrap(headline, cw - 28, 3):
            cv.text(line, cx + 14, hy, 3, INK)
            hy += 26
        # body
        by = cy + 166
        for line in cv.wrap(body, cw - 28, 2)[:4]:
            cv.text(line, cx + 14, by, 2, INK)
            by += 18

    # footer
    cv.text_centred("Sources: Reuters - CNN - AP - 25 November 2026",
                    W // 2, 962, 2, GREY)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    data = encode_png(build())
    with open(path, "wb") as f:
        f.write(data)
    # re-read the file from disk and verify its sha256
    with open(path, "rb") as f:
        on_disk = f.read()
    digest = hashlib.sha256(on_disk).hexdigest()
    if on_disk != data or hashlib.sha256(data).hexdigest() != digest:
        print("ERROR: written file does not match generated bytes",
              file=sys.stderr)
        return 1
    print("wrote %s (%d bytes) sha256=%s" % (path, len(on_disk), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
