import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 2400
PAPER = (244, 239, 226); INK = (40, 36, 30); MUTED = (115, 105, 90)
G = (1.29648773841961695, 230183.10134386923164129, 585818.20150613074656576)
PX0, PY0, PX1, PY1 = 232000, 584000, 235024, 580976      # photo extent (RD)

src = Image.open("/mnt/user-data/uploads/46f1bcc1-image.png").convert("RGB")
a = np.asarray(src).astype(np.int16)
def e2px(x, y): return (x - G[1]) / G[0], (G[2] - y) / G[0]
sx0, sy0 = e2px(PX0, PY0); sx1, sy1 = e2px(PX1, PY1)
pad = 90
cx0, cy0, cx1, cy1 = int(sx0 - pad), int(sy0 - pad), int(sx1 + pad), int(sy1 + pad)
crop = a[cy0:cy1, cx0:cx1]
h, w = crop.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
inside = (xx >= sx0 - cx0) & (xx < sx1 - cx0) & (yy >= sy0 - cy0) & (yy < sy1 - cy0)
whiteish = (crop > 238).all(-1)
from scipy import ndimage
ink = ndimage.binary_dilation(~whiteish & ~inside, iterations=7)       # labels sticking out + their halo
alpha = np.where(inside | ink, 255, 0).astype(np.uint8)
mapimg = Image.fromarray(np.dstack([crop.astype(np.uint8), alpha]), "RGBA")

M = 1720                                             # size of the map square on the poster
k = M / (sx1 - sx0)
mapimg = mapimg.resize((round(w * k), round(h * k)), Image.LANCZOS)
MX, MY = S - 90 - M, 110                             # top-left of the map square
poster = Image.new("RGB", (S, S), PAPER)
# sheet shadow
shd = Image.new("L", (S, S), 0)
ImageDraw.Draw(shd).rectangle((MX + 8, MY + 12, MX + M + 8, MY + M + 12), fill=255)
shd = shd.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.25))
poster.paste(Image.new("RGB", (S, S), (60, 50, 40)), (0, 0), shd)
d = ImageDraw.Draw(poster)
# neat line + graduated border with RD ticks every 500 m
d.rectangle((MX, MY, MX + M, MY + M), outline=INK, width=3)
d.rectangle((MX - 14, MY - 14, MX + M + 14, MY + M + 14), outline=INK, width=2)
def rdx(x): return MX + (x - PX0) / (PX1 - PX0) * M
def rdy(y): return MY + (PY0 - y) / (PY0 - PY1) * M
for x in range(232500, 235001, 500):
    X = rdx(x)
    d.line([(X, MY - 14), (X, MY)], fill=INK, width=2); d.line([(X, MY + M), (X, MY + M + 14)], fill=INK, width=2)
    d.text((X, MY + M + 20), f"{x // 1000} {x % 1000:03d}", font=pop(17), fill=MUTED, anchor="mt")
for y in range(581000, 584001, 500):
    Y = rdy(y)
    d.line([(MX - 14, Y), (MX, Y)], fill=INK, width=2); d.line([(MX + M, Y), (MX + M + 14, Y)], fill=INK, width=2)
    d.text((MX + M + 24, Y), f"{y // 1000} {y % 1000:03d}", font=pop(17), fill=MUTED, anchor="lm", )

poster.paste(mapimg, (MX - round(pad * k), MY - round(pad * k)), mapimg)
d = ImageDraw.Draw(poster)

