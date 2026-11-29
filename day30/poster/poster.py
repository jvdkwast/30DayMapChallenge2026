import math
from PIL import Image, ImageDraw, ImageFilter
exec(open("/home/claude/day27p/helpers_src.py").read())     # lora, pop, ss_text (global poster), hx

S = 2400
U = "/mnt/user-data/uploads/"
PAPER = (250, 248, 243); INK = (34, 36, 92); BLACK = (20, 20, 24); MUTED = (110, 112, 124)
poster = Image.new("RGB", (S, S), PAPER)
d = ImageDraw.Draw(poster)

# ------------------------------------------------------------------ title + hand-drawn strip as underline
TF = lora(118)
d.text((64, 46), "The straightest way to school", font=TF, fill=BLACK)
tw = d.textlength("The straightest way to school", font=TF)
uy = 246
d.line([(70, uy), (64 + tw, uy)], fill=INK, width=6)
d.ellipse((58, uy - 11, 80, uy + 11), fill=INK)
d.ellipse((64 + tw - 12, uy - 12, 64 + tw + 12, uy + 12), fill=PAPER, outline=INK, width=5)
import random; random.seed(30)
x = 150
pattern = [(1, 1), (0, 1), (1, 0), (1, 1), (0, 0, 45), (1, 1), (1, 0), (0, 1), (1, 1), (1, 0, -45), (0, 1), (1, 1)]
for p in pattern:
    if len(p) == 3:                                   # diagonal stub
        d.line([(x, uy), (x + 26, uy - 28 if p[2] > 0 else uy + 28)], fill=INK, width=5)
    else:
        if p[0]: d.line([(x, uy - 30), (x, uy)], fill=INK, width=5)
        if p[1]: d.line([(x, uy), (x, uy + 30)], fill=INK, width=5)
    x += (tw - 200) / len(pattern)
ss_text((68, 304), "A scouting stripkaart: the route pulled into one straight line, every side road you pass a short stub.",
        30, "Light", fill=BLACK)

# ------------------------------------------------------------------ pen & paper: the photo
PX, PY, PW = 60, 390, 1490
photo = Image.open(U + "cc5a5a5d-image.jpg").convert("RGB").resize((PW, PW), Image.LANCZOS)
sh = Image.new("RGBA", (PW + 80, PW + 80), (0, 0, 0, 0))
ImageDraw.Draw(sh).rectangle((40, 40, PW + 40, PW + 40), fill=(0, 0, 0, 70))
sh = sh.filter(ImageFilter.GaussianBlur(16)); poster.paste(sh, (PX - 30, PY - 26), sh)
poster.paste(photo, (PX, PY))
def tag(x, y, text, fill):
    f = pop(24, "Bold"); w = d.textlength(text, font=f) + 8 * len(text) * 0.25
    d.rounded_rectangle((x, y, x + w + 36, y + 48), 24, fill=fill)
    ss_text((x + 18, y + 10), text, 24, "Bold", fill=(255, 255, 255), track=3)
tag(PX + 24, PY + 24, "PEN & PAPER", INK)

# ------------------------------------------------------------------ pixels: the QGIS output, both parts side by side
RX = 1640
ss_text((RX, PY + 2), "THE SAME ROUTE IN QGIS", 22, "Bold", fill=BLACK, track=3)
ss_text((RX, PY + 38), "Generated afterwards by a", 21, "Light", fill=BLACK)
ss_text((RX, PY + 66), "Processing script, for comparison", 21, "Light", fill=BLACK)
q = Image.open(U + "3c1538b5-image.png").convert("L")
SCL = 0.46
boxes = [(600, 420, 900, 3240), (1700, 420, 2000, 3240)]
top = PY + 150
for k, b in enumerate(boxes):
    c = q.crop(b); c = c.resize((int(c.width * SCL), int(c.height * SCL)), Image.LANCZOS)
    ink = Image.new("RGB", c.size, BLACK)
    mask = c.point(lambda v: 255 - v)                 # white paper -> transparent
    cx = RX + 30 + k * 330
    poster.paste(ink, (cx, top), mask)
    ss_text((cx + c.width / 2, top - 36), ("part 1", "part 2 (continued)")[k], 20, "Medium", fill=MUTED, anchor="ma")
# ------------------------------------------------------------------ how to read / how it was made
by = PY + PW + 56
cols = [
    ("HOW TO READ IT", [
        "Start at the dot and read upwards. The line",
        "is the way you walk; each stub is a side road",
        "you pass, drawn at its real angle. Turns are",
        "not drawn: you take the strip, so the road",
        "you leave becomes a stub. Count and walk."]),
    ("FIRST BY HAND", [
        "For the last day of the challenge the laptop",
        "closed: I worked out the route from OpenStreet-",
        "Map and drew it with a pen in a notebook, the",
        "way scouts have made these maps for genera-",
        "tions. 1.2 km from home to school."]),
    ("THEN BY QGIS", [
        "A Processing script does the same: shortest",
        "path between start and end, the network minus",
        "a buffer around the route gives the side roads,",
        "each becomes a stub snapped to 45°, print layout",
        "included. Spot the differences! Day 30 of 30."]),
]
cw = (S - 120) / 3
for i, (h, lines) in enumerate(cols):
    x0 = 64 + i * cw
    ss_text((x0, by), h, 23, "Bold", fill=INK, track=3)
    for j, t in enumerate(lines):
        ss_text((x0, by + 44 + j * 33), t, 23, "Regular", fill=BLACK)

# ------------------------------------------------------------------ footer
fy = S - 120
d.line([(60, fy - 16), (S - 60, fy - 16)], fill=(214, 210, 200), width=2)
ss_text((60, fy), "#30DayMapChallenge 2026  ·  Day 30: Pen & paper  ·  Map: Hans van der Kwast", 30, "Medium", fill=BLACK)
ss_text((S - 60, fy + 4), "Made with QGIS  ·  finishing touches with Claude", 24, "Regular", fill=MUTED, anchor="ra")
ss_text((60, fy + 50), "Path network: BRT TOP10NL, Kadaster (CC-BY 4.0) and © OpenStreetMap contributors  ·  Hand drawing: ballpoint on paper", 19, "Light", fill=MUTED)
poster.save("the_straightest_way_to_school.png", optimize=True)
print("saved", by)
