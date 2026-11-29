import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (241, 239, 234); INK = (34, 40, 52); MUTED = (96, 104, 116); NAVY = (8, 48, 107); AMBER = (214, 140, 20)
def lora(sz, w=700):
    f = ImageFont.truetype(GF + "Lora-Italic-Variable.ttf", sz); f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 2400; M = 1900; MX = 250; MY = 300
UP = "/mnt/user-data/uploads/"
imgs = [np.array(Image.open(UP + p).convert("RGB").resize((M, M), Image.LANCZOS)) for p in
        ("21139430-image.png", "1e31daa9-image.png", "8955a9c7-image.png")]

# equal-area diagonal bands (boundaries x + y = c)
c1 = M * np.sqrt(2 / 3); c2 = 2 * M - c1
yy, xx = np.mgrid[0:M, 0:M]; ssum = xx + yy
out = np.where((ssum < c1)[..., None], imgs[0], np.where((ssum < c2)[..., None], imgs[1], imgs[2])).astype(np.uint8)
gap = 7
line = (np.abs(ssum - c1) < gap) | (np.abs(ssum - c2) < gap)
out[line] = PAPER
mapimg = Image.fromarray(out)

poster = Image.new("RGB", (S, S), PAPER)
sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(sh).rectangle([MX + 8, MY + 14, MX + M + 8, MY + M + 14], fill=(40, 40, 60, 70))
sh = sh.filter(ImageFilter.GaussianBlur(18)); poster.paste(sh, (0, 0), sh)
poster.paste(mapimg, (MX, MY))
d = ImageDraw.Draw(poster)

# header
d.text((MX - 6, 62), "The Map Is the Territory", font=lora(118), fill=NAVY)
d.text((MX, 218), "One street corner in Rotterdam, copied three times: as a map, as an image and as a measurement.",
       font=pop(34, "Light"), fill=INK)

# band labels
def chip(x, y, n, title, sub, anchor="l"):
    f1, f2 = pop(38, "Medium"), pop(30, "Light")
    num = f"{n}  "
    tw = d.textlength(num, font=f1) + sum(d.textlength(c, font=f1) + 8 for c in title)
    bw = max(tw, d.textlength(sub, font=f2)) + 70
    x0 = x if anchor == "l" else x - bw
    lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x0, y, x0 + bw, y + 136], 20, fill=PAPER + (236,))
    poster.paste(lay, (0, 0), lay)
    cx = x0 + 35
    d.text((cx, y + 20), num, font=f1, fill=MUTED); cx += d.textlength(num, font=f1)
    for c in title:
        d.text((cx, y + 20), c, font=f1, fill=AMBER); cx += d.textlength(c, font=f1) + 8
    d.text((x0 + 35, y + 78), sub, font=f2, fill=INK)

chip(MX + 40, MY + 40, 1, "THE MAP", "BGT: every kerb, tree and lamp post")
chip(MX + M - 40, MY + 40, 2, "THE IMAGE", "Aerial photo, 8 cm pixels", "r")
chip(MX + M - 40, MY + M - 176, 3, "THE MEASUREMENT", "AHN6 LiDAR points, coloured by height", "r")

# scale bar (bottom-left, in the image band)
px50 = M / 200 * 50
x0, y0 = MX + 70, MY + 252
lay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
ImageDraw.Draw(lay).rounded_rectangle([x0 - 30, y0 - 34, x0 + px50 + 40, y0 + 64], 16, fill=PAPER + (236,))
poster.paste(lay, (0, 0), lay)
for k in range(2):
    a = x0 + k * px50 / 2
    d.rectangle([a, y0, a + px50 / 2, y0 + 14], fill=INK if k == 0 else (251, 250, 247), outline=INK, width=2)
for k, t in [(0, "0"), (1, "25"), (2, "50 m")]:
    tw = d.textlength(t, font=pop(26))
    d.text((x0 + k * px50 / 2 - (tw if k == 2 else tw / 2), y0 + 20), t, font=pop(26), fill=INK)

# footer
fy = MY + M + 38
d.text((MX, fy), "#30DayMapChallenge 2026  ·  Day 14: Borgesian map  ·  Map: Hans van der Kwast",
       font=pop(36, "Medium"), fill=INK)
lines = ["Oude Haven & Cube Houses, Rotterdam  ·  200 × 200 m  ·  Made with QGIS  ·  finishing touches with Claude",
         "Data: BGT (Kadaster/PDOK)  ·  Luchtfoto Beeldmateriaal Nederland (PDOK)  ·  "
         "AHN6, Actueel Hoogtebestand Nederland (Het Waterschapshuis, ahn.nl)",
         "Inspired by J.L. Borges, \u201cOn Exactitude in Science\u201d (1946)"]
f = pop(24, "Light")
while max(d.textlength(t, font=f) for t in lines) > M: f = pop(f.size - 1, "Light")
for k, t in enumerate(lines):
    d.text((MX, fy + 54 + k * 34), t, font=f, fill=MUTED)
poster.save("the_map_is_the_territory_poster.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
