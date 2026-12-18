#!/usr/bin/env python3
"""Main figure (two panels):
A — encoding gradient x reader capability; the curves fan out at E1->E2
B — E2 zoom-in: the within-family size ladder
"""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 2960, 1500
BG = (255, 255, 255)
INK = (30, 33, 37)
MUTED = (122, 128, 135)
GRID = (230, 233, 237)
BAND = (250, 245, 232)
HUMANC = (15, 15, 15)

CAND = ["/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc"]


def font(size, bold=False):
    for p in (["/System/Library/Fonts/Supplemental/Arial Bold.ttf"] if bold else []) + CAND:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


F_TITLE, F_SUB = font(46, True), font(27)
F_TICK, F_SM = font(35, True), font(24)
F_AXIS, F_LEG = font(27), font(24)
F_ANNO = font(26, True)
F_PANEL = font(30, True)

SERIES = [
    ("Qwen3.8-27b",       [78.1, 86.5, 0.0, 1.0],   (168, 176, 184), 2.0, False),
    ("Claude Haiku 5.5",  [94.8, 88.5, 0.0, 0.0],   (200, 204, 208), 2.2, False),
    ("Qwen3.8-flash",     [97.9, 90.6, 8.3, 0.0],   (238, 186, 124), 2.0, False),
    ("Qwen3.8-max",       [96.9, 95.8, 10.4, 10.4], (226, 150, 44),  2.2, False),
    ("Claude Sonnet 5.5", [100.0, 97.9, 16.7, 2.1], (140, 182, 200), 2.2, False),
    ("Claude Opus 5.5",   [100.0, 100.0, 21.9, 14.6], (62, 126, 162), 2.4, False),
    ("Qwen4-max",         [100.0, 100.0, 53.1, 6.3], (34, 136, 118),  2.4, False),
    ("GPT-6.2-sol",       [96.9, 100.0, 56.3, 13.5], (200, 100, 84),  2.4, False),
    ("GPT-6.2-astra",     [96.9, 97.9, 67.7, 14.6], (166, 56, 86),    2.7, False),
    ("Gemini-4-neon",     [100.0, 100.0, 83.3, 22.9], (24, 60, 108),  3.6, True),
]
HUMAN = [92.0, 92.0, 0.0, 0.0]
MEAN = [96.5, 98.1, 41.1, 11.9]
LABELS = ["E0", "E1", "E2", "E3"]
DESC = ["tone-marked\npinyin", "pinyin +\ntone digits", "rime + tone\n(onset deleted)", "onset only"]

L, R, T, B = 200, 1500, 250, 1250
XS = [L + i * (R - L) / 3 for i in range(4)]
YMIN = -3.5


def ypos(v):
    return B - (v - YMIN) / (100.0 - YMIN) * (B - T)


def vtext(img, pos, s, f, fill):
    tmp = Image.new("RGBA", (760, 46), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((0, 0), s, font=f, fill=fill)
    rot = tmp.rotate(90, expand=True)
    img.paste(rot, pos, rot)


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

d.text((L, 56), "Legibility collapses at E2 — and how far it collapses depends on the reader",
       font=F_TITLE, fill=INK)
d.text((L, 118), "9 frontier models  ·  6 within-family sizes  ·  12 human subjects  ·  96 stimuli  ·  identical carrier",
       font=F_SUB, fill=MUTED)

# ===== Panel A =====
d.text((L - 4, 190), "A", font=F_PANEL, fill=MUTED)
d.rectangle([XS[1], T, XS[2], B], fill=BAND)
for x in (XS[1], XS[2]):
    d.line([x, T, x, B], fill=(214, 200, 174), width=2)
d.text(((XS[1] + XS[2]) / 2 - 88, T + 12), "THE GATE", font=F_ANNO, fill=(178, 120, 30))

for v in range(0, 101, 20):
    y = ypos(v)
    d.line([L, y, R, y], fill=GRID, width=2)
    d.text((L - 18, y), f"{v}", font=F_SM, fill=MUTED, anchor="rm")
vtext(img, (70, 450), "Exact-match accuracy (%)", F_AXIS, INK)

d.line([L, B, R, B], fill=INK, width=3)
d.line([L, T - 8, L, B], fill=INK, width=3)

for name, ys, color, lw, cens in SERIES:
    pts = [(XS[i], ypos(ys[i])) for i in range(4)]
    wd = int(round(lw))
    if cens:
        d.line(pts[:3], fill=color, width=wd, joint="curve")
        x0, y0 = pts[2]; x1, y1 = pts[3]
        for k in range(0, 24, 2):
            a0, a1 = k / 24, (k + 1) / 24
            d.line([x0 + (x1 - x0) * a0, y0 + (y1 - y0) * a0,
                    x0 + (x1 - x0) * a1, y0 + (y1 - y0) * a1], fill=color, width=wd)
    else:
        d.line(pts, fill=color, width=wd, joint="curve")
    for i, (x, y) in enumerate(pts):
        r = 8 if lw < 2.5 else 10
        if i == 3 and cens:
            d.ellipse([x - r, y - r, x + r, y + r], fill=BG, outline=color, width=4)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=color, outline=BG, width=2)

