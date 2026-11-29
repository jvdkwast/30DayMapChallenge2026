from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

SRC = "/home/claude/day13/export_merged.png"
OUT = "/home/claude/day13/everybodys_downstream_square.png"
GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (241, 239, 234)
INK = (34, 40, 52)
NAVY = (8, 48, 107)
MUTED = (96, 104, 116)
ORANGE = (232, 120, 30)

def lora(size, weight=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), size)
    f.set_variation_by_axes([weight])
    return f
def pop(size, w="Regular"):
    return ImageFont.truetype(GF + f"Poppins-{w}.ttf", size)

def spaced(d, xy, text, font, fill, track):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + track
    return x
def spaced_len(d, text, font, track):
    return sum(d.textlength(c, font=font) + track for c in text) - track

# ---------------- square layout ----------------
src = Image.open(SRC).convert("RGB")
CX0, CY0, CX1, CY1 = 380, 140, 2560, 2410
W = H = 2400
MAPH = 1775
s = MAPH / (CY1 - CY0)
mp = src.crop((CX0, CY0, CX1, CY1)).resize((round((CX1 - CX0) * s), MAPH), Image.LANCZOS)
MX, MY = W - mp.width + 40, 425
def P(ox, oy): return (MX + (ox - CX0) * s, MY + (oy - CY0) * s)

poster = Image.new("RGB", (W, H), PAPER)
fe = 140
def ramp(n): return np.clip(np.arange(n) / fe, 0, 1)
ax = np.minimum(ramp(mp.width), ramp(mp.width)[::-1]); ay = np.minimum(ramp(mp.height), ramp(mp.height)[::-1])
poster.paste(mp, (MX, MY), Image.fromarray((np.minimum.outer(ay, ax) ** 0.8 * 255).astype("uint8")))
d = ImageDraw.Draw(poster)
spaced(d, P(700, 360), "North Sea", lora(38, 500), (120, 150, 175), 8)

# title
spaced(d, (90, 100), "EVERYBODY'S", pop(56, "Medium"), INK, 20)
f_t = lora(215, 700)
light, dark = np.array((120, 180, 222)), np.array(NAVY)
layer = Image.new("RGBA", (W, 520), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
x, y0 = 82, 160
for i, ch in enumerate("Downstream"):
    t = i / 9
    ld.text((x, y0 + i * 6), ch, font=f_t, fill=tuple(int(v) for v in light * (1 - t) + dark * t) + (255,))
    x += d.textlength(ch, font=f_t) - 3
x_end = x
sh = Image.new("RGBA", layer.size, (8, 48, 107, 0)); sh.putalpha(layer.split()[3].filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * 0.18))
poster.paste(sh, (5, 9), sh); poster.paste(layer, (0, 0), layer)
xs = np.linspace(92, x_end + 30, 400)
for j in range(399):
    t, t2 = j / 399, (j + 1) / 399
    yy = lambda t: 470 + 9 * np.sin(t * 7.5) + t * 30
    d.line([(xs[j], yy(t)), (xs[j + 1], yy(t2))], fill=tuple(int(v) for v in light * (1 - t) + dark * t), width=int(2 + 14 * t ** 1.3))
d.ellipse([x_end + 22, 490, x_end + 50, 518], fill=ORANGE)

sx, sy = 1560, 95
for i, l in enumerate(["Every drop the Rhine and Meuse", "carry into the Netherlands fell", "on someone else's land first."]):
    d.text((sx, sy + i * 50), l, font=pop(33, "Light"), fill=INK)
d.text((sx, sy + 175), "Share of the upstream catchment area, by country", font=pop(25), fill=MUTED)

# cards
COL = {"Germany": (227, 207, 168), "Switzerland": (242, 201, 196), "France": (215, 199, 213),
       "Luxembourg": (214, 231, 206), "Austria": (191, 227, 224), "Belgium": (243, 227, 168)}
