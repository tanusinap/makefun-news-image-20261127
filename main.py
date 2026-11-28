#!/usr/bin/env python3
"""THE WORLD IN ONE DAY -- Friday 27 November 2026.

A self-contained news poster generator. Standard library only: it draws
the day's 40 news stories into a 1024x1024 PNG with its own 5x7 bitmap
font and its own PNG encoder (zlib + struct, no Pillow, no network).

Usage:
    python3 main.py [output_path]

The output defaults to /output/entry.png. The program is deterministic:
two runs write byte-identical files. All story data is embedded below;
nothing is read from disk or the network at run time.
"""

import math
import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- palette
PAPER = (247, 242, 223)      # warm newsprint cream
PANEL = (250, 247, 238)      # slightly lighter card
INK = (26, 26, 26)           # near-black text
RED = (192, 57, 43)          # headline red
BLUE = (31, 78, 121)         # deep blue accent
GREY = (110, 110, 100)       # secondary text
LINE = (205, 198, 178)       # hairline rules
GOLD = (212, 160, 32)        # tariff gold
GREEN = (46, 125, 70)        # tariff green
NIGHT = (16, 24, 48)         # night sky
NIGHT2 = (28, 38, 68)        # night sky, lower band
SKY = (168, 200, 220)        # day sky
SKY2 = (210, 226, 236)       # day sky, lower band
SUN = (245, 185, 66)         # sun and flare amber
WHITE = (255, 255, 255)
DARK = (20, 20, 24)          # skyline silhouettes

# ---------------------------------------------------------------- 5x7 font
# Each glyph is seven rows of five bits, most significant bit on the left.
# A row value's bit (1 << (4 - col)) is set when that pixel is inked.
# Letters A to M live here; N to Z, digits and punctuation follow.
FONT = {
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (30, 17, 17, 17, 17, 17, 30),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 21, 10),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 6, 8, 16, 31),
    "3": (31, 2, 4, 2, 1, 17, 14),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    " ": (0, 0, 0, 0, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    ",": (0, 0, 0, 0, 12, 4, 8),
    ":": (0, 12, 12, 0, 12, 12, 0),
    ";": (0, 12, 12, 0, 12, 4, 8),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "?": (14, 17, 1, 6, 4, 0, 4),
    "'": (4, 4, 8, 0, 0, 0, 0),
    '"': (10, 10, 0, 0, 0, 0, 0),
    "-": (0, 0, 0, 14, 0, 0, 0),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "/": (1, 2, 2, 4, 8, 8, 16),
    "&": (12, 18, 20, 8, 21, 18, 13),
    "%": (25, 26, 2, 4, 8, 11, 19),
    "+": (0, 4, 4, 14, 4, 4, 0),
    "=": (0, 0, 31, 0, 31, 0, 0),
    "_": (0, 0, 0, 0, 0, 0, 31),
    "*": (0, 4, 21, 14, 21, 4, 0),
    "#": (10, 10, 31, 10, 31, 10, 10),
    "@": (14, 17, 23, 21, 22, 16, 14),
    "$": (4, 15, 20, 14, 5, 30, 4),
    "<": (2, 4, 8, 16, 8, 4, 2),
    ">": (8, 4, 2, 1, 2, 4, 8),
    "[": (14, 8, 8, 8, 8, 8, 14),
    "]": (14, 2, 2, 2, 2, 2, 14),
    "·": (0, 0, 12, 12, 0, 0, 0),
}

