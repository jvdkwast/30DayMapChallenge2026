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
PAPER = (246, 242, 233); INK = (27, 33, 64); MUTED = (104, 100, 112)
RAMP = [("#1b2140", "<15"), ("#3d3f6e", "15–25"), ("#76598d", "25–35"),
        ("#b9738a", "35–45"), ("#ea9a6a", "45–60"), ("#ffd35c", "≥60")]
hexc = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))

# ------------------------------------------------------------- map cut-out
src = Image.open("/mnt/user-data/uploads/bef3a8e8-image.png").convert("RGB")
GT = (51.54041267308850394, 6877.56566375676175085, 631147.3591873268596828)
a = np.asarray(src).astype(np.int16)
white = (a > 243).all(-1)
L, n = ndimage.label(white)
sz = ndimage.sum(white, L, range(1, n + 1))
bg = np.isin(L, np.where(sz > 4000)[0] + 1)          # sea, lakes, outside
alpha = np.where(bg, 0, 255).astype(np.uint8)
rgba = np.dstack([a.astype(np.uint8), alpha])
cut = Image.fromarray(rgba, "RGBA")
X0, Y0, X1, Y1 = 128, 229, 5264, 6296
cut = cut.crop((X0 - 20, Y0 - 20, X1 + 20, Y1 + 20))
MH = 2050
k = MH / cut.height
MW = round(cut.width * k)
cut = cut.resize((MW, MH), Image.LANCZOS)
MX, MY = S - 50 - MW, 115

def P(x, y):  # RD -> poster px
    px = (x - GT[1]) / GT[0] - (X0 - 20)
    py = (GT[2] - y) / GT[0] - (Y0 - 20)
    return MX + px * k, MY + py * k

poster = Image.new("RGB", (S, S), PAPER)
sh = Image.new("L", cut.size, 0); sh.paste(cut.getchannel("A"))
sh = sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.28))
poster.paste(Image.new("RGB", cut.size, (60, 50, 40)), (MX + 8, MY + 14), sh)
poster.paste(cut, (MX, MY), cut)
d = ImageDraw.Draw(poster)

# ------------------------------------------------------------- title
d.text((92, 92), "WHAT 32,758 OPENSTREETMAP OPENING_HOURS TAGS REVEAL", font=pop(25, "Medium"), fill=(150, 112, 70))
ft = lora(148, 700)
title = "Closed on Sunday"
# glow behind the title: lamplight on 'Sunday'
glow = Image.new("L", (S, 400), 0); dg = ImageDraw.Draw(glow)
x_sun = 92 + d.textlength("Closed on ", font=ft)
dg.text((x_sun, 150 - 120), "Sunday", font=ft, fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(22))
poster.paste(Image.new("RGB", (S, 400), (255, 211, 92)), (0, 120), glow.point(lambda v: int(v * 0.85)))
d.text((92, 150), "Closed on ", font=ft, fill=INK)
d.text((x_sun, 150), "Sunday", font=ft, fill=(214, 132, 58))
sub = ["Share of shops in each municipality that open every",
       "Sunday, read from the opening hours mapped in OSM."]
for i, l in enumerate(sub):
    d.text((94, 345 + i * 40), l, font=pop(28, "Light"), fill=INK)

# ------------------------------------------------------------- legend ramp
LY = 480
d.text((94, LY), "SHOPS OPEN EVERY SUNDAY", font=pop(23, "Medium"), fill=MUTED)
bw = 128
for i, (c, lab) in enumerate(RAMP):
    x = 94 + i * bw
    d.rectangle((x, LY + 44, x + bw - 4, LY + 96), fill=hexc(c))
    t = lab + ("%" if i in (0, 5) else "")
    d.text((x + (bw - 4) / 2, LY + 124), t, font=pop(22), fill=INK, anchor="mm")
# no-data swatch with hatch
hx = 94 + 6 * bw + 26
sw = Image.new("RGB", (90, 52), (190, 180, 155)); ds = ImageDraw.Draw(sw)
for o in range(-60, 150, 14):
    ds.line([(o, 52), (o + 52, 0)], fill=(150, 142, 122), width=3)
poster.paste(sw, (hx, LY + 44))
d.text((hx + 45, LY + 124), "< 10 shops", font=pop(22), fill=INK, anchor="mm")

# ------------------------------------------------------------- national split bar
NY = 690
d.text((94, NY), "THE NETHERLANDS AS A WHOLE", font=pop(23, "Medium"), fill=MUTED)
W0 = 860
parts = [(38.9, (255, 211, 92), "39% open every Sunday"), (0.7, (234, 154, 106), ""),
         (60.4, (27, 33, 64), "60% closed")]
x = 94
for pct, col, lab in parts:
    w = W0 * pct / 100
    d.rectangle((x, NY + 44, x + w, NY + 96), fill=col)
    x += w
d.text((108, NY + 70), "39% open", font=pop(25, "Medium"), fill=INK, anchor="lm")
d.text((94 + W0 - 14, NY + 70), "60% closed", font=pop(25, "Medium"), fill=(246, 242, 233), anchor="rm")
d.text((94, NY + 112), "plus 0.7% open only on some Sundays (koopzondagen)", font=pop(21, "Light"), fill=MUTED)

