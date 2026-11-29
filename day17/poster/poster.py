import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
NIGHT = (10, 20, 36); TXT = (232, 226, 210); MUTED = (150, 160, 178); WARM = (255, 214, 140)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

X0, Y0, RES = -51248.15634612221, 677776.5780879554, 153.38310775558165   # EPSG:28992
src = Image.open("/mnt/user-data/uploads/e24a090b-image.png").convert("RGB")
CX0, CY0, CX1, CY1 = 250, 290, 2250, 2470
S = 2400; MH = 2090
s = MH / (CY1 - CY0)
mp = src.crop((CX0, CY0, CX1, CY1)).resize((round((CX1 - CX0) * s), MH), Image.LANCZOS)
MX, MY = S - mp.width - 30, 140
def P(x, y):  # RD New -> poster px
    return (MX + ((x - X0) / RES - CX0) * s, MY + ((Y0 - y) / RES - CY0) * s)

poster = Image.new("RGB", (S, S), NIGHT)
def edge(n, a, b):                     # feather a px at start, b px at end
    i = np.arange(n); return np.minimum(np.clip(i / a, 0, 1), np.clip((n - 1 - i) / b, 0, 1))
al = np.minimum.outer(edge(mp.height, 110, 30), edge(mp.width, 140, 140)) ** 0.9
poster.paste(mp, (MX, MY), Image.fromarray((al * 255).astype(np.uint8)))
d = ImageDraw.Draw(poster)

def glow_text(xy, text, font, fill, glow=WARM, radius=18, strength=0.55):
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(xy, text, font=font, fill=glow + (255,))
    g = lay.filter(ImageFilter.GaussianBlur(radius))
    g.putalpha(g.split()[3].point(lambda v: int(v * strength)))
    poster.paste(g, (0, 0), g)
    d.text(xy, text, font=font, fill=fill)

# ---- title --------------------------------------------------------------------------------
# lighthouse lamp + beam behind the title
ox, oy = 64, 168
yy, xx = np.mgrid[0:420, 0:S]
ang = np.degrees(np.arctan2(yy - oy, xx - ox)); dist = np.hypot(xx - ox, yy - oy)
soft = np.clip(1 - np.abs(ang + 4) / 12, 0, 1) ** 1.5
fall = np.clip(1 - dist / 1700, 0, 1) ** 0.8
beam = Image.new("RGBA", (S, 420), (255, 222, 160, 0))
beam.putalpha(Image.fromarray((soft * fall * 175).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)))
base = poster.convert("RGBA"); base.alpha_composite(beam, (0, 0)); poster.paste(base.convert("RGB"))
d = ImageDraw.Draw(poster)
TITLE = "Navigating the Night"
glow_text((112, 52), TITLE, lora(118), (255, 244, 222), glow=(255, 190, 90), radius=40, strength=1.0)
glow_text((112, 52), TITLE, lora(118), (255, 248, 232), glow=(255, 225, 160), radius=11, strength=0.9)
lamp = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(lamp).ellipse([ox - 22, oy - 22, ox + 22, oy + 22], fill=(255, 230, 170, 255))
lamp = lamp.filter(ImageFilter.GaussianBlur(20)); poster.paste(lamp, (0, 0), lamp); poster.paste(lamp, (0, 0), lamp)
d.ellipse([ox - 11, oy - 11, ox + 11, oy + 11], fill=(255, 252, 240))
d.text((116, 218), "Lighthouses and navigation lights of the Netherlands, each drawn",
       font=pop(32, "Light"), fill=TXT)
d.text((116, 262), "with its own colour and nominal range", font=pop(32, "Light"), fill=TXT)

# ---- water + place labels -----------------------------------------------------------------
def spaced(xy, text, font, fill, track):
    x, y = xy
    for c in text:
        d.text((x, y), c, font=font, fill=fill); x += d.textlength(c, font=font) + track
for name, x, y in [("North Sea", 20000, 585000), ("Wadden Sea", 185000, 600000), ("IJsselmeer", 158000, 516000)]:
    px, py = P(x, y)
    f = lora(40, 600)
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay); xx = px
    for c in name:
        dl.text((xx, py), c, font=f, fill=NIGHT + (255,), stroke_width=9, stroke_fill=NIGHT + (255,))
        xx += dl.textlength(c, font=f) + 8
    lay = lay.filter(ImageFilter.GaussianBlur(5)); poster.paste(lay, (0, 0), lay)
    spaced((px, py), name, f, (150, 180, 214), 8)
for name, x, y, dx in [("Amsterdam", 121500, 487000, 18), ("Rotterdam", 92500, 437500, 18),
                       ("Vlissingen", 30500, 385500, 18), ("Delfzijl", 259000, 594000, 18),
                       ("Den Helder", 113000, 553000, -18), ("Twentekanaal", 236000, 470000, 0)]:
    px, py = P(x, y)
    f = pop(26, "Light")
    w = d.textlength(name, font=f)
    tx = px + dx if dx > 0 else (px + dx - w if dx < 0 else px - w / 2)
    ty = py - 14 if dx else py + 34
    d.text((tx, ty), name, font=f, fill=(196, 202, 214), stroke_width=3, stroke_fill=NIGHT)

# ---- legend (over empty German land, right) -----------------------------------------------
lx, ly = 120, 1080
d.text((lx, ly), "LIGHT COLOUR", font=pop(24, "Medium"), fill=MUTED)
COLS = [("White", (255, 240, 200)), ("Red", (255, 80, 70)), ("Green", (60, 255, 140)), ("Yellow", (255, 210, 60))]
for i, (n, c) in enumerate(COLS):
    cx, cy = lx + 26, ly + 78 + i * 64
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=c + (200,))
    g = g.filter(ImageFilter.GaussianBlur(10)); poster.paste(g, (0, 0), g)
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(255, 246, 225))
    d.text((cx + 46, cy - 20), n, font=pop(28), fill=TXT)
for i, l in enumerate(["Glow radius = nominal range", "Overlapping beams add up,", "so red + yellow turns orange"]):
    d.text((lx, ly + 340 + i * 36), l, font=pop(23, "Light"), fill=MUTED)

# ---- scale bar ------------------------------------------------------------------------------
L = 50000 / (RES / s)
bx, by = lx, ly + 480
for k in range(2):
    d.rectangle([bx + k * L / 2, by, bx + (k + 1) * L / 2, by + 10], fill=TXT if k == 0 else NIGHT, outline=TXT, width=2)
for k, t in [(0, "0"), (1, "25"), (2, "50 km")]:
    tw = d.textlength(t.split()[0], font=pop(22))
    d.text((bx + k * L / 2 - tw / 2, by + 16), t, font=pop(22), fill=TXT)

# ---- footer ---------------------------------------------------------------------------------
fy = MY + MH + 30
d.line([(90, fy), (S - 90, fy)], fill=(50, 62, 82), width=2)
d.text((90, fy + 24), "#30DayMapChallenge 2026  ·  Day 17: Light and dark  ·  Map: Hans van der Kwast",
       font=pop(30, "Medium"), fill=TXT)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 28), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 72), "Data: © OpenStreetMap contributors (ODbL), seamark light tags (OpenSeaMap)  ·  "
       "Basemap © MapTiler © OpenStreetMap contributors, contains OS data  ·  RD New (EPSG:28992)", font=pop(22, "Light"), fill=MUTED)
d.text((90, fy + 102), "Major lighthouses: light character and nominal range from Wikipedia, List of lighthouses in the Netherlands",
       font=pop(22, "Light"), fill=MUTED)
poster.save("navigating_the_night.png", optimize=True)
print(mp.size, MX, fy + 110)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