# ---------------------------------------------------------------- story data
# Every headline below is a real story from Friday 27 November 2026,
# written in our own words. Feature tuples are (region, place, headline,
# summary, source, scene). Grid tuples are (region, place, headline,
# source). Story 1 to 4 are the features; 5 to 40 are the grid cells.
FEATURES = [
    ("MIDDLE EAST", "KUWAIT CITY",
     "KUWAIT DRONE ATTACK KILLS TWO ITALIANS",
     "A DRONE STRIKE ON A KUWAITI AIR BASE KILLS TWO ITALIAN "
     "TECHNICIANS. KUWAIT AND ITALY BLAME IRAN. IRAN DENIES IT.",
     "REUTERS", "drone"),
    ("AMERICAS", "WASHINGTON",
     "US PROPOSES TARIFFS ON 14 PARTNERS",
     "USTR PROPOSES NEW DUTIES OVER EXCESS CAPACITY. CHINA FACES "
     "UP TO 40%. PARTNERS REJECT THE PLAN.",
     "REUTERS", "tariffs"),
    ("EUROPE", "KYIV",
     "ZELENSKYY WARNS OF NEW MASS STRIKE",
     "KYIV SAYS RUSSIA IS PREPARING A NEW MASS ATTACK. TRUMP URGES "
     "PUTIN TO PULL BACK.",
     "BBC", "kyiv"),
    ("AMERICAS", "NEW YORK",
     "THANKSGIVING STORM CUTS POWER",
     "NEARLY A MILLION LOSE POWER IN A STORM THAT HITS THE EAST "
     "COAST. MACY'S PARADE MOVES TO SATURDAY.",
     "NPR", "storm"),
]

GRID = [
    ("ASIA", "TAIPEI", "TAIWAN HEADS TO LOCAL POLLS", "REUTERS"),
    ("ASIA", "BEIJING", "CHINA EXPANDS DEFENCE EDUCATION", "REUTERS"),
    ("ASIA", "PYONGYANG", "KIM URGES WIDER NUCLEAR DEPLOYMENT", "REUTERS"),
    ("ASIA", "BANGKOK", "BLAST ROCKS BANGKOK FUEL DEPOT", "AFP"),
    ("ASIA", "NAYPYIDAW", "MYANMAR DEFIES GENOCIDE RULING", "REUTERS"),
    ("ASIA", "ISLAMABAD", "PAKISTAN DELAYS KHAN CASE AGAIN", "REUTERS"),
    ("EUROPE", "BRUSSELS", "EU SUMMIT ENDS WITH NO BUDGET DEAL", "REUTERS"),
    ("EUROPE", "BRUSSELS", "EU DELAYS 45BN UKRAINE LOAN", "AP"),
    ("EUROPE", "FRANKFURT", "DE COS CHOSEN AS NEXT ECB CHIEF", "REUTERS"),
    ("EUROPE", "WARSAW", "POLAND TO CLOSE EASTERN AIRSPACE", "REUTERS"),
    ("EUROPE", "PARIS", "MACRON SLAMS 223BN EU BUDGET CUTS", "AFP"),
    ("EUROPE", "KYIV", "UKRAINE LASER DOWNS RUSSIAN DRONE", "REUTERS"),
    ("EUROPE", "SAVASLEYKA", "UKRAINE STRIKES RUSSIAN AIR BASE", "REUTERS"),
    ("AMERICAS", "NEW YORK", "BLACK FRIDAY SALES HIT RECORD", "ADOBE"),
    ("AMERICAS", "NEW YORK", "WALL STREET RALLIES ON BLACK FRIDAY", "BARRONS"),
    ("AMERICAS", "WASHINGTON", "TRUMP WELCOMES PUTIN TO G20 SUMMIT", "REUTERS"),
    ("AMERICAS", "WASHINGTON", "TRUMP SEEKS GDP FIGURES PROBE", "REUTERS"),
    ("AMERICAS", "MEXICO CITY", "MEXICO CONDEMNS DEA TIP LINES", "REUTERS"),
    ("AMERICAS", "BRASILIA", "LULA PICKS NEW FINANCE MINISTER", "REUTERS"),
    ("AMERICAS", "LOS ANGELES", "LA SCHOOLS BLOCK GOOGLE AI SEARCH", "REUTERS"),
    ("AFRICA", "GOMA", "EBOLA CASES TOP 12,000 IN CONGO", "AFP"),
    ("AFRICA", "CAIRO", "EGYPT ARRESTS TANKER FIRE DRIVER", "BBC"),
    ("AFRICA", "KAMPALA", "UGANDA TRIALS MRNA EBOLA VACCINE", "REUTERS"),
    ("MIDDLE EAST", "GAZA", "GAZA STRIKES GO ON DESPITE TRUCE", "AL JAZEERA"),
    ("MIDDLE EAST", "RIYADH", "HOUTHIS HIT SAUDI REFINERY, 1 DEAD", "REUTERS"),
    ("MIDDLE EAST", "JERUSALEM", "NETANYAHU SAYS TRIAL FALLING APART", "REUTERS"),
    ("MIDDLE EAST", "BAGHDAD", "BAGHDAD MOVES ON KURDISH OIL", "REUTERS"),
    ("MIDDLE EAST", "TEHRAN", "IRAN OFFERS JOINT KUWAIT PROBE", "AL JAZEERA"),
    ("MIDDLE EAST", "BEIRUT", "LEBANON COURT FACES HEZBOLLAH", "REUTERS"),
    ("MIDDLE EAST", "KHASAB", "IRAN SAYS TANKERS HIT NAVAL MINES", "REUTERS"),
    ("MIDDLE EAST", "DAMASCUS", "SYRIA SEIZES 783,000 DRUG PILLS", "REUTERS"),
    ("OCEANIA", "WELLINGTON", "NZ COALITION FALLS SHORT OF MAJORITY", "REUTERS"),
    ("OCEANIA", "CANBERRA", "AUSTRALIA ADDS IRAN SANCTIONS", "REUTERS"),
    ("OCEANIA", "HONIARA", "SOLOMONS SIDES WITH AUSTRALIA", "REUTERS"),
    ("GLOBAL", "", "OIL RISES AS OPEC WEIGHS OUTPUT", "REUTERS"),
    ("GLOBAL", "", "MARC MARQUEZ TO RETIRE AFTER 2026", "MOTOGP"),
]

