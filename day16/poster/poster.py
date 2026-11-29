import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (241, 239, 234); INK = (34, 40, 52); MUTED = (96, 104, 116); VIOLET = (59, 31, 92)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

SRC = "/mnt/user-data/uploads/8f14ef28-image.png"
src = Image.open(SRC).convert("RGB"); A = np.array(src).astype(float)
K = src.width / 1876                       # displayed-preview -> actual pixel factor
# hexagon centres (from the labels) and their n_users
HEX = [(89, 233, 437), (156, 514, 595), (123, 790, 430), (105, 1072, 587), (118, 1348, 422), (124, 1630, 579),
       (90, 237, 760), (129, 795, 752), (115, 1353, 744), (106, 519, 918), (124, 1077, 909), (111, 1633, 902),
       (61, 241, 1083), (161, 800, 1075), (107, 1357, 1067), (125, 523, 1240), (111, 1081, 1232), (131, 1638, 1224),
       (76, 246, 1406), (97, 804, 1397), (138, 1361, 1390), (86, 528, 1563), (132, 1085, 1555), (72, 1643, 1547)]
def sample(x, y):
    cx, cy = int(x * K), int((y - 85) * K)
    return tuple(int(v) for v in np.median(A[cy - 30:cy + 30, cx - 30:cx + 30].reshape(-1, 3), 0))
cols = sorted([(v, sample(x, y)) for v, x, y in HEX])

S = 2400
CY0, CY1 = 200, 2330
MH = 1895
s = MH / (CY1 - CY0)
mp = src.crop((0, CY0, src.width, CY1)).resize((round(src.width * s), MH), Image.LANCZOS)
TOP = 345
MX = (S - mp.width) // 2 + 40
def P(x, y): return (MX + x * K * s, TOP + (y * K - CY0) * s)   # preview coords -> poster

poster = Image.new("RGB", (S, S), PAPER)
fe = 110
ramp = lambda n: np.clip(np.arange(n) / fe, 0, 1)
alpha = np.minimum.outer(np.minimum(ramp(mp.height), ramp(mp.height)[::-1]),
                         np.minimum(ramp(mp.width), ramp(mp.width)[::-1])) ** 0.8
poster.paste(mp, (MX, TOP), Image.fromarray((alpha * 255).astype(np.uint8)))
d = ImageDraw.Draw(poster)

# ---- title -------------------------------------------------------------------------------
d.text((90, 52), "Drawn by Many Hands", font=lora(112), fill=VIOLET)
d.text((96, 205), "How many different people have edited OpenStreetMap in each 150 m hexagon",
       font=pop(32, "Light"), fill=INK)
d.text((96, 250), "around Delft station, 2008–2026", font=pop(32, "Light"), fill=INK)

# ---- legend: the hexagons themselves, sorted ---------------------------------------------
def hexagon(cx, cy, r):
    return [(cx + r * math.cos(math.radians(60 * i)), cy + r * math.sin(math.radians(60 * i))) for i in range(6)]
lx0, ly = 1500, 150
r = 17; step = 2 * r * 0.92
d.text((lx0, 72), "OSM CONTRIBUTORS PER HEXAGON", font=pop(24, "Medium"), fill=MUTED)
for i, (v, c) in enumerate(cols):
    d.polygon(hexagon(lx0 + r + i * step, ly + r, r), fill=c, outline=(255, 255, 255))
lend = lx0 + r + (len(cols) - 1) * step
d.text((lx0, ly + 2 * r + 12), f"{cols[0][0]}", font=pop(28, "Medium"), fill=INK)
t = f"{cols[-1][0]}"; d.text((lend + r - d.textlength(t, font=pop(28, 'Medium')), ly + 2 * r + 12), t, font=pop(28, "Medium"), fill=INK)
mid = "each hexagon of this map, sorted"
d.text(((lx0 + lend + r) / 2 - d.textlength(mid, font=pop(22, "Light")) / 2, ly + 2 * r + 16), mid, font=pop(22, "Light"), fill=MUTED)

# ---- highlight + callout for the busiest hexagon ------------------------------------------
AMBER = (242, 160, 30)
hx, hy = P(800, 1075)
rr = (323 / math.sqrt(3)) * K * s                    # hexagon circumradius in poster px (flat-top grid)
hexpts = [(hx + rr * math.cos(math.radians(60 * i)), hy + rr * math.sin(math.radians(60 * i))) for i in range(6)]
# soft glow + white casing + amber outline
glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(glow).line(hexpts + [hexpts[0]], fill=AMBER + (200,), width=34, joint="curve")
glow = glow.filter(ImageFilter.GaussianBlur(14)); poster.paste(glow, (0, 0), glow)
d.line(hexpts + [hexpts[0]], fill=(255, 255, 255), width=16, joint="curve")
d.line(hexpts + [hexpts[0]], fill=AMBER, width=9, joint="curve")

bx0, by0, bx1, by1 = 50, 1880, 640, 2175
vx, vy = hexpts[2]                                   # lower-left vertex of the hexagon
d.line([(bx1 - 150, by0), (vx, vy)], fill=(255, 255, 255), width=11)
d.line([(bx1 - 150, by0), (vx, vy)], fill=AMBER, width=5)
d.ellipse([bx1 - 150 - 10, by0 - 10, bx1 - 150 + 10, by0 + 10], fill=AMBER, outline=(255, 255, 255), width=3)
sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(sh).rounded_rectangle([bx0 + 6, by0 + 10, bx1 + 6, by1 + 10], 24, fill=(40, 30, 60, 80))
sh = sh.filter(ImageFilter.GaussianBlur(14)); poster.paste(sh, (0, 0), sh)
d.rounded_rectangle([bx0, by0, bx1, by1], 24, fill=(251, 250, 247), outline=AMBER, width=5)
d.text((bx0 + 36, by0 + 14), "161 people", font=lora(92), fill=VIOLET)
for i, l in enumerate(["have edited the map in this single", "hexagon: the most of any cell here.",
                       "Every street, building and canal", "is a group effort."]):
    d.text((bx0 + 38, by0 + 140 + i * 36), l, font=pop(26, "Light"), fill=INK)

# ---- scale bar (Web Mercator: true scale at 52.0°N) ----------------------------------------
m_per_px = 0.59101468502295396 * math.cos(math.radians(52.0073)) / s
L = 100 / m_per_px
sx1 = S - 150; sx0 = sx1 - L; sy = TOP + mp.height - 80
lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(lay).rounded_rectangle([sx0 - 26, sy - 26, sx1 + 70, sy + 48], 14, fill=PAPER + (230,))
poster.paste(lay, (0, 0), lay)
for k in range(2):
    a = sx0 + k * L / 2
    d.rectangle([a, sy, a + L / 2, sy + 12], fill=INK if k == 0 else (251, 250, 247), outline=INK, width=2)
for k, t in [(0, "0"), (1, "50"), (2, "100 m")]:
    tw = d.textlength(t.split()[0], font=pop(22))
    d.text((sx0 + k * L / 2 - tw / 2, sy + 16), t, font=pop(22), fill=INK)

# ---- footer ---------------------------------------------------------------------------------
fy = TOP + mp.height + 8
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 16: Collaborative map  ·  Map: Hans van der Kwast",
       font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 48), "Data: OpenStreetMap full history via the ohsome API (HeiGIT)  ·  © OpenStreetMap contributors (ODbL)  ·  "
       "Basemap © MapTiler © OpenStreetMap contributors", font=pop(22, "Light"), fill=MUTED)
poster.save("drawn_by_many_hands.png", optimize=True)
print(fy + 90, cols[:3], cols[-3:])
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
