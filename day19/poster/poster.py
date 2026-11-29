import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, "/home/claude/day19p")
from windrose import windrose

GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (246, 244, 239); INK = (34, 40, 52); MUTED = (96, 104, 116)
OLIVE = (120, 112, 10)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

src = Image.open("/mnt/user-data/uploads/5be5be2b-image.png").convert("RGB")
RES = 12.57765035033086676
S = 2400
s = S / src.width
mp = src.resize((S, round(src.height * s)), Image.LANCZOS)
MY = 330
def P(x, y): return (x * s, MY + y * s)          # actual export px -> poster

poster = Image.new("RGB", (S, S), PAPER)
poster.paste(mp, (0, MY))
d = ImageDraw.Draw(poster)
# soft fade of the map's lower edge into the panel
fade = Image.new("RGBA", (S, 60), PAPER + (0,))
fade.putalpha(Image.fromarray(np.tile(np.linspace(0, 255, 60).astype(np.uint8)[:, None], (1, S))))
poster.paste(fade, (0, MY + mp.height - 60), fade)

# ---- title with rising scent wisps -----------------------------------------------------------
title = "Follow Your Nose"
ft = lora(120)
d.text((90, 92), title, font=ft, fill=OLIVE)
tw = d.textlength(title, font=ft)
for i, (x0, col) in enumerate([(tw + 130, (170, 160, 20)), (tw + 175, (120, 95, 140)), (tw + 220, (230, 130, 50))]):
    pts = [(x0 + 14 * math.sin(t / 14 + i), 210 - t) for t in range(0, 150, 2)]
    d.line(pts, fill=col, width=7, joint="curve")
d.text((96, 240), "Where the smells of the Rijnmond drift: every odour source, pushed downwind by five years of Rotterdam wind",
       font=pop(30, "Light"), fill=INK)

# ---- place labels -----------------------------------------------------------------------------
def lab(name, x, y, size=26, w="Medium", col=INK, italic=False, dx=0, dy=0):
    px, py = P(x, y); f = lora(size, 600) if italic else pop(size, w)
    tw_ = d.textlength(name, font=f)
    d.text((px - tw_ / 2 + dx, py - size * 0.7 + dy), name, font=f, fill=col, stroke_width=4, stroke_fill=(255, 255, 255))
for n, x, y, dx, dy in [("Rotterdam", 3145, 905, 118, -52), ("Schiedam", 2706, 929, 0, -34), ("Vlaardingen", 2393, 986, 0, 36),
                        ("Maassluis", 1892, 880, -10, 34), ("Delft", 2489, 108, 60, 0), ("Spijkenisse", 2314, 1580, 0, 40),
                        ("Hellevoetsluis", 1240, 1666, 0, 34), ("Brielle", 1410, 1064, 0, 30), ("Dordrecht", 4289, 1884, 0, 34),
                        ("Hoek van Holland", 1262, 391, 0, -30)]:
    lab(n, x, y, dx=dx, dy=dy)
for n, x, y in [("Botlek", 2105, 1380), ("Europoort", 1347, 690), ("Maasvlakte", 560, 640)]:
    lab(n, x, y, size=30, italic=True, col=(95, 90, 10))
lab("NORTH SEA", 250, 1500, size=26, w="Medium", col=(110, 140, 165))

# ---- bottom panel -------------------------------------------------------------------------------
PY = MY + mp.height + 30
# 1. wind rose
wr = windrose(size=600, ink=INK, fill=(170, 160, 20))
poster.paste(wr, (40, PY + 40), wr)
d.text((90, PY), "THE WIND", font=pop(26, "Medium"), fill=MUTED)
for i, l in enumerate(["Hours per wind direction,", "Rotterdam 2021–2025 (KNMI).", "Mostly from the south-west:",
                       "smells drift north-east."]):
    d.text((660, PY + 200 + i * 38), l, font=pop(24, "Light"), fill=INK)

# 2. legend
LX = 1080
d.text((LX, PY), "THE SMELLS", font=pop(26, "Medium"), fill=MUTED)
def blob(cx, cy, col):
    g = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([cx - 34, cy - 24, cx + 34, cy + 24], fill=col + (150,))
    g = g.filter(ImageFilter.GaussianBlur(10)); poster.paste(g, (0, 0), g)
rows = [("Industry", "refineries, chemical plants", (170, 160, 20), (120, 112, 10), 12),
        ("Waste", "landfills, waste stations", (120, 95, 140), (85, 65, 100), 9),
        ("Sewage", "wastewater treatment plants", (130, 95, 50), (95, 68, 35), 9)]
for i, (n, sub, c, dc, r) in enumerate(rows):
    cy = PY + 80 + i * 92
    blob(LX + 40, cy, c)
    d.ellipse([LX + 40 - r, cy - r, LX + 40 + r, cy + r], fill=dc, outline=(255, 255, 255), width=3)
    d.text((LX + 100, cy - 30), n, font=pop(30, "Medium"), fill=INK)
    d.text((LX + 100, cy + 6), sub, font=pop(22, "Light"), fill=MUTED)
# food icons cropped from the export itself
icons = [("Market", 2417, 822), ("Brewery", 2334, 985), ("Bakery", 642, 1843), ("Coffee roaster", 3281, 1496)]
fy0 = PY + 80 + 3 * 92
d.text((LX + 100, fy0 - 30), "Food", font=pop(30, "Medium"), fill=INK)
for i, (n, x, y) in enumerate(icons):
    ic = src.crop((x - 36, y - 36, x + 36, y + 36)).resize((60, 60), Image.LANCZOS)
    m = Image.new("L", (60, 60), 0); ImageDraw.Draw(m).ellipse([2, 2, 58, 58], fill=255)
    cx = LX + 100 + i * 190
    poster.paste(ic, (cx, fy0 + 16), m)
    d.text((cx + 68, fy0 + 30), n, font=pop(22, "Light"), fill=MUTED)

# 3. how to read
TX = LX; TY = fy0 + 140
for i, l in enumerate(["Each source gets a plume for every wind direction. Its length shows how often the wind",
                       "blows that way. Illustrative, not an odour dispersion model."]):
    d.text((TX, TY + i * 34), l, font=pop(22, "Light"), fill=INK)

# scale bar (RD New)
L = 5000 / (RES / s)
bx0, by = S - 90 - L, PY + 6
for k in range(2):
    d.rectangle([bx0 + k * L / 2, by, bx0 + (k + 1) * L / 2, by + 10], fill=INK if k == 0 else PAPER, outline=INK, width=2)
for k, t in [(0, "0"), (1, "2.5"), (2, "5 km")]:
    tw_ = d.textlength(t.split()[0], font=pop(22))
    d.text((bx0 + k * L / 2 - tw_ / 2, by + 16), t, font=pop(22), fill=INK)

# ---- footer --------------------------------------------------------------------------------------
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(205, 200, 192), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 19: Smell  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: odour sources © OpenStreetMap contributors (ODbL)  ·  hourly wind KNMI station 344 Rotterdam (CC BY 4.0)  ·  "
       "Basemap © MapTiler © OpenStreetMap contributors  ·  RD New", font=pop(21, "Light"), fill=MUTED)
poster.save("follow_your_nose.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
print(mp.size, PY)