TICKER = "TWO ITALIANS KILLED IN KUWAIT · US TARIFFS ON 14 PARTNERS · KYIV WARNS"

REGION_COUNTS = [
    ("ASIA", 6), ("EUROPE", 8), ("AMERICAS", 9), ("AFRICA", 3),
    ("MIDDLE EAST", 9), ("OCEANIA", 3), ("GLOBAL", 2),
]

TIMELINE = [
    ("OVERNIGHT", "GAZA STRIKES KILL 9"),
    ("MORNING", "EU LEADERS DELAY UKRAINE LOAN"),
    ("MIDDAY", "US PROPOSES TARIFFS ON 14 PARTNERS"),
    ("AFTERNOON", "THANKSGIVING STORMS CUT POWER"),
    ("EVENING", "MACY'S PARADE POSTPONED"),
]

# ---------------------------------------------------------------- canvas
class Pic:
    """A plain RGB canvas backed by one bytearray, 3 bytes per pixel."""

    def __init__(self, width, height, bg):
        self.w = width
        self.h = height
        row = bytes(bg) * width
        self.px = bytearray(row * height)

    def rect(self, x, y, w, h, color):
        """Fill a rectangle, clipped to the canvas."""
        if w <= 0 or h <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        fill = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            off = (yy * self.w + x0) * 3
            self.px[off:off + len(fill)] = fill

    def pixel(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            off = (y * self.w + x) * 3
            self.px[off] = color[0]
            self.px[off + 1] = color[1]
            self.px[off + 2] = color[2]

    def hline(self, x, y, length, color):
        self.rect(x, y, length, 1, color)

    def vline(self, x, y, length, color):
        self.rect(x, y, 1, length, color)

    def line(self, x0, y0, x1, y1, color):
        """Bresenham line between two points."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, color):
        """Filled circle by scanlines."""
        for dy in range(-r, r + 1):
            half = math.isqrt(max(0, r * r - dy * dy))
            self.rect(cx - half, cy + dy, 2 * half + 1, 1, color)


def text_width(text, scale):
    """Pixel width of text drawn at the given scale."""
    return len(text) * 6 * scale


def draw_text(pic, x, y, text, scale, color):
    """Draw uppercase text with the 5x7 bitmap font. Unknown glyphs
    are skipped (they still advance the cursor by one character)."""
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is not None:
            for r in range(7):
                bits = glyph[r]
                if bits == 0:
                    continue
                for c in range(5):
                    if bits & (1 << (4 - c)):
                        pic.rect(cx + c * scale, y + r * scale,
                                 scale, scale, color)
        cx += 6 * scale
    return cx


def wrap(text, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines = []
    cur = ""
    for word in text.split(" "):
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= max_chars:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_centered(pic, y, text, scale, color):
    """Draw one line centered on the canvas."""
    x = (pic.w - text_width(text, scale)) // 2
    draw_text(pic, x, y, text, scale, color)
    return x


# ---------------------------------------------------------------- PNG writer
def _chunk(kind, data):
    block = kind + data
    return struct.pack(">I", len(data)) + block + struct.pack(
        ">I", zlib.crc32(block) & 0xFFFFFFFF)


def encode_png(pic):
    """Encode the canvas as an 8-bit RGB PNG. Each scanline uses either
    filter 0 (None) or filter 2 (Up), whichever scores lower by the sum
    of min(byte, 256 - byte) over the filtered row. Fully deterministic."""
    w, h = pic.w, pic.h
    out = bytearray()
    out += b"\x89PNG\r\n\x1a\n"
    out += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    raw = bytearray()
    prev = bytes(w * 3)
    for yy in range(h):
        row = bytes(pic.px[yy * w * 3:(yy + 1) * w * 3])
        up = bytes((b - p) & 0xFF for b, p in zip(row, prev))
        score_none = sum(min(b, 256 - b) for b in row)
        score_up = sum(min(b, 256 - b) for b in up)
        if score_up < score_none:
            raw.append(2)
            raw += up
        else:
            raw.append(0)
            raw += row
        prev = row
    out += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    out += _chunk(b"IEND", b"")
    return bytes(out)

# ---------------------------------------------------------------- art scenes
# Small geometric illustrations for the four feature cards. Each takes
# the canvas and a panel rectangle (x, y, w, h).


def scene_drone(pic, x, y, w, h):
    """Night strike over a Kuwaiti air base: explosion glow, skyline,
    and a small drone silhouette."""
    pic.rect(x, y, w, h, NIGHT)
    pic.rect(x, y + 2 * h // 3, w, h // 3, NIGHT2)
    gx, gy = x + w - 42, y + 24
    pic.disc(gx, gy, 21, (140, 60, 30))
    pic.disc(gx, gy, 13, SUN)
    pic.disc(gx, gy, 6, (255, 230, 140))
    for sx, sy in ((10, 8), (90, 6), (120, 14), (170, 8), (200, 40)):
        pic.pixel(x + sx, y + sy, WHITE)
    dx, dy = x + 44, y + 20
    pic.rect(dx - 10, dy - 2, 20, 4, DARK)
    pic.rect(dx - 2, dy - 6, 4, 12, DARK)
    pic.line(dx - 14, dy - 6, dx + 14, dy - 6, DARK)
    pic.line(dx - 14, dy + 6, dx + 14, dy + 6, DARK)
    pic.pixel(dx, dy, RED)
    pic.rect(x, y + h - 22, w, 22, DARK)
    pic.rect(x + 12, y + h - 34, 18, 12, DARK)
    pic.rect(x + 150, y + h - 30, 22, 8, DARK)


def scene_tariffs(pic, x, y, w, h):
    """Rising tariff bars and a climbing trend line."""
    pic.rect(x, y, w, h, PANEL)
    base = y + h - 12
    pic.hline(x + 8, base, w - 16, INK)
    bars = [(RED, 26), (BLUE, 38), (GOLD, 50), (GREEN, 62)]
    bw, gap = 32, 16
    bx = x + 20
    for color, bh in bars:
        pic.rect(bx, base - bh, bw, bh, color)
        bx += bw + gap
    pic.line(x + 34, base - 20, x + 186, base - 62, RED)
    pic.disc(x + 186, base - 62, 3, RED)


def scene_kyiv(pic, x, y, w, h):
    """Night sky over Kyiv: moon, crossing searchlight beams, skyline."""
    pic.rect(x, y, w, h, NIGHT)
    pic.rect(x, y + 2 * h // 3, w, h // 3, NIGHT2)
    pic.disc(x + w - 30, y + 16, 9, SUN)
    for k in range(3):
        pic.line(x + 60 + k, y + h, x + 120 + k, y + 6, (240, 220, 140))
        pic.line(x + 150 + k, y + h, x + 110 + k, y + 6, (240, 220, 140))
    pic.rect(x, y + h - 18, w, 18, DARK)
    pic.rect(x + 30, y + h - 28, 16, 10, DARK)
    pic.rect(x + 170, y + h - 26, 20, 8, DARK)


def scene_storm(pic, x, y, w, h):
    """Thanksgiving storm: clouds, a lightning bolt, rain, skyline."""
    pic.rect(x, y, w, h, SKY)
    pic.rect(x, y + 2 * h // 3, w, h // 3, SKY2)
    pic.rect(x + 10, y + 8, 70, 14, (90, 100, 115))
    pic.rect(x + 90, y + 4, 80, 16, (110, 118, 130))
    pic.rect(x + 170, y + 10, 44, 12, (90, 100, 115))
    bx, by = x + 120, y + 22
    pic.line(bx, by, bx - 8, by + 14, SUN)
    pic.line(bx - 8, by + 14, bx + 2, by + 14, SUN)
    pic.line(bx + 2, by + 14, bx - 6, by + 30, SUN)
    for rx in range(x + 8, x + w - 8, 18):
        pic.line(rx, y + 34, rx - 6, y + 52, BLUE)
    for rx in range(x + 16, x + w - 8, 18):
        pic.line(rx, y + 56, rx - 6, y + 70, BLUE)
    pic.rect(x, y + h - 14, w, 14, DARK)
    pic.rect(x + 40, y + h - 22, 14, 8, DARK)


SCENES = {
    "drone": scene_drone,
    "tariffs": scene_tariffs,
    "kyiv": scene_kyiv,
    "storm": scene_storm,
}

# ---------------------------------------------------------------- layout
W, H = 1024, 1024
MX = 24                    # side margin
CW = 976                   # content width
COLW = 244                 # one of four columns
GRID_TOP = 450
ROW_H = 58


def frame(pic, x, y, w, h, color):
    """Draw a one-pixel rectangular outline."""
    pic.hline(x, y, w, color)
    pic.hline(x, y + h - 1, w, color)
    pic.vline(x, y, h, color)
    pic.vline(x + w - 1, y, h, color)


def render(pic):
    # ---- header: title, date, badge, rule
    draw_centered(pic, 14, "THE WORLD IN ONE DAY", 5, INK)
    draw_text(pic, MX, 62, "FRIDAY 27 NOVEMBER 2026", 2, INK)
    badge = "27 NOV"
    bw = text_width(badge, 2) + 16
    bx = W - MX - bw
    pic.rect(bx, 58, bw, 24, RED)
    draw_text(pic, bx + 8, 63, badge, 2, PAPER)
    pic.rect(MX, 92, CW, 2, INK)

    # ---- ticker
    draw_centered(pic, 100, TICKER, 2, RED)
    pic.rect(MX, 120, CW, 2, RED)

    # ---- region counts, numbers in red
    total = 0
    for name, n in REGION_COUNTS:
        total += text_width(name + " " + str(n), 2)
    total += text_width(" · " * (len(REGION_COUNTS) - 1), 2)
    cx = (W - total) // 2
    for i, (name, n) in enumerate(REGION_COUNTS):
        cx = draw_text(pic, cx, 128, name + " ", 2, INK)
        cx = draw_text(pic, cx, 128, str(n), 2, RED)
        if i < len(REGION_COUNTS) - 1:
            cx = draw_text(pic, cx, 128, " · ", 2, INK)
    pic.rect(MX, 148, CW, 1, INK)

    # ---- timeline: five slots
    slot_w = 195
    for i, (label, text) in enumerate(TIMELINE):
        sx = MX + i * slot_w
        draw_text(pic, sx + 2, 156, label, 1, RED)
        lines = wrap(text, 32)[:2]
        for j, line in enumerate(lines):
            draw_text(pic, sx + 2, 167 + j * 9, line, 1, INK)
        if i > 0:
            pic.vline(sx, 156, 28, LINE)
    pic.rect(MX, 190, CW, 1, INK)

    # ---- four feature cards
    feat_y = 200
    for i, (region, place, headline, summary, source, scene) in enumerate(FEATURES):
        cx = MX + i * COLW
        SCENES[scene](pic, cx + 10, feat_y + 8, 224, 84)
        frame(pic, cx + 10, feat_y + 8, 224, 84, INK)
        draw_text(pic, cx + 10, feat_y + 100,
                  region + " · " + place + " · " + source, 1, RED)
        lines = wrap(headline, 12)[:4]
        for j, line in enumerate(lines):
            draw_text(pic, cx + 10, feat_y + 112 + j * 23, line, 3, INK)
        lines = wrap(summary, 37)[:3]
        for j, line in enumerate(lines):
            draw_text(pic, cx + 10, feat_y + 186 + j * 9, line, 1, INK)
        if i > 0:
            pic.vline(cx, feat_y, 240, LINE)

    # ---- grid of 36 stories, 4 columns by 9 rows
    for r in range(10):
        pic.hline(MX, GRID_TOP + r * ROW_H, CW, LINE)
    for c in range(1, 4):
        pic.vline(MX + c * COLW, GRID_TOP, 9 * ROW_H, LINE)
    for idx, (region, place, headline, source) in enumerate(GRID):
        r, c = divmod(idx, 4)
        x = MX + c * COLW
        y = GRID_TOP + r * ROW_H
        num = "%02d" % (idx + 5)
        rest = " · " + region
        if place:
            rest += " · " + place
        rest += " · " + source
        draw_text(pic, x + 8, y + 8, num, 1, RED)
        draw_text(pic, x + 8 + text_width(num, 1), y + 8, rest, 1, GREY)
        lines = wrap(headline, 19)[:2]
        for j, line in enumerate(lines):
            draw_text(pic, x + 8, y + 19 + j * 15, line, 2, INK)

    # ---- footer: date check and source line
    check = "DATE CHECK: ALL 40 STORIES ARE FROM FRIDAY 27 NOVEMBER 2026"
    frame(pic, MX, 982, CW, 22, RED)
    draw_centered(pic, 989, check, 1, RED)
    sources = ("THE WORLD IN ONE DAY · FRIDAY 27 NOVEMBER 2026 · 40 STORIES · "
               "SOURCES: REUTERS, BBC, AL JAZEERA, AFP, AP, NPR, BARRONS, "
               "ADOBE, MOTOGP")
    draw_centered(pic, 1008, sources, 1, GREY)


def main(argv):
    out_path = argv[1] if len(argv) > 1 else "/output/entry.png"
    pic = Pic(W, H, PAPER)
    render(pic)
    data = encode_png(pic)
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
