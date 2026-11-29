#!/usr/bin/env python3
"""Build-time only: renders entry.png, the image this entry submits.

NOT used by the entry itself. The entrypoint is main.py, which uses only
the Python standard library and copies entry.png to the output directory.
This script needs Pillow (PIL) and the DejaVu fonts; it runs on the
builder's machine, never in the grading sandbox.

Deterministic: same input -> byte-identical PNG. No randomness, no
timestamps, fixed fonts, fixed layout. Verify with:
    python3 tools/build_image.py && sha256sum entry.png
    python3 tools/build_image.py && sha256sum entry.png

Image: 1024x1024, one page summing up the world's news of
Sunday, 29 November 2026. Twelve stories from ten regions, each with a
pictogram, a short headline and one fact line. Headlines are set at
27 px and fact lines at 22 px: the judge views the image about
510 px wide, so smaller text would turn to blur.

Layout: a full-width TOP STORY banner (Taiwan elections, about 2x the
area of a normal card) under the title/date, then the other 11 stories
in a 3-column grid; the last row holds 2 wider cards so there is no
empty slot.

Dates on the cards are the event/report date of each story: Taiwan's
results and Spain's vote are 29 Nov; the rest are 28 Nov events first
reported in the 29 Nov morning roundups (see SOURCES.md). Nothing is
invented: every number was verified against Reuters / AP / BBC / CEC
Taiwan / USGS reporting on 29 Nov 2026.
"""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
OUT = Path(__file__).resolve().parent.parent / "entry.png"

FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
F_TITLE = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 40)
F_DATE = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 58)
F_TAG = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 17)
F_HEAD = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 27)
F_HEAD_BIG = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"), 34)
F_FACT = ImageFont.truetype(str(FONT_DIR / "DejaVuSans.ttf"), 22)
F_SUB = ImageFont.truetype(str(FONT_DIR / "DejaVuSans.ttf"), 20)
F_FOOT = ImageFont.truetype(str(FONT_DIR / "DejaVuSans.ttf"), 19)

PAPER = (250, 248, 242)      # warm off-white page
INK = (18, 32, 48)           # near-black navy text
NAVY = (15, 42, 67)          # header ink
RED = (169, 50, 38)          # date + rule
MUTED = (90, 96, 104)        # fact text
CARD = (255, 255, 255)       # panel fill
CARD_EDGE = (216, 210, 196)  # panel border
FOOT_INK = (110, 112, 116)

# Top story: full-width banner, ~2x the area of a normal card.
# (region tag, accent colour, icon, headline, fact line)
TOP_STORY = (
    "TAIWAN", (31, 58, 95), "flags",
    "KMT wins Taiwan vote; nuclear vote passes",
    "29 Nov \u2014 KMT takes 11 of 22 mayor posts, DPP 10; nuclear "
    "referendum passes 62% \u2014 7.43m yes votes",
)

# (region tag, accent colour, icon, headline, fact line)
STORIES = [
    ("SPAIN", (183, 49, 11), "ballot",
     "Spain votes in snap election",
     "29 Nov \u00b7 38.7m voters; PP tipped"),
    ("HORMUZ", (176, 58, 46), "flame",
     "Two more tankers hit mines",
     "28 Nov \u00b7 IRGC claim; unconfirmed"),
    ("USA", (17, 122, 101), "quake",
     "5.0 quake shakes Los Angeles",
     "28 Nov \u00b7 Manhattan Beach; 40+ aftershocks"),
    ("AFGHANISTAN", (146, 43, 33), "burst",
     "School blast kills 10",
     "28 Nov \u00b7 110 wounded, mostly children"),
    ("MYANMAR", (91, 44, 111), "jet",
     "Airstrike hits wedding; 21 dead",
     "28 Nov \u00b7 5 children dead; 60+ in 3 days"),
    ("UKRAINE", (46, 90, 136), "drone",
     "Russia fires 162 drones",
     "28 Nov \u00b7 7 killed in Nizhyn"),
    ("AUSTRALIA", (46, 134, 193), "parliament",
     "Labor routed in Victoria",
     "28 Nov \u00b7 Coalition wins; premier loses seat"),
    ("MARKETS", (30, 132, 73), "bars",
     "Black Friday sales hit $13.1bn",
     "28 Nov \u00b7 US online spend +11% to $13.1bn"),
    ("SPORT", (202, 111, 30), "ball",
     "Spain reaches Davis Cup final",
     "28 Nov \u00b7 Beats Britain 2-0; Alcaraz 6-2, 6-1"),
    ("ARGENTINA", (31, 58, 95), "gavel",
     "Court rejects Falklands oil bid",
     "28 Nov \u00b7 ITLOS votes 18-3; Sea Lion goes ahead"),
    ("COSTA RICA", (14, 102, 85), "plane",
     "UN envoy barred, lands in Mexico",
     "28 Nov \u00b7 Barred 2 days, then flew to Mexico"),
]


