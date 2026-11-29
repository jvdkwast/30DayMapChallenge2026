import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
exec(open("/home/claude/day27p/helpers_src.py").read())     # lora, pop, ss_text (global poster), hx
from rdconv import rd

S = 2400
U = "/mnt/user-data/uploads/"
PAPER = (250, 248, 243); INK = (24, 48, 78); MUTED = (110, 116, 128); BLUE = (31, 92, 148)
poster = Image.new("RGB", (S, S), PAPER)
d = ImageDraw.Draw(poster)

# ------------------------------------------------------------------ main map
G = (11.5754189944134076, 172592.78770949720637873, 327822.04189944133395329)
MX0, MY0, MS = 180, 172, 2900                      # square crop in the export (inside the white frame)
MAP_X, MAP_Y, MAP_W = 60, 300, 1700
SC = MAP_W / MS
src = Image.open(U + "a0a3a424-image.png").convert("RGB").crop((MX0, MY0, MX0 + MS, MY0 + MS))
poster.paste(src.resize((MAP_W, MAP_W), Image.LANCZOS), (MAP_X, MAP_Y))
d.rectangle((MAP_X, MAP_Y, MAP_X + MAP_W, MAP_Y + MAP_W), outline=(200, 196, 186), width=2)
def P(lat, lon):
    x, y = rd(lat, lon)
    return MAP_X + ((x - G[1]) / G[0] - MX0) * SC, MAP_Y + ((G[2] - y) / G[0] - MY0) * SC
def E(px, py):                                     # export pixel -> poster
    return MAP_X + (px - MX0) * SC, MAP_Y + (py - MY0) * SC

def place(lat, lon, name, anchor="la", dx=12, dy=-14, size=23, w="Medium", dot=True):
    x, y = P(lat, lon)
    if dot:
        d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(255, 255, 255), outline=INK, width=2)
    ss_text((x + dx, y + dy), name, size, w, fill=INK, anchor=anchor, stroke=5, stroke_fill=(255, 255, 255))

def rot_label(xy, text, angle, font, fill, halo=(255, 255, 255), sw=5):
    w = int(d.textlength(text, font=font)) + 40; h = font.size * 2
    t = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((w / 2, h / 2), text, font=font, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=halo)
    t = t.rotate(angle, resample=Image.BICUBIC, expand=True)
    poster.paste(t, (int(xy[0] - t.width / 2), int(xy[1] - t.height / 2)), t)

def river_label(p1, p2, text, size=30, offset=-26):
    (x1, y1), (x2, y2) = P(*p1), P(*p2)
    ang = math.degrees(math.atan2(-(y2 - y1), x2 - x1))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    nx, ny = -(y2 - y1), (x2 - x1); L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
    rot_label(((x1 + x2) / 2 + nx * offset, (y1 + y2) / 2 + ny * offset), text, ang,
              pop(size, "MediumItalic"), BLUE)

# places (labels next to their dot)
place(50.897, 5.732, "Bunde", dx=-12, anchor="ra")
place(50.884, 5.751, "Meerssen", dy=4)
place(50.865, 5.830, "Valkenburg", dx=-12, dy=8, anchor="ra")
place(50.815, 5.890, "Gulpen", dx=-12, anchor="ra")
place(50.796, 5.926, "Mechelen")
place(50.7745, 5.911, "Epen", dx=-12, dy=6, anchor="ra")
place(50.771, 6.016, "Vaals")
place(50.737, 5.962, "Plombières")
place(50.716, 6.010, "Kelmis")
place(50.756, 5.857, "Teuven", dx=-12, anchor="ra")
# source of the Geul: the most upstream end of the main channel in the export
sx, sy = 1648, 1461
d.ellipse((sx - 9, sy - 9, sx + 9, sy + 9), fill=BLUE, outline=(255, 255, 255), width=3)
ss_text((sx - 4, sy + 16), "source", 21, "MediumItalic", fill=BLUE, anchor="ma", stroke=5, stroke_fill=(255, 255, 255))
# outlet into the Maas
ox_, oy_ = E(461, 311)
d.ellipse((ox_ - 10, oy_ - 10, ox_ + 10, oy_ + 10), fill=(255, 255, 255), outline=BLUE, width=4)
d.ellipse((ox_ - 4, oy_ - 4, ox_ + 4, oy_ + 4), fill=BLUE)
ss_text((ox_ + 16, oy_ - 30), "outlet", 21, "MediumItalic", fill=BLUE, stroke=5, stroke_fill=(255, 255, 255))
# rivers
river_label((50.858, 5.858), (50.836, 5.886), "Geul", 32)
rot_label((1452, 1560), "Geul", 2, pop(30, "MediumItalic"), BLUE)
river_label((50.805, 5.872), (50.785, 5.862), "Gulp", 26, offset=26)
mx, my = E(418, 1000)
rot_label((mx, my), "Maas", 88, pop(28, "MediumItalic"), (95, 130, 165))
# countries
for (la, lo), t in (((50.877, 5.985), "NEDERLAND"), ((50.700, 5.850), "BELGIË  ·  BELGIQUE"), ((50.790, 6.085), "DEUTSCHLAND")):
    x, y = P(la, lo)
    ss_text((x, y), t, 22, "Medium", fill=(120, 120, 120), anchor="mm", track=5, stroke=4, stroke_fill=(255, 255, 255))

