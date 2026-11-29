import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 2400
PAPER = (247, 245, 240); INK = (16, 40, 72); MUTED = (105, 112, 125)
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
STOPS = [(-7, "#0b2e59"), (-4, "#2f6fa6"), (-1.5, "#8fc1e3"), (-0.1, "#eef6fb"), (0.1, "#f4f1dc"), (1.2, "#b9d39a"), (3, "#c9a46b")]
def col(v):
    v = max(-7, min(3, v))
    v = np.floor(v / 0.5) * 0.5 + 0.25                      # discrete 0.5 m classes, like the map
    for (v0, c0), (v1, c1) in zip(STOPS, STOPS[1:]):
        if v0 <= v <= v1:
            t = (v - v0) / (v1 - v0); a, b = hx(c0), hx(c1)
            return tuple(int(a[i] + t * (b[i] - a[i])) for i in range(3))
    return hx(STOPS[-1][1])

# ------------------------------------------------------------------ map
G = (16.144, 49172.1993, 485741.7655)
src = Image.open("/mnt/user-data/uploads/687fc39f-image.png").convert("RGBA")
a = np.asarray(src).astype(np.int16)
alpha = np.where((a[..., :3] > 247).all(-1) | (a[..., 3] < 10), 0, 255).astype(np.uint8)
img = Image.fromarray(np.dstack([a[..., :3].astype(np.uint8), alpha]), "RGBA")
X0, Y0, X1, Y1 = 24, 248, 5049, 4822
cut = img.crop((X0, Y0, X1, Y1))
MH = 1560; k = MH / cut.height; MW = round(cut.width * k)
cut = cut.resize((MW, MH), Image.LANCZOS)
MX, MY = S - 60 - MW, 70
def P(x, y): return MX + ((x - G[1]) / G[0] - X0) * k, MY + ((G[2] - y) / G[0] - Y0) * k

poster = Image.new("RGB", (S, S), PAPER)
sh = Image.new("L", cut.size, 0); sh.paste(cut.getchannel("A"))
sh = sh.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.22))
poster.paste(Image.new("RGB", cut.size, (40, 50, 70)), (MX + 6, MY + 10), sh)
poster.paste(cut, (MX, MY), cut)
d = ImageDraw.Draw(poster)

def label(x, y, t, size=24, w="Medium", fill=INK, halo=(255, 255, 255), anchor="mm"):
    d.text(P(x, y), t, font=pop(size, w), fill=fill, anchor=anchor, stroke_width=4 if halo else 0, stroke_fill=halo)
label(81000, 456500, "Den Haag")
label(93500, 465500, "Leiden")
label(84500, 446500, "Delft")
label(92300, 437300, "Rotterdam")
label(108600, 449500, "Gouda")
label(105500, 423000, "Dordrecht")
label(115500, 433000, "Alblasserwaard", 22, "Light")
label(89000, 418500, "Hoeksche Waard", 22, "Light")
label(62000, 416500, "Goeree-Overflakkee", 22, "Light")
d.text(P(101000, 445600), "Zuidplaspolder", font=lora(34, 700), fill=(255, 255, 255), anchor="mm")
d.text(P(101000, 443500), "−7.02 m NAP", font=pop(22, "Medium"), fill=(255, 255, 255), anchor="mm")

def rlabel(xy, t, ang, font, fill, halo=(255, 255, 255)):
    w = int(d.textlength(t, font=font)) + 20; h = font.size * 2
    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
    td.text((w / 2, h / 2), t, font=font, fill=fill, anchor="mm", stroke_width=4, stroke_fill=halo)
    tile = tile.rotate(ang, resample=Image.BICUBIC, expand=True)
    poster.paste(tile, (int(xy[0] - tile.width / 2), int(xy[1] - tile.height / 2)), tile)