def darker(c, k=0.72): return tuple(int(v * k) for v in c)
def card(x0, y0, x1, y1):
    shl = Image.new("RGBA", poster.size, (0, 0, 0, 0))
    ImageDraw.Draw(shl).rounded_rectangle([x0 + 6, y0 + 10, x1 + 6, y1 + 10], 26, fill=(40, 40, 60, 55))
    shl = shl.filter(ImageFilter.GaussianBlur(14)); poster.paste(shl, (0, 0), shl)
    d.rounded_rectangle([x0, y0, x1, y1], 26, fill=(251, 250, 247), outline=(222, 218, 210), width=2)
PPP = 5.7
def bars(x0, y0, title, where, rows, facts, lab_w=200):
    d.text((x0, y0), title, font=lora(64, 700), fill=NAVY)
    d.text((x0 + d.textlength(title, font=lora(64, 700)) + 16, y0 + 25), where, font=pop(28, "Medium"), fill=MUTED)
    y = y0 + 102
    for name, pct in rows:
        d.text((x0, y + 2), name, font=pop(28), fill=INK)
        L = max(6, PPP * pct)
        d.rounded_rectangle([x0 + lab_w, y + 4, x0 + lab_w + L, y + 38], 8, fill=darker(COL[name], 0.93), outline=darker(COL[name]), width=2)
        d.text((x0 + lab_w + L + 12, y + 1), f"{pct}%", font=pop(28, "Medium"), fill=INK)
        y += 54
    d.text((x0, y + 10), facts, font=pop(24), fill=MUTED)

LX0, LX1 = 50, 770
card(LX0, 590, LX1, 1065)
bars(LX0 + 38, 614, "Rhine", "at Lobith",
     [("Germany", 64), ("Switzerland", 18), ("France", 15), ("Luxembourg", 2), ("Austria", 2)],
     "159,450 km² upstream  ·  ≈ 2,200 m³/s")
card(LX0, 1110, LX1, 1420)
bars(LX0 + 38, 1134, "Meuse", "at Eijsden", [("Belgium", 56), ("France", 43)],
     "20,844 km² upstream  ·  ≈ 230 m³/s", lab_w=170)

# big number
by = 1500
d.text((LX0 + 4, by), "180,294 km²", font=lora(104, 700), fill=NAVY)
for i, l in enumerate(["of upstream catchment drains into", "the Netherlands at Lobith and Eijsden:",
                       "over four times the country's own size."]):
    d.text((LX0 + 8, by + 138 + i * 46), l, font=pop(31, "Light"), fill=INK)
for i, l in enumerate(["Rivers drawn by mean discharge (HydroRIVERS). Downstream of",
                       "the border only the main channel is shown: the Rhine to the",
                       "Nieuwe Waterweg, the Meuse towards the Haringvliet."]):
    d.text((LX0 + 8, by + 330 + i * 36), l, font=pop(23, "Light"), fill=MUTED)

# scale bar (EPSG:3035)
km100 = 100000 / (387.8096747413486 / s)
bx, byy = W - 150 - km100, P(0, 2330)[1]
for k in range(4):
    seg = km100 / 4
    d.rectangle([bx + k * seg, byy, bx + (k + 1) * seg, byy + 12], fill=INK if k % 2 == 0 else (251, 250, 247), outline=INK, width=2)
for k, lab in [(0, "0"), (2, "50"), (4, "100 km")]:
    tw = d.textlength(lab.split()[0], font=pop(24))
    d.text((bx + k * km100 / 4 - tw / 2, byy + 20), lab, font=pop(24), fill=INK)

# footer
fy = 2232
d.line([(90, fy), (W - 90, fy)], fill=(200, 196, 188), width=2)
d.text((90, fy + 26), "#30DayMapChallenge 2026  ·  Day 13: Interactions  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((W - 90 - d.textlength(mt, font=pop(26)), fy + 30), mt, font=pop(26), fill=MUTED)
d.text((90, fy + 82), "Data: HydroSHEDS – HydroBASINS level 12 & HydroRIVERS v1.0 (Lehner & Grill 2013)  ·  Boundaries: UN Geospatial; Netherlands: CBS via PDOK  ·  ETRS89-LAEA (EPSG:3035)",
       font=pop(23, "Light"), fill=MUTED)
poster.save(OUT, optimize=True); print(poster.size, MX, MY, mp.size)
