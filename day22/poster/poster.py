import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 2400
PAPER = (247, 243, 234); INK = (30, 40, 62); MUTED = (108, 106, 112)
GOLD = (255, 201, 60); GOLD_D = (150, 100, 0); BEZEL = (35, 50, 74)

# ------------------------------------------------------------- map -> circle
src = Image.open("/mnt/user-data/uploads/11fe7513-image.png").convert("RGB")
GT = (74.79170617098134244, -93383.25619382903096266, 711383.25619382900185883)
CX0, CY0 = (155000 - GT[1]) / GT[0], (GT[2] - 463000) / GT[0]   # Amersfoort in the export (px)
MPP = GT[0]
R_KM = 192
rpx = R_KM * 1000 / MPP
box = (round(CX0 - rpx), round(CY0 - rpx), round(CX0 + rpx), round(CY0 + rpx))
disc = src.crop(box)

CX, CY, R = 1250, 1225, 820      # poster position of the disc
disc = disc.resize((2 * R, 2 * R), Image.LANCZOS)
K = 4
mask = Image.new("L", (2 * R * K, 2 * R * K), 0)
ImageDraw.Draw(mask).ellipse((0, 0, 2 * R * K - 1, 2 * R * K - 1), fill=255)
mask = mask.resize((2 * R, 2 * R), Image.LANCZOS)

poster = Image.new("RGB", (S, S), PAPER)
# soft shadow
sh = Image.new("L", (S, S), 0)
ImageDraw.Draw(sh).ellipse((CX - R - 30, CY - R - 18, CX + R + 30, CY + R + 42), fill=255)
sh = sh.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * 0.30))
poster.paste(Image.new("RGB", (S, S), (70, 60, 45)), (0, 0), sh)

# bezel (drawn 3x then downsampled for crisp ticks)
BR = R + 34
bz = Image.new("RGBA", (S * 2, S * 2), (0, 0, 0, 0)); db = ImageDraw.Draw(bz)
c2 = (CX * 2, CY * 2)
db.ellipse((c2[0] - BR * 2, c2[1] - BR * 2, c2[0] + BR * 2, c2[1] + BR * 2), fill=BEZEL)
for deg in range(0, 360, 5):
    a = math.radians(deg - 90)
    long = deg % 30 == 0
    r1 = (R + 6) * 2; r2 = (R + (26 if long else 16)) * 2
    db.line([(c2[0] + r1 * math.cos(a), c2[1] + r1 * math.sin(a)),
             (c2[0] + r2 * math.cos(a), c2[1] + r2 * math.sin(a))],
            fill=(238, 226, 196) if long else (150, 160, 178), width=5 if long else 3)
bz = bz.resize((S, S), Image.LANCZOS)
poster.paste(bz, (0, 0), bz)
poster.paste(disc, (CX - R, CY - R), mask)
d = ImageDraw.Draw(poster)
d.ellipse((CX - R, CY - R, CX + R, CY + R), outline=(238, 226, 196), width=3)
# north mark on bezel
d.polygon([(CX, CY - BR - 30), (CX - 14, CY - BR - 6), (CX + 14, CY - BR - 6)], fill=GOLD_D)
d.text((CX, CY - BR - 52), "N", font=pop(26, "Medium"), fill=INK, anchor="mm")

# ------------------------------------------------------------- own place labels
PXKM = R / R_KM                       # poster px per km
def RD(x, y):
    return CX + (x - 155000) / 1000 * PXKM, CY - (y - 463000) / 1000 * PXKM

HALO = (255, 255, 255)
def place(x, y, name, val, pos, big=False, gap=None):
    """two-line label; positions measured from the point, using text baselines"""
    px, py = RD(x, y)
    fn = pop(34 if big else 25, "Medium"); fv = pop(30 if big else 22)
    lh = 40 if big else 30                       # baseline-to-baseline
    g = gap if gap is not None else 14
    if pos == "t":
        b2 = py - g; b1 = b2 - lh; ax, an = px, "m"
    elif pos == "b":
        b1 = py + g + 24; b2 = b1 + lh; ax, an = px, "m"
    elif pos in ("r", "l"):
        b1 = py - 2; b2 = b1 + lh - 4
        ax, an = (px + g, "l") if pos == "r" else (px - g, "r")
    for txt, f, bl in ((name, fn, b1), (val, fv, b2)):
        d.text((ax, bl), txt, font=f, fill=INK, anchor=an + "s", stroke_width=4, stroke_fill=HALO)

