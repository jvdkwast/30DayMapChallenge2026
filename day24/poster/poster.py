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
PAPER = (250, 248, 243); INK = (18, 38, 70); MUTED = (110, 116, 128)
NAVY = (8, 48, 107); MID = (33, 113, 181)

src = Image.open("/mnt/user-data/uploads/7d29a41d-image.png").convert("RGB")
GT = (128.07243223010243582, -16890.72998388494670507, 625201.18788388499524444)
a = np.asarray(src).astype(np.int16)
H0, W0 = a.shape[:2]
# remove the attribution text in the lower right corner
a[int(H0 * 0.975):, int(W0 * 0.66):] = 255
white = (a > 247).all(-1)
L, n = ndimage.label(white)
sz = ndimage.sum(white, L, range(1, n + 1))
bg = np.isin(L, np.where(sz > 3000)[0] + 1)
alpha = np.where(bg, 0, 255).astype(np.uint8)
rgba = Image.fromarray(np.dstack([a.astype(np.uint8), alpha]), "RGBA")
ys, xs = np.where(~bg)
X0, X1, Y0, Y1 = xs.min() - 10, xs.max() + 10, ys.min() - 10, ys.max() + 10
cut = rgba.crop((X0, Y0, X1, Y1))
MH = 2010
k = MH / cut.height
MW = round(cut.width * k)
cut = cut.resize((MW, MH), Image.LANCZOS)
MX, MY = S - 60 - MW, 100

def P(x, y):
    return MX + ((x - GT[1]) / GT[0] - X0) * k, MY + ((GT[2] - y) / GT[0] - Y0) * k

poster = Image.new("RGB", (S, S), PAPER)
sh = Image.new("L", cut.size, 0); sh.paste(cut.getchannel("A"))
sh = sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.18))
poster.paste(Image.new("RGB", cut.size, (60, 70, 90)), (MX + 6, MY + 10), sh)
poster.paste(cut, (MX, MY), cut)
d = ImageDraw.Draw(poster)

# ------------------------------------------------------------------ orientation labels
CITIES = [("Amsterdam", 121500, 487500, "r"), ("Utrecht", 136500, 455800, "t"), ("Groningen", 233500, 582000, "t"),
          ("Leeuwarden", 182000, 579000, "t"), ("Zwolle", 203000, 502500, "l"), ("Arnhem", 190500, 444500, "t"),
          ("Enschede", 258000, 471500, "t"), ("Eindhoven", 161000, 383500, "l"), ("Maastricht", 176500, 318000, "l"),
          ("Middelburg", 31500, 391500, "t"), ("Breda", 112500, 400500, "l")]
for name, x, y, pos in CITIES:
    px, py = P(x, y)
    f = pop(21, "Medium")
    if pos == "r": xy, an = (px + 12, py), "lm"
    elif pos == "l": xy, an = (px - 12, py), "rm"
    else: xy, an = (px, py - 12), "mb"
    d.text(xy, name, font=f, fill=(90, 100, 118), anchor=an, stroke_width=4, stroke_fill=(244, 241, 234))

# ------------------------------------------------------------------ destination + fingerpost
DX, DY = P(95197, 437682)
d.ellipse((DX - 13, DY - 13, DX + 13, DY + 13), outline=(255, 255, 255), width=3)
# photo of the replica signpost, framed, with a leader to Kralingen
ph = Image.open("/mnt/user-data/uploads/69fa541e-image.jpg").convert("RGB").crop((270, 380, 1150, 1330))
PW = 450; PH = round(PW * ph.height / ph.width)
ph = ph.resize((PW, PH), Image.LANCZOS)
PX, PY = 96, 700
mask = Image.new("L", (PW * 3, PH * 3), 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, PW * 3 - 1, PH * 3 - 1), radius=36, fill=255)
mask = mask.resize((PW, PH), Image.LANCZOS)
shp = Image.new("L", (S, S), 0)
ImageDraw.Draw(shp).rounded_rectangle((PX + 6, PY + 10, PX + PW + 6, PY + PH + 10), radius=14, fill=255)
shp = shp.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.25))
poster.paste(Image.new("RGB", (S, S), (40, 50, 70)), (0, 0), shp)
d.rounded_rectangle((PX - 8, PY - 8, PX + PW + 8, PY + PH + 8), radius=18, fill=(255, 255, 255))
poster.paste(ph, (PX, PY), mask)
d.line([(PX + PW + 8, PY + PH * 0.55), (DX - 16, DY)], fill=INK, width=2)
d.ellipse((PX + PW + 2, PY + PH * 0.55 - 6, PX + PW + 14, PY + PH * 0.55 + 6), fill=INK)
cap = ["Replica of the first ANWB signpost,",
       "placed here in October 1894 on the",
       "route Rotterdam–Utrecht. The copy",
       "stands at the 's-Gravenweg since 1994."]