mp = [(XS[i], ypos(MEAN[i])) for i in range(4)]
for i in range(3):
    x0, y0 = mp[i]; x1, y1 = mp[i + 1]
    for k in range(0, 22, 2):
        a0, a1 = k / 22, (k + 1) / 22
        d.line([x0 + (x1 - x0) * a0, y0 + (y1 - y0) * a0,
                x0 + (x1 - x0) * a1, y0 + (y1 - y0) * a1], fill=(112, 112, 112), width=3)

hp = [(XS[i], ypos(HUMAN[i])) for i in range(4)]
for i in range(3):
    x0, y0 = hp[i]; x1, y1 = hp[i + 1]
    for k in range(0, 18, 2):
        a0, a1 = k / 18, (k + 1) / 18
        d.line([x0 + (x1 - x0) * a0, y0 + (y1 - y0) * a0,
                x0 + (x1 - x0) * a1, y0 + (y1 - y0) * a1], fill=HUMANC, width=6)
for x, y in hp:
    q = 11
    d.rectangle([x - q, y - q, x + q, y + q], fill=HUMANC, outline=BG, width=3)

for i, x in enumerate(XS):
    d.text((x, B + 22), LABELS[i], font=F_TICK, fill=INK, anchor="mt")
    d.multiline_text((x, B + 66), DESC[i], font=F_SM, fill=MUTED, anchor="ma", align="center", spacing=5)

d.text((XS[2] + 18, ypos(83.3) - 40), "83%", font=font(28, True), fill=(24, 60, 108))

byname = {n: (n, y, c, w, cen) for n, y, c, w, cen in SERIES}
order = ["Gemini-4-neon", "GPT-6.2-astra", "GPT-6.2-sol", "Qwen4-max",
         "Claude Opus 5.5", "Claude Sonnet 5.5", "Qwen3.8-max", "Qwen3.8-flash",
         "Claude Haiku 5.5", "Qwen3.8-27b"]

lx, ly = 1560, 300
d.text((lx, ly - 40), "capability  ↓", font=font(22, True), fill=MUTED)
d.text((lx + 320, ly - 40), "E2", font=font(22, True), fill=MUTED, anchor="rm")
for n in order:
    nm, ys, color, lw, cens = byname[n]
    d.line([lx, ly, lx + 42, ly], fill=color, width=int(max(lw, 3)))
    r = 7
    if cens:
        d.ellipse([lx + 42 - r, ly - r, lx + 42 + r, ly + r], fill=BG, outline=color, width=3)
    else:
        d.ellipse([lx + 42 - r, ly - r, lx + 42 + r, ly + r], fill=color)
    d.text((lx + 60, ly), nm, font=F_LEG, fill=INK, anchor="lm")
    d.text((lx + 320, ly), f"{ys[2]:.0f}%", font=font(23, True), fill=color, anchor="rm")
    ly += 50

d.line([lx, ly - 6, lx + 42, ly - 6], fill=(112, 112, 112), width=3)
d.text((lx + 60, ly - 6), "9-model mean", font=font(24, True), fill=INK, anchor="lm")
d.text((lx + 320, ly - 6), f"{MEAN[2]:.0f}%", font=font(23, True), fill=MUTED, anchor="rm")
ly += 50