place(155000, 463000, "Amersfoort (origin)", "−9.2 cm/km", "t", big=True, gap=74)
_dx, _dy = RD(92500, 437500)
d.ellipse((_dx - 9, _dy - 9, _dx + 9, _dy + 9), fill=INK, outline=(255, 255, 255), width=2)
place(92500, 437500, "Rotterdam", "−6.4 cm/km", "r")
place(203000, 502500, "Zwolle", "−6.8 cm/km", "r")
place(113000, 553000, "Den Helder", "−3.2 cm/km", "r")
place(206000, 609000, "Schiermonnikoog", "+5.5 cm/km", "t")
place(254500, 607500, "Eemshaven", "+9.7 cm/km", "t")
place(13500, 381500, "Cadzand", "+7.2 cm/km", "b")
place(200500, 307500, "Vaals", "+6.9 cm/km", "l")

# ------------------------------------------------------------- curved labels on the perfect circle
RC = 122.5 * PXKM
LBL_COL = (134, 84, 0)                     # same as the QGIS label in the export
def arc_text(txt, centre_deg, font, col, top=True, outer=14):
    """Text along the perfect circle, inside it, matching the QGIS label:
    outer edge of the glyphs 'outer' px inside the circle.
    top=True: clockwise, letter tops outward; top=False: counter-clockwise, tops inward."""
    asc = -font.getbbox("k", anchor="ls")[1]
    r_b = RC - outer - asc if top else RC - outer
    widths = [font.getlength(ch) for ch in txt]
    total = font.getlength(txt)
    scale = total / sum(widths)                   # keep kerning-ish spacing
    ang_total = total / r_b
    a = math.radians(centre_deg) + (-ang_total / 2 if top else ang_total / 2)
    for ch, w in zip(txt, widths):
        w *= scale
        da = (w / 2) / r_b
        a_mid = a + da if top else a - da
        cx = CX + r_b * math.sin(a_mid); cy = CY - r_b * math.cos(a_mid)
        T = int(max(w, 10) * 2 + 80)
        tile = Image.new("RGBA", (T, T), (0, 0, 0, 0))
        ImageDraw.Draw(tile).text((T / 2, T / 2), ch, font=font, fill=col, anchor="ms",
                                  stroke_width=3, stroke_fill=(255, 255, 255, 215))
        rot = -math.degrees(a_mid) if top else 180 - math.degrees(a_mid)
        tile = tile.rotate(rot, resample=Image.BICUBIC, center=(T / 2, T / 2))
        poster.paste(tile, (int(round(cx - T / 2)), int(round(cy - T / 2))), tile)
        a = a + 2 * da if top else a - 2 * da

LBL = "k = 1 · true to scale"
arc_text(LBL, 32, lora(42, 400), LBL_COL, top=True)
arc_text(LBL, 138, lora(42, 400), LBL_COL, top=False)

# ------------------------------------------------------------- title (top left)
d.text((90, 84), "DAY 22  ·  PROJECTIONS  ·  RD NEW, EPSG:28992", font=pop(24, "Medium"), fill=GOLD_D)
ft = lora(132, 700)
glow = Image.new("L", (S, 300), 0); dg = ImageDraw.Draw(glow)
xc = 92 + d.textlength("The Perfect ", font=ft)
dg.text((xc, 10), "Circle", font=ft, fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(20))
poster.paste(Image.new("RGB", (S, 300), GOLD), (0, 120), glow.point(lambda v: int(v * 0.9)))
d.text((92, 130), "The Perfect ", font=ft, fill=INK)
d.text((xc, 130), "Circle", font=ft, fill=(196, 140, 10))
sub = ["The Dutch national grid stretches or",
       "shrinks every distance by a few cm",
       "per km, except on one circle of",
       "122 km around Amersfoort."]
