import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
exec(open("/home/claude/day27p/helpers_src.py").read())     # fonts, ss_text (uses global poster), utm()

S = 2400
U = "/mnt/user-data/uploads/"
LOMA = "/usr/share/fonts/opentype/tlwg/Loma.otf"
PGW = (6.41212474497231089, 485474.35150102007901296, 2088996.79393762745894492)
src = Image.open(U + "b1edcdf8-image.png").convert("RGB")
SC = S / src.width
poster = src.resize((S, S), Image.LANCZOS)
d = ImageDraw.Draw(poster)

def P(lon, lat):
    X, Y = utm(lon, lat, zone=47)
    return (X - PGW[1]) / PGW[0] * SC, (PGW[2] - Y) / PGW[0] * SC

LIGHT = (236, 232, 245); SOFT = (178, 172, 200); DARK = (5, 4, 10)

def glow_text(xy, text, font, fill, glow, radius=16, strength=2):
    """text with a soft coloured glow behind it"""
    tw = int(d.textlength(text, font=font)) + 4 * radius; th = font.size * 2 + 4 * radius
    lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((2 * radius, radius), text, font=font, fill=glow + (255,))
    g = lay.filter(ImageFilter.GaussianBlur(radius))
    for _ in range(strength): poster.paste(g, (int(xy[0] - 2 * radius), int(xy[1] - radius)), g)
    d.text(xy, text, font=font, fill=fill)

def glow_dot(xy, col, r=22):
    yy, xx = np.mgrid[-2 * r:2 * r + 1, -2 * r:2 * r + 1]
    rr = np.hypot(xx, yy) / (2 * r)
    a = np.clip(1 - rr, 0, 1) ** 2.2
    arr = np.zeros(rr.shape + (4,), np.uint8)
    core = np.clip(1 - np.hypot(xx, yy) / (0.35 * r), 0, 1)
    for i in range(3): arr[..., i] = np.clip(col[i] + (255 - col[i]) * core * 0.6, 0, 255)
    arr[..., 3] = np.clip(a * 255, 0, 255)
    im = Image.fromarray(arr, "RGBA"); poster.paste(im, (int(xy[0] - 2 * r), int(xy[1] - 2 * r)), im)

# ------------------------------------------------------------------ soft dark bands for legibility (top, bottom)
for y0, y1, top in ((0, 420, True), (S - 230, S, False)):
    h = y1 - y0
    a = np.linspace(200, 0, h) if top else np.linspace(0, 225, h)
    band = np.zeros((h, S, 4), np.uint8); band[..., :3] = DARK; band[..., 3] = a[:, None].astype(np.uint8)
    b = Image.fromarray(band, "RGBA"); poster.paste(b, (0, y0), b)

# ------------------------------------------------------------------ title
# title: "Where all lights" glows letter by letter in the category colours; "merge" is three coloured
# copies of the word added together like light, so they merge to white in the middle
TF = lora(124)
PAL = ["#ffb43a", "#ff3b30", "#ff4fd8", "#7f6bff", "#2fe37a", "#36d6ff"]
def add_light(img_rgb):                                       # additive paste onto the poster
    base = np.asarray(poster).astype(int); add = np.asarray(img_rgb).astype(int)
    poster.paste(Image.fromarray(np.clip(base + add, 0, 255).astype(np.uint8)))
x, y = 90, 62
W_, H_ = S, 260
k = 0
for ch in "Where all lights ":
    if ch == " ":
        x += d.textlength(" ", font=TF); continue
    col = hx(PAL[k % len(PAL)]); k += 1
    lay = Image.new("RGB", (W_, H_), (0, 0, 0))
    ImageDraw.Draw(lay).text((x, y), ch, font=TF, fill=col)
    glow = lay.filter(ImageFilter.GaussianBlur(14))
    full = Image.new("RGB", poster.size, (0, 0, 0)); full.paste(glow, (0, 0))
    add_light(full)
    core = Image.new("RGB", poster.size, (0, 0, 0))
    ImageDraw.Draw(core).text((x, y), ch, font=TF, fill=tuple(int(c * 0.75 + 255 * 0.25) for c in col))
    add_light(core)
    x += d.textlength(ch, font=TF)