def Pinv(px, py): return ((px - MX) / k + X0) * G[0] + G[1], G[2] - ((py - MY) / k + Y0) * G[0]
print("IJssel mid RD", Pinv(1786 + 20, 918 + 25))
# curved river label: control points traced along the Hollandse IJssel in the source export (SW -> NE)
CX, CY = 2838.69, 2275.88
ctrl = [(300, 740), (380, 690), (450, 640), (530, 560), (545, 470), (560, 400), (640, 320), (720, 255), (820, 190), (915, 135)]
pts = np.array([(MX + (CX + u - X0) * k, MY + (CY + v - Y0) * k) for u, v in ctrl])
for _ in range(4):                                             # Chaikin smoothing
    q = [pts[0]]
    for p0, p1 in zip(pts[:-1], pts[1:]): q += [0.75 * p0 + 0.25 * p1, 0.25 * p0 + 0.75 * p1]
    pts = np.array(q + [pts[-1]])
sm = pts.copy()
for _ in range(25): sm[1:-1] = (sm[:-2] + 2 * sm[1:-1] + sm[2:]) / 4
tg = np.gradient(sm, axis=0); tg /= np.hypot(*tg.T)[:, None]
OFF = 22                                                       # shift the text path to the SE bank
tp = sm + np.c_[-tg[:, 1], tg[:, 0]] * OFF
for _ in range(45): tp[1:-1] = (tp[:-2] + 2 * tp[1:-1] + tp[2:]) / 4   # make the text path gentle
seg = np.diff(tp, axis=0); L = np.r_[0, np.cumsum(np.hypot(*seg.T))]
def along(sv):
    i = int(np.clip(np.searchsorted(L, sv) - 1, 0, len(seg) - 1))
    t = (sv - L[i]) / max(L[i + 1] - L[i], 1e-9)
    return tp[i] + t * seg[i], np.arctan2(seg[i][1], seg[i][0])
def curved(text, font, fill, track=1.0, halo=(255, 255, 255)):
    widths = [d.textlength(c, font=font) * track for c in text]
    s0 = L[-1] - sum(widths) - 34                               # hug the NE end, where the river bends
    glyphs = []
    for c, w in zip(text, widths):
        p, a = along(s0 + w / 2); glyphs.append((c, p, a)); s0 += w
    for layer in ("halo", "fill"):                             # all halos first, then all letters
        for c, p, a in glyphs:
            tile = Image.new("RGBA", (int(font.size * 2), int(font.size * 2)), (0, 0, 0, 0))
            kw = dict(stroke_width=3, stroke_fill=halo, fill=halo) if layer == "halo" else dict(fill=fill)
            ImageDraw.Draw(tile).text((tile.width / 2, tile.height / 2), c, font=font, anchor="mm", **kw)
            tile = tile.rotate(-np.degrees(a), resample=Image.BICUBIC)
            poster.paste(tile, (int(round(p[0] - tile.width / 2)), int(round(p[1] - tile.height / 2))), tile)
print("text path length px", L[-1])
curved("Hollandse IJssel", lora(24, 600), hx("#1f5c94"), track=1.04)

# transect line A-B on the map
A, B = P(73500, 451000), P(110489, 446002)
d.line([A, B], fill=(255, 255, 255), width=7); d.line([A, B], fill=INK, width=3)
for p, t in ((A, "A"), (B, "B")):
    d.ellipse((p[0] - 17, p[1] - 17, p[0] + 17, p[1] + 17), fill=(255, 255, 255), outline=INK, width=3)
    d.text(p, t, font=pop(20, "Medium"), fill=INK, anchor="mm")

# ------------------------------------------------------------------ title + legend (left)
d.text((90, 86), "DAY 26  ·  WATER", font=pop(24, "Medium"), fill=hx("#2f6fa6"))
TF = lora(92, 700)
words = ["Down", "the", "polder", "stairs"]
wcol = [col(v) for v in (-2.6, -4.1, -5.6, -7.0)]
x, y, STEP, GAP = 86, 122, 74, 26
treads = []
for i, w in enumerate(words):
    pass
    wl = d.textlength(w, font=TF) + (0 if i == 0 else 18)
    by = y + 104                                              # tread just under the baseline
    treads.append((x - (10 if i == 0 else 0), x + wl + GAP, by, wcol[i]))
    x += wl + GAP; y += STEP