d = ImageDraw.Draw(poster)
# river names (italic, blue, along the channel)
def river(x, y, text, ang, size=34):
    f = lora(size, 600)
    tw = int(d.textlength(text, font=f)) + 40
    tile = Image.new("RGBA", (tw, size * 2), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((tw / 2, size), text, font=f, fill=(25, 70, 130), anchor="mm",
                              stroke_width=3, stroke_fill=(150, 190, 230))
    tile = tile.rotate(ang, resample=Image.BICUBIC, expand=True)
    poster.paste(tile, (int(x - tile.width / 2), int(y - tile.height / 2)), tile)
def P(x, y): return rdx(x), rdy(y)
river(*P(233590, 582520), "Stamrivier", -38, 40)
river(*P(232930, 583290), "Takker Aa", -62, 28)
river(*P(232250, 582020), "Twijgdiep", 8, 26)
river(*P(234200, 581250), "Schorsmond", -50, 30)

# ------------------------------------------------------------------ left column: title
d.text((92, 92), "DAY 25", font=pop(24, "Medium"), fill=(176, 58, 46))
tf = lora(104, 700)
d.text((88, 124), "Is this", font=tf, fill=INK)
d.text((88, 236), "a map?", font=tf, fill=(45, 100, 160))
for i, l in enumerate(["Sheet 1 of 1 · Takkum and", "the Stamrivier estuary"]):
    d.text((94, 380 + i * 36), l, font=lora(28, 500), fill=MUTED)

# legend
LX, LY = 94, 500
d.text((LX, LY), "LEGEND", font=pop(22, "Medium"), fill=MUTED)
y = LY + 50
def row(draw_fn, label):
    global y
    draw_fn(LX, y); d.text((LX + 90, y), label, font=pop(22), fill=INK, anchor="lm"); y += 46
row(lambda x, y_: d.rectangle((x, y_ - 13, x + 60, y_ + 13), fill=(92, 150, 205), outline=(45, 100, 160), width=2), "river, lake")
row(lambda x, y_: (d.line([(x, y_), (x + 60, y_)], fill=(90, 74, 58), width=11), d.line([(x, y_), (x + 60, y_)], fill=(246, 200, 95), width=7)), "main road")
row(lambda x, y_: (d.line([(x, y_), (x + 60, y_)], fill=(90, 74, 58), width=8), d.line([(x, y_), (x + 60, y_)], fill=(255, 255, 255), width=5)), "minor road")
row(lambda x, y_: (d.line([(x + 12, y_), (x + 48, y_)], fill=(30, 30, 30), width=14), d.line([(x + 12, y_), (x + 48, y_)], fill=(255, 255, 255), width=9),
                   d.line([(x, y_), (x + 12, y_)], fill=(255, 255, 255), width=5), d.line([(x + 48, y_), (x + 60, y_)], fill=(255, 255, 255), width=5)), "bridge")
row(lambda x, y_: d.rectangle((x + 20, y_ - 11, x + 42, y_ + 11), fill=(176, 58, 46), outline=(255, 255, 255)), "town")
row(lambda x, y_: d.ellipse((x + 23, y_ - 8, x + 39, y_ + 8), fill=(58, 58, 58), outline=(255, 255, 255)), "village")
row(lambda x, y_: (d.line([(x, y_ - 6), (x + 60, y_ - 6)], fill=(120, 85, 50), width=4), d.line([(x, y_ + 7), (x + 60, y_ + 7)], fill=(150, 115, 80), width=1)), "contours 10 m, index 50 m")

# scale bar + north arrow
sy_ = y + 40
km = M / ((PX1 - PX0) / 1000)
d.text((LX, sy_), "SCALE", font=pop(19, "Medium"), fill=MUTED)
bx, by = LX, sy_ + 50
km = km / 2                      # 500 m bar
for i in range(5):
    d.rectangle((bx + i * km / 5, by, bx + (i + 1) * km / 5, by + 12), fill=INK if i % 2 == 0 else PAPER, outline=INK, width=2)
for v, t in ((0, "0"), (km, "500 m")):
    d.text((bx + v, by + 22), t, font=pop(17), fill=INK, anchor="mt")
ax, ay = LX + 330, by - 40
d.polygon([(ax, ay - 40), (ax - 16, ay + 14), (ax, ay + 4)], fill=INK)
d.polygon([(ax, ay - 40), (ax + 16, ay + 14), (ax, ay + 4)], fill=PAPER, outline=INK)
d.text((ax, ay - 48), "N", font=pop(20, "Medium"), fill=INK, anchor="mb")

# ------------------------------------------------------------------ the reveal: original photo
photo = Image.open("/mnt/user-data/uploads/bdbbf1e3-tree_georef.tif").convert("RGB")
PS = 400
ph = photo.resize((PS, PS), Image.LANCZOS)
PXp, PYp = 94, 1500
d.rectangle((PXp - 10, PYp - 10, PXp + PS + 10, PYp + PS + 10), fill=(255, 255, 255))
poster.paste(ph, (PXp, PYp))
d.text((PXp, PYp - 50), "SOURCE MATERIAL", font=pop(22, "Medium"), fill=MUTED)
for i, l in enumerate(["No: it's a tree. Branches photographed",
                       "against a grey sky in a park in",
                       "Groningen, December 2025. Branches",
                       "became rivers; everything else",
                       "is invented."]):
    d.text((PXp, PYp + PS + 26 + i * 31), l, font=pop(20, "Light"), fill=INK)

# ------------------------------------------------------------------ footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(214, 204, 184), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 25: Is this a map?  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: one photo of a tree (Hans van der Kwast). Terrain, place names, roads and bridges are invented with PyQGIS + GDAL. "
       "Coordinates in RD New, location purely fictional.", font=pop(20, "Light"), fill=MUTED)

poster.save("is_this_a_map.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