# "merge": gold, magenta-violet and cyan copies, slightly offset, added together
for col, (dx, dy) in [((255, 150, 40), (-4, -2)), ((150, 70, 255), (4, 2)), ((40, 230, 210), (0, 4))]:
    lay = Image.new("RGB", poster.size, (0, 0, 0))
    ImageDraw.Draw(lay).text((x + dx, y + dy), "merge", font=TF, fill=col)
    add_light(lay.filter(ImageFilter.GaussianBlur(16))); add_light(lay)
ss_text((94, 246), "The spiritual places of Chiang Mai as light. Every temple, shrine, church, mosque", 30, "Light", fill=LIGHT)
ss_text((94, 290), "and place of meditation in OpenStreetMap glows in its own colour.", 30, "Light", fill=LIGHT)
d.text((94, 330), "เชียงใหม่", font=ImageFont.truetype(LOMA, 34), fill=(214, 190, 150))
ss_text((94 + d.textlength("เชียงใหม่", font=ImageFont.truetype(LOMA, 34)) + 16, 336), "·  Chiang Mai, Thailand", 26, "Light", fill=SOFT)

# ------------------------------------------------------------------ map labels
# Doi Suthep (mountain)
mx, my = P(98.888, 18.828)
ss_text((mx, my), "D O I   S U T H E P", 30, "LightItalic", fill=(190, 180, 255), anchor="mm", stroke=5, stroke_fill=DARK)
ss_text((mx, my + 36), "sacred mountain  ·  1,676 m", 20, "Light", fill=(150, 144, 190), anchor="mm", stroke=4, stroke_fill=DARK)
# Wat Phra That Doi Suthep
tx, ty = P(98.9216, 18.8048)
d.ellipse((tx - 30, ty - 30, tx + 30, ty + 30), outline=(255, 210, 130), width=2)
lx, ly = tx - 60, ty + 70
d.line([(tx - 22, ty + 22), (lx + 10, ly - 14)], fill=(255, 210, 130), width=2)
ss_text((lx, ly), "Wat Phra That Doi Suthep", 24, "Medium", fill=(255, 226, 170), anchor="ra", stroke=5, stroke_fill=DARK)
lom = ImageFont.truetype(LOMA, 24)
d.text((lx - d.textlength("วัดพระธาตุดอยสุเทพ", font=lom), ly + 34), "วัดพระธาตุดอยสุเทพ", font=lom, fill=(220, 196, 150),
       stroke_width=4, stroke_fill=DARK)
# old city
ox_, oy_ = P(98.9860, 18.7962)
pill = Image.new("RGBA", (170, 40), (5, 4, 10, 215)); poster.paste(pill, (int(ox_ - 85), int(oy_ - 58)), pill)
ss_text((ox_, oy_ - 50), "OLD CITY", 21, "Bold", fill=(255, 214, 140), anchor="ma", track=4)
# Mae Ping
rx, ry = P(98.9935, 18.858)
ss_text((rx - 16, ry), "Mae Ping", 26, "LightItalic", fill=(130, 190, 235), anchor="rm", stroke=5, stroke_fill=DARK)
# where all lights merge: callout from the multi-faith quarter by the river
qx, qy = P(99.0015, 18.7885)
ax, ay = 1720, 560
d.line([(qx + 14, qy - 14), (ax, ay + 10)], fill=DARK, width=6); d.line([(qx + 14, qy - 14), (ax, ay + 10)], fill=(255, 255, 255), width=2)
d.ellipse((qx - 18, qy - 18, qx + 18, qy + 18), outline=DARK, width=6); d.ellipse((qx - 18, qy - 18, qx + 18, qy + 18), outline=(255, 255, 255), width=2)
for i, (t, sz, w, col) in enumerate([("The old trading quarter by the Ping", 24, "Medium", LIGHT),
                                     ("Chinese shrines, mosques, churches and temples", 21, "Light", SOFT),
                                     ("side by side: their light adds up to white", 21, "Light", SOFT)]):
    ss_text((ax - 10, ay - 96 + i * 32), t, sz, w, fill=col, anchor="la", stroke=4, stroke_fill=DARK)