for i, (xa, xb, by, c) in enumerate(treads):                  # stair treads + risers
    d.line([(xa, by), (xb, by)], fill=c, width=5)
    if i + 1 < len(treads):
        d.line([(xb, by), (xb, treads[i + 1][2])], fill=c, width=5)
x, y = 86, 122
for i, w in enumerate(words):                                  # words on top, knocking out the treads
    ox = 0 if i == 0 else 18
    d.text((x + ox, y), w, font=TF, fill=wcol[i], anchor="la", stroke_width=7, stroke_fill=PAPER)
    d.text((x + ox, y), w, font=TF, fill=wcol[i], anchor="la")
    x += d.textlength(w, font=TF) + ox + GAP; y += STEP
TITLE_BOTTOM = treads[-1][2]
for i, l in enumerate(["Every polder in Zuid-Holland keeps its",
                       "own water level, set by the water board",
                       "and held by pumps and weirs. Together",
                       "they form a staircase that goes down",
                       "to 7 metres below sea level."]):
    d.text((90, TITLE_BOTTOM + 50 + i * 36), l, font=pop(23, "Light"), fill=INK)

LX, LY = 90, TITLE_BOTTOM + 280
d.text((LX, LY), "TARGET WATER LEVEL", font=pop(21, "Medium"), fill=MUTED)
d.text((LX, LY + 30), "m relative to NAP (≈ mean sea level)", font=pop(19, "Light"), fill=MUTED)
lv = np.arange(2.5, -6.51, -0.5)
cw, ch = 46, 34
y0 = LY + 80
for i, v in enumerate(lv):                                  # vertical staircase legend
    x = LX + int(i * 0.0)
    y = y0 + i * ch
    d.rectangle((LX, y, LX + cw, y + ch), fill=col(v - 0.25))
    if abs(v) < 1e-9:
        d.line([(LX - 10, y), (LX + cw + 160, y)], fill=INK, width=2)
        d.text((LX + cw + 170, y), "0  sea level", font=pop(19, "Medium"), fill=INK, anchor="lm")
    elif v % 1 == 0:
        d.text((LX + cw + 14, y), f"{v:+.0f}".replace("-", "−"), font=pop(18), fill=INK, anchor="lm")
d.text((LX + cw + 14, y0 + len(lv) * ch), "−7", font=pop(18), fill=INK, anchor="lm")
d.rectangle((LX, y0, LX + cw, y0 + len(lv) * ch), outline=(140, 150, 165), width=1)
d.text((LX, y0 + len(lv) * ch + 34), "White: no level area (rivers, some towns)", font=pop(17, "Light"), fill=MUTED)

# ------------------------------------------------------------------ transect (bottom)
D = np.genfromtxt("/mnt/user-data/uploads/c62c87be-peil_transect.csv", delimiter=",", names=True)
dist, pl = D["dist_m"] / 1000, D["peil"]
# ------------------------------------------------------------------ scale bar (map)
KM = P(G[1] + 1000, G[2])[0] - P(G[1], G[2])[0]           # poster px per km
SB_R, SB_Y, SB_H = 2300, 1560, 10
SB_L = SB_R - 20 * KM
for i in range(4):                                          # 4 segments of 5 km
    xa, xb = SB_L + i * 5 * KM, SB_L + (i + 1) * 5 * KM
    d.rectangle((xa, SB_Y, xb, SB_Y + SB_H), fill=INK if i % 2 == 0 else (255, 255, 255), outline=INK, width=2)
for km in (0, 5, 10, 20):
    d.text((SB_L + km * KM, SB_Y - 10), f"{km}", font=pop(17), fill=INK, anchor="ms")
d.text((SB_R + d.textlength("20", font=pop(17)) / 2 + 6, SB_Y - 10), "km", font=pop(17), fill=INK, anchor="ls")
print(f"scale bar: {KM:.2f} px/km")