for i, l in enumerate(sub):
    d.text((94, 312 + i * 40), l, font=pop(28, "Light"), fill=INK)

# ------------------------------------------------------------- legend (top right)
LX, LY = 1740, 96
d.text((LX, LY), "SCALE ERROR", font=pop(23, "Medium"), fill=MUTED)
lw, lh = 500, 34
stops = [(-10, (43, 92, 138)), (-5, (143, 179, 211)), (0, (247, 243, 234)), (5, (240, 163, 107)), (10, (178, 65, 46))]
grad = Image.new("RGB", (lw, lh)); gp = grad.load()
for x in range(lw):
    v = -10 + 20 * x / (lw - 1)
    for (v0, c0), (v1, c1) in zip(stops, stops[1:]):
        if v0 <= v <= v1:
            t = (v - v0) / (v1 - v0)
            col = tuple(int(c0[j] + t * (c1[j] - c0[j])) for j in range(3)); break
    for y in range(lh): gp[x, y] = col
poster.paste(grad, (LX, LY + 42))
d.rectangle((LX, LY + 42, LX + lw, LY + 42 + lh), outline=(190, 182, 166), width=1)
gx = LX + lw / 2
d.line([(gx, LY + 34), (gx, LY + 84)], fill=GOLD, width=6)
for v, lab in [(-10, "−10"), (-5, "−5"), (0, "0"), (5, "+5"), (10, "+10")]:
    x = LX + (v + 10) / 20 * lw
    anc = "lt" if v == -10 else ("rt" if v == 10 else "mt")
    d.text((x, LY + 88), lab, font=pop(20), fill=INK, anchor=anc)
d.text((LX + lw + 10, LY + 47), "cm/km", font=pop(20), fill=INK)
d.text((LX, LY + 124), "map too short", font=pop(21, "Light"), fill=(43, 92, 138))
d.text((LX + lw, LY + 124), "map too long", font=pop(21, "Light"), fill=(178, 65, 46), anchor="ra")
d.line([(LX, LY + 180), (LX + 54, LY + 180)], fill=GOLD, width=7)
d.text((LX + 68, LY + 162), "k = 1 · true to scale", font=lora(28, 400), fill=(134, 84, 0))

# ------------------------------------------------------------- why note (bottom left)
WX, WY = 90, 1690
d.text((WX, WY), "WHY 0.9999079?", font=pop(23, "Medium"), fill=MUTED)
why = ["RD is a stereographic projection:",
       "its scale grows with distance from",
       "Amersfoort. Shrinking the centre by",
       "9.2 cm/km pushes the true-scale line",
       "out to a 122 km circle. No place in",
       "the country is then off by more than",
       "about 10 cm/km, instead of 19."]
for i, l in enumerate(why):
    d.text((WX, WY + 42 + i * 34), l, font=pop(22, "Light"), fill=INK)

# ------------------------------------------------------------- RD quirks (bottom right)
QX, QY = 1990, 1690
d.text((QX, QY), "RD QUIRKS", font=pop(23, "Medium"), fill=MUTED)
qk = ["Amersfoort's church tower is",
      "(155 000, 463 000), so (0, 0)",
      "lies in northern France.",
      "Every Dutch coordinate is",
      "positive, and x (0–280 km)",
      "is always smaller than",
      "y (300–625 km)."]
for i, l in enumerate(qk):
    d.text((QX, QY + 42 + i * 34), l, font=pop(22, "Light"), fill=INK)

# ------------------------------------------------------------- footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(214, 206, 190), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 22: Projections  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Point scale factor of RD New (EPSG:28992, oblique stereographic, Bessel 1841, k0 = 0.9999079), "
       "computed on a 1 km grid  ·  Country boundary © CBS via PDOK", font=pop(21, "Light"), fill=MUTED)

poster.save("the_perfect_circle.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
