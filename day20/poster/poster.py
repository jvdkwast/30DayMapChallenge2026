import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 2400
PAPER = (245, 236, 214); INK = (59, 42, 26); MUTED = (122, 98, 72)
WOOD = (122, 74, 34); WOOD_D = (78, 45, 18); SEA = (31, 95, 139)

# ---------------------------------------------------------------- board cut-out
src = Image.open("/mnt/user-data/uploads/2d8eb73e-image.jpg").convert("RGB")
a = np.asarray(src).astype(np.int16)
sat = a.max(-1) - a.min(-1)
lum = a.mean(-1)
solid = (sat > 30) | (lum < 110)
solid = ndimage.binary_closing(solid, iterations=3)
solid = ndimage.binary_fill_holes(solid)
L, n = ndimage.label(solid)
sizes = ndimage.sum(solid, L, range(1, n + 1))
board = L == (np.argmax(sizes) + 1)
board = ndimage.binary_fill_holes(board)
shadow_a = np.clip(1 - lum / 252.0, 0, 1) * 255
shadow_a[board] = 0
rgba = np.dstack([a.astype(np.uint8), np.where(board, 255, 0).astype(np.uint8)])
rgba[~board, :3] = (40, 25, 10)
rgba[~board, 3] = (shadow_a[~board] * 0.9).astype(np.uint8)
ys, xs = np.where(board | (shadow_a > 6))
x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
cut = Image.fromarray(rgba, "RGBA").crop((x0, y0, x1 + 1, y1 + 1))

BH = 2090
BW = round(cut.width * BH / cut.height)
cut = cut.resize((BW, BH), Image.LANCZOS)
BX, BY = S - 40 - BW, 120

# ---------------------------------------------------------------- paper + hex lattice
poster = Image.new("RGB", (S, S), PAPER)
lat = Image.new("L", (S, S), 0); dl = ImageDraw.Draw(lat)
R = 46
for j in range(-1, int(S / (R * 1.5)) + 2):
    for i in range(-1, int(S / (R * math.sqrt(3))) + 2):
        cx = i * R * math.sqrt(3) + (j % 2) * R * math.sqrt(3) / 2
        cy = j * R * 1.5
        pts = [(cx + R * math.cos(math.radians(60 * k + 30)), cy + R * math.sin(math.radians(60 * k + 30))) for k in range(7)]
        dl.line(pts, fill=255, width=2)
poster.paste(Image.new("RGB", (S, S), (232, 219, 190)), (0, 0), lat.point(lambda v: v * 0.55))
# soft vignette
vig = Image.new("L", (S, S), 0); dv = ImageDraw.Draw(vig)
dv.rectangle((0, 0, S, S), outline=255, width=140)
vig = vig.filter(ImageFilter.GaussianBlur(120))
poster.paste(Image.new("RGB", (S, S), (214, 194, 156)), (0, 0), vig.point(lambda v: v * 0.6))

poster.paste(cut, (BX, BY), cut)
d = ImageDraw.Draw(poster)

def B(fx, fy):  # fraction of board cut-out -> poster px
    return BX + fx * BW, BY + fy * BH

# ---------------------------------------------------------------- title block (box-lid style)
d.text((92, 92), "A  B O A R D   G A M E   O F   T H E   N E T H E R L A N D S", font=pop(26, "Medium"), fill=WOOD)
title = "Polder Pioneers"
ft = lora(150, 700)
tl = Image.new("RGBA", (S, 300), (0, 0, 0, 0)); dt = ImageDraw.Draw(tl)
dt.text((92, 30), title, font=ft, fill=(0, 0, 0, 120))
tl = tl.filter(ImageFilter.GaussianBlur(7))
poster.paste(tl, (6, 120), tl)
d.text((92, 140), title, font=ft, fill=(236, 178, 40), stroke_width=7, stroke_fill=WOOD_D)
# hex-pip underline
tw = d.textlength(title, font=ft)
cols = [(232, 185, 35), (124, 194, 66), (232, 93, 138), (46, 107, 52), (181, 83, 47), (217, 178, 106), (79, 163, 199)]
for k, c in enumerate(cols):
    cx, cy, r = 112 + k * 52, 352, 21
    d.polygon([(cx + r * math.cos(math.radians(60 * q + 30)), cy + r * math.sin(math.radians(60 * q + 30))) for q in range(6)],
              fill=c, outline=PAPER, width=3)
sub = ["Every 10 km hexagon is dealt the resource that",
       "dominates its land in the LGN2025 land-use map."]
for i, l in enumerate(sub):
    d.text((92, 398 + i * 40), l, font=pop(29, "Light"), fill=INK)