# ------------------------------------------------------------- callouts
def dot(x, y, r=11, col=INK):
    d.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), fill=(255, 255, 255))
    d.ellipse((x - r, y - r, x + r, y + r), fill=col)

def card(x, y, w, big, bigcol, name, lines):
    d.text((x, y), big, font=lora(96, 700), fill=bigcol)
    bwid = d.textlength(big, font=lora(96, 700))
    d.text((x + bwid + 18, y + 22), name, font=pop(34, "Medium"), fill=INK)
    d.text((x + bwid + 18, y + 66), lines[0], font=pop(22, "Light"), fill=MUTED)
    for i, l in enumerate(lines[1:]):
        d.text((x, y + 132 + i * 33), l, font=pop(23, "Light"), fill=INK)

# Bunschoten
bx, by = P(152600, 472600)
card(94, 935, 700, "0%", INK, "Bunschoten", ["0 of 85 tagged shops",
     "Spakenburg's fishing-village shops all",
     "stay shut: the clearest point of the",
     "Bible Belt, running from Zeeland's",
     "islands to Staphorst."])
d.line([(560, 1012), (bx - 16, by)], fill=INK, width=3)
dot(bx, by, 10, INK)

# Roermond
rx, ry = P(196300, 356800)
cx0, cy0 = 1985, 1840
d.text((cx0, cy0), "79%", font=lora(88, 700), fill=(214, 132, 58))
d.text((cx0, cy0 + 112), "Roermond", font=pop(34, "Medium"), fill=INK)
d.text((cx0, cy0 + 156), "145 of 183 tagged shops", font=pop(21, "Light"), fill=MUTED)
for i, l in enumerate(["Outlet town at the", "German border: Sunday", "is shopping day."]):
    d.text((cx0, cy0 + 196 + i * 32), l, font=pop(23, "Light"), fill=INK)
d.line([(rx + 12, ry + 6), (cx0 - 14, cy0 + 50)], fill=INK, width=3)
dot(rx, ry, 10, INK)

# small spot labels
def spot(x, y, name, val, side="r", dy=0):
    px, py = P(x, y)
    dot(px, py, 6, INK)
    f = pop(24, "Medium")
    t = f"{name}  {val}"
    tw = d.textlength(t, font=f)
    tx = px + 16 if side == "r" else px - 16 - tw
    d.text((tx, py - 17 + dy), t, font=f, fill=INK, stroke_width=4, stroke_fill=(255, 255, 255))

def name_spot(x, y, name, side="r", dy=0):
    px, py = P(x, y)
    dot(px, py, 6, INK)
    f = pop(24, "Medium")
    tw = d.textlength(name, font=f)
    tx = px + 16 if side == "r" else px - 16 - tw
    d.text((tx, py - 17 + dy), name, font=f, fill=INK, stroke_width=4, stroke_fill=(255, 255, 255))

VAL = {"Urk": 7.7, "Staphorst": 6.2}          # fill in pct_open from sunday_areas
def v(n): return f"  {VAL[n]:.0f}%" if VAL[n] is not None else ""

# Urk: tiny polygon -> label in the IJsselmeer with a short leader, no dot on top
ux, uy = P(170300, 519900)                      # west edge of the Urk polygon
lx, ly = ux - 34, uy - 30
d.line([(lx + 4, ly + 6), (ux - 3, uy)], fill=INK, width=2)
t = "Urk" + v("Urk")
f_ = pop(24, "Medium")
d.text((lx - d.textlength(t, font=f_), ly - 12), t, font=f_, fill=INK, stroke_width=4, stroke_fill=(255, 255, 255))

name_spot(206500, 520000, "Staphorst" + v("Staphorst"), "r")
px_, py_ = P(152600, 472600)
d.text((px_ + 18, py_ - 4), "Spakenburg  0%", font=pop(24, "Medium"), fill=INK, stroke_width=4, stroke_fill=(255, 255, 255))
spot(98200, 488300, "Zandvoort", "83%", "l")
spot(66000, 398500, "Tholen", "0%", "l", 0)
spot(199300, 497500, "Hattem", "3%", "r", -8)
spot(209500, 374800, "Venlo", "70%", "r")
spot(63500, 368500, "Hulst", "73%", "r", 0)

# ------------------------------------------------------------- method / caveat (lower left)
HX, HY = 94, 1795
d.text((HX, HY), "HOW TO READ IT", font=pop(23, "Medium"), fill=MUTED)
txt = ["Every shop with an opening_hours tag was read:",
       "'Su 12:00-17:00' counts as open, 'Su off' or no",
       "Sunday at all counts as closed. Only about one in five",
       "mapped shops has opening hours, so each colour is the",
       "share among tagged shops. Hatched: fewer than 10.",
       "In the Netherlands, each municipality sets its own rules."]
for i, l in enumerate(txt):
    d.text((HX, HY + 42 + i * 35), l, font=pop(23, "Light"), fill=INK)

# ------------------------------------------------------------- footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(214, 206, 190), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 21: OpenStreetMap  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: shops & opening_hours © OpenStreetMap contributors (ODbL), via Overpass API, November 2026  ·  "
       "Municipal boundaries © CBS via PDOK  ·  RD New", font=pop(21, "Light"), fill=MUTED)

poster.save("closed_on_sunday.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
print(P(150800, 470700), P(196300, 356800))
