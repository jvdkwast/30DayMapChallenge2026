"""Day 4 poster: traditional windmills vs modern wind turbines (heat maps)."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

SRC = "/mnt/user-data/uploads/e6636bce-image.png"
CROP = (1351, 180, 3911, 2740)              # square around the Netherlands in the source
OUT = "old_mills_new_winds.png"
W = H = 3507
FD = "/usr/share/fonts/truetype/google-fonts/"
ORANGE = (214, 104, 40); BLUE = (40, 104, 176); INK = (44, 52, 64); SOFT = (100, 110, 124)

def font(name, size, var=None):
    f = ImageFont.truetype(FD + name, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

# ---- background: airy sky gradient with faint wind streamlines
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
top, bottom = np.array([238, 243, 248]), np.array([247, 245, 241])
bg = top * (1 - yy[..., None] / H) + bottom * (yy[..., None] / H)
canvas = Image.fromarray(bg.astype(np.uint8), "RGB").convert("RGBA")
streams = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(streams)
rng = np.random.default_rng(11)
for k in range(46):                                   # gentle south-westerly wind lines
    y0 = rng.uniform(-300, H); amp = rng.uniform(20, 70); ph = rng.uniform(0, 6.28)
    pts = [(x, y0 - 0.18 * x + amp * np.sin(x / 420 + ph)) for x in range(0, W + 40, 40)]
    sd.line(pts, fill=(150, 170, 195, int(rng.uniform(18, 40))), width=int(rng.uniform(3, 6)))
canvas.alpha_composite(streams)
d = ImageDraw.Draw(canvas)

# ---- map
src = Image.open("map_square.png").convert("RGB")
M = 2720
s = M / src.width
mapimg = src.resize((M, M), Image.LANCZOS)
mx, my = (W - M) // 2, 560
sh = Image.new("L", (W, H), 0)
ImageDraw.Draw(sh).rectangle([mx + 12, my + 16, mx + M + 12, my + M + 16], fill=120)
sh = sh.filter(ImageFilter.GaussianBlur(22))
canvas.paste(Image.new("RGBA", (W, H), (60, 70, 90, 255)), (0, 0), sh)
canvas.paste(mapimg, (mx, my))
d = ImageDraw.Draw(canvas)
d.rectangle([mx - 2, my - 2, mx + M + 1, my + M + 1], outline=INK + (255,), width=4)

# ---- simple pictograms (drawn, generic)
def trad_mill(dr, cx, cy, h, col):
    w0, w1 = h * 0.42, h * 0.24
    dr.polygon([(cx - w0 / 2, cy + h / 2), (cx + w0 / 2, cy + h / 2), (cx + w1 / 2, cy - h * 0.18), (cx - w1 / 2, cy - h * 0.18)], fill=col)
    dr.pieslice([cx - w1 * 0.65, cy - h * 0.36, cx + w1 * 0.65, cy - h * 0.06], 180, 360, fill=col)
    hub = (cx, cy - h * 0.24); L = h * 0.62
    for ang in (35, 125, 215, 305):
        a = np.deg2rad(ang); ex, ey = hub[0] + L * np.cos(a), hub[1] + L * np.sin(a)
        dr.line([hub, (ex, ey)], fill=col, width=max(3, int(h * 0.025)))
        px, py = -np.sin(a), np.cos(a)                 # sail frame on one side of the stock
        q0 = (hub[0] + 0.25 * L * np.cos(a), hub[1] + 0.25 * L * np.sin(a))
        sw = h * 0.10
        dr.polygon([q0, (ex, ey), (ex + sw * px, ey + sw * py), (q0[0] + sw * px, q0[1] + sw * py)], outline=col, width=max(2, int(h * 0.015)))
    dr.ellipse([hub[0] - h * 0.03, hub[1] - h * 0.03, hub[0] + h * 0.03, hub[1] + h * 0.03], fill=col)

def turbine(dr, cx, cy, h, col):
    base, top_ = (cx, cy + h / 2), (cx, cy - h * 0.25)
    dr.polygon([(cx - h * 0.025, base[1]), (cx + h * 0.025, base[1]), (cx + h * 0.012, top_[1]), (cx - h * 0.012, top_[1])], fill=col)
    L = h * 0.45
    for ang in (-90, 30, 150):
        a = np.deg2rad(ang + 12); ex, ey = top_[0] + L * np.cos(a), top_[1] + L * np.sin(a)
        nx, ny = -np.sin(a) * h * 0.028, np.cos(a) * h * 0.028
        dr.polygon([top_, (top_[0] + nx, top_[1] + ny), (ex, ey)], fill=col)
    dr.ellipse([top_[0] - h * 0.03, top_[1] - h * 0.03, top_[0] + h * 0.03, top_[1] + h * 0.03], fill=col)

# ---- title
f_title = font("Lora-Variable.ttf", 190, "Bold")
f_sub = font("Poppins-Light.ttf", 56)
t1, t2, t3 = "Old Mills", ",  ", "New Winds"
w1, w2, w3 = (d.textlength(t, font=f_title) for t in (t1, t2, t3))
tx = (W - (w1 + w2 + w3)) / 2; ty = 110
d.text((tx, ty), t1, font=f_title, fill=ORANGE + (255,))
d.text((tx + w1, ty), t2, font=f_title, fill=INK + (255,))
d.text((tx + w1 + w2, ty), t3, font=f_title, fill=BLUE + (255,))
trad_mill(d, tx - 190, ty + 120, 250, ORANGE + (255,))
turbine(d, tx + w1 + w2 + w3 + 170, ty + 95, 300, BLUE + (255,))
sub = "Where the Netherlands catches the wind: traditional windmills versus modern wind turbines"
d.text(((W - d.textlength(sub, font=f_sub)) / 2, ty + 280), sub, font=f_sub, fill=SOFT + (255,))

# ---- a few city names (RD New coordinates -> source px -> poster)
PX, X0, Y0 = 127.77790207674052, -190438.75304896163, 648540.9371633505
CITIES = [("Amsterdam", 121500, 487300, (22, -8)), ("Rotterdam", 92500, 437500, (-24, -52, "r")),
          ("Utrecht", 136700, 455900, (22, -8)), ("Groningen", 233800, 582000, (22, -8)),
          ("Leeuwarden", 182000, 579000, (22, -8)), ("Zwolle", 203000, 503000, (22, -8)),
          ("Arnhem", 191000, 444000, (22, -8)), ("Eindhoven", 161000, 383000, (22, -8)),
          ("Enschede", 258000, 471000, (22, -8)), ("Middelburg", 31500, 392500, (22, -8))]
f_city = font("Lora-Italic-Variable.ttf", 42, "Italic")
cl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
for name, x, y, off in CITIES:
    sx, sy = (x - X0) / PX - CROP[0], (Y0 - y) / PX - CROP[1]
    if not (0 <= sx < src.width and 0 <= sy < src.height): continue
    px, py = mx + sx * s, my + sy * s
    cd.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(90, 96, 108, 230))
    tw = cd.textlength(name, font=f_city)
    tx0 = px + off[0] if len(off) == 2 else px + off[0] - tw
    for ddx in (-3, 0, 3):
        for ddy in (-3, 0, 3):
            cd.text((tx0 + ddx, py + off[1] - 20 + ddy), name, font=f_city, fill=(255, 255, 255, 200))
    cd.text((tx0, py + off[1] - 20), name, font=f_city, fill=(80, 86, 98, 255))
canvas.alpha_composite(cl); d = ImageDraw.Draw(canvas)

# ---- hotspot labels (source-crop pixel coordinates -> poster)
f_lab = font("Poppins-Medium.ttf", 44)
def P(x, y): return mx + x * s, my + y * s
LABELS = [  # (x, y) in crop px, label, colour, label offset (dx, dy), anchor side
    ((1045, 996), "Zaanse Schans", ORANGE, (-360, -60)),
    ((1009, 850), "Schermer", ORANGE, (-330, -40)),
    ((899, 1244), "Polders around Leiden", ORANGE, (-330, 150)),
    ((953, 1508), "Kinderdijk", ORANGE, (-340, 110)),
    ((1389, 1080), "Flevoland", BLUE, (260, 120)),
    ((1289, 540), "Windpark Fryslân", BLUE, (150, -150)),
    ((1469, 720), "Noordoostpolder", BLUE, (230, -20)),
    ((2099, 140), "Eemshaven", BLUE, (-150, -80)),
]
lab_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lab_layer)
for (x, y), txt, col, (dx, dy) in LABELS:
    px, py = P(x, y); lx, ly = px + dx, py + dy
    tw = ld.textlength(txt, font=f_lab)
    tx0 = lx if dx > 0 else lx - tw
    ld.line([(px, py), (lx, ly + 28)], fill=INK + (200,), width=3)
    ld.ellipse([px - 9, py - 9, px + 9, py + 9], outline=INK + (230,), width=3)
    ld.rounded_rectangle([tx0 - 16, ly - 6, tx0 + tw + 16, ly + 62], radius=12, fill=(255, 255, 255, 215), outline=col + (230,), width=3)
    ld.text((tx0, ly), txt, font=f_lab, fill=col + (255,))
canvas.alpha_composite(lab_layer); d = ImageDraw.Draw(canvas)

# ---- legend in the North Sea (top-left of map)
lx0, ly0 = mx + 70, my + 70
lw, lh = 860, 420
d.rounded_rectangle([lx0, ly0, lx0 + lw, ly0 + lh], radius=22, fill=(255, 255, 255, 225), outline=INK + (120,), width=2)
f_lh = font("Lora-Variable.ttf", 54, "SemiBold"); f_lt = font("Poppins-Light.ttf", 36); f_lm = font("Poppins-Medium.ttf", 38)
d.text((lx0 + 40, ly0 + 30), "Density of mills", font=f_lh, fill=INK + (255,))
bx0, bx1, by = lx0 + 40, lx0 + lw - 40, ly0 + 150
for i in range(int(bx1 - bx0)):                       # diverging colour bar
    t = i / (bx1 - bx0)
    if t < 0.5: c = np.array(BLUE) * (1 - t * 2) + np.array([240, 240, 240]) * (t * 2)
    else: c = np.array([240, 240, 240]) * (1 - (t - 0.5) * 2) + np.array(ORANGE) * ((t - 0.5) * 2)
    d.line([(bx0 + i, by), (bx0 + i, by + 44)], fill=tuple(int(v) for v in c) + (255,))
d.rectangle([bx0, by, bx1, by + 44], outline=INK + (160,), width=2)
d.text((bx0, by + 62), "Modern turbines", font=f_lm, fill=BLUE + (255,))
tr = "Traditional mills"
d.text((bx1 - d.textlength(tr, font=f_lm), by + 62), tr, font=f_lm, fill=ORANGE + (255,))
d.text((bx0, by + 130), "Heat maps (kernel density); stronger colour", font=f_lt, fill=SOFT + (255,))
d.text((bx0, by + 176), "means more mills or turbines close together.", font=f_lt, fill=SOFT + (255,))

# ---- footer
f_ft = font("Poppins-Light.ttf", 38)
fy = my + M + 40
left = "#30DayMapChallenge 2026 · Day 4: Clusters · Map: Hans van der Kwast"
right = "Data: © OpenStreetMap contributors · Country boundary: CBS Wijk- en buurtkaart 2025"
d.text((mx, fy), left, font=f_ft, fill=SOFT + (255,))
d.text((mx, fy + 52), right, font=f_ft, fill=SOFT + (255,))

canvas.convert("RGB").save(OUT, optimize=True)
canvas.convert("RGB").resize((1609, 1420), Image.LANCZOS).save("preview.jpg", quality=88)
print("saved", OUT)