# ---------------------------------------------------------------- resource cards
RES = [  # key, name, what, colour, tiles
    ("dairy",   "Dairy",   "grassland",                 (124, 194, 66), 216),
    ("grain",   "Grain",   "arable fields",             (232, 185, 35), 126),
    ("brick",   "Brick",   "cities & villages",         (181, 83, 47), 43),
    ("water",   "Water",   "lakes & marshes",           (79, 163, 199), 35),
    ("wood",    "Wood",    "forest & tall shrubs",      (46, 107, 52), 33),
    ("sand",    "Sand",    "dunes, beaches & heath",    (217, 178, 106), 16),
    ("flowers", "Flowers", "bulbs, glasshouses, orchards", (232, 93, 138), 2),
]
LAND = sum(r[4] for r in RES)
CY0, CH = 500, 96
d.text((92, CY0), "RESOURCE CARDS", font=pop(24, "Medium"), fill=MUTED)
d.text((470, CY0), "TILES", font=pop(24, "Medium"), fill=MUTED)

def hexagon(cx, cy, r, fill, outline=None, w=0):
    pts = [(cx + r * math.cos(math.radians(60 * q + 30)), cy + r * math.sin(math.radians(60 * q + 30))) for q in range(6)]
    d.polygon(pts, fill=fill, outline=outline, width=w)

def paste_icon(name, cx, cy, size):
    ic = Image.open(f"icon_{name}.png").resize((size, size), Image.LANCZOS)
    poster.paste(ic, (int(cx - size / 2), int(cy - size / 2)), ic)

for k, (key, nm, what, col, n) in enumerate(RES):
    y = CY0 + 50 + k * CH
    # card
    d.rounded_rectangle((86, y, 640, y + CH - 14), radius=16, fill=(251, 245, 230), outline=(214, 196, 160), width=2)
    hexagon(138, y + (CH - 14) / 2, 36, col, outline=(243, 230, 196), w=4)
    paste_icon(key, 138, y + (CH - 14) / 2, 44)
    d.text((190, y + 8), nm, font=pop(30, "Medium"), fill=INK)
    d.text((190, y + 46), what, font=pop(21, "Light"), fill=MUTED)
    ns = str(n)
    d.text((530 - d.textlength(ns, font=pop(34, "Medium")), y + 14), ns, font=pop(34, "Medium"), fill=INK)
    pct = f"{100 * n / LAND:.0f}%" if n / LAND >= 0.01 else "<1%"
    d.text((546, y + 26), pct, font=pop(21), fill=MUTED)
# sea + ports row
y = CY0 + 50 + len(RES) * CH + 6
hexagon(118, y + 26, 24, (42, 115, 168), outline=(243, 230, 196), w=3)
paste_icon("sea", 118, y + 26, 30)
d.text((154, y + 8), "Sea  ·  50 tiles of salt water", font=pop(23), fill=INK)
d.ellipse((96, y + 66, 140, y + 110), fill=(255, 246, 220), outline=WOOD, width=3)
paste_icon("anchor", 118, y + 88, 30)
d.text((154, y + 70), "Ferry ports on the sea edge", font=pop(23), fill=INK)

# ---------------------------------------------------------------- how-to-read (lower left)
HX, HY = 92, 1965
d.text((HX, HY), "HOW TO READ THE BOARD", font=pop(24, "Medium"), fill=MUTED)
# mini badge illustration
hexagon(HX + 56, HY + 120, 56, (124, 194, 66), outline=(243, 230, 196), w=5)
paste_icon("dairy", HX + 56, HY + 100, 40)
d.ellipse((HX + 38, HY + 128, HX + 74, HY + 164), fill=(255, 246, 220), outline=WOOD, width=2)
d.text((HX + 56, HY + 146), "72", font=pop(19, "Medium"), fill=INK, anchor="mm")
rules = ["The colour and icon show the land use that covers most of the tile.",
         "The number is that resource's share of the tile's land, in %:",
         "a 100 is a pure tile, a 25 is a close contest.",
         "Island rule: sea tiles with ≥ 15% dry land count as land,",
         "so the Wadden Islands stay on the board."]
for i, l in enumerate(rules):
    d.text((HX + 140, HY + 46 + i * 36), l, font=pop(23, "Light"), fill=INK)

# ---------------------------------------------------------------- rarest card (lower right)
RX, RY = 1950, 1790
d.text((RX, RY), "RAREST CARD", font=pop(24, "Medium"), fill=MUTED)
hexagon(RX + 46, RY + 96, 44, (232, 93, 138), outline=(243, 230, 196), w=4)
paste_icon("flowers", RX + 46, RY + 96, 52)
d.text((RX + 108, RY + 50), "Flowers", font=lora(46, 700), fill=(196, 58, 106))
d.text((RX + 108, RY + 104), "only 2 of 471 tiles", font=pop(22, "Medium"), fill=INK)
fl = ["The bulb fields of the Kop van",
      "Noord-Holland. The famous",
      "Bollenstreek and Westland are",
      "out-voted by their neighbours."]
for i, l in enumerate(fl):
    d.text((RX, RY + 160 + i * 33), l, font=pop(21, "Light"), fill=INK)

# ---------------------------------------------------------------- footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(205, 186, 150), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 20: Hexagons  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: LGN2025 land use © Wageningen Environmental Research  ·  Country boundary © CBS via PDOK  ·  "
       "10 km hexagons, RD New  ·  Original game design, icons drawn for this map", font=pop(21, "Light"), fill=MUTED)

poster.save("polder_pioneers.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
print("board", BX, BY, BW, BH)