for i, l in enumerate(cap):
    d.text((PX, PY + PH + 24 + i * 32), l, font=pop(21, "Light"), fill=INK)
d.text((PX, PY + PH + 24 + len(cap) * 32 + 4), "Photo: Hans van der Kwast", font=pop(17, "Light"), fill=MUTED)

# ------------------------------------------------------------------ title block (North Sea)
d.text((92, 88), "DAY 24  ·  NETWORK", font=pop(24, "Medium"), fill=MID)
tf = lora(104, 700)
d.text((88, 124), "Zo oud als de weg", font=tf, fill=INK)
d.text((88, 240), "naar Kralingen", font=tf, fill=MID)
d.text((94, 376), "“As old as the road to Kralingen” – Dutch for", font=lora(30, 500), fill=(70, 80, 100))
d.text((94, 414), "something ancient that everybody knows.", font=lora(30, 500), fill=(70, 80, 100))
sub = ["All roads lead to Kralingen: the fastest road",
       "route from every inhabited Dutch neighbourhood",
       "to the Hoflaankerk in Rotterdam-Kralingen.",
       "Like a river basin draining to its mouth."]
for i, l in enumerate(sub):
    d.text((94, 486 + i * 38), l, font=pop(26, "Light"), fill=INK)

# ------------------------------------------------------------------ legend (lower left)
LX, LY = 92, 1640
d.text((LX, LY), "LINE WIDTH", font=pop(23, "Medium"), fill=MUTED)
d.text((LX, LY + 32), "inhabitants whose fastest route passes here,", font=pop(21, "Light"), fill=INK)
d.text((LX, LY + 60), "scaled with the square root, like river discharge", font=pop(21, "Light"), fill=INK)
samples = [(1.5, (158, 202, 225), "one neighbourhood"), (6, (66, 146, 198), "a town or region"),
           (16, MID, "a whole province"), (30, NAVY, "millions of people")]
yy = LY + 120
for w, c, t in samples:
    d.line([(LX, yy), (LX + 150, yy)], fill=c, width=int(round(w)))
    if w > 3:
        d.ellipse((LX + 150 - w / 2, yy - w / 2, LX + 150 + w / 2, yy + w / 2), fill=c)
        d.ellipse((LX - w / 2, yy - w / 2, LX + w / 2, yy + w / 2), fill=c)
    d.text((LX + 190, yy), t, font=pop(23), fill=INK, anchor="lm")
    yy += 52
d.text((LX, yy + 6), "Simplified: speeds by road manager (motorway 100,", font=pop(19, "Light"), fill=MUTED)
d.text((LX, yy + 32), "provincial 70, municipal 40 km/h), one-way streets", font=pop(19, "Light"), fill=MUTED)
d.text((LX, yy + 58), "ignored; ferries to the islands count as roads.", font=pop(19, "Light"), fill=MUTED)

# ------------------------------------------------------------------ footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(214, 210, 200), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 24: Network  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: Nationaal Wegenbestand © Rijkswaterstaat (CC0)  ·  Wijken en Buurten 2025 © CBS via PDOK (CC BY 4.0)  ·  "
       "One shortest-path tree (Dijkstra) from Kralingen, PyQGIS", font=pop(20, "Light"), fill=MUTED)

poster.save("zo_oud_als_de_weg_naar_kralingen.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
print(MX, MY, MW, MH, (DX, DY))
