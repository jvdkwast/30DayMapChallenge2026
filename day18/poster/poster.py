import numpy as np
from PIL import Image, ImageDraw, ImageFont

GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (241, 239, 234); INK = (29, 53, 87); TXT = (34, 40, 52); MUTED = (96, 104, 116)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

X0, Y0, RES = 91056.24506548571, 441422.23433725716, 2.172130971428572   # EPSG:28992
src = Image.open("/mnt/user-data/uploads/45095a44-image.png").convert("RGB")
K = src.width / 1960                     # preview -> actual pixels
S = 2400; MH = 1990
s = MH / src.height
mp = src.resize((round(src.width * s), MH), Image.LANCZOS)
MX, MY = (S - mp.width) // 2, 285
def P(px, py): return (MX + px * K * s, MY + py * K * s)          # preview px -> poster

poster = Image.new("RGB", (S, S), PAPER)
poster.paste(mp, (MX, MY))
d = ImageDraw.Draw(poster)

# ---- title: NULL as hollow letters (an outline with nothing inside) ---------------------------
ft = pop(230, "Bold")
d.text((MX - 12, 18), "NULL", font=ft, fill=PAPER, stroke_width=5, stroke_fill=INK)
tw = d.textlength("NULL", font=ft)
sx = MX + tw + 60
d.text((sx, 70), "Drawn by absence", font=lora(64), fill=INK)
d.text((sx + 4, 160), "Rotterdam’s water, mapped only by the gaps in the AHN: every blue pixel is a place",
       font=pop(28, "Light"), fill=TXT)
d.text((sx + 4, 200), "where the laser got no answer back, because water swallows or scatters the pulse.",
       font=pop(28, "Light"), fill=TXT)

# ---- water labels: paper-coloured on the ink, ink on the paper --------------------------------
def label(px, py, text, on_ink=True, size=40, poster_xy=False):
    if "\n" in text:
        for i, line in enumerate(text.split("\n")):
            label(px, py + (i - 0.5) * size * 1.15 * (1 if poster_xy else 1 / (K * s)), line, on_ink, size, poster_xy)
        return
    x, y = (px, py) if poster_xy else P(px, py); f = lora(size, 600)
    track = 6; w = sum(d.textlength(c, font=f) + track for c in text) - track
    x -= w / 2; y -= size * 0.6
    for c in text:
        if on_ink:
            d.text((x, y), c, font=f, fill=PAPER)
        else:
            d.text((x, y), c, font=f, fill=INK, stroke_width=6, stroke_fill=PAPER)
        x += d.textlength(c, font=f) + track
label(1640, 1195, "Kralingse\nPlas", size=40, poster_xy=True)
label(800, 742, "Bergse Plassen", on_ink=False, size=34, poster_xy=True)
label(1040, 1545, "Nieuwe Maas", size=34)
label(925, 1688, "Noordereiland", on_ink=False, size=30)

# ---- footer: scale bar + credits ---------------------------------------------------------------
fy = MY + MH + 26
L = 1000 / (RES / s)
bx1 = MX + mp.width; bx0 = bx1 - L; by = fy + 10
for k in range(2):
    d.rectangle([bx0 + k * L / 2, by, bx0 + (k + 1) * L / 2, by + 10], fill=INK if k == 0 else PAPER, outline=INK, width=2)
for k, t in [(0, "0"), (1, "500"), (2, "1000 m")]:
    tw_ = d.textlength(t.split()[0], font=pop(22))
    d.text((bx0 + k * L / 2 - tw_ / 2, by + 16), t, font=pop(22), fill=TXT)
d.text((MX, fy), "#30DayMapChallenge 2026  ·  Day 18: NULL  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=TXT)
d.text((MX, fy + 46), "Made with QGIS  ·  finishing touches with Claude  ·  Data: AHN, Actueel Hoogtebestand Nederland "
       "(Het Waterschapshuis, ahn.nl)  ·  RD New (EPSG:28992)", font=pop(22, "Light"), fill=MUTED)
poster.save("null_drawn_by_absence.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
print(mp.size, MX, fy + 80)
