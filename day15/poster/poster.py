import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from utm import utm

GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (241, 239, 234); INK = (34, 40, 52); MUTED = (96, 104, 116); NAVY = (8, 48, 107)
BLUE = (31, 120, 180); RUST = (150, 82, 40)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

X0, Y0, RES = 276562.586, 5682710.281, 49.44498539     # world file, EPSG:25832
CX0, CY0, CX1, CY1 = 92, 56, 1484, 2044

def load(p):
    a = np.array(Image.open(p).convert("RGB")).astype(float)
    a[2000] = (a[1999] + a[2001]) / 2                    # remove tile seam
    return Image.fromarray(a.astype(np.uint8)).crop((CX0, CY0, CX1, CY1))
normal = load("/mnt/user-data/uploads/9b474469-image.png")
inv = load("/mnt/user-data/uploads/de213e47-image.png")

S = 2400; MARG = 90; GAP = 70
PW = (S - 2 * MARG - GAP) // 2
s = PW / (CX1 - CX0); PH = round((CY1 - CY0) * s)
PY = 545
PXs = [MARG, MARG + PW + GAP]

poster = Image.new("RGB", (S, S), PAPER)
d = ImageDraw.Draw(poster)

# ---- title with an upside-down "reflection" --------------------------------------------
title = "Rivers of the Ridges"
ft = lora(120)
tw = d.textlength(title, font=ft)
tx = (S - tw) / 2
lay = Image.new("RGBA", (S, 260), (0, 0, 0, 0)); ImageDraw.Draw(lay).text((tx, 20), title, font=ft, fill=NAVY + (255,))
bbox = lay.getbbox()
glyph = lay.crop(bbox)
poster.paste(glyph, (bbox[0], 40 + bbox[1] - 20), glyph)
ref = glyph.transpose(Image.FLIP_TOP_BOTTOM)
alpha = np.array(ref.split()[3]).astype(float)
grad = np.linspace(0.42, 0.0, alpha.shape[0])[:, None] ** 1.2
ref_rgba = Image.new("RGBA", ref.size, BLUE + (0,)); ref_rgba.putalpha(Image.fromarray((alpha * grad).astype(np.uint8)))
ref_rgba = ref_rgba.filter(ImageFilter.GaussianBlur(1.2))
ry = 40 + bbox[3] - 20 + 6
poster.paste(ref_rgba, (bbox[0], ry), ref_rgba)
# thin "waterline"
d.line([(tx - 40, ry - 3), (tx + tw + 40, ry - 3)], fill=(185, 200, 212), width=2)

sub = "The Rur catchment, turned inside out. Multiply the elevation by −1 and water runs along the watersheds."
fs = pop(34, "Light")
d.text(((S - d.textlength(sub, font=fs)) / 2, 318), sub, font=fs, fill=INK)

# ---- panels ------------------------------------------------------------------------------
def P(ox, oy, k):  # original pixel -> poster pixel in panel k
    return (PXs[k] + (ox - CX0) * s, PY + (oy - CY0) * s)

places = [("Roermond", 5.99, 51.194, "r"), ("Jülich", 6.361, 50.922, "r"), ("Düren", 6.483, 50.804, "r"),
          ("Aachen", 6.083, 50.776, "l"), ("Monschau", 6.243, 50.555, "r")]
heads = [("DOWNHILL", "Elevation as it is: rivers gather in the valleys"),
         ("INSIDE OUT", "Elevation × −1: the ‘rivers’ trace the ridges")]
for k, img in enumerate((normal, inv)):
    im = img.resize((PW, PH), Image.LANCZOS)
    sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rectangle([PXs[k] + 8, PY + 14, PXs[k] + PW + 8, PY + PH + 14], fill=(30, 30, 40, 80))
    sh = sh.filter(ImageFilter.GaussianBlur(16)); poster.paste(sh, (0, 0), sh)
    poster.paste(im, (PXs[k], PY))
    d.rectangle([PXs[k], PY, PXs[k] + PW, PY + PH], outline=(60, 60, 60), width=1)
    # header above panel
    hx = PXs[k]
    f1 = pop(34, "Medium"); x = hx
    for c in heads[k][0]:
        d.text((x, PY - 118), c, font=f1, fill=RUST if k else BLUE); x += d.textlength(c, font=f1) + 6
    d.text((hx, PY - 70), heads[k][1], font=pop(28, "Light"), fill=INK)
    # place names
    for name, lon, lat, side in places:
        ux, uy = utm(lon, lat, 32)
        px, py = P((ux - X0) / RES, (Y0 - uy) / RES, k)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(255, 255, 255), outline=INK, width=3)
        f = pop(30, "Medium")
        w = d.textlength(name, font=f)
        tx_ = px + 16 if side == "r" else px - 16 - w
        lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.text((tx_, py - 22), name, font=f, fill=INK + (255,), stroke_width=4, stroke_fill=(250, 248, 242, 200))
        poster.paste(lay, (0, 0), lay)

# ---- scale bar + north arrow (between/below panels) --------------------------------------
km10 = 10000 / (RES / s)
by = PY + PH + 46
bx = (S - 2 * km10) / 2
for i in range(4):
    seg = km10 / 2
    d.rectangle([bx + i * seg, by, bx + (i + 1) * seg, by + 12], fill=INK if i % 2 == 0 else (251, 250, 247), outline=INK, width=2)
for i, t in [(0, "0"), (2, "10"), (4, "20 km")]:
    f = pop(24); tw_ = d.textlength(t.split()[0], font=f)   # centre the number on its tick, unit trails right
    d.text((bx + i * km10 / 2 - tw_ / 2, by + 18), t, font=f, fill=INK)
nx, ny = bx - 70, by - 6
d.polygon([(nx, ny - 26), (nx - 12, ny + 14), (nx, ny + 6), (nx + 12, ny + 14)], fill=INK)
d.text((nx - 8, ny + 16), "N", font=pop(22, "Medium"), fill=INK)

# ---- footer --------------------------------------------------------------------------------
fy = by + 80
d.line([(MARG, fy), (S - MARG, fy)], fill=(200, 196, 188), width=2)
d.text((MARG, fy + 24), "#30DayMapChallenge 2026  ·  Day 15: Inside out  ·  Map: Hans van der Kwast",
       font=pop(32, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - MARG - d.textlength(mt, font=pop(26)), fy + 28), mt, font=pop(26), fill=MUTED)
d.text((MARG, fy + 76), "Same colour ramp in both panels, applied to elevation (left) and to −elevation (right). "
       "Drainage networks derived in QGIS  ·  ETRS89 / UTM 32N", font=pop(24, "Light"), fill=MUTED)
poster.save("rivers_of_the_ridges.png", optimize=True)
print(PW, PH, fy + 120)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
