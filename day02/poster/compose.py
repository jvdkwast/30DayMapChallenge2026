"""Compose 4 drainage maps into one square poster for #30DayMapChallenge Day 2 (Lines)."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

UP = "/mnt/user-data/uploads/"
import json
PANELS = [  # key (panel_<key>.png from render_panels.py), place, region, pattern
    ("taranaki", "Mount Taranaki", "New Zealand", "RADIAL"),
    ("ngorongoro", "Ngorongoro Crater", "Tanzania", "CENTRIPETAL"),
    ("valley", "Valley and Ridge", "Pennsylvania, USA", "TRELLIS"),
    ("yanan", "Loess Plateau near Yan'an", "China", "DENDRITIC"),
]
STATS = json.load(open("stats.json")); EXT = json.load(open("extents.json"))
OUT = sys.argv[1] if len(sys.argv) > 1 else "fingerprints_of_water.png"

W = 4000
TOP, P, GAP = 590, 1580, 90
X0 = (W - 2 * P - GAP) // 2
BG0, BG1 = np.array([4, 14, 26]), np.array([12, 36, 56])
LINE = np.array([215, 244, 255]); THIN = np.array([70, 150, 205]); GLOW = np.array([40, 160, 220])
BRASS = (206, 172, 98); BRASS_DIM = (150, 125, 75)
FD = "/usr/share/fonts/truetype/google-fonts/"

def font(name, size, var=None):
    f = ImageFont.truetype(FD + name, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

# ---------- background: radial gradient + faint topographic contours ----------
yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
r = np.sqrt((xx - W / 2) ** 2 + (yy - W * 0.42) ** 2) / (W * 0.75)
t = np.clip(r, 0, 1)[..., None]
bg = BG1 * (1 - t) + BG0 * t

rng = np.random.default_rng(7)
small = gaussian_filter(rng.standard_normal((250, 250)), 18)
small = (small - small.min()) / (small.max() - small.min())
field = np.array(Image.fromarray((small * 65535).astype(np.uint16)).resize((W, W), Image.BICUBIC), dtype=np.float32) / 65535
k = field * 34
d = np.abs(k - np.round(k))                       # distance to nearest contour level
gx, gy = np.gradient(k)
px = d / (np.hypot(gx, gy) + 1e-6)                # distance in pixels
cont = np.clip(1.6 - px, 0, 1)
index = (np.round(k) % 5 == 0)                    # every 5th contour slightly stronger
a = cont * np.where(index, 0.16, 0.07)
bg = bg * (1 - a[..., None]) + np.array([110, 170, 200]) * a[..., None]
canvas = Image.fromarray(bg.astype(np.uint8), "RGB")

# ---------- panels ----------
def recolor(path, size):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    alpha = np.clip((255 - arr[..., 0]) / 224, 0, 1)          # blue (R~31) and black -> 1, white -> 0
    a = Image.fromarray((alpha * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
    a = np.asarray(a, dtype=np.float32) / 255
    a = np.clip(a * 1.3, 0, 1) ** 0.85                          # keep thin order-1 lines visible
    thick = np.clip(gaussian_filter(a, 1.6) * 2.2 - 0.35, 0, 1)  # ~1 on main stems, ~0 on order-1 rills
    glow = (gaussian_filter(a * thick, 7) * 2.2 + gaussian_filter(a, 2.5) * 0.35)
    base = np.zeros((size, size, 3), np.float32) + np.array([5, 17, 30])
    yy, xx = np.mgrid[0:size, 0:size]
    vig = np.clip(np.hypot(xx - size / 2, yy - size / 2) / (size * 0.72), 0, 1)[..., None]
    base = base * (1 - vig * 0.6)
    g = np.clip(glow, 0, 1)[..., None]
    base = base * (1 - g * 0.55) + GLOW * g * 0.55
    col = THIN * (1 - thick[..., None]) + LINE * thick[..., None]
    al = (a * (0.62 + 0.38 * thick))[..., None]
    base = base * (1 - al) + col * al
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")

draw = ImageDraw.Draw(canvas, "RGBA")
f_place = font("Lora-Variable.ttf", 70, "SemiBold")
f_region = font("Lora-Italic-Variable.ttf", 46, "Italic")
f_pat = font("Poppins-Light.ttf", 34)

def spaced(d, xy, text, f, fill, spacing):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill)
        x += d.textlength(ch, font=f) + spacing
    return x

def frame(d, x, y, s):
    d.rectangle([x - 16, y - 16, x + s + 15, y + s + 15], outline=BRASS_DIM + (255,), width=2)
    d.rectangle([x - 3, y - 3, x + s + 2, y + s + 2], outline=BRASS + (255,), width=5)
    L = 56                                                       # corner brackets
    for cx, cy, sx, sy in [(x - 26, y - 26, 1, 1), (x + s + 25, y - 26, -1, 1),
                           (x - 26, y + s + 25, 1, -1), (x + s + 25, y + s + 25, -1, -1)]:
        d.line([(cx, cy), (cx + sx * L, cy)], fill=BRASS + (255,), width=5)
        d.line([(cx, cy), (cx, cy + sy * L)], fill=BRASS + (255,), width=5)

f_small = font("Poppins-Light.ttf", 28)
f_stat = font("Lora-Variable.ttf", 40, "SemiBold")

def scalebar(d, x, y, s, width_m):
    mpp = width_m / s
    nice = [500, 1000, 2000, 5000, 10000, 20000, 50000]
    L = min(nice, key=lambda v: abs(v / mpp - s * 0.2))
    lp = L / mpp
    bx1 = x + s - 70; bx0 = bx1 - lp; by = y + s - 70
    d.rounded_rectangle([bx0 - 30, by - 70, bx1 + 30, by + 32], radius=12, fill=(5, 16, 28, 215))
    d.line([(bx0, by), (bx1, by)], fill=BRASS + (255,), width=4)
    for k in range(3):
        xx = bx0 + lp * k / 2
        d.line([(xx, by - (14 if k % 2 == 0 else 9)), (xx, by)], fill=BRASS + (255,), width=3)
    for k, v in enumerate([0, L / 2, L]):
        lab = (f"{v/1000:g}" if L >= 1000 else f"{v:g}") + (" km" if k == 2 and L >= 1000 else (" m" if k == 2 else ""))
        tw = d.textlength(lab, font=f_small)
        d.text((bx0 + lp * k / 2 - (tw / 2 if k < 2 else tw - 8), by - 56), lab, font=f_small, fill=(200, 225, 238, 255))

NMAX = max(max(v["counts"].values()) for v in STATS.values())
def stats_box(d, x, y, s, st):
    counts = {int(k): v for k, v in st["counts"].items()}
    bw, gap, H = 26, 10, 120
    n = max(counts)
    rb_txt = f"Rb {st['rb']:.1f}"
    w = max(n * (bw + gap) - gap, d.textlength(rb_txt, font=f_stat) + 22 + d.textlength("bifurcation ratio", font=f_small))
    bx, by = x + 70, y + s - 70                       # bottom-left anchor of bars
    d.rounded_rectangle([bx - 30, by - H - 150, bx + w + 30, by + 62], radius=12, fill=(5, 16, 28, 215))
    d.text((bx, by - H - 132), rb_txt, font=f_stat, fill=(236, 246, 252, 255))
    d.text((bx + d.textlength(rb_txt, font=f_stat) + 22, by - H - 118), "bifurcation ratio", font=f_small, fill=(170, 205, 225, 255))
    for o in range(1, n + 1):
        c = counts.get(o, 0)
        h = H * np.log10(max(c, 1) + 1) / np.log10(NMAX + 1)
        t = (o - 1) / 7
        col = tuple(int(v) for v in (np.array([62, 140, 196]) * (1 - t) + np.array([235, 251, 255]) * t)) + (255,)
        xx = bx + (o - 1) * (bw + gap)
        d.rectangle([xx, by - h, xx + bw, by], fill=col)
        lab = str(o); d.text((xx + bw / 2 - d.textlength(lab, font=f_small) / 2, by + 10), lab, font=f_small, fill=(170, 205, 225, 255))

for i, (fn, place, region, pattern) in enumerate(PANELS):
    x = X0 + (i % 2) * (P + GAP)
    y = TOP + (i // 2) * (P + GAP)
    panel = Image.open(f"panel_{fn}.png").convert("RGB").resize((P, P), Image.LANCZOS)
    canvas.paste(panel, (x, y))
    frame(draw, x, y, P)
    tx, ty = x + 70, y + 62
    bw = max(draw.textlength(place, font=f_place), draw.textlength(region, font=f_region)) + 2 * 46
    draw.rounded_rectangle([tx - 46, ty - 36, tx - 46 + bw, ty + 245], radius=14,
                           fill=(5, 16, 28, 228), outline=BRASS + (170,), width=2)
    spaced(draw, (tx, ty), pattern, f_pat, BRASS + (255,), 9)
    draw.line([(tx, ty + 56), (tx + 120, ty + 56)], fill=BRASS + (200,), width=3)
    draw.text((tx, ty + 70), place, font=f_place, fill=(236, 246, 252, 255))
    draw.text((tx + 2, ty + 160), region, font=f_region, fill=(170, 205, 225, 255))
    scalebar(draw, x, y, P, (EXT[fn]["xmax"] - EXT[fn]["xmin"]))

# ---------- title ----------
f_title = font("Lora-Variable.ttf", 205, "Bold")
f_title_it = font("Lora-Italic-Variable.ttf", 205, "Bold Italic")
f_sub = font("Poppins-Light.ttf", 50)
part1, part2 = "Fingerprints of ", "Water"
w1 = draw.textlength(part1, font=f_title); w2 = draw.textlength(part2, font=f_title_it)
tx = (W - w1 - w2) / 2; ty = 115
# soft glow behind the title
glow = Image.new("L", (W, 420), 0); gd = ImageDraw.Draw(glow)
gd.text((tx, ty - 60), part1, font=f_title, fill=255); gd.text((tx + w1, ty - 60), part2, font=f_title_it, fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(28))
canvas.paste(Image.new("RGB", (W, 420), tuple(int(c) for c in GLOW)), (0, 60), glow.point(lambda v: int(v * 0.55)))
draw = ImageDraw.Draw(canvas, "RGBA")
draw.text((tx, ty), part1, font=f_title, fill=(240, 247, 252, 255))
draw.text((tx + w1, ty), part2, font=f_title_it, fill=tuple(int(c) for c in LINE) + (255,))
sub = "Four landscapes, four drainage patterns  ·  stream networks derived from elevation, line width and brightness by Strahler order"
sw = draw.textlength(sub, font=f_sub)
draw.text(((W - sw) / 2, ty + 268), sub, font=f_sub, fill=(170, 205, 225, 255))
# ornament under subtitle
cy = ty + 375
draw.line([(W / 2 - 420, cy), (W / 2 - 40, cy)], fill=BRASS + (220,), width=3)
draw.line([(W / 2 + 40, cy), (W / 2 + 420, cy)], fill=BRASS + (220,), width=3)
draw.ellipse([W / 2 - 12, cy - 12, W / 2 + 12, cy + 12], outline=BRASS + (255,), width=3)

# ---------- footer ----------
f_foot = font("Poppins-Light.ttf", 38)
fy = TOP + 2 * P + GAP + 42
FOOT = (170, 205, 225, 255)
left = ["#30DayMapChallenge 2026  ·  Day 2: Lines", "DEM: SRTM 30 m (NASA/USGS)"]
right = ["Hans van der Kwast  ·  Made with QGIS native hydrology tools", "Finishing touches with Claude"]
xr = X0 + 2 * P + GAP + 30
for k in range(2):
    draw.text((X0 - 30, fy + k * 50), left[k], font=f_foot, fill=FOOT)
    draw.text((xr - draw.textlength(right[k], font=f_foot), fy + k * 50), right[k], font=f_foot, fill=FOOT)

canvas.save(OUT, optimize=True)
canvas.resize((1600, 1600), Image.LANCZOS).save(OUT.replace(".png", "_preview.jpg"), quality=88)
print("saved", OUT, canvas.size)
