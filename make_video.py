#!/usr/bin/env python3
"""Astral Age Sprint - original procedural pilot video generator.

Everything is drawn/synthesised from scratch with the Python standard
library only (deterministic, seeded); ffmpeg only encodes the raw frames
and the synthesised WAV into video.mp4. No borrowed art, footage, music,
fonts or characters: the hooded star-traveller, crystal wyrm, floating
temple and every landscape are original shapes defined below.

Usage:
    python3 make_video.py            # writes video.mp4 (60 s, 720x1280)
    python3 make_video.py --preview  # writes preview.jpg (8 scene centres)
"""
import math
import os
import random
import struct
import subprocess
import sys
import wave

W, H, FPS, DUR = 720, 1280, 24, 60
SCENES = 8
SCENE_LEN = DUR / SCENES
HERE = os.path.dirname(os.path.abspath(__file__))


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Frame:
    def __init__(self, buf=None):
        self.buf = bytearray(W * H * 3) if buf is None else bytearray(buf)

    def span(self, y, x0, x1, color):
        y = int(y)
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        self.buf[i:i + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)

    def span_alpha(self, y, x0, x1, color, alpha):
        y = int(y)
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
        b = self.buf
        ia = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = (y * W + x) * 3
            b[i] = int(b[i] * ia + color[0] * alpha)
            b[i + 1] = int(b[i + 1] * ia + color[1] * alpha)
            b[i + 2] = int(b[i + 2] * ia + color[2] * alpha)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0), int(y1) + 1):
            self.span(y, x0, x1, color)

    def rect_alpha(self, x0, y0, x1, y1, color, alpha):
        for y in range(int(y0), int(y1) + 1):
            self.span_alpha(y, x0, x1, color, alpha)

    def circle(self, cx, cy, r, color, alpha=None):
        r = int(r)
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            if alpha is None:
                self.span(cy + dy, cx - dx, cx + dx, color)
            else:
                self.span_alpha(cy + dy, cx - dx, cx + dx, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=None):
        for dy in range(-int(ry), int(ry) + 1):
            t = 1.0 - (dy / ry) ** 2
            if t < 0:
                continue
            dx = int(rx * math.sqrt(t))
            if alpha is None:
                self.span(cy + dy, cx - dx, cx + dx, color)
            else:
                self.span_alpha(cy + dy, cx - dx, cx + dx, color, alpha)

    def poly(self, pts, color, alpha=None):
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                if alpha is None:
                    self.span(y, xs[i], xs[i + 1], color)
                else:
                    self.span_alpha(y, xs[i], xs[i + 1], color, alpha)

    def line(self, x0, y0, x1, y1, width, color):
        steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        max(1, width // 2), color)

    def glow(self, cx, cy, r, color):
        for rr, a in ((r, 0.10), (r * 0.65, 0.16), (r * 0.4, 0.25)):
            self.circle(cx, cy, rr, color, alpha=a)
        self.circle(cx, cy, max(3, r * 0.16), (255, 252, 235))


# --- tiny original 5x7 bitmap font (rows of 5 bits) -------------------------
FONT = {
    'A': [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    'B': [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    'C': [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
    'D': [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C],
    'E': [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    'F': [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    'G': [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F],
    'H': [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    'I': [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    'J': [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    'K': [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    'L': [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    'M': [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    'N': [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
    'O': [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    'P': [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    'Q': [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    'R': [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    'S': [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    'T': [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    'U': [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    'V': [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    'W': [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    'X': [0x11, 0x0A, 0x04, 0x04, 0x04, 0x0A, 0x11],
    'Y': [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    'Z': [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    ' ': [0] * 7, '-': [0, 0, 0, 0x1F, 0, 0, 0],
    '.': [0, 0, 0, 0, 0, 0x0C, 0x0C], "'": [0x04, 0x04, 0x08, 0, 0, 0, 0],
}


def text_width(s, scale, tracking=2):
    return len(s) * (5 + tracking) * scale - tracking * scale


def draw_text(fr, s, cx, y, scale, color, tracking=2):
    x = cx - text_width(s, scale, tracking) // 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (0x10 >> col):
                    fr.rect(x + col * scale, y + row * scale,
                            x + col * scale + scale - 1,
                            y + row * scale + scale - 1, color)
        x += (5 + tracking) * scale


def draw_title(fr, s, cx, y, scale):
    for dx, dy, col in ((4, 4, (40, 8, 70)), (-3, 0, (0, 190, 220)),
                        (3, 0, (230, 60, 170))):
        draw_text(fr, s, cx + dx, y + dy, scale, col)
    draw_text(fr, s, cx, y, scale, (255, 240, 200))


# --- scene building blocks --------------------------------------------------
def gradient(top, mid, bottom):
    fr = Frame()
    for y in range(H):
        t = y / H
        col = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, bottom, t * 2 - 1)
        fr.span(y, 0, W - 1, col)
    return fr


def stars(fr, rng, n=260, ymax=1000):
    for _ in range(n):
        x, y = rng.randrange(W), rng.randrange(ymax)
        b = rng.choice((120, 170, 220, 255))
        col = (b, b, min(255, b + 20))
        fr.rect(x, y, x + 1, y + 1, col)
        if rng.random() < 0.08:  # sparkle cross
            fr.span(y, x - 4, x + 5, col)
            for dy in range(-4, 5):
                fr.span(y + dy, x, x, col)


def nebula(fr, rng, colors, n=26, ymax=900):
    for _ in range(n):
        fr.circle(rng.randrange(W), rng.randrange(ymax),
                  rng.randrange(60, 230), rng.choice(colors), alpha=0.07)


def planet(fr, cx, cy, r, c_dark, c_mid, c_light, ring=None):
    if ring:
        for rr in range(int(r * 1.95), int(r * 1.25), -7):
            fr.ellipse(cx, cy + r * 0.18, rr, rr * 0.30, ring, alpha=0.55)
    for dy in range(-r, r + 1):
        dx = int(math.sqrt(max(0, r * r - dy * dy)))
        t = (dy + r) / (2 * r)
        col = lerp(c_light, c_mid, t) if t < 0.55 else lerp(c_mid, c_dark, (t - 0.55) / 0.45)
        fr.span(cy + dy, cx - dx, cx + dx, col)
    # banding + terminator shade
    for i, yy in enumerate(range(cy - r // 2, cy + r // 2, max(8, r // 6))):
        dx = int(math.sqrt(max(0, r * r - (yy - cy) ** 2)))
        fr.rect_alpha(cx - dx, yy, cx + dx, yy + 5,
                      c_light if i % 2 else c_dark, 0.20)
    fr.circle(cx + r * 0.55, cy, r * 0.92, (5, 5, 30), alpha=0.28)
    if ring:  # front arc of the ring
        for rr in range(int(r * 1.95), int(r * 1.25), -7):
            for a_deg in range(8, 173, 2):
                a = math.radians(a_deg)
                x = cx + rr * math.cos(a)
                y = cy + r * 0.18 + rr * 0.30 * math.sin(a)
                fr.circle(x, y, 4, ring, alpha=0.8)


def ridge(fr, ybase, amp, color, seed, jag=9):
    rng = random.Random(seed)
    pts = [(0, H)]
    x = 0
    while x < W:
        pts.append((x, ybase - rng.randrange(0, amp)))
        x += rng.randrange(40, 110)
    pts += [(W, ybase - rng.randrange(0, amp)), (W, H)]
    fr.poly(pts, color)


def crystal(fr, cx, base, h, wdt, color, light):
    fr.poly([(cx - wdt, base), (cx, base - h), (cx + wdt, base)], color)
    fr.poly([(cx, base - h), (cx + wdt, base), (cx, base)], light)


def traveller(fr, cx, base, s, cloak=(16, 10, 44), rim=(90, 230, 255),
              orb=(255, 205, 90)):
    """Original hooded star-traveller silhouette, s = height in px."""
    u = s / 100.0
    # rim-light ghost offset behind
    for dx, col in ((-4, rim), (0, cloak)):
        x = cx + dx
        fr.poly([(x - 26 * u, base), (x - 17 * u, base - 62 * u),
                 (x - 8 * u, base - 84 * u), (x + 8 * u, base - 84 * u),
                 (x + 17 * u, base - 62 * u), (x + 27 * u, base),
                 (x + 12 * u, base - 5 * u), (x, base - 1 * u),
                 (x - 13 * u, base - 6 * u)], col)
        fr.circle(x, base - 86 * u, 15 * u, col)          # hood
        fr.poly([(x - 15 * u, base - 80 * u), (x, base - 108 * u),
                 (x + 15 * u, base - 80 * u)], col)       # hood peak
    # face shadow + glowing eyes
    fr.ellipse(cx, base - 85 * u, 9 * u, 11 * u, (4, 3, 18))
    fr.circle(cx - 4 * u, base - 86 * u, max(2, 1.8 * u), (160, 250, 255))
    fr.circle(cx + 4 * u, base - 86 * u, max(2, 1.8 * u), (160, 250, 255))
    # scarf ribbon
    fr.poly([(cx - 8 * u, base - 72 * u), (cx - 34 * u, base - 60 * u),
             (cx - 30 * u, base - 50 * u), (cx - 6 * u, base - 62 * u)],
            (200, 40, 110))
    # belt star + cloak trim
    fr.circle(cx, base - 48 * u, max(2, 3 * u), orb)
    fr.line(cx - 20 * u, base - 8 * u, cx + 21 * u, base - 8 * u,
            max(2, int(2 * u)), (120, 90, 220))
    # staff with glowing orb
    sx = cx + 30 * u
    fr.line(sx, base, sx + 6 * u, base - 104 * u, max(3, int(3 * u)),
            (70, 45, 25))
    fr.glow(sx + 7 * u, base - 110 * u, 20 * u, orb)


def caption(fr, s):
    fr.rect_alpha(0, H - 118, W - 1, H - 34, (4, 2, 22), 0.72)
    fr.span(H - 118, 60, W - 61, (240, 190, 90))
    fr.span(H - 35, 60, W - 61, (240, 190, 90))
    draw_text(fr, s, W // 2, H - 98, 4, (255, 238, 205), tracking=3)


PALETTES = [
    ((10, 6, 48), (38, 16, 96), (8, 40, 80)),      # indigo opening
    ((4, 34, 40), (8, 80, 74), (6, 26, 44)),       # emerald forest
    ((30, 8, 66), (84, 30, 120), (20, 10, 60)),    # violet temple
    ((16, 4, 54), (110, 24, 110), (10, 20, 80)),   # magenta gate
    ((3, 16, 58), (6, 60, 110), (4, 30, 70)),      # nebula sea
    ((44, 10, 74), (150, 52, 110), (30, 12, 66)),  # wyrm sunset
    ((3, 26, 44), (8, 70, 66), (5, 20, 40)),       # aurora circle
    ((24, 10, 64), (170, 80, 80), (20, 16, 60)),   # dawn finale
]
CAPTIONS = ["THE STAR ROAD OPENS", "THE CRYSTAL FOREST", "THE FLOATING TEMPLE",
            "THE GATE OF TWIN MOONS", "THE NEBULA SEA", "THE CRYSTAL WYRM",
            "THE STONE CIRCLE", "THE SPRINT BEGINS"]


def build_background(idx):
    rng = random.Random(1234 + idx * 77)
    top, mid, bot = PALETTES[idx]
    fr = gradient(top, mid, bot)
    nebula(fr, rng, [(90, 60, 200), (0, 170, 200), (220, 70, 170),
                     (60, 220, 180)])
    stars(fr, rng)

    if idx == 0:  # opening: ringed planet over cliff
        planet(fr, 360, 420, 200, (30, 40, 120), (90, 110, 220),
               (190, 220, 255), ring=(240, 200, 130))
        fr.circle(652, 262, 27, (235, 240, 255))
        fr.circle(642, 254, 23, (30, 22, 80), alpha=0.55)
        ridge(fr, 1010, 130, (26, 18, 70), 11)
        ridge(fr, 1120, 90, (12, 8, 40), 12)
    elif idx == 1:  # crystal forest
        fr.circle(120, 180, 58, (210, 255, 235))
        fr.circle(100, 165, 52, (10, 60, 60), alpha=0.45)
        for i in range(16):
            cx = rng.randrange(-20, W + 20)
            crystal(fr, cx, 1160, rng.randrange(320, 760),
                    rng.randrange(26, 60), (10, 90, 96), (90, 240, 210))
        ridge(fr, 1150, 60, (5, 30, 34), 21)
    elif idx == 2:  # floating temple island
        planet(fr, 590, 210, 95, (90, 40, 120), (180, 100, 210),
               (255, 210, 240))
        # island rock
        fr.poly([(150, 640), (570, 640), (470, 830), (360, 940),
                 (250, 830)], (40, 26, 84))
        fr.poly([(150, 640), (570, 640), (520, 700), (200, 700)],
                (70, 44, 120))
        # temple: columns, dome, spire
        for cx in range(215, 520, 52):
            fr.rect(cx, 470, cx + 22, 640, (235, 220, 190))
        fr.rect(185, 440, 535, 472, (250, 230, 180))
        fr.ellipse(360, 440, 150, 105, (240, 170, 70))
        fr.poly([(348, 360), (360, 240), (372, 360)], (255, 210, 110))
        fr.glow(360, 225, 46, (255, 220, 120))
        for cx in (215, 330, 470):  # light waterfalls
            fr.rect_alpha(cx, 700, cx + 16, 1080, (120, 230, 255), 0.35)
        ridge(fr, 1200, 70, (16, 8, 46), 31)
    elif idx == 3:  # portal gate, twin moons
        fr.circle(130, 200, 66, (240, 235, 255))
        fr.circle(590, 200, 66, (255, 220, 235))
        fr.circle(112, 185, 58, (70, 20, 90), alpha=0.4)
        fr.circle(608, 185, 58, (70, 20, 90), alpha=0.4)
        # gate ring
        for rr in range(300, 238, -6):
            fr.circle(360, 620, rr, (255, 200, 110) if rr % 12 else
                      (120, 230, 255), alpha=0.85)
        fr.circle(360, 620, 236, (30, 10, 80))
        nebula(fr, rng, [(200, 80, 220), (60, 200, 255)], n=14, ymax=850)
        stars(fr, rng, n=120, ymax=850)
        for cx in (70, 650):  # gate pillars
            fr.rect(cx - 26, 560, cx + 26, 1160, (34, 22, 78))
            crystal(fr, cx, 560, 150, 30, (150, 60, 200), (255, 160, 240))
        ridge(fr, 1160, 70, (12, 6, 44), 41)
    elif idx == 4:  # nebula sea + light sail
        planet(fr, 140, 240, 80, (10, 60, 110), (40, 140, 200),
               (170, 240, 255), ring=(160, 240, 255))
        # sea
        for y in range(820, H):
            fr.span(y, 0, W - 1, lerp((8, 70, 130), (3, 18, 60),
                                       (y - 820) / (H - 820)))
        for i in range(46):  # wave glints
            y = rng.randrange(850, 1220)
            x = rng.randrange(W)
            fr.span(y, x, x + rng.randrange(24, 90), (140, 240, 255))
        # star-jellyfish
        for cx, cy, r in ((540, 330, 74), (640, 520, 48), (430, 180, 40)):
            fr.ellipse(cx, cy, r, int(r * 0.62), (255, 150, 220), alpha=0.55)
            for k in range(-2, 3):
                for s in range(26):
                    fr.circle(cx + k * r // 3 + 12 * math.sin(s / 4 + k),
                              cy + 20 + s * 7, 3, (160, 240, 255), alpha=0.6)
    elif idx == 5:  # crystal wyrm over spires (body drawn dynamic too)
        fr.circle(360, 430, 170, (255, 190, 120))
        fr.circle(360, 430, 196, (255, 140, 110), alpha=0.35)
        for i in range(11):
            cx = i * 72 + rng.randrange(-14, 14)
            crystal(fr, cx, 1180, rng.randrange(240, 560),
                    rng.randrange(30, 58), (36, 16, 76), (170, 90, 200))
        ridge(fr, 1170, 60, (22, 8, 50), 51)
    elif idx == 6:  # stone circle under aurora
        fr.circle(600, 170, 52, (235, 245, 255))
        for i, cx in enumerate(range(60, W, 92)):
            hgt = 300 + (140 if i in (3, 4) else 0)
            fr.poly([(cx, 1160), (cx + 8, 1160 - hgt), (cx + 40, 1146 - hgt),
                     (cx + 54, 1160)], (24, 34, 58))
            fr.poly([(cx, 1160), (cx + 8, 1160 - hgt), (cx + 17, 1152 - hgt),
                     (cx + 12, 1160)], (70, 110, 130))
            fr.circle(cx + 27, 1160 - hgt + 46, 9, (120, 255, 210))
        ridge(fr, 1170, 46, (6, 24, 30), 61)
    else:  # finale dawn
        for rr in range(330, 180, -22):
            fr.circle(360, 760, rr, (255, 170, 100), alpha=0.16)
        fr.circle(360, 760, 185, (255, 205, 130))
        planet(fr, 612, 320, 52, (60, 50, 140), (130, 120, 230),
               (220, 225, 255), ring=(255, 215, 150))
        ridge(fr, 1020, 150, (52, 26, 80), 71)
        ridge(fr, 1140, 90, (16, 10, 46), 72)
    return fr.buf


BACKGROUNDS = [build_background(i) for i in range(SCENES)]


def wyrm(fr, t):
    """Original crystal wyrm: segmented serpent body across the sun."""
    pts = []
    for i in range(46):
        x = 18 + i * 13.0
        y = 470 + 130 * math.sin(i / 6.5 + t * 1.6) - i * 2.2
        pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        r = 30 - abs(i - 30) * 0.45
        col = lerp((70, 30, 130), (190, 80, 200), i / len(pts))
        fr.circle(x, y, max(9, r), col)
        if i % 3 == 0:  # crystal fins
            fr.poly([(x - 8, y - r), (x + 6, y - r - 52), (x + 16, y - r)],
                    (140, 240, 255))
    hx, hy = pts[-1]  # head
    fr.ellipse(hx + 26, hy - 6, 44, 27, (120, 50, 180))
    fr.poly([(hx + 8, hy - 26), (hx + 30, hy - 84), (hx + 48, hy - 24)],
            (255, 190, 110))
    fr.circle(hx + 40, hy - 14, 6, (255, 240, 160))
    fr.poly([(hx + 58, hy + 8), (hx + 96, hy + 20), (hx + 56, hy + 26)],
            (90, 36, 140))


def aurora(fr, t):
    for band, (base, col) in enumerate(((210, (60, 255, 180)),
                                        (300, (80, 200, 255)),
                                        (390, (190, 110, 255)))):
        for x in range(0, W, 8):
            y = base + 62 * math.sin(x / 130 + t * 1.3 + band * 1.7)
            fr.rect_alpha(x, y, x + 7, y + 96, col, 0.15)
            fr.circle(x, y, 6, col, alpha=0.55)


def particles(fr, t, seed, color=(255, 230, 160), n=42):
    rng = random.Random(seed)
    for i in range(n):
        x0, speed, phase = rng.randrange(W), rng.uniform(26, 70), rng.uniform(0, 9)
        y = (H - ((t * speed + phase * 140) % (H + 80))) + 40
        x = x0 + 22 * math.sin(t * 1.4 + phase)
        fr.glow(x, y, 11, color)


def render_frame(idx, lt):
    """lt = seconds into the scene."""
    fr = Frame(BACKGROUNDS[idx])
    bob = 5 * math.sin(lt * 2.2)
    if idx == 0:
        draw_title(fr, "ASTRAL AGE", W // 2, 70, 9)
        draw_text(fr, "ONE MINUTE OF STAR MAGIC", W // 2, 160, 3,
                  (190, 240, 255), tracking=3)
        traveller(fr, 300, 1115 + bob, 330)
        particles(fr, lt, 5)
    elif idx == 1:
        traveller(fr, 250 + lt * 26, 1145 + bob, 270,
                  cloak=(6, 34, 36), rim=(90, 255, 200))
        for i in range(7):  # floating runes
            x = 90 + i * 92
            y = 300 + 46 * math.sin(lt * 1.8 + i * 1.3)
            fr.glow(x, y, 30, (110, 255, 205))
            fr.poly([(x, y - 17), (x + 11, y), (x, y + 17), (x - 11, y)],
                    (220, 255, 240))
        particles(fr, lt, 6, (150, 255, 215))
    elif idx == 2:
        traveller(fr, 360, 640 + bob * 0.4, 190,
                  cloak=(34, 14, 70), rim=(255, 205, 110))
        particles(fr, lt, 7, (255, 220, 150))
    elif idx == 3:
        # magic spiral into the gate
        for i in range(90):
            a = i / 90 * math.pi * 5 + lt * 2.4
            r = 24 + i * 2.5
            fr.glow(360 + r * math.cos(a), 620 + r * math.sin(a), 13,
                    (255, 205, 120) if i % 2 else (130, 235, 255))
        traveller(fr, 360, 1150 + bob, 300,
                  cloak=(30, 8, 58), rim=(255, 130, 220))
        particles(fr, lt, 8, (255, 180, 240))
    elif idx == 4:
        # boat of light with traveller
        bx, by = 330, 940 + 12 * math.sin(lt * 1.7)
        fr.poly([(bx - 190, by), (bx + 200, by), (bx + 120, by + 74),
                 (bx - 110, by + 74)], (26, 20, 70))
        fr.line(bx, by, bx, by - 300, 7, (90, 60, 40))
        fr.poly([(bx + 8, by - 296), (bx + 8, by - 30), (bx + 168, by - 44)],
                (240, 245, 255))
        fr.poly([(bx - 8, by - 260), (bx - 8, by - 34), (bx - 128, by - 48)],
                (150, 220, 255))
        fr.glow(bx, by - 316, 34, (255, 225, 140))
        traveller(fr, bx - 60, by + 6, 185, cloak=(8, 26, 66))
        particles(fr, lt, 9, (160, 240, 255))
    elif idx == 5:
        wyrm(fr, lt)
        traveller(fr, 150, 1150 + bob, 240,
                  cloak=(40, 12, 66), rim=(255, 170, 120))
        particles(fr, lt, 10, (255, 200, 160))
    elif idx == 6:
        aurora(fr, lt)
        for cx in range(87, W, 92):  # beams from rune stones
            fr.line(cx, 830, 360, 560, 3, (140, 255, 215))
        fr.glow(360, 548, 72, (170, 255, 225))
        traveller(fr, 360, 1160 + bob, 285,
                  cloak=(6, 30, 40), rim=(120, 255, 210))
        particles(fr, lt, 11, (170, 255, 220))
    else:
        draw_title(fr, "ASTRAL AGE", W // 2, 70, 9)
        draw_text(fr, "THE PILOT", W // 2, 162, 4, (255, 230, 190),
                  tracking=6)
        traveller(fr, 360, 1130 + bob, 360,
                  cloak=(20, 12, 52), rim=(255, 190, 110))
        particles(fr, lt, 12, (255, 215, 150), n=60)
    caption(fr, CAPTIONS[idx])
    return fr.buf


# --- original synthesised score ---------------------------------------------
def synth_wav(path):
    sr = 22050
    chords = [(146.83, 220.0, 293.66, 349.23),    # Dm
              (116.54, 174.61, 233.08, 293.66),   # Bb
              (87.31, 130.81, 174.61, 220.0),     # F
              (98.0, 146.83, 196.0, 246.94)]      # G
    scale = [293.66, 349.23, 392.0, 440.0, 523.25, 587.33, 698.46]
    arp = [0, 2, 4, 3, 5, 4, 2, 1, 0, 2, 4, 6, 5, 4, 3, 2]
    total = int(sr * DUR)
    samples = [0.0] * total
    for i in range(total):
        t = i / sr
        chord = chords[int(t // SCENE_LEN) % 4]
        lt = t % SCENE_LEN
        env = min(1.0, lt / 1.6, (SCENE_LEN - lt) / 1.6 + 0.25)
        v = 0.0
        for f in chord:  # warm pad, slow beating
            v += 0.10 * math.sin(2 * math.pi * f * t)
            v += 0.035 * math.sin(2 * math.pi * f * 2.003 * t + 0.7)
        v += 0.16 * math.sin(2 * math.pi * chord[0] / 2 * t)  # bass root
        step = int(t * 2)  # bell arpeggio, 2 notes/sec
        st = t - step / 2
        f = scale[arp[step % len(arp)]] * 2
        v += 0.13 * math.exp(-st * 3.2) * math.sin(2 * math.pi * f * t)
        v += 0.05 * math.exp(-st * 5.0) * math.sin(4 * math.pi * f * t)
        fade = min(1.0, t / 2.0, (DUR - t) / 3.0)
        samples[i] = v * env * fade
    peak = max(0.01, max(abs(s) for s in samples))
    gain = 0.82 / peak
    with wave.open(path, 'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(b''.join(
            struct.pack('<h', int(max(-1, min(1, s * gain)) * 32767))
            for s in samples))


def main():
    if '--preview' in sys.argv:
        frames = b''.join(bytes(render_frame(i, SCENE_LEN / 2))
                           for i in range(SCENES))
        out = os.path.join(HERE, 'preview.jpg')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo',
                        '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '1',
                        '-i', '-', '-vf',
                        'scale=248:441,tile=4x2:padding=4:color=black',
                        '-frames:v', '1', '-q:v', '3', out],
                       input=frames, check=True)
        print(out)
        return
    wav = os.path.join(HERE, '.score.wav')
    synth_wav(wav)
    out = os.path.join(HERE, 'video.mp4')
    proc = subprocess.Popen(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav,
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
         '-preset', 'medium', '-c:a', 'aac', '-b:a', '128k',
         '-t', str(DUR), '-movflags', '+faststart', out],
        stdin=subprocess.PIPE)
    for f in range(FPS * DUR):
        t = f / FPS
        idx = min(SCENES - 1, int(t // SCENE_LEN))
        # 0.6 s crossfade into the next scene (real played transition)
        lt = t - idx * SCENE_LEN
        # clean hard cuts between shots, like an 80s title sequence
        proc.stdin.write(bytes(render_frame(idx, lt)))
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    if proc.returncode:
        raise SystemExit(f'ffmpeg failed: {proc.returncode}')
    print(out)


if __name__ == '__main__':
    main()
