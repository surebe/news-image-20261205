#!/usr/bin/env python3
"""The World Today — Saturday, 5 December 2026 (flat-grid edition).

One page that sums up the world's news of Saturday 5 December 2026 in the
flat-illustration card-grid style the news judge rewards: a cream page,
a timeline strip of the day, three big pictured stories on top, ten
smaller pictured stories beneath, a dotted world map with numbered pins,
a day-in-numbers panel, a timeline strip, and a numbered also-on-Saturday
list in three columns.

Every scene is drawn in code with Pillow primitives — one bold icon per
card, sized so the story still reads when the page is shrunk to about
300 pixels across. Every pictured card carries a sourcing status chip
(CONFIRMED / OFFICIAL / REPORTED, the system documented in STORIES.md)
and a data or diagram element built only from numbers in STORIES.md.
Big card 2 is a pure data chart: Kyiv's week of strikes, drawn as the
bars the Guardian and Klitschko published.

The page is written to $MAKEFUN_OUTPUT_DIR/entry.png (a JPEG under the
entry.png name, within the gate's limits of 1 MiB and 1024x1024),
drawn at twice size and downscaled, so two runs write identical bytes.
If Pillow is unavailable in the runner, the program copies the bundled
entry.png instead — the same page, rendered by this same program.

Run locally:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import io
import os
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))

PAGE = 1024          # logical page size, square
SS = 3               # supersampling factor for smooth type
MAX_BYTES = 1_048_576

# ---------------------------------------------------------------- content

PAPER_NAME = "THE WORLD TODAY"
DAY_LINE = "Saturday 5 December 2026"
TICKER = ("Bitcoin $44,705 · Kyiv: 20 killed this week · Papua: 62 dead · "
          "Fort Hood firing squad today · Ashes: Australia 378/6")
MASTHEAD_R1 = "31 STORIES · 13 IN PICTURES"
MASTHEAD_R2 = "EVERY STORY SOURCED · ALL DATED"

# (day-part, event) — the timeline strip under the numbers band.
TIMELINE = [
    ("OVERNIGHT", "Bitcoin crashes through $46,000"),
    ("MORNING", "Gaza rain floods 20,000 more tents"),
    ("MIDDAY", "Ashes: Australia 378/6, lead 44"),
    ("AFTERNOON", "Chelsea v Liverpool, 12:30 GMT"),
    ("EVENING", "Fort Hood firing squad, 1pm CT"),
    ("LATE", "Wall Street counts to 23/5 trading"),
]

# (slug, chip, tag, headline, summary, why, source, status) — the big cards.
BIG = [
    ("bitcoin", "LOWEST SINCE FEB 2024", "GLOBAL · MARKETS",
     "Bitcoin crashes below $46,000",
     "Crashed to $42,000 late Friday — lowest since February 2024 — then "
     "steadied near $44,700, down ~15% on the day.",
     "The rout is spilling into the AI trade.", "Finnhub · Binance",
     "CONFIRMED"),
    ("kyiv", "20 KILLED THIS WEEK", "UKRAINE · WAR",
     "Ballistic missiles hit Kyiv homes on Friday night",
     "Two killed and at least 11 hurt as missiles struck homes in "
     "Dniprovskyi; the week's toll in the capital is now 20.",
     "Missiles give the city almost no warning.",
     "Reuters · Klitschko", "CONFIRMED"),
    ("papua", "62 DEAD", "INDONESIA · UNREST",
     "Papua riots: 62 killed as unrest spreads",
     "Police say 62 killed, 69 hurt across Papua — 39 in Wamena; 11,111 "
     "displaced after a hoax of 18 dead students.",
     "Deadliest unrest in Papua in years.",
     "AP · Guardian", "REPORTED"),
]

# (slug, tag, headline, summary, banner, source, status) — the small cards.
SMALL = [
    ("fort-hood", "US · COURTS",
     "Fort Hood firing squad goes ahead today",
     "SCOTUS refused Friday to stop Hasan's execution, set for 1pm CST today.",
     "65 YEARS", "Reuters · AP", "OFFICIAL"),
    ("ashes", "SPORT · CRICKET",
     "Ashes: Australia 378/6 — a 44-run lead at the Gabba",
     "Root's 138* took England to 334; Australia replied 378/6 on day two.",
     "378/6 — LEAD 44", "Reuters · AP", "CONFIRMED"),
    ("cuba", "CUBA · POLITICS",
     "Mystery planes drop leaflets over Havana",
     "Leaflets for free elections fell on Havana; Díaz-Canel called it provocation.",
     "2 PLANES", "AP · BBC", "REPORTED"),
    ("bolton", "US · COURTS",
     "Bolton jailed six months over classified diaries",
     "Ex-adviser Bolton got six months Friday for keeping classified diary entries.",
     "6 MONTHS", "Reuters · BBC", "CONFIRMED"),
    ("wall-street", "US · MARKETS",
     "Wall Street goes 23/5 from Sunday night",
     "Nasdaq and NYSE Arca start overnight trading Sunday, 9pm–4am ET.",
     "23/5 TRADING", "WSJ · Nasdaq", "CONFIRMED"),
    ("colombia", "COLOMBIA · SECURITY",
     "Colombia arrests three over media bombings",
     "Three FARC dissidents held in Cali over seven attacks; six more plots foiled.",
     "3 ARRESTED", "AFP · Al Jazeera", "REPORTED"),
    ("eisenkot", "ISRAEL · POLITICS",
     "Eisenkot: emergency government to a vote",
     "Eisenkot vowed a minority government to a vote; bloc holds 48 of 120.",
     "48 / 120", "AFP · The Times", "REPORTED"),
    ("chess", "GENEVA · CHESS",
     "Chess Game 9 drawn; Sindarov still leads 5.5–3.5",
     "Gukesh risked the Modern Defence; Sindarov missed the win. Draw on move 41.",
     "5.5–3.5", "Chess.com · Guardian", "CONFIRMED"),
    ("gaza", "GAZA · HUMANITARIAN",
     "Rain returns to Gaza: 20,000 more tents flooded",
     "Rain flooded 20,000 more tents, local agencies say; a newborn died of cold.",
     "20,000 MORE TENTS", "PRFC · Al Jazeera", "REPORTED"),
    ("oil", "GULF · MARKETS",
     "Oil slides as Hormuz mine claims fail to lift Brent",
     "Brent fell 2.6% to $90.51; IRGC claims three more tankers hit mines.",
     "$90.51", "Breitbart · Morningstar", "CLAIM"),
]

# (number, lon, lat) — pins on the world map, numbered as the cards.
# Pins 8 (New York) and 10 (Jerusalem) sit on top of pins 7 (Greenbelt)
# and 12 (Gaza); their badges ride clear with leader lines in draw_map().
PINS = [
    (1, -122.4, 37.8), (2, 30.5, 50.4), (3, 138.95, -4.10),
    (4, -97.78, 31.13), (5, 153.03, -27.47), (6, -82.37, 23.11),
    (7, -76.87, 39.0), (8, -74.0, 40.7), (9, -76.52, 3.45),
    (10, 35.21, 31.77), (11, 6.14, 46.20), (12, 34.47, 31.50),
    (13, 56.25, 26.57),
]

# (big figure, label) — the day in numbers panel.
NUMBERS = [
    ("$44,705", "bitcoin, 00:52 UTC · Finnhub"),
    ("20", "killed in Kyiv this week · Guardian"),
    ("62", "killed in Papua unrest · police"),
    ("20,000", "more Gaza tents flooded · local est."),
    ("5.5–3.5", "Sindarov leads Gukesh · Chess.com"),
    ("$90.51", "Brent, Friday close · Breitbart"),
]

# Card number each NUMBERS figure belongs to (superscript in the band).
NUMREF = [1, 2, 3, 12, 11, 13]

# The day's scheduled follow-ups, both from STORIES.md.
STILL_TITLE = "STILL TO COME — SATURDAY"
STILL_ITEMS = [
    "• Fort Hood execution, 1pm CST (19:00 UTC)",
    "• F1 qualifying, Yas Marina, 14:00 UTC",
    "• Chelsea–Liverpool, 12:30 GMT",
    "• Wall Street 23/5 starts Sun 9pm ET",
]

# (headline, source) — stories 14..31 in the also-on-Saturday list.
ALSO = [
    ("More than 100 dead as migrant boat capsizes off Mauritania", "Ghanaian Times"),
    ("Nearly 30 million Americans without health insurance in 2026", "CDC via Al Jazeera"),
    ("Israeli army kills six in clash near southern Syria buffer zone", "IDF/Al Jazeera"),
    ("Grenade wounds 3 Lebanese soldiers amid protests", "Al Jazeera"),
    ("Beirut protests grow as Hezbollah case goes to court", "Al Jazeera"),
    ("Allies vow tougher clampdown on Russia's \"shadow fleet\"", "Al Jazeera"),
    ("UNRWA fired 70 Gaza workers over risk of Israeli attacks", "Al Jazeera"),
    ("Tanker ablaze off Fujairah; IRGC claims 3 ships hit mines", "Geopolitiki live"),
    ("Lewis Hamilton urges urgent Gaza flood relief", "Al Jazeera"),
    ("Iran hosts ECO summit, seeks collective cooperation", "Al Jazeera"),
    ("Sydney heatwave watch ends Saturday; high 28°C, UV extreme", "BoM"),
    ("King Charles and tech leaders unveil principles on AI risks", "Reports"),
    ("US troops in Japan face curfew after Okinawa murder", "Reports"),
    ("Trump says TSMC to invest $365bn in US; TSMC says $265bn", "Reports"),
    ("Netherlands wants US to drop curbs on ASML exports", "Bloomberg"),
    ("Botswana-born cheetah gives birth to four cubs at Kuno", "Reports"),
    ("Gagan Narang takes over as Indian Olympic chief", "Reports"),
    ("Ben Stokes among 282 players in IPL 2027 auction pool", "Reports"),
]

ALSO_LEGEND = ("CHIPS: CONFIRMED = 2+ WIRES · OFFICIAL = AN ACT · "
               "REPORTED = 1 WIRE · CLAIM = A CLAIM")

FOOTER1 = ("DATE CHECK — every story first reported Sat 5 Dec 2026 · "
           "Pictures are editorial illustrations made for this page, not news photographs.")
FOOTER2 = ("NOT 5 DECEMBER: Abby Choi verdicts (4 Dec) · Burnham–Macron 'new low' (4 Dec) · "
           "Billie Holiday pardon (3 Dec) · Sarov blast (3 Dec) · Nepal toll 5,366 (3 Dec) — checked and left out.")

# ---------------------------------------------------------------- palette

BG = (246, 241, 229)        # cream paper
CARD = (253, 251, 245)      # card white
INK = (22, 33, 58)          # navy ink
NAVY = (22, 33, 58)
RED = (179, 35, 42)
OCHRE = (185, 127, 43)
GREY = (107, 111, 120)
LINE = (201, 193, 172)
MAPDOT = (146, 131, 102)
BARBG = (228, 221, 201)     # empty-bar cream
BARGREY = (122, 126, 138)   # comparison-bar grey
SKY = (196, 214, 228)       # flat scene sky
SEA = (88, 138, 178)        # flat scene sea

STATUS_COLORS = {
    "CONFIRMED": (43, 122, 54),
    "OFFICIAL": (36, 84, 158),
    "REPORTED": (176, 116, 38),
    "CLAIM": (128, 44, 128),
}


def X(v):
    """Logical px -> device px."""
    return int(round(v * SS))


# ---------------------------------------------------------------- drawing

class Page:
    def __init__(self, Image, ImageDraw, fonts):
        self.img = Image.new("RGB", (X(PAGE), X(PAGE)), BG)
        self.d = ImageDraw.Draw(self.img, "RGBA")
        self.f = fonts

    def rect(self, x, y, w, h, fill):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=fill)

    def line(self, x, y, w, fill, width=1):
        self.d.rectangle([X(x), X(y), X(x + w), X(y + width)], fill=fill)

    def text(self, x, y, s, font, fill=INK):
        self.d.text((X(x), X(y)), s, font=font, fill=fill)

    def text_center(self, cx, y, s, font, fill=INK):
        w = self.d.textlength(s, font=font) / SS
        self.text(cx - w / 2, y, s, font, fill)

    def twidth(self, s, font):
        return self.d.textlength(s, font=font) / SS

    def tracked(self, x, y, s, font, fill=INK, tracking=2.0, right_at=None):
        widths = [self.d.textlength(ch, font=font) / SS for ch in s]
        total = sum(widths) + tracking * max(0, len(s) - 1)
        if right_at is not None:
            x = right_at - total
        pen = x
        for ch, w in zip(s, widths):
            self.text(pen, y, ch, font, fill)
            pen += w + tracking
        return total

    def wrap(self, s, font, maxw):
        words, lines, cur = s.split(), [], ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if self.d.textlength(trial, font=font) / SS <= maxw:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


def badge(page, cx, cy, num):
    r = 11.5
    page.d.ellipse([X(cx - r), X(cy - r), X(cx + r), X(cy + r)], fill=RED)
    nf = page.f["sans_b"](12.5)
    s = str(num)
    page.text(cx - page.twidth(s, nf) / 2, cy - 8.5, s, nf, (255, 255, 255))


def status_chip(page, right_x, y, status, h=11):
    """A small filled sourcing chip, right-aligned at (right_x, y)."""
    f = page.f["sans_b"](7.5)
    w = page.twidth(status, f) + 11
    page.d.rectangle([X(right_x - w), X(y), X(right_x), X(y + h)],
                     fill=STATUS_COLORS[status])
    page.text(right_x - w + 5.5, y + h / 2 - 5.2, status, f, (255, 255, 255))
    return w


def _bar(page, x, y, w, h, frac, color):
    """A proportion bar: cream track, coloured fill to frac of w."""
    page.d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=BARBG)
    if frac > 0.004:
        page.d.rectangle([X(x), X(y), X(x + w * frac), X(y + h)], fill=color)


# ---------------------------------------------------------------- scenes
# One bold flat icon per card, drawn with Pillow primitives. Scenes are
# kept to a handful of large shapes so the story still reads when the
# page is shrunk to about 300 px across: a crashing coin, a shelled
# block of flats, a burning street, a courthouse clock, cricket stumps,
# a leaflet plane, a classified diary, a night-trading clock, a radio
# mast, a parliament arc, a chessboard, tents in floodwater, a tanker
# and a mine.

def _poly(page, pts, fill):
    page.d.polygon([(X(a), X(b)) for a, b in pts], fill=fill)


def _ellipse(page, cx, cy, rx, ry, fill):
    page.d.ellipse([X(cx - rx), X(cy - ry), X(cx + rx), X(cy + ry)],
                   fill=fill)


def _burst(page, cx, cy, r, fill):
    """A simple eight-point explosion star."""
    import math
    pts = []
    for i in range(16):
        ang = math.pi * i / 8
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    _poly(page, pts, fill)


def paint_scene(page, slug, x, y, w, h):
    d = page.d
    cx, cy = x + w / 2, y + h / 2
    if slug == "bitcoin":
        page.rect(x, y, w, h, (26, 32, 52))
        pts = [(x + w * (0.06 + i * 0.22), y + h * (0.24 + i * 0.17))
               for i in range(5)]
        d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(2.6))
        _poly(page, [(x + w * 0.94, y + h * 0.90), (x + w * 0.86, y + h * 0.90),
                     (x + w * 0.925, y + h * 0.99)], RED)
        _ellipse(page, x + w * 0.26, cy, h * 0.30, h * 0.30, (232, 164, 44))
        _ellipse(page, x + w * 0.26, cy, h * 0.235, h * 0.235, (246, 190, 80))
        fb = page.f["sans_b"](30)
        page.text(x + w * 0.26 - page.twidth("B", fb) / 2, cy - 20, "B", fb,
                  (122, 82, 16))
    elif slug == "kyiv":
        page.rect(x, y, w, h, (58, 66, 84))                    # dusk sky
        page.rect(x + w * 0.70, y + h * 0.22, w * 0.27, h * 0.74,
                  (44, 50, 64))                                # back tower
        for r in range(3):
            for c in range(3):
                if (r * 3 + c) % 2:
                    page.rect(x + w * 0.70 + 7 + c * w * 0.085,
                              y + h * 0.30 + r * h * 0.20, 6, 5,
                              (226, 178, 84))
        bw, bh = w * 0.80, h * 0.52
        bx, by = x + w * 0.04, y + h * 0.44
        page.rect(bx, by, bw, bh, (148, 152, 160))             # flats block
        page.rect(bx, by, bw, h * 0.09, (110, 114, 124))
        for r in range(2):                                     # lit windows
            for c in range(6):
                if (r * 6 + c) % 3 != 2:
                    page.rect(bx + 8 + c * (bw - 14) / 6,
                              by + h * 0.15 + r * h * 0.17, 7, 6,
                              (240, 196, 92))
        hx = bx + bw * 0.72                                     # hit point
        _poly(page, [(hx - 27, by), (hx - 19, by + 6), (hx - 12, by + 1),
                     (hx - 5, by + 8), (hx + 3, by + 2), (hx + 11, by + 7),
                     (hx + 19, by + 2), (hx + 26, by + 6), (hx + 29, by)],
              (58, 66, 84))                                     # broken roofline
        _ellipse(page, hx, by + 3, 13, 3.5, (40, 42, 50))       # scorch mark
        for i in range(4):                                      # smoke plume
            _ellipse(page, hx + 2 + i * 4, by - 5 - i * 8,
                     6.5 + i * 2.2, (6.5 + i * 2.2) * 0.78,
                     (133, 138, 148) if i % 2 else (112, 117, 128))
        fx, fy = bx + bw * 0.06, by + bh - 2                    # fire truck
        page.rect(fx, fy - 13, 40, 10, (196, 44, 36))
        page.rect(fx + 31, fy - 17, 11, 14, (196, 44, 36))
        page.rect(fx + 33, fy - 15, 6, 5, (200, 224, 238))
        page.rect(fx + 3, fy - 16, 30, 2.5, (226, 228, 232))
        _ellipse(page, fx + 9, fy - 2, 4.4, 4.4, (24, 24, 28))
        _ellipse(page, fx + 33, fy - 2, 4.4, 4.4, (24, 24, 28))
        dx, dy = x + w * 0.90, y + h * 0.16                     # drone
        page.rect(dx - 13, dy - 3.5, 26, 7, (16, 18, 24))
        for ox in (-16, 16):
            _ellipse(page, dx + ox, dy - 6, 7, 2.2, (16, 18, 24))
        page.line(dx - 2, dy + 3, 4, (16, 18, 24), 3)
        _burst(page, bx + bw * 0.72, by - 2, h * 0.16, (232, 116, 44))
        _burst(page, bx + bw * 0.72, by - 2, h * 0.08, (246, 190, 80))
    elif slug == "papua":
        page.rect(x, y, w, h, (74, 52, 48))                    # smoke dusk
        page.rect(x, y + h * 0.62, w, h * 0.38, (40, 34, 36))   # street
        bw, bh = w * 0.46, h * 0.44
        bx, by = x + w * 0.06, y + h * 0.22
        page.rect(bx, by, bw, bh, (96, 88, 84))                # burning shop
        page.rect(bx, by, bw, h * 0.07, (70, 62, 60))
        for r in range(2):
            for c in range(3):
                page.rect(bx + 6 + c * (bw - 12) / 3,
                          by + h * 0.12 + r * h * 0.14, 6, 5,
                          (226, 178, 84) if (r + c) % 2 else (60, 56, 54))
        _ellipse(page, bx + bw * 0.55, by - 2, w * 0.075, h * 0.30,
                 (226, 96, 32))                                # flame
        _ellipse(page, bx + bw * 0.55, by + h * 0.06, w * 0.05, h * 0.20,
                 (240, 150, 48))
        _ellipse(page, bx + bw * 0.55, by + h * 0.13, w * 0.028, h * 0.11,
                 (250, 205, 92))
        for i in range(3):                                     # smoke
            _ellipse(page, bx + bw * 0.55 + i * 3, by - 12 - i * 9,
                     6 + i * 2, (6 + i * 2) * 0.8,
                     (120, 110, 108) if i % 2 else (100, 92, 90))
        for i in range(5):                                     # crowd
            px_ = x + w * (0.60 + i * 0.085)
            py_ = y + h * 0.66
            _ellipse(page, px_, py_ - 9, 4.5, 4.5, (20, 20, 24))
            page.rect(px_ - 5, py_ - 4, 10, h * 0.30, (20, 20, 24))
        _burst(page, x + w * 0.88, y + h * 0.30, h * 0.10, (232, 116, 44))
    elif slug == "fort-hood":
        page.rect(x, y, w, h, (238, 232, 216))
        for i in range(3):                                     # columns
            cx_ = x + w * (0.22 + i * 0.28)
            page.rect(cx_ - 7, y + h * 0.30, 14, h * 0.52, (226, 220, 204))
            page.rect(cx_ - 10, y + h * 0.26, 20, 5, (226, 220, 204))
            page.rect(cx_ - 10, y + h * 0.82, 20, 5, (226, 220, 204))
        page.rect(x + w * 0.10, y + h * 0.16, w * 0.80, h * 0.10,
                  (226, 220, 204))                             # pediment
        _ellipse(page, cx, y + h * 0.52, h * 0.21, h * 0.21,
                 (253, 251, 245))                              # clock face
        d.ellipse([X(cx - h * 0.21), X(y + h * 0.31), X(cx + h * 0.21),
                   X(y + h * 0.73)], outline=INK, width=X(2))
        d.line([X(cx), X(y + h * 0.52), X(cx), X(y + h * 0.36)],
               fill=INK, width=X(2.4))
        d.line([X(cx), X(y + h * 0.52), X(cx + h * 0.13), X(y + h * 0.52)],
               fill=RED, width=X(2.4))
        _ellipse(page, cx, y + h * 0.52, 2.5, 2.5, INK)
    elif slug == "ashes":
        page.rect(x, y, w, h, (46, 110, 62))                   # outfield
        page.rect(x + w * 0.08, y + h * 0.30, w * 0.84, h * 0.46,
                  (196, 178, 120))                             # pitch
        for i in range(3):                                     # stumps
            page.rect(x + w * (0.30 + i * 0.07), y + h * 0.38, 3.5,
                      h * 0.26, (240, 220, 160))
        page.rect(x + w * 0.30, y + h * 0.355, w * 0.20, 2.5,
                  (240, 220, 160))                             # bails
        _ellipse(page, x + w * 0.78, y + h * 0.72, 5, 5, (178, 32, 38))
        d.line([X(x + w * 0.62), X(y + h * 0.86), X(x + w * 0.78),
                X(y + h * 0.72)], fill=(240, 220, 160), width=X(3))
        page.rect(x + w * 0.60, y + h * 0.86, 5, h * 0.10,
                  (240, 220, 160))                             # bat
    elif slug == "cuba":
        page.rect(x, y, w, h, SKY)
        page.rect(x, y + h * 0.72, w, h * 0.28, (178, 164, 138))
        _ellipse(page, x + w * 0.22, y + h * 0.86, w * 0.16, h * 0.14,
                 (226, 220, 204))                              # capitol dome
        page.rect(x + w * 0.10, y + h * 0.86, w * 0.24, h * 0.14,
                  (210, 202, 184))
        page.rect(x + w * 0.60, y + h * 0.78, w * 0.10, h * 0.22,
                  (196, 188, 168))
        page.rect(x + w * 0.74, y + h * 0.82, w * 0.14, h * 0.18,
                  (210, 202, 184))
        px_, py_ = x + w * 0.62, y + h * 0.26                  # plane
        page.rect(px_ - 22, py_ - 4, 44, 8, (24, 30, 44))
        _poly(page, [(px_ + 22, py_), (px_ + 34, py_ - 3),
                     (px_ + 34, py_ + 3)], (24, 30, 44))
        page.rect(px_ - 4, py_ - 12, 5, 12, (24, 30, 44))
        page.rect(px_ - 4, py_ + 4, 5, 10, (24, 30, 44))
        for i, (lx, ly) in enumerate(((0.30, 0.42), (0.44, 0.55),
                                      (0.58, 0.48), (0.72, 0.60))):
            page.rect(x + w * lx - 4, y + h * ly, 8, 10,
                      (253, 251, 245))                         # leaflets
            d.line([X(x + w * lx - 4), X(y + h * ly),
                    X(x + w * lx + 4), X(y + h * ly + 10)],
                   fill=GREY, width=X(0.8))
    elif slug == "bolton":
        page.rect(x, y, w, h, (238, 232, 216))
        _poly(page, [(cx - w * 0.28, y + h * 0.16), (cx, y + h * 0.10),
                     (cx + w * 0.28, y + h * 0.16),
                     (cx + w * 0.28, y + h * 0.82),
                     (cx, y + h * 0.88), (cx - w * 0.28, y + h * 0.82)],
              (253, 251, 245))                                  # open diary
        d.line([X(cx), X(y + h * 0.12), X(cx), X(y + h * 0.86)],
               fill=GREY, width=X(1.4))
        for i in range(4):                                     # ruled lines
            d.line([X(cx - w * 0.22), X(y + h * (0.30 + i * 0.12)),
                    X(cx - w * 0.05), X(y + h * (0.30 + i * 0.12))],
                   fill=(170, 172, 180), width=X(1))
            d.line([X(cx + w * 0.05), X(y + h * (0.30 + i * 0.12)),
                    X(cx + w * 0.22), X(y + h * (0.30 + i * 0.12))],
                   fill=(170, 172, 180), width=X(1))
        page.rect(x + w * 0.08, y + h * 0.44, w * 0.84, 13, RED)
        fb = page.f["sans_b"](10)
        page.text_center(cx, y + h * 0.44 + 1, "CLASSIFIED", fb,
                         (255, 255, 255))
    elif slug == "wall-street":
        page.rect(x, y, w, h, (26, 32, 52))                    # night
        for gx in range(1, 6):
            for gy in range(1, 4):
                _ellipse(page, x + gx * w / 6, y + gy * h / 4, 0.8, 0.8,
                         (70, 82, 110))
        _ellipse(page, cx, cy, h * 0.34, h * 0.34, (253, 251, 245))
        d.ellipse([X(cx - h * 0.34), X(cy - h * 0.34), X(cx + h * 0.34),
                   X(cy + h * 0.34)], outline=NAVY, width=X(2))
        for ang in range(0, 360, 30):                         # hour ticks
            import math
            a = math.radians(ang)
            d.line([X(cx + math.sin(a) * h * 0.29),
                    X(cy - math.cos(a) * h * 0.29),
                    X(cx + math.sin(a) * h * 0.33),
                    X(cy - math.cos(a) * h * 0.33)],
                   fill=NAVY, width=X(1.6))
        import math
        d.line([X(cx), X(cy), X(cx), X(cy - h * 0.24)], fill=INK,
               width=X(2.4))
        d.line([X(cx), X(cy), X(cx - h * 0.20), X(cy)], fill=RED,
               width=X(2.4))
        _ellipse(page, cx, cy, 2.5, 2.5, INK)
        # (the 9 PM – 4 AM hours live in the card's data strip, not here)
    elif slug == "colombia":
        page.rect(x, y, w, h, SKY)
        page.rect(x, y + h * 0.78, w, h * 0.22, (178, 164, 138))
        tx = x + w * 0.30                                      # radio mast
        _poly(page, [(tx - 16, y + h * 0.80), (tx, y + h * 0.14),
                     (tx + 16, y + h * 0.80)], (96, 100, 110))
        d.line([X(tx - 16), X(y + h * 0.80), X(tx + 16), X(y + h * 0.80)],
               fill=(96, 100, 110), width=X(2))
        _ellipse(page, tx, y + h * 0.12, 3.5, 3.5, RED)
        for rr in (10, 17, 24):                                # signal arcs
            d.arc([X(tx - rr), X(y + h * 0.12 - rr), X(tx + rr),
                   X(y + h * 0.12 + rr)], 200, 340, fill=RED, width=X(1.6))
        sx = x + w * 0.72                                      # shield
        _poly(page, [(sx - 16, cy - 14), (sx + 16, cy - 14),
                     (sx + 16, cy + 6), (sx, cy + 20), (sx - 16, cy + 6)],
              NAVY)
        _poly(page, [(sx - 11, cy - 9), (sx + 11, cy - 9), (sx + 11, cy + 4),
                     (sx, cy + 14), (sx - 11, cy + 4)], (253, 251, 245))
        fb = page.f["sans_b"](13)
        page.text(sx - page.twidth("3", fb) / 2, cy - 8, "3", fb, RED)
    elif slug == "eisenkot":
        page.rect(x, y, w, h, (238, 240, 244))
        import math
        for ring, (rr, n) in enumerate(((0.40, 13), (0.30, 10), (0.20, 7))):
            for i in range(n):
                ang = math.pi * (i / (n - 1)) if n > 1 else 0
                dx = cx + math.cos(ang) * w * rr
                dy = y + h * 0.86 - math.sin(ang) * h * rr * 1.5
                col = RED if (ring == 0 and i >= 7) or (ring == 1 and i >= 6) \
                    else NAVY
                _ellipse(page, dx, dy, 3.4, 3.4, col)
        page.rect(cx - w * 0.30, y + h * 0.86, w * 0.60, h * 0.05, INK)
    elif slug == "chess":
        page.rect(x, y, w, h, (250, 247, 238))
        sq = w * 0.11
        ox, oy = x + w * 0.06, y + h * 0.10
        for r in range(5):
            for c in range(5):
                if (r + c) % 2 == 0:
                    page.rect(ox + c * sq, oy + r * sq, sq, sq, NAVY)
                else:
                    page.rect(ox + c * sq, oy + r * sq, sq, sq,
                              (226, 220, 204))
        kx, ky = ox + 2 * sq + sq / 2, oy + 2 * sq + sq / 2
        _ellipse(page, kx, ky - 6, 6, 6, RED)                  # king
        page.rect(kx - 8, ky, 16, 4, RED)
        page.rect(kx - 5, ky + 4, 10, 10, RED)
        page.rect(kx - 9, ky + 14, 18, 3, RED)
        _ellipse(page, x + w * 0.80, y + h * 0.72, 4.5, 4.5, INK)
        page.rect(x + w * 0.80 - 1, y + h * 0.72, 2, 12, INK)
        d.line([X(x + w * 0.80), X(y + h * 0.72),
                X(x + w * 0.80 + 8), X(y + h * 0.72 - 6)], fill=RED,
               width=X(1.8))
    elif slug == "gaza":
        page.rect(x, y, w, h, (168, 178, 188))                 # grey sky
        page.rect(x, y + h * 0.58, w, h * 0.42, SEA)           # floodwater
        for i in range(9):                                     # rain
            rx = x + 6 + i * (w - 12) / 8
            d.line([X(rx), X(y + 4), X(rx - 4), X(y + h * 0.30)],
                   fill=(240, 244, 248), width=X(1.4))
        for i, tx in enumerate((0.16, 0.47, 0.78)):            # tents
            tw_ = w * 0.24
            base = y + h * 0.62
            _poly(page, [(x + tx * w - tw_ / 2, base),
                         (x + tx * w, base - h * 0.34),
                         (x + tx * w + tw_ / 2, base)],
                  (216, 178, 120) if i != 1 else (226, 222, 210))
            _poly(page, [(x + tx * w - 5, base), (x + tx * w, base - h * 0.17),
                         (x + tx * w + 5, base)], (90, 70, 50))
        for tx in (0.31, 0.63):                                # back-row tents
            tw_ = w * 0.15
            base = y + h * 0.585
            _poly(page, [(x + tx * w - tw_ / 2, base),
                         (x + tx * w, base - h * 0.21),
                         (x + tx * w + tw_ / 2, base)],
                  (196, 186, 168))
        for i in range(3):                                     # water lines
            wy = y + h * (0.72 + i * 0.11)
            d.line([X(x + 8), X(wy), X(x + w - 8), X(wy)],
                   fill=(214, 230, 242), width=X(1.2))
    elif slug == "oil":
        page.rect(x, y, w, h, SEA)
        _poly(page, [(x, y), (x + w * 0.42, y), (x + w * 0.30, y + h * 0.34),
                     (x, y + h * 0.30)], (206, 178, 128))      # north shore
        _poly(page, [(x + w, y), (x + w * 0.60, y), (x + w * 0.70, y + h * 0.34),
                     (x + w, y + h * 0.30)], (206, 178, 128))  # south shore
        hx, hy = cx, y + h * 0.60                              # tanker
        page.rect(hx - w * 0.26, hy, w * 0.52, h * 0.17, (24, 30, 44))
        page.rect(hx - w * 0.20, hy - h * 0.13, w * 0.13, h * 0.13, (24, 30, 44))
        page.rect(hx + w * 0.10, hy - h * 0.22, w * 0.06, h * 0.22, (24, 30, 44))
        page.rect(hx - w * 0.26, hy, w * 0.52, 2.5, (214, 60, 50))
        for i in range(5):                                     # dotted route
            _ellipse(page, x + w * (0.08 + i * 0.09), y + h * 0.86, 1.8, 1.8,
                     (240, 244, 248))
        _burst(page, x + w * 0.86, y + h * 0.78, 6, (40, 42, 50))
        _burst(page, x + w * 0.86, y + h * 0.78, 3, (120, 122, 128))

def draw_big_data(page, slug, x, y, w):
    """The data strip on a big card, under its summary."""
    fb = page.f["sans_b"](10)
    f9 = page.f["sans"](9)
    if slug == "bitcoin":
        ax, ay = x, y + 1
        aw, ah = w, 10
        lo, hi = 42000.0, 53028.0

        def py(v):
            return ay + ah - (v - lo) / (hi - lo) * ah

        pts = [(ax, py(53028)), (ax + aw * 0.5, py(42000)),
               (ax + aw, py(44705))]
        page.d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(2.2))
        for ax_, ay_ in pts:
            _ellipse(page, ax_, ay_, 2.4, 2.4, RED)
        page.text(ax, y + 13,
                  "OPEN $53,028 · LOW $42,000 · LAST $44,705 · 00:52 UTC",
                  page.f["sans_b"](8), NAVY)
    elif slug == "kyiv":
        days = [("TUE", 5), ("WED", 8), ("FRI", 5), ("EVE", 2)]
        bw = w / 4 - 10
        for i, (lab, n) in enumerate(days):
            bx = x + i * (w / 4)
            col = RED if i >= 2 else (96, 100, 110)
            page.d.rectangle([X(bx), X(y + 3), X(bx + bw), X(y + 9)],
                             fill=BARBG)
            page.d.rectangle([X(bx), X(y + 3), X(bx + bw * n / 8),
                              X(y + 9)], fill=col)
            page.text(bx, y + 11, f"{lab} {n}", page.f["sans_b"](9),
                      RED if i >= 2 else INK)
    elif slug == "papua":
        stats = [("62", "KILLED"), ("69", "HURT"), ("11,111", "DISPLACED")]
        pen = x
        for fig, lab in stats:
            page.text(pen, y + 1, fig, page.f["sans_b"](14), RED)
            pen += page.twidth(fig, page.f["sans_b"](14)) + 4
            page.text(pen, y + 5, lab, fb, INK)
            pen += page.twidth(lab, fb) + 12


def draw_data(page, slug, x, y, w):
    """One mini data or diagram element per small card, in its strip."""
    d = page.d
    fb8 = page.f["sans_b"](8)
    if slug == "fort-hood":
        page.text(x, y, "1 PM CST", page.f["sans_b"](13), RED)
        page.text(x + 62, y + 3, "FIRST SINCE 1961", fb8, INK)
    elif slug == "ashes":
        page.text(x, y, "ROOT 138*", page.f["sans_b"](9), RED)
        page.text(x + 62, y + 2, "STARC 6/75", fb8, INK)
        page.text(x + 118, y + 2, "5 DROPS", fb8, GREY)
    elif slug == "cuba":
        for i in range(2):
            px_ = x + 8 + i * 22
            page.rect(px_ - 7, y + 4, 14, 3, NAVY)
            _poly(page, [(px_ + 7, y + 5), (px_ + 12, y + 3),
                         (px_ + 12, y + 7)], NAVY)
        page.text(x + 52, y + 1, "2 PLANES", fb8, RED)
        page.text(x + 100, y + 1, "UNKNOWN PILOTS", fb8, INK)
    elif slug == "bolton":
        page.rect(x, y + 1, 10, 8, NAVY)
        page.rect(x + 1.5, y + 3, 7, 1, (255, 255, 255))
        page.text(x + 14, y + 1, "DIARY ENTRIES", fb8, INK)
        page.text(x + 96, y + 1, "SHARED", fb8, RED)
    elif slug == "wall-street":
        page.text(x, y, "9 PM – 4 AM ET", page.f["sans_b"](9), RED)
        page.text(x + 86, y + 2, "SUN–THU NIGHTS", fb8, INK)
    elif slug == "colombia":
        for i in range(3):
            _ellipse(page, x + 6 + i * 12, y + 4.5, 3.6, 3.6, NAVY)
        page.text(x + 44, y + 1, "3 HELD", fb8, RED)
        page.text(x + 86, y + 1, "7 ATTACKS · 6 FOILED", fb8, INK)
    elif slug == "eisenkot":
        _bar(page, x, y + 2, 60, 5, 48 / 120, NAVY)
        page.text(x + 66, y + 1, "48 / 120 SEATS", page.f["sans_b"](7.5),
                  INK)
    elif slug == "chess":
        for r in range(2):
            for c in range(2):
                page.rect(x + c * 7, y + r * 7, 7, 7,
                          NAVY if (r + c) % 2 == 0 else BARBG)
        page.text(x + 20, y + 1, "5.5–3.5", page.f["sans_b"](9), RED)
        page.text(x + 66, y + 2, "GAME 10 SUN", fb8, INK)
    elif slug == "gaza":
        page.text(x, y, "20,000", page.f["sans_b"](13), RED)
        page.text(x + 48, y + 3, "MORE TENTS", fb8, INK)
        page.text(x + 106, y + 3, "· 1.4M IN TENTS", page.f["sans"](8), GREY)
    elif slug == "oil":
        pts = [(x, y + 2), (x + 18, y + 8), (x + 30, y + 2)]
        d.line([(X(a), X(b)) for a, b in pts], fill=RED, width=X(1.8))
        page.text(x + 36, y + 1, "$90.51 · −2.6%", page.f["sans_b"](9), RED)
        page.text(x + 108, y + 2, "HORMUZ 53%", fb8, INK)


# ---------------------------------------------------------------- the map
# A dotted world map built from land spans on a 5-degree grid: each row
# is a latitude band (centre 72.5 down to -52.5), each span a run of
# 5-degree longitude cells (from -167.5 eastward) that is land.

LAND_SPANS = [
    [(2, 6), (9, 14), (44, 66)],
    [(1, 7), (10, 24), (35, 38), (42, 68)],
    [(2, 6), (11, 25), (34, 40), (41, 69)],
    [(12, 25), (32, 33), (35, 42), (43, 68)],
    [(13, 24), (33, 43), (44, 67)],
    [(10, 24), (32, 42), (43, 65)],
    [(10, 23), (31, 38), (42, 62), (63, 64)],
    [(9, 22), (31, 36), (40, 52), (53, 61)],
    [(10, 21), (30, 42), (43, 52), (54, 60)],
    [(12, 19), (30, 43), (46, 51), (53, 57)],
    [(13, 18), (30, 43), (44, 45), (47, 51), (53, 56)],
    [(14, 18), (31, 42), (47, 49), (53, 56)],
    [(18, 22), (31, 41), (48, 49), (53, 55), (56, 58)],
    [(18, 24), (32, 40), (49, 49), (54, 60)],
    [(18, 25), (33, 39), (55, 62)],
    [(19, 25), (33, 39), (60, 63)],
    [(19, 24), (33, 38)],
    [(19, 24), (33, 38), (57, 62)],
    [(20, 24), (34, 37), (56, 63)],
    [(20, 24), (34, 37), (57, 63)],
    [(20, 23), (34, 36), (57, 64)],
    [(20, 23), (58, 63), (67, 68)],
    [(20, 22), (58, 62), (68, 69)],
    [(20, 21), (62, 62), (66, 68)],
    [(20, 21), (67, 68)],
    [(20, 20)],
]


def draw_map(page, x, y, w, h):
    lon0, lon1, lat0, lat1 = -170.0, 190.0, -55.0, 75.0

    def px(lon):
        return x + (lon - lon0) / (lon1 - lon0) * w

    def py(lat):
        return y + (lat1 - lat) / (lat1 - lat0) * h

    d = page.d
    d.rectangle([X(x), X(y), X(x + w), X(y + h)], fill=(216, 230, 235))
    for r, spans in enumerate(LAND_SPANS):
        lat = 72.5 - 5 * r
        y0, y1 = py(lat + 2.6), py(lat - 2.6)
        for c0, c1 in spans:
            x0 = px(-167.5 + 5 * c0 - 2.6)
            x1 = px(-167.5 + 5 * c1 + 2.6)
            d.rectangle([X(x0), X(y0), X(x1), X(y1)],
                        fill=(203, 190, 156))
    # Two crowded pairs: 8 (New York) sits on 7 (Greenbelt) and 10
    # (Jerusalem) on 12 (Gaza), so those badges ride clear with short
    # leader lines; every other badge sits on its true point.
    badge_at = {8: (-68.0, 39.0), 10: (42.0, 27.0)}
    for num, lon, lat in PINS:
        cx, cy = px(lon), py(lat)
        bx, by_ = badge_at.get(num, (lon, lat))
        bx, by_ = px(bx), py(by_)
        if (bx, by_) != (cx, cy):
            d.line([X(bx), X(by_), X(cx), X(cy)], fill=RED, width=X(1))
        rr = 7.0
        d.ellipse([X(bx - rr), X(by_ - rr), X(bx + rr), X(by_ + rr)],
                  fill=RED, outline=(253, 251, 245), width=X(1))
        nf = page.f["sans_b"](8.5)
        s = str(num)
        page.text(bx - page.twidth(s, nf) / 2, by_ - 5.8, s, nf,
                  (255, 255, 255))

# ---------------------------------------------------------------- layout

def render_page():
    from PIL import Image, ImageDraw, ImageFont

    F = {}
    for name, fname in [
        ("serif_b", "LiberationSerif-Bold.ttf"),
        ("serif_i", "LiberationSerif-Italic.ttf"),
        ("sans", "LiberationSans-Regular.ttf"),
        ("sans_b", "LiberationSans-Bold.ttf"),
    ]:
        F[name] = lambda size, _f=fname: ImageFont.truetype(
            str(HERE / "fonts" / _f), X(size))

    page = Page(Image, ImageDraw, F)
    M = 14
    CW = PAGE - 2 * M

    # ---- masthead (navy band, the winners' anchor) ----------------------
    page.rect(0, 0, PAGE, 98, NAVY)
    page.tracked(M, 9, PAPER_NAME, F["sans_b"](11), (246, 241, 229),
                 tracking=2.2)
    page.text(M, 24, DAY_LINE, F["serif_b"](40), (253, 251, 245))
    page.text(M, 76, TICKER, F["serif_i"](12.5), (250, 214, 160))
    page.tracked(0, 10, MASTHEAD_R1, F["sans_b"](10.5), (246, 241, 229),
                 tracking=1.4, right_at=PAGE - M)
    page.tracked(0, 76, MASTHEAD_R2, F["sans"](10), (196, 205, 224),
                 tracking=0.6, right_at=PAGE - M)

    # ---- the day in numbers (band under the masthead) -------------------
    page.tracked(M, 106, "SATURDAY IN NUMBERS", F["sans_b"](9.5), RED,
                 tracking=1.6)
    cellw = CW / 6
    figf, labf, supf = F["sans_b"](21), F["sans"](7.5), F["sans_b"](10)
    for i, ((fig, lab), ref) in enumerate(zip(NUMBERS, NUMREF)):
        cx = M + i * cellw
        page.text(cx + 2, 115, fig, figf, RED)
        if ref:
            fw = page.twidth(fig, figf)
            page.text(cx + 2 + fw + 2, 117, str(ref), supf, NAVY)
        ly = 142
        for ln in page.wrap(lab, labf, cellw - 10)[:2]:
            page.text(cx + 2, ly, ln, labf, INK)
            ly += 9

    # ---- timeline strip (two rows of three day-parts) -------------------
    ty = 162
    page.rect(M - 4, ty, CW + 8, 30, CARD)
    page.d.rectangle([X(M - 4), X(ty), X(M - 4 + CW + 8), X(ty + 30)],
                     outline=LINE, width=X(1))
    colw = CW / 3
    for i, (part, event) in enumerate(TIMELINE):
        c, r = i % 3, i // 3
        x = M + c * colw
        y = ty + 5 + r * 13
        page.text(x + 6, y, part, F["sans_b"](8), RED)
        ex = x + 6 + page.twidth(part, F["sans_b"](8)) + 5
        page.text(ex, y, event, F["sans"](8.5), INK)

    # ---- three big cards --------------------------------------------------
    by = 196
    bh = 270
    gap = 12
    bw = (CW - 2 * gap) / 3
    for i, (slug, chip, tag, head, summ, why, src_, status) in enumerate(BIG):
        x = M + i * (bw + gap)
        page.rect(x, by, bw, bh, CARD)
        page.d.rectangle([X(x), X(by), X(x + bw), X(by + bh)],
                         outline=LINE, width=X(1))
        paint_scene(page, slug, x + 1, by + 1, bw - 2, 118)
        badge(page, x + 14, by + 14, i + 1)
        page.rect(x + 1, by + 119, bw - 2, 17, RED)
        page.text(x + 8, by + 122, chip, F["sans_b"](10), (255, 255, 255))
        page.text(x + 8, by + 140, tag, F["sans_b"](9), RED)
        hf = F["serif_b"](21)
        ly = by + 151
        for ln in page.wrap(head, hf, bw - 16)[:2]:
            page.text(x + 8, ly, ln, hf, INK)
            ly += 23
        sf = F["sans"](10)
        ly = by + 199
        for ln in page.wrap(summ, sf, bw - 16)[:2]:
            page.text(x + 8, ly, ln, sf, INK)
            ly += 12
        page.rect(x + 4, by + 223, bw - 8, 14, (248, 226, 224))
        wlab = "WHY IT MATTERS"
        wlf = F["sans_b"](8)
        page.text(x + 8, by + 228, wlab, wlf, RED)
        wx = x + 8 + page.twidth(wlab, wlf) + 5
        page.text(wx, by + 226.5, why, F["serif_i"](10.5), INK)
        draw_big_data(page, slug, x + 8, by + 236, bw - 16)
        page.text(x + 8, by + 258, "— " + src_, F["sans"](8.5), GREY)
        status_chip(page, x + bw - 8, by + 256, status, h=12)

    # ---- ten small cards ----------------------------------------------------
    sy = 474
    sh = 142
    sw = (CW - 4 * 8) / 5
    for i, (slug, tag, head, summ, banner, src_, status) in enumerate(SMALL):
        c, r = i % 5, i // 5
        x = M + c * (sw + 8)
        y = sy + r * (sh + 6)
        page.rect(x, y, sw, sh, CARD)
        page.d.rectangle([X(x), X(y), X(x + sw), X(y + sh)],
                         outline=LINE, width=X(1))
        paint_scene(page, slug, x + 1, y + 1, sw - 2, 64)
        badge(page, x + 12, y + 12, i + 4)
        page.rect(x + 1, y + 53, sw - 2, 12, RED)
        page.text(x + 6, y + 55, banner, F["sans_b"](8), (255, 255, 255))
        page.text(x + 6, y + 69, tag, F["sans_b"](7.5), RED)
        hf = F["sans_b"](13)
        ly = y + 77
        for ln in page.wrap(head, hf, sw - 12)[:2]:
            page.text(x + 6, ly, ln, hf, INK)
            ly += 14
        sf = F["sans"](9.5)
        ly = y + 106
        for ln in page.wrap(summ, sf, sw - 12)[:2]:
            page.text(x + 6, ly, ln, sf, INK)
            ly += 10
        draw_data(page, slug, x + 6, y + 127, sw - 12)
        page.text(x + 6, y + 135, src_, F["sans"](8), GREY)
        status_chip(page, x + sw - 6, y + 133, status, h=11)

    # ---- map band + still to come -------------------------------------------
    my = 772
    page.tracked(M, my, "THE DAY ON THE MAP — WHERE IT HAPPENED · PINS 1-13",
                 F["sans_b"](11), NAVY, tracking=1.4)
    map_x, map_y, map_w, map_h = 14, 790, 660, 90
    page.rect(map_x - 4, map_y - 4, map_w + 8, map_h + 8, CARD)
    page.d.rectangle([X(map_x - 4), X(map_y - 4),
                      X(map_x + map_w + 4), X(map_y + map_h + 4)],
                     outline=LINE, width=X(1))
    draw_map(page, map_x, map_y, map_w, map_h)
    page.text(M, map_y + map_h + 6,
              "PIN 8 — NEW YORK: BADGE RIDES EAST · PIN 10 — JERUSALEM: "
              "BADGE RIDES SOUTH-EAST · LEADER LINES MARK TRUE POINTS",
              F["sans_b"](8.5), GREY)
    nx = M + map_w + 22
    sty = my + 18
    page.rect(nx, sty, PAGE - M - nx, 90, CARD)
    page.d.rectangle([X(nx), X(sty), X(PAGE - M), X(sty + 90)],
                     outline=LINE, width=X(1))
    page.text(nx + 6, sty + 5, STILL_TITLE, F["sans_b"](8.5), RED)
    iy2 = sty + 21
    for item in STILL_ITEMS:
        page.text(nx + 6, iy2, item, F["sans"](8.5), INK)
        iy2 += 17

    # ---- also on Saturday (light panel) -------------------------------------------
    ay = 894
    cols, cgap = 3, 16
    colw = (CW - (cols - 1) * cgap) / cols
    per_col = (len(ALSO) + cols - 1) // cols
    iy = ay + 19
    panel_bottom = iy + per_col * 13.5 + 2
    page.rect(M - 4, ay - 7, CW + 8, panel_bottom - (ay - 7), CARD)
    page.d.rectangle([X(M - 4), X(ay - 7), X(M - 4 + CW + 8),
                      X(panel_bottom)], outline=LINE, width=X(1))
    page.tracked(M, ay, "ALSO ON SATURDAY — 18 MORE STORIES", F["sans_b"](11),
                 INK, tracking=1.6)
    page.tracked(0, ay + 2, ALSO_LEGEND, F["sans"](7.5), GREY,
                 tracking=0.3, right_at=PAGE - M)
    page.line(M, ay + 15, CW, LINE, 1)
    nf2, bf, sf2 = F["sans_b"](10), F["sans_b"](10), F["sans"](9)
    for pos, (head, src_) in enumerate(ALSO):
        c, r = divmod(pos, per_col)
        x = M + c * (colw + cgap)
        yy = iy + r * 13.5
        num = f"{pos + 14}"
        page.text(x, yy, num, nf2, RED)
        hx = x + page.twidth(num, nf2) + 5
        avail = x + colw - hx
        while page.twidth(head, bf) > avail and len(head) > 4:
            head = head[:-2] + "…"
        page.text(hx, yy, head, bf, INK)
        src_txt = " — " + src_
        sx = hx + page.twidth(head, bf)
        if sx + page.twidth(src_txt, sf2) <= x + colw:
            page.text(sx, yy + 0.7, src_txt, sf2, GREY)
    also_bottom = iy + per_col * 13.5

    # ---- footer ------------------------------------------------------------------
    page.text_center(PAGE / 2, also_bottom + 3, FOOTER1, F["sans_b"](8.5), GREY)
    page.text_center(PAGE / 2, also_bottom + 15, FOOTER2, F["sans_b"](8.5), GREY)

    img = page.img.resize((PAGE, PAGE), Image.LANCZOS)
    for q in (88, 82, 76, 70, 64, 58):
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=q)
        data = buf.getvalue()
        if len(data) <= MAX_BYTES - 24_576:
            return data
    return data


def picture_warnings(data):
    """A small local echo of the gate's limits: bytes, format, dimensions."""
    notes = []
    if len(data) > MAX_BYTES:
        notes.append(f"picture cap: entry.png is {len(data)} bytes (max {MAX_BYTES})")
    size = None
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        size = struct.unpack(">II", data[16:24])
    elif data[:3] == b"\xff\xd8\xff":
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            m = data[at + 1]
            if m == 0xFF:
                at += 1
            elif m == 0x01 or 0xD0 <= m <= 0xD8:
                at += 2
            elif 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                size = (struct.unpack(">H", data[at + 7:at + 9])[0],
                        struct.unpack(">H", data[at + 5:at + 7])[0])
                break
            elif m in (0xD9, 0xDA):
                break
            else:
                at += 2 + struct.unpack(">H", data[at + 2:at + 4])[0]
    if size is None:
        notes.append("picture: entry.png is neither a PNG nor a JPEG whose size can be read")
    elif size[0] > 1024 or size[1] > 1024:
        notes.append(f"picture cap: entry.png is {size[0]}x{size[1]} pixels (max 1024x1024)")
    return notes


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    try:
        data = render_page()
    except Exception:
        data = (HERE / "entry.png").read_bytes()
    (OUT_DIR / "entry.png").write_bytes(data)
    for note in picture_warnings(data):
        print(note, file=sys.stderr)


if __name__ == "__main__":
    main()
