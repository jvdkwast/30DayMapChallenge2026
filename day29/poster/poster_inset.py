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


G = (11.5754189944134076, 172592.78770949720637873, 327822.04189944133395329)
IX0, IY1, IPX = 192607.19536308100214228, 310018.24924084008671343, 0.0855446927374232
IN = 3221
# ------------------------------------------------------------------ inset, large
IX, IY, IW = 60, 300, 1860
ins = Image.open(U + "8a9e3b3d-image.png").convert("RGB").crop((0, 0, IN, IN)).resize((IW, IW), Image.LANCZOS)
poster.paste(ins, (IX, IY))
d.rectangle((IX, IY, IX + IW, IY + IW), outline=(214, 60, 40), width=5)
M50 = 50 / IPX * IW / IN
sbx, sby = IX + 40, IY + IW - 60
pill = Image.new("RGBA", (int(M50) + 140, 64), (255, 255, 255, 225)); poster.paste(pill, (sbx - 20, sby - 36), pill)
d.rectangle((sbx, sby, sbx + M50, sby + 12), fill=INK)
ss_text((sbx + M50 + 14, sby + 13), "50 m", 24, "Medium", fill=INK, anchor="ls")
ss_text((sbx, sby - 8), "0", 20, "Regular", fill=INK, anchor="ms")

# ------------------------------------------------------------------ right column
RX, RW = 1960, 380
ss_text((RX, IY), "PIXEL LEVEL", 24, "Bold", fill=(214, 60, 40), track=4)
for i, t in enumerate(["Upper Geul near Epen", "275 × 275 m  ·  AHN 5 m DTM", "55 × 55 cells"]):
    ss_text((RX, IY + 44 + i * 32), t, 21, "Regular" if i else "Medium", fill=INK)

# locator: main map around the inset
ipx, ipy = (IX0 + IN * IPX / 2 - G[1]) / G[0], (G[2] - (IY1 - IN * IPX / 2)) / G[0]
half = 150
loc = Image.open(U + "a0a3a424-image.png").convert("RGB").crop((int(ipx - half), int(ipy - half), int(ipx + half), int(ipy + half)))
loc = loc.resize((RW, RW), Image.LANCZOS)
ly = IY + 170
poster.paste(loc, (RX, ly)); d.rectangle((RX, ly, RX + RW, ly + RW), outline=(200, 196, 186), width=2)
sq = IN * IPX / G[0] / (2 * half) * RW
cx, cy = RX + RW / 2, ly + RW / 2
d.rectangle((cx - sq / 2, cy - sq / 2, cx + sq / 2, cy + sq / 2), outline=(214, 60, 40), width=4)
ss_text((RX, ly + RW + 12), "Location in the catchment (3.5 km wide)", 18, "Light", fill=MUTED)

# legend
gy = ly + RW + 80
ss_text((RX, gy), "HOW TO READ IT", 20, "Bold", fill=INK, track=3)
def arrow(x, y, ang, ln=34):
    ex, ey = x + ln * math.sin(math.radians(ang)), y - ln * math.cos(math.radians(ang))
    d.line([(x, y), (ex, ey)], fill=(70, 70, 70), width=3)
    for s_ in (150, -150):
        a = math.radians(ang + s_)
        d.line([(ex, ey), (ex + 12 * math.sin(a), ey - 12 * math.cos(a))], fill=(70, 70, 70), width=3)
cell = 54
d.rectangle((RX, gy + 50, RX + cell, gy + 50 + cell), fill=hx("#ece7dc"), outline=(190, 186, 176))
arrow(RX + cell / 2 - 10, gy + 50 + cell / 2 + 12, 45)
for i, t in enumerate(["one 5 m cell; its arrow points", "to the steepest neighbour (D8)"]):
    ss_text((RX + cell + 18, gy + 54 + i * 26), t, 19, "Regular", fill=INK)
ramp = ["#ece7dc", "#c9d4dc", "#9fb6c8", "#7c9cb8", "#5d84a8"]
ry = gy + 140
for i, c in enumerate(ramp):
    d.rectangle((RX + i * 44, ry, RX + i * 44 + 40, ry + 40), fill=hx(c))
ss_text((RX, ry + 52), "Strahler order: darker where", 19, "Regular", fill=INK)
ss_text((RX, ry + 78), "more flow lines have joined", 19, "Regular", fill=INK)
wy = ry + 140
d.line([(RX, wy), (RX + 54, wy)], fill=BLUE, width=6)
ss_text((RX + 72, wy - 14), "the Geul (OSM),", 19, "Regular", fill=INK)
ss_text((RX + 72, wy + 12), "burned into the DEM", 19, "Regular", fill=INK)

ny = wy + 80
note = ["Why burn the river in?", "The Geul is not always the lowest", "line in its valley. Without the burn,",
        "the model chose a ditch along", "the valley side.", "",
        "Why so many straight lines?", "D8 knows only 8 directions, so", "on an even slope the water runs",
        "in parallel columns: a raster", "artefact you can see here."]
for i, t in enumerate(note):
    ss_text((RX, ny + i * 27), t, 18, "Medium" if t.endswith("?") else "Light", fill=INK)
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
ss_text((68, 214), "Zoom in to the pixels: how single 5 m cells become a river  ·  2 / 2", 30, "Light", fill=INK)
# ------------------------------------------------------------------ footer
fy = S - 120
d.line([(60, fy - 16), (S - 60, fy - 16)], fill=(214, 210, 200), width=2)
ss_text((60, fy), "#30DayMapChallenge 2026  ·  Day 29: Raster  ·  Map: Hans van der Kwast  ·  2 / 2", 30, "Medium", fill=INK)
ss_text((S - 60, fy + 4), "Made with QGIS  ·  finishing touches with Claude", 24, "Regular", fill=MUTED, anchor="ra")
ss_text((60, fy + 48), "Elevation: AHN 5 m DTM (AHN, CC0)  ·  Locator: GEM-15 (CC-BY 4.0). This dataset is produced by Google.  ·  Geul line: © OpenStreetMap contributors", 19, "Light", fill=MUTED)
# ss_text((60, fy + 76), "July 2021 figures: Asselman & Van Heeringen (Deltares, 2023), Een watersysteemanalyse – wat leren we van het hoogwater van juli 2021?, for Waterschap Limburg", 19, "Light", fill=MUTED)

poster.save("from_pixel_to_river_2_pixel_level.png", optimize=True)
print("saved")
