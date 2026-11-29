"""Re-layout of the Duinpannen map: sand background, dune-lettering title, framed map, new footer."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter

SRC = "/mnt/user-data/uploads/4e0b5ab4-image.png"
OUT = "duinpannen_kaart_v2.png"
W = H = 3507
MAP_BOX = (0, 416, 3507, 3148)          # map area in the source image
SCALE_M, SCALE_PX = 200, 541             # source scale bar: 200 m = 541 px
FD = "/usr/share/fonts/truetype/google-fonts/"
INK = (78, 52, 26); INK_SOFT = (120, 88, 52); SAND = (239, 227, 200)

def font(name, size, var=None):
    f = ImageFont.truetype(FD + name, size)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

# ---- background: warm sand with fine grain and faint wind ripples
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
grain = gaussian_filter(rng.normal(0, 1, (H, W)).astype(np.float32), 0.8)
rip = np.sin(yy * 0.045 + 6 * np.sin(xx / 260.0) + 2 * np.sin(xx / 77.0)) ** 8
bg = np.array(SAND, np.float32) + grain[..., None] * 3.5 - rip[..., None] * np.array([5, 6, 7])
vig = np.clip(np.hypot(xx - W / 2, yy - H / 2) / (W * 0.75), 0, 1)[..., None]
bg = bg * (1 - 0.10 * vig)
canvas = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
d = ImageDraw.Draw(canvas)

# ---- map, scaled into a frame
src = Image.open(SRC).convert("RGB").crop(MAP_BOX)
margin = 120
mw = W - 2 * margin
s = mw / src.width
mh = int(src.height * s)
mapimg = src.resize((mw, mh), Image.LANCZOS)
mx, my = margin, 470
shadow = Image.new("L", (W, H), 0)
ImageDraw.Draw(shadow).rectangle([mx + 14, my + 18, mx + mw + 14, my + mh + 18], fill=150)
shadow = shadow.filter(ImageFilter.GaussianBlur(22))
canvas.paste(Image.new("RGBA", (W, H), (90, 60, 25, 255)), (0, 0), shadow)
canvas.paste(mapimg, (mx, my))
d = ImageDraw.Draw(canvas)
d.rectangle([mx - 2, my - 2, mx + mw + 1, my + mh + 1], outline=INK + (255,), width=5)
d.rectangle([mx - 16, my - 16, mx + mw + 15, my + mh + 15], outline=INK_SOFT + (200,), width=2)

# ---- title: dune lettering + subtitle
t = Image.open("duinpannen_title.png")
th = 300
t = t.resize((int(t.width * th / t.height), th), Image.LANCZOS)
# darker sand + thin brown outline so the title stands out on the sand background
ta = np.asarray(t, dtype=np.float32)
rgb, a = ta[..., :3] * 0.80, ta[..., 3]
outline = np.clip(gaussian_filter((a > 120).astype(np.float32), 2.2) * 2.5, 0, 1) * 255
o = np.zeros_like(ta); o[..., :3] = INK; o[..., 3] = np.maximum(outline * 0.85, 0)
ol = Image.fromarray(o.astype(np.uint8), "RGBA")
ta[..., :3] = rgb
t = Image.fromarray(np.clip(ta, 0, 255).astype(np.uint8), "RGBA")
canvas.alpha_composite(ol, (margin - 10, 40))
canvas.alpha_composite(t, (margin - 10, 40))
f_sub = font("Lora-Italic-Variable.ttf", 92, "Italic")
f_sub2 = font("Poppins-Light.ttf", 50)
sx = margin + t.width + 70
d.text((sx, 128), "in de Schoorlse Duinen", font=f_sub, fill=INK + (255,))

# ---- footer
fy = my + mh + 70
f_lab = font("Poppins-Medium.ttf", 46)
f_txt = font("Poppins-Light.ttf", 40)
f_small = font("Poppins-Light.ttf", 34)
f_fact_h = font("Lora-Variable.ttf", 52, "SemiBold")
f_fact = font("Lora-Variable.ttf", 42)

# legend: a small cluster of irregular hollow shapes, like the digitised duinpannen
def blob(cx, cy, r, seed, elong=1.0, rot=0.0, lobes=0.0, notch=0.0):
    g = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, 160, endpoint=False)
    rr = np.ones_like(th)
    for k in range(2, 7):                                 # low-frequency wobble
        rr += g.normal(0, 0.10 / k ** 0.6) * np.cos(k * th + g.uniform(0, 2 * np.pi))
    rr += lobes * np.cos(3 * th + 0.6)                    # lobed outline
    rr -= notch * np.exp(-((th - 1.2) % (2 * np.pi) - np.pi) ** 2 * 3)  # bite (horseshoe-like)
    x = rr * np.cos(th) * elong; y = rr * np.sin(th)
    c, s_ = np.cos(rot), np.sin(rot)
    return [(cx + r * (c * a - s_ * b), cy + r * (s_ * a + c * b)) for a, b in zip(x, y)]

def dashed(dr, pts, col, w=3, dash=7, gap=6):
    pts = pts + [pts[0]]
    acc, on = 0.0, True
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = np.hypot(x1 - x0, y1 - y0)
        if on: dr.line([(x0, y0), (x1, y1)], fill=col, width=w)
        acc += seg
        if acc > (dash if on else gap): acc, on = 0.0, not on

lx, ly = margin + 10, fy + 20
shapes = [((lx + 55, ly + 40), 40, 11, 1.35, 0.3, 0.0, 0.0, (155, 120, 220)),
          ((lx + 150, ly + 30), 30, 12, 1.0, 0.0, 0.18, 0.0, (110, 200, 120)),
          ((lx + 205, ly + 92), 28, 13, 1.6, -0.5, 0.0, 0.0, (230, 140, 110)),
          ((lx + 95, ly + 112), 30, 14, 1.1, 0.0, 0.0, 0.55, (225, 140, 200)),
          ((lx + 18, ly + 118), 18, 15, 1.2, 0.8, 0.0, 0.0, (120, 180, 230))]
layer = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
for (cx, cy), r, seed, el, rot, lob, notch, c in shapes:
    pts = blob(cx, cy, r, seed, el, rot, lob, notch)
    ld.polygon(pts, fill=c + (175,))
    dashed(ld, pts, (95, 95, 95, 230))
canvas.alpha_composite(layer); d = ImageDraw.Draw(canvas)
d.text((lx + 270, ly + 45), "Duinpan", font=f_lab, fill=INK + (255,))

# fact box in the middle
fact = ["Koude lucht zakt naar de bodem van de pan. Bij heldere,",
        "windstille nachten kan het er 10–15 °C kouder zijn dan",
        "in de omgeving; zelfs midden in de zomer kan het vriezen."]
bw = 80 + max(d.textlength(l, font=f_fact) for l in fact)
bx0 = (W - bw) / 2; bx1 = bx0 + bw
d.rounded_rectangle([bx0, fy, bx1, fy + 280], radius=22, fill=(255, 250, 238, 200), outline=INK_SOFT + (160,), width=3)
d.text((bx0 + 40, fy + 26), "Koudekommen", font=f_fact_h, fill=INK + (255,))
for i, line in enumerate(fact):
    d.text((bx0 + 40, fy + 96 + i * 50), line, font=f_fact, fill=INK + (255,))

# optional "made with QGIS" logo at the far right (if supplied); shift arrow + scale bar left
import os
LOGO = "made_with_qgis.png"
logo, shift = None, 0
if os.path.exists(LOGO):
    logo = Image.open(LOGO).convert("RGBA")
    lh = 170
    logo = logo.resize((int(logo.width * lh / logo.height), lh), Image.LANCZOS)
    shift = logo.width + 80

# north arrow + scale bar on the right
nx, ny = W - margin - 760 - shift, fy + 15
d.polygon([(nx + 40, ny), (nx, ny + 150), (nx + 40, ny + 115)], fill=INK + (255,))
d.polygon([(nx + 40, ny), (nx + 80, ny + 150), (nx + 40, ny + 115)], fill=SAND + (255,), outline=INK + (255,))
d.line([(nx + 40, ny), (nx + 80, ny + 150)], fill=INK + (255,), width=3)
d.text((nx + 40 - d.textlength("N", font=f_lab) / 2, ny + 158), "N", font=f_lab, fill=INK + (255,))

sb_px = SCALE_PX * s / 2                  # 100 m
sbx, sby = W - margin - 90 - sb_px - shift, fy + 140
for k in range(4):                         # alternating 50 m blocks
    x0 = sbx + k * sb_px / 4
    d.rectangle([x0, sby, x0 + sb_px / 4, sby + 22], fill=(INK if k % 2 == 0 else SAND) + (255,), outline=INK + (255,), width=3)
for k, v in enumerate([0, 50, 100]):
    lab = str(v); tw = d.textlength(lab, font=f_txt)
    d.text((sbx + k * sb_px / 2 - tw / 2, sby - 62), lab, font=f_txt, fill=INK + (255,))
d.text((sbx + sb_px + 22, sby - 18), "m", font=f_txt, fill=INK + (255,))

# credits line
cy = H - 95
left = "#30DayMapChallenge 2026 · Day 3: Polygons · Kaart: Hans van der Kwast, Pieter Bliek, Yonas Asfaha en Kornika Bhattacharya"
right = "Achtergrond: © MapTiler, © OpenStreetMap-bijdragers, AHN DTM"
d.line([(margin, cy - 22), (W - margin, cy - 22)], fill=INK_SOFT + (150,), width=2)
d.text((margin, cy), left, font=f_small, fill=INK_SOFT + (255,))
d.text((W - margin - d.textlength(right, font=f_small), cy), right, font=f_small, fill=INK_SOFT + (255,))

if logo is not None:
    canvas.alpha_composite(logo, (int(W - margin - logo.width), int(fy + 55)))
canvas.convert("RGB").save(OUT, optimize=True)
canvas.convert("RGB").resize((1400, 1400), Image.LANCZOS).save("v2_preview.jpg", quality=88)
print("saved", OUT, "map", mw, mh, "footer y", fy)