# ------------------------------------------------------------------ legend
CATS = [("#ffb43a", "Buddhist temples"), ("#ff3b30", "Chinese shrines & temples"),
        ("#ff4fd8", "Other faiths: Hindu, Sikh & unspecified"), ("#7f6bff", "Churches"),
        ("#2fe37a", "Mosques"), ("#36d6ff", "Mind & wellness: meditation, yoga, tarot")]
LX, LY = 96, 1500
ss_text((LX, LY), "ONE PLACE, ONE LIGHT", 22, "Medium", fill=SOFT, track=4)
for i, (c, t) in enumerate(CATS):
    y = LY + 62 + i * 46
    glow_dot((LX + 22, y + 14), hx(c), r=13)
    ss_text((LX + 62, y), t, 23, "Regular", fill=LIGHT, stroke=4, stroke_fill=DARK)
sy = LY + 62 + len(CATS) * 46 + 14                     # spirit-house star
cxs, cys, R = LX + 22, sy + 14, 13
pts = []
for i in range(8):
    rr = R if i % 2 == 0 else R * 0.32; ang = math.pi / 4 * i - math.pi / 2
    pts.append((cxs + rr * math.cos(ang), cys + rr * math.sin(ang)))
d.polygon(pts, fill=(255, 255, 255), outline=DARK)
ss_text((LX + 62, sy), "Shrines & spirit houses", 23, "Regular", fill=LIGHT, stroke=4, stroke_fill=DARK)
ss_text((LX + 62, sy + 32), "only a few are mapped in OSM; in reality nearly every house and shop has one", 18, "Light", fill=SOFT, stroke=4, stroke_fill=DARK)
ny = sy + 84
for i, t in enumerate(["Dots mark every place that is not a Buddhist temple, so you can find it inside the glow.",
                       "Where colours overlap, light adds up: white = many faiths together.",
                       "Rings around the temples: density ripples  ·  circle: 7.5 km around the old city."]):
    ss_text((LX, ny + i * 30), t, 19, "Light", fill=SOFT, stroke=4, stroke_fill=DARK)

# ------------------------------------------------------------------ scale bar (bottom right)
KM = 1000 / PGW[0] * SC
SBR, SBY = S - 100, S - 200
SBL = SBR - 5 * KM
for i in range(5):
    xa, xb = SBL + i * KM, SBL + (i + 1) * KM
    d.rectangle((xa, SBY, xb, SBY + 8), fill=(255, 196, 110) if i % 2 == 0 else DARK, outline=(255, 196, 110), width=1)
for km in (0, 1, 2, 5):
    ss_text((SBL + km * KM, SBY - 10), str(km), 19, "Light", fill=SOFT, anchor="ms")
ss_text((SBR + 16, SBY + 10), "km", 19, "Light", fill=SOFT, anchor="ls")

# ------------------------------------------------------------------ footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(70, 62, 96), width=2)
ss_text((90, fy), "#30DayMapChallenge 2026  ·  Day 28: Feeling  ·  Map: Hans van der Kwast", 30, "Medium", fill=LIGHT)
ss_text((S - 90, fy + 4), "Made with QGIS  ·  finishing touches with Claude", 24, "Regular", fill=SOFT, anchor="ra")
ss_text((90, fy + 50), "Data: © OpenStreetMap contributors (places of worship, shrines, meditation and yoga, moat, Mae Ping, roads)  ·  "
        "Copernicus DEM GLO-30 via OpenTopography  ·  UTM 47N", 19, "Light", fill=SOFT)

poster.save("where_all_lights_merge.png", optimize=True)
print("saved")