TX0, TX1, TY0, TY1 = 300, 2310, 1745, 2120
ZMAX, ZMIN = 1.0, -8.0
xs = lambda km: TX0 + km / dist.max() * (TX1 - TX0)
ys = lambda z: TY0 + (ZMAX - z) / (ZMAX - ZMIN) * (TY1 - TY0)
d.text((90, TY0 - 70), "SECTION A–B  ·  from the dunes at Kijkduin to the Krimpenerwaard", font=pop(22, "Medium"), fill=MUTED)
d.rectangle((TX0, TY0, TX1, TY1), fill=(236, 240, 246))
for i in range(len(dist) - 1):                              # filled stair blocks
    if np.isnan(pl[i]): continue
    x0, x1 = xs(dist[i]), xs(dist[i + 1])
    d.rectangle((x0, ys(pl[i]), x1 + 1, TY1), fill=col(pl[i]))
# outline of the water surface
for i in range(len(dist) - 1):
    if np.isnan(pl[i]): continue
    x0, x1 = xs(dist[i]), xs(dist[i + 1])
    d.line([(x0, ys(pl[i])), (x1, ys(pl[i]))], fill=INK, width=2)
    if not np.isnan(pl[i + 1]) and pl[i + 1] != pl[i]:
        d.line([(x1, ys(pl[i])), (x1, ys(pl[i + 1]))], fill=INK, width=2)
# sea level
for x in range(TX0, TX1, 18):
    d.line([(x, ys(0)), (x + 9, ys(0))], fill=hx("#2f6fa6"), width=2)
d.text((xs(23.5), ys(0) - 6), "sea level (0 m NAP)", font=pop(18, "Medium"), fill=hx("#2f6fa6"), anchor="rb")
# axes
for z in range(0, -9, -2):
    d.line([(TX0 - 8, ys(z)), (TX0, ys(z))], fill=INK, width=2)
    d.text((TX0 - 14, ys(z)), ("−" if z < 0 else "") + f"{abs(z)}", font=pop(17), fill=MUTED, anchor="rm")
d.text((TX0 - 14, TY0 - 30), "m NAP", font=pop(16), fill=MUTED, anchor="rm")
for km in range(0, 38, 5):
    d.line([(xs(km), TY1), (xs(km), TY1 + 8)], fill=INK, width=2)
    d.text((xs(km), TY1 + 12), f"{km}", font=pop(17), fill=MUTED, anchor="mt")
d.text((TX1, TY1 + 12), "km", font=pop(17), fill=MUTED, anchor="rt")
d.rectangle((TX0, TY0, TX1, TY1), outline=(140, 150, 165), width=1)
BG = (236, 240, 246)
def ann(km, z, t, anchor="lm", size=19, w="Medium", c=INK, lead=None):
    if lead is not None:
        d.line([(xs(lead[0]), ys(z) + 12), (xs(lead[0]), ys(lead[1]) - 4)], fill=c, width=2)
    d.text((xs(km), ys(z)), t, font=pop(size, w), fill=c, anchor=anchor, stroke_width=4, stroke_fill=BG)
ann(0.3, 0.5, "A  Kijkduin", anchor="lm")
ann(10.6, -1.35, "Delft")
ann(12.7, -3.6, "Lansingerland")
ann(28.1, -4.3, "Zuidplaspolder  \u22127.02 m", anchor="mm", lead=(28.1, -7.02))
ann(35.6, -1.25, "Hollandse IJssel", anchor="mm", size=17, w="Light", c=MUTED)
ann(37.2, 0.5, "Krimpenerwaard  B", anchor="rm")
d.text((xs(18.5), ys(-0.6)), "narrow spikes: the boezem canals that carry the pumped water to the sea (\u22120.43 m)",
       font=pop(17, "Light"), fill=MUTED, anchor="mm")

# ------------------------------------------------------------------ footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(214, 210, 200), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 26: Water  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: Peilbesluiten Zuid-Holland, water boards via Provincie Zuid-Holland (public domain)  ·  "
       "level = fixed level, or mean of summer and winter level  ·  hillshade of the level raster, strongly exaggerated",
       font=pop(19, "Light"), fill=MUTED)

poster.save("down_the_polder_stairs.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