# inset location
IX0, IY1, IPX = 192607.19536308100214228, 310018.24924084008671343, 0.0855446927374232
ipx, ipy = (IX0 + 3221 * IPX / 2 - G[1]) / G[0], (G[2] - (IY1 - 3221 * IPX / 2)) / G[0]
qx, qy = E(ipx, ipy)
d.rectangle((qx - 11, qy - 11, qx + 11, qy + 11), outline=(214, 60, 40), width=4)

# main map scale bar (bottom left inside the map)
KM = 1000 / G[0] * SC
bx, by = MAP_X + 50, MAP_Y + MAP_W - 60
for i in range(5):
    d.rectangle((bx + i * KM, by, bx + (i + 1) * KM, by + 9), fill=INK if i % 2 == 0 else (255, 255, 255), outline=INK, width=1)
for k in (0, 1, 2, 5):
    ss_text((bx + k * KM, by - 10), str(k), 19, "Regular", fill=INK, anchor="ms", stroke=4, stroke_fill=(255, 255, 255))
ss_text((bx + 5 * KM + 12, by + 9), "km", 19, "Regular", fill=INK, anchor="ls", stroke=4, stroke_fill=(255, 255, 255))

# ------------------------------------------------------------------ inset
INS_X, INS_Y, INS_W = 1800, 330, 540
ins = Image.open(U + "8a9e3b3d-image.png").convert("RGB").crop((0, 0, 3221, 3221)).resize((INS_W, INS_W), Image.LANCZOS)
poster.paste(ins, (INS_X, INS_Y))
d.rectangle((INS_X, INS_Y, INS_X + INS_W, INS_Y + INS_W), outline=(214, 60, 40), width=4)
d.line([(qx + 11, qy - 11), (INS_X, INS_Y + 40)], fill=(214, 60, 40), width=2)
d.line([(qx + 11, qy + 11), (INS_X, INS_Y + INS_W - 40)], fill=(214, 60, 40), width=2)
# inset scale bar: 50 m
M50 = 50 / IPX * INS_W / 3221
sbx, sby = INS_X + 24, INS_Y + INS_W - 36
pill = Image.new("RGBA", (int(M50) + 110, 46), (255, 255, 255, 215)); poster.paste(pill, (sbx - 12, sby - 30), pill)
d.rectangle((sbx, sby, sbx + M50, sby + 8), fill=INK)
ss_text((sbx + M50 + 10, sby + 9), "50 m", 18, "Medium", fill=INK, anchor="ls")
ss_text((INS_X, INS_Y - 38), "PIXEL LEVEL", 22, "SemiBold" if False else "Bold", fill=(214, 60, 40), track=4)
ss_text((INS_X + 186, INS_Y - 38), "upper Geul near Epen  ·  AHN 5 m", 19, "Regular", fill=INK)
cap = ["Every square is one 5 m cell; its arrow points to the",
       "steepest neighbour (D8). Blue: Strahler order, darker",
       "where more cells join. The line is the Geul, burned",
       "into the DEM so the model follows the real river."]
for i, t in enumerate(cap):
    ss_text((INS_X, INS_Y + INS_W + 16 + i * 28), t, 18, "Light", fill=INK)

# ------------------------------------------------------------------ key figures
fy0 = INS_Y + INS_W + 160
def figure(y, big, lines):
    ss_text((INS_X, y), big, 64, "Bold", fill=BLUE)
    for i, t in enumerate(lines):
        ss_text((INS_X, y + 84 + i * 30), t, 21, "Regular", fill=INK)
figure(fy0, "342 km²", ["catchment of the Geul, traced from the", "mouth near Bunde to the source near Eynatten"])
figure(fy0 + 210, "48 %", ["of it lies outside the Netherlands,", "mainly in Belgium"])
figure(fy0 + 420, "2/3", ["of the July 2021 flood peak at Valkenburg", "came from the Belgian part"])
ss_text((INS_X, fy0 + 610), "A sponge and a dishcloth: in two Dutch side", 20, "Light", fill=INK)
ss_text((INS_X, fy0 + 640), "valleys 13–20 % of the rain ran off directly,", 20, "Light", fill=INK)
ss_text((INS_X, fy0 + 670), "in the Belgian part over 60 %.", 20, "Light", fill=INK)