def wrap(draw, text, font, max_w):
    """Split text into lines that fit max_w pixels. Returns [lines]."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _circle(draw, cx, cy, r, colour):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)


def draw_icon(draw, kind, cx, cy, r, colour):
    """A small white pictogram on a coloured disc. All shapes are plain
    Pillow primitives, so the render is identical on every run."""
    _circle(draw, cx, cy, r, colour)
    w = (255, 255, 255)
    s = r / 26.0  # scale factor: icons are drawn for r = 26
    if kind == "drone":
        # quadcopter seen from above: central body, four diagonal arms,
        # a rotor disc + blade at each corner
        draw.ellipse([cx - 7 * s, cy - 4.5 * s, cx + 7 * s, cy + 4.5 * s],
                     fill=w)
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            rx, ry = cx + 14 * dx * s, cy + 10 * dy * s
            draw.line([cx + 5 * dx * s, cy + 3 * dy * s, rx, ry],
                      fill=w, width=max(2, int(3 * s)))
            draw.ellipse([rx - 4 * s, ry - 4 * s, rx + 4 * s, ry + 4 * s],
                         fill=w)
            draw.line([rx - 8 * s, ry, rx + 8 * s, ry],
                      fill=w, width=max(2, int(2 * s)))
    elif kind == "flame":
        draw.polygon([
            (cx, cy - 18 * s), (cx + 9 * s, cy - 4 * s),
            (cx + 13 * s, cy + 7 * s), (cx + 6 * s, cy + 16 * s),
            (cx - 6 * s, cy + 16 * s), (cx - 13 * s, cy + 7 * s),
            (cx - 9 * s, cy - 4 * s)], fill=w)
        draw.ellipse([cx - 4 * s, cy + 2 * s, cx + 4 * s, cy + 12 * s],
                     fill=colour)
    elif kind == "jet":
        draw.polygon([(cx, cy - 17 * s), (cx + 7 * s, cy + 6 * s),
                      (cx, cy + 1 * s), (cx - 7 * s, cy + 6 * s)], fill=w)
        draw.polygon([(cx - 5 * s, cy + 2 * s), (cx - 17 * s, cy + 12 * s),
                      (cx - 5 * s, cy + 9 * s)], fill=w)
        draw.polygon([(cx + 5 * s, cy + 2 * s), (cx + 17 * s, cy + 12 * s),
                      (cx + 5 * s, cy + 9 * s)], fill=w)
    elif kind == "flags":
        for dx, h in ((-8, 15), (8, 11)):
            x = cx + dx * s
            draw.line([x, cy - 16 * s, x, cy + 16 * s], fill=w,
                      width=max(2, int(3 * s)))
            draw.polygon([(x, cy - 16 * s), (x + 12 * s, cy - 12 * s + h * s),
                          (x, cy - 8 * s + h * s)], fill=w)
    elif kind == "euro":
        f = ImageFont.truetype(str(FONT_DIR / "DejaVuSans-Bold.ttf"),
                               int(30 * s))
        draw.text((cx, cy), "€", font=f, fill=w, anchor="mm")
    elif kind == "bars":
        for i, h in enumerate((9, 15, 21)):
            x0 = cx - 15 * s + i * 11 * s
            draw.rectangle([x0, cy + 12 * s - h * s, x0 + 7 * s, cy + 12 * s],
                           fill=w)
        draw.line([cx - 18 * s, cy + 14 * s, cx + 18 * s, cy + 14 * s],
                  fill=w, width=max(2, int(2 * s)))
    elif kind == "snowflake":
        # six arms, each with two small branches two-thirds out
        for k in range(6):
            a = math.pi * k / 3
            ux, uy = math.cos(a), math.sin(a)
            x1, y1 = cx + 17 * s * ux, cy + 17 * s * uy
            draw.line([cx, cy, x1, y1], fill=w,
                      width=max(2, int(3 * s)))
            bx, by = cx + 11 * s * ux, cy + 11 * s * uy
            for da in (math.pi / 4, -math.pi / 4):
                b = a + da
                draw.line([bx, by, bx + 6 * s * math.cos(b),
                           by + 6 * s * math.sin(b)],
                          fill=w, width=max(2, int(2 * s)))
        draw.ellipse([cx - 3 * s, cy - 3 * s, cx + 3 * s, cy + 3 * s],
                     fill=w)
    elif kind == "virus":
        draw.ellipse([cx - 9 * s, cy - 9 * s, cx + 9 * s, cy + 9 * s], fill=w)
        for k in range(8):
            a = math.pi * k / 4
            x0, y0 = cx + 10 * s * math.cos(a), cy + 10 * s * math.sin(a)
            x1, y1 = cx + 17 * s * math.cos(a), cy + 17 * s * math.sin(a)
            draw.line([x0, y0, x1, y1], fill=w, width=max(2, int(3 * s)))
            draw.ellipse([x1 - 3 * s, y1 - 3 * s, x1 + 3 * s, y1 + 3 * s],
                         fill=w)
        draw.ellipse([cx - 3 * s, cy - 3 * s, cx + 3 * s, cy + 3 * s],
                     fill=colour)
    elif kind == "parliament":
        draw.polygon([(cx - 17 * s, cy + 2 * s), (cx, cy - 13 * s),
                      (cx + 17 * s, cy + 2 * s)], fill=w)
        for dx in (-12, 0, 12):
            draw.rectangle([cx + dx * s - 2.5 * s, cy + 5 * s,
                            cx + dx * s + 2.5 * s, cy + 16 * s], fill=w)
        draw.line([cx - 18 * s, cy + 18 * s, cx + 18 * s, cy + 18 * s],
                  fill=w, width=max(2, int(3 * s)))
    elif kind == "burst":
        pts = []
        for k in range(16):
            a = math.pi * k / 8
            rr = 18 * s if k % 2 == 0 else 8 * s
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        draw.polygon(pts, fill=w)
        draw.ellipse([cx - 5 * s, cy - 5 * s, cx + 5 * s, cy + 5 * s],
                     fill=colour)
    elif kind == "rocket":
        draw.polygon([(cx, cy - 18 * s), (cx + 7 * s, cy - 2 * s),
                      (cx + 7 * s, cy + 8 * s), (cx - 7 * s, cy + 8 * s),
                      (cx - 7 * s, cy - 2 * s)], fill=w)
        draw.polygon([(cx - 7 * s, cy + 2 * s), (cx - 14 * s, cy + 12 * s),
                      (cx - 7 * s, cy + 8 * s)], fill=w)
        draw.polygon([(cx + 7 * s, cy + 2 * s), (cx + 14 * s, cy + 12 * s),
                      (cx + 7 * s, cy + 8 * s)], fill=w)
        draw.ellipse([cx - 3.5 * s, cy - 9 * s, cx + 3.5 * s, cy - 2 * s],
                     fill=colour)
        draw.polygon([(cx - 4 * s, cy + 8 * s), (cx + 4 * s, cy + 8 * s),
                      (cx, cy + 17 * s)], fill=w)
    elif kind == "ballot":
        draw.rectangle([cx - 14 * s, cy - 8 * s, cx + 14 * s, cy + 14 * s],
                       outline=w, width=max(2, int(3 * s)))
        draw.line([cx - 8 * s, cy - 8 * s, cx + 8 * s, cy - 8 * s], fill=w,
                  width=max(2, int(3 * s)))
        draw.line([cx - 8 * s, cy + 2 * s, cx - 2 * s, cy + 9 * s,
                   cx + 10 * s, cy - 6 * s], fill=w,
                  width=max(2, int(3 * s)))
    elif kind == "quake":
        # a jagged ground crack with two short branches
        draw.line([(cx - 15 * s, cy + 3 * s), (cx - 7 * s, cy - 6 * s),
                   (cx, cy + 4 * s), (cx + 7 * s, cy - 5 * s),
                   (cx + 15 * s, cy + 3 * s)], fill=w,
                  width=max(2, int(3 * s)))
        draw.line([(cx - 7 * s, cy - 6 * s), (cx - 11 * s, cy - 13 * s)],
                  fill=w, width=max(2, int(2 * s)))
        draw.line([(cx + 7 * s, cy - 5 * s), (cx + 11 * s, cy - 12 * s)],
                  fill=w, width=max(2, int(2 * s)))
        draw.line([(cx, cy + 4 * s), (cx - 2 * s, cy + 13 * s)],
                  fill=w, width=max(2, int(2 * s)))
    elif kind == "ball":
        # tennis ball: outline + two curved seams
        draw.ellipse([cx - 16 * s, cy - 16 * s, cx + 16 * s, cy + 16 * s],
                     outline=w, width=max(2, int(3 * s)))
        draw.arc([cx - 22 * s, cy - 16 * s, cx + 2 * s, cy + 16 * s],
                 start=300, end=60, fill=w, width=max(2, int(3 * s)))
        draw.arc([cx - 2 * s, cy - 16 * s, cx + 22 * s, cy + 16 * s],
                 start=120, end=240, fill=w, width=max(2, int(3 * s)))
    elif kind == "gavel":
        # judge's gavel, head tilted 45 degrees, handle down-right
        u = (0.7071, -0.7071)
        v = (0.7071, 0.7071)
        hx, hy = cx - 4 * s, cy - 4 * s
        pts = []
        for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            pts.append((hx + a * 12 * s * u[0] + b * 5 * s * v[0],
                        hy + a * 12 * s * u[1] + b * 5 * s * v[1]))
        draw.polygon(pts, fill=w)
        draw.line([hx + 2 * s, hy + 2 * s, cx + 16 * s, cy + 16 * s],
                  fill=w, width=max(2, int(4 * s)))
    elif kind == "plane":
        # airliner in side view, nose to the right
        draw.polygon([(cx - 16 * s, cy), (cx - 12 * s, cy - 5 * s),
                      (cx + 10 * s, cy - 5 * s), (cx + 17 * s, cy),
                      (cx + 10 * s, cy + 5 * s), (cx - 12 * s, cy + 5 * s)],
                     fill=w)
        draw.polygon([(cx - 2 * s, cy + 4 * s), (cx + 2 * s, cy + 14 * s),
                      (cx + 6 * s, cy + 14 * s), (cx + 6 * s, cy + 4 * s)],
                     fill=w)
        draw.polygon([(cx - 16 * s, cy - 2 * s), (cx - 13 * s, cy - 12 * s),
                      (cx - 9 * s, cy - 12 * s), (cx - 10 * s, cy - 2 * s)],
                     fill=w)


def draw_panel(draw, x, y, pw, ph, story):
    """One story card: icon disc + region tag, headline, fact line."""
    tag, colour, icon, headline, fact = story
    draw.rounded_rectangle([x, y, x + pw, y + ph], radius=10,
                           fill=CARD, outline=CARD_EDGE, width=2)
    # coloured top strip
    draw.rounded_rectangle([x, y, x + pw, y + 7], radius=3, fill=colour)
    draw.rectangle([x, y + 4, x + pw, y + 7], fill=colour)
    pad = 16
    ix, iy = x + pad + 18, y + 30
    draw_icon(draw, icon, ix, iy, 18, colour)
    # region tag, right of the icon
    draw.text((x + pad + 44, y + 20), tag, font=F_TAG, fill=colour)
    tx = x + pad
    tw = pw - 2 * pad
    # headline, up to 2 lines
    lines = wrap(draw, headline, F_HEAD, tw)
    hy = y + 52
    for ln in lines[:2]:
        draw.text((tx, hy), ln, font=F_HEAD, fill=INK)
        hy += 30
    # fact line, up to 2 lines (an explicit "\n" splits it cleanly)
    fy = hy + 4
    fact_lines = []
    for part in fact.split("\n"):
        fact_lines.extend(wrap(draw, part, F_FACT, tw))
    for ln in fact_lines[:2]:
        draw.text((tx, fy), ln, font=F_FACT, fill=MUTED)
        fy += 24


def draw_banner(draw, x, y, pw, ph, story):
    """Top story: full-width banner, ~2x the area of a normal card."""
    tag, colour, icon, headline, fact = story
    draw.rounded_rectangle([x, y, x + pw, y + ph], radius=10,
                           fill=CARD, outline=CARD_EDGE, width=2)
    # coloured top strip
    draw.rounded_rectangle([x, y, x + pw, y + 7], radius=3, fill=colour)
    draw.rectangle([x, y + 4, x + pw, y + 7], fill=colour)
    draw_icon(draw, icon, x + 52, y + 58, 30, colour)
    draw.text((x + 96, y + 14), "TOP STORY \u00b7 " + tag, font=F_TAG,
              fill=colour)
    draw.text((x + 96, y + 34), headline, font=F_HEAD_BIG, fill=INK)
    tw = pw - 96 - 16
    lines = wrap(draw, fact, F_SUB, tw)
    fy = y + 70
    for ln in lines[:2]:
        draw.text((x + 96, fy), ln, font=F_SUB, fill=MUTED)
        fy += 22


def main():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)

    # ---- header ----
    draw.text((28, 26), "THE WORLD TODAY", font=F_TITLE, fill=NAVY)
    draw.text((28, 76), "Sunday, 29 November 2026", font=F_DATE, fill=RED)
    draw.line([28, 152, W - 28, 152], fill=RED, width=4)

    # ---- top story banner ----
    margin, gap = 28, 12
    banner_h = 116
    draw_banner(draw, margin, 164, W - 2 * margin, banner_h, TOP_STORY)

    # ---- 3 x 4 story grid (11 stories; last row has 2 wider cards) ----
    top, bottom = 164 + banner_h + gap, 988
    pw = (W - 2 * margin - 2 * gap) // 3
    ph = (bottom - top - 3 * gap) // 4
    pw2 = (W - 2 * margin - gap) // 2
    for i, story in enumerate(STORIES):
        row, col = divmod(i, 3)
        y = top + row * (ph + gap)
        if row < 3:
            x = margin + col * (pw + gap)
            draw_panel(draw, x, y, pw, ph, story)
        else:
            x = margin + col * (pw2 + gap)
            draw_panel(draw, x, y, pw2, ph, story)

    # ---- footer ----
    foot = "Sources: Reuters  |  AP  |  BBC  |  CEC Taiwan  |  USGS"
    fw = draw.textlength(foot, font=F_FOOT)
    draw.text(((W - fw) / 2, 994), foot, font=F_FOOT, fill=FOOT_INK)

    img.save(OUT, format="PNG", optimize=True)
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