for k in range(0, 8, 2):
    d.line([lx + k * 6, ly - 6, lx + (k + 1) * 6, ly - 6], fill=HUMANC, width=6)
q = 9
d.rectangle([lx + 42 - q, ly - 6 - q, lx + 42 + q, ly - 6 + q], fill=HUMANC)
d.text((lx + 60, ly - 6), "Humans (n = 12)", font=font(25, True), fill=INK, anchor="lm")
d.text((lx + 320, ly - 6), "0%", font=font(23, True), fill=HUMANC, anchor="rm")
ly += 48

d.text((lx, ly), "same E2 carrier:", font=font(21), fill=MUTED)
d.text((lx, ly + 28), "0% — 83%", font=font(34, True), fill=(24, 60, 108))
ly += 72
for i, s in enumerate(["Humans tie with the two small-",
                       "est models at E2 (0%); only the",
                       "largest reach 83%.",
                       "",
                       "* Gemini E3 censored: 73/96",
                       "  calls lost to upstream 524",
                       "  timeouts; plotted on n=23."]):
    d.text((lx, ly + i * 24), s, font=font(18), fill=MUTED)

# ===== Panel B =====
PBNAME, PBX0, PBX1 = 2350, 2380, 2900
PBHDR, BT, BB = 2140, 330, 992

d.text((PBHDR, 190), "B", font=F_PANEL, fill=MUTED)
d.text((PBHDR, 226), "Zoom on E2: within-family scaling", font=font(27, True), fill=INK)
d.text((PBHDR, 262), "same carrier, same 96 stimuli, only reader size varies", font=font(19), fill=MUTED)


def bx(v):
    return PBX0 + v / 90.0 * (PBX1 - PBX0)


for v in range(0, 91, 30):
    d.line([bx(v), BT, bx(v), BB], fill=GRID, width=2)
    d.text((bx(v), BB + 14), f"{v}%", font=font(19), fill=MUTED, anchor="mt")
d.line([bx(0), BT, bx(0), BB], fill=(188, 192, 197), width=2)
d.line([bx(0), BB, PBX1, BB], fill=INK, width=3)

rows = [
    ("hdr", "Claude 5.5", None, None),
    ("bar", "Haiku", 0.0, (200, 204, 208)),
    ("bar", "Sonnet", 16.7, (140, 182, 200)),
    ("bar", "Opus", 21.9, (62, 126, 162)),
    ("hdr", "Qwen 3.8", None, None),
    ("bar", "27b", 0.0, (168, 176, 184)),
    ("bar", "flash", 8.3, (238, 186, 124)),
    ("bar", "max", 10.4, (226, 150, 44)),
    ("hdr", "Qwen 4", None, None),
    ("bar", "max", 53.1, (34, 136, 118)),
]
y = BT + 16
for kind, name, val, color in rows:
    if kind == "hdr":
        d.text((PBHDR, y + 8), name, font=font(21, True), fill=MUTED)
        y += 42
        continue
    h = 24
    d.text((PBNAME, y + h / 2), name, font=font(21), fill=INK, anchor="rm")
    if val > 0:
        d.rectangle([bx(0), y, bx(val), y + h], fill=color)
    d.rectangle([bx(0), y, bx(0) + 5, y + h], fill=color)
    d.text((bx(val) + 12, y + h / 2), f"{val:.0f}%", font=font(22, True), fill=color, anchor="lm")
    y += h + 24

y += 10
d.line([PBHDR, y, PBX1, y], fill=(206, 210, 215), width=2)
y += 16
d.text((PBNAME, y + 12), "Humans", font=font(22, True), fill=INK, anchor="rm")
d.rectangle([bx(0), y, bx(0) + 5, y + 24], fill=HUMANC)
d.text((bx(0) + 12, y + 12), "0%", font=font(22, True), fill=HUMANC, anchor="lm")

ny = BB + 62
d.text((PBHDR, ny), "Size buys a little (0 → 22%).", font=font(20), fill=MUTED)
d.text((PBHDR, ny + 30), "Generation buys more (10 → 53%).", font=font(20), fill=MUTED)
d.text((PBHDR, ny + 60), "Humans: 0%.", font=font(20, True), fill=HUMANC)

img.save("fig_ladder.png")
print("saved", img.size)