# ------------------------------------------------------------------ title: "pixel" in pixels, "river" flowing
TF = lora(116)
tx, ty = 64, 52
d.text((tx, ty), "From ", font=TF, fill=INK); tx += d.textlength("From ", font=TF)
pw = int(d.textlength("pixel", font=TF)); BLK = 11
small = Image.new("L", (pw // BLK + 4, (TF.size * 2) // BLK), 0)
big = Image.new("L", (pw + 20, TF.size * 2), 0); ImageDraw.Draw(big).text((0, 0), "pixel", font=TF, fill=255)
small = big.resize((big.width // BLK, big.height // BLK), Image.BOX).point(lambda v: 255 if v > 90 else 0)
grid = np.asarray(small)
rng = np.random.default_rng(7)
blues = [hx(c) for c in ("#c9d8e6", "#9bb8d3", "#6f97bd", "#4a7aa8", "#1f5c94")]
for j in range(grid.shape[0]):
    for i in range(grid.shape[1]):
        if grid[j, i]:
            c = blues[min(4, int(rng.random() * 2 + j / grid.shape[0] * 3.2))]
            x0, y0 = tx + i * BLK, ty + j * BLK
            d.rectangle((x0, y0, x0 + BLK - 2, y0 + BLK - 2), fill=c)
tx += pw + 6
d.text((tx, ty), " to ", font=TF, fill=INK); tx += d.textlength(" to ", font=TF)
d.text((tx, ty), "river", font=TF, fill=BLUE)
rw = d.textlength("river", font=TF)
wave = [(tx + t, ty + 150 + 9 * math.sin(t / 34)) for t in range(0, int(rw), 3)]
d.line(wave, fill=BLUE, width=5, joint="curve")
ss_text((68, 214), "The Geul catchment, traced cell by cell with the native hydrology tools new in QGIS 4.4", 30, "Light", fill=INK)

# ------------------------------------------------------------------ legend + method (bottom band)
ly = MAP_Y + MAP_W + 40
lx = 64
for k, wdt in enumerate((2, 4, 7)):
    d.line([(lx + k * 46, ly + 30), (lx + k * 46 + 36, ly + 30)], fill=BLUE, width=wdt)
ss_text((lx + 150, ly + 16), "channels, wider with Strahler order", 21, "Regular", fill=INK)
d.line([(lx + 560, ly + 30), (lx + 610, ly + 30)], fill=(50, 50, 50), width=4)
ss_text((lx + 625, ly + 16), "catchment boundary", 21, "Regular", fill=INK)
d.line([(lx + 876, ly + 30), (lx + 936, ly + 30)], fill=(255, 255, 255), width=9)
xx = lx + 878
while xx < lx + 934:
    d.line([(xx, ly + 30), (min(xx + 14, lx + 934), ly + 30)], fill=(74, 74, 74), width=3); xx += 19
    if xx < lx + 934: d.line([(xx, ly + 30), (xx + 2, ly + 30)], fill=(74, 74, 74), width=3); xx += 7
ss_text((lx + 950, ly + 16), "national border", 21, "Regular", fill=INK)
d.rectangle((lx + 1170, ly + 20, lx + 1190, ly + 40), outline=(214, 60, 40), width=3)
ss_text((lx + 1205, ly + 16), "pixel-level inset", 21, "Regular", fill=INK)
ss_text((64, ly + 70), "Method: GEM-15 bare-earth DTM (15 m)  ›  fill NoData  ›  burn in the Geul  ›  Fill sinks (Wang & Liu)  ›  "
        "Strahler order  ›  channel network (order ≥ 6)  ›  upslope area from the mouth.", 20, "Light", fill=MUTED)
ss_text((64, ly + 100), "The burn was needed because the river is not always the lowest line in its valley: the model first chose a "
        "ditch along the valley side.", 20, "Light", fill=MUTED)

# ------------------------------------------------------------------ footer
fy = S - 120
d.line([(60, fy - 16), (S - 60, fy - 16)], fill=(214, 210, 200), width=2)
ss_text((60, fy), "#30DayMapChallenge 2026  ·  Day 29: Raster  ·  Map: Hans van der Kwast  ·  1 / 2", 30, "Medium", fill=INK)
ss_text((S - 60, fy + 4), "Made with QGIS  ·  finishing touches with Claude", 24, "Regular", fill=MUTED, anchor="ra")
ss_text((60, fy + 48), "Elevation: GEM-15 (CC-BY 4.0). This dataset is produced by Google.  ·  AHN 5 m DTM (AHN, CC0)  ·  Border: PDOK "
        "Bestuurlijke gebieden (Kadaster)  ·  Geul line: © OpenStreetMap contributors", 19, "Light", fill=MUTED)
ss_text((60, fy + 76), "July 2021 figures: Asselman & Van Heeringen (Deltares, 2023), Een watersysteemanalyse – wat leren we van het hoogwater van juli 2021?, for Waterschap Limburg", 19, "Light", fill=MUTED)

poster.save("from_pixel_to_river.png", optimize=True)
print("saved")
