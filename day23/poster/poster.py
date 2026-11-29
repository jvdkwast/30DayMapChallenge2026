import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy import ndimage

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 2400
PAPER = (246, 243, 236); INK = (32, 38, 52); MUTED = (110, 108, 112)
CLS = ["#6d1a36", "#b8433f", "#e8915a", "#f3d29a", "#9cc9dc", "#2f6fa6"]
LAB = ["0–5 m", "5–10 m", "10–25 m", "25–50 m", "50–100 m", "> 100 m"]
hexc = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
K = 3

poster = Image.new("RGB", (S, S), PAPER)

# ------------------------------------------------------------------ main map
src = Image.open("/mnt/user-data/uploads/695229fa-image.png").convert("RGB")
a = np.asarray(src).astype(np.int16)
GT = (49.38808705599036131, -18217.83711294400927727, 627067.83711294399108738)
nonwhite = (a < 242).any(-1)
L, n = ndimage.label(nonwhite)
sz = ndimage.sum(nonwhite, L, range(1, n + 1))
cm = ndimage.center_of_mass(nonwhite, L, range(1, n + 1))
drop = [i + 1 for i, (s, c) in enumerate(zip(sz, cm)) if s <= 500 and c[0] > 5400]   # stray cells south of Zeeland
keep = nonwhite & ~np.isin(L, drop)
alpha = np.where(keep, 255, 0).astype(np.uint8)
alpha = np.asarray(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(0.6)))
rgba = Image.fromarray(np.dstack([a.astype(np.uint8), alpha]), "RGBA")
X0, X1, Y0, Y1 = 600, 6050, 130, 6530                 # crop (px) around the country
cut = rgba.crop((X0, Y0, X1, Y1))
MH = 1980
k = MH / cut.height
MW = round(cut.width * k)
cut = cut.resize((MW, MH), Image.LANCZOS)
MX, MY = S - 40 - MW, 95

def P(x, y):
    return MX + ((x - GT[1]) / GT[0] - X0) * k, MY + ((GT[2] - y) / GT[0] - Y0) * k

sh = Image.new("L", cut.size, 0); sh.paste(cut.getchannel("A"))
sh = sh.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.25))
poster.paste(Image.new("RGB", cut.size, (60, 50, 40)), (MX + 6, MY + 10), sh)
poster.paste(cut, (MX, MY), cut)
d = ImageDraw.Draw(poster)

# place labels
def label(x, y, txt, size=26, w="Medium", col=INK, anchor="mm", halo=True, f=None):
    px, py = P(x, y)
    d.text((px, py), txt, font=f or pop(size, w), fill=col, anchor=anchor,
           stroke_width=4 if halo else 0, stroke_fill=(255, 255, 255))

_zx, _zy = P(52000, 391500)
d.text((_zx, _zy), "Zeeland", font=pop(28, "Medium"), fill=(255, 255, 255), anchor="mm",
       stroke_width=3, stroke_fill=(70, 20, 35))
_gx, _gy = P(203000, 593500)
d.multiline_text((_gx, _gy), "Friesland & Groningen\ncoast", font=pop(24, "Medium"), fill=(255, 255, 255),
                 anchor="mm", align="center", stroke_width=3, stroke_fill=(70, 20, 35))
label(122000, 540000, "", 24)
label(245000, 470000, "Twente", 28)
label(185000, 470000, "Veluwe", 28, col=(255, 255, 255), halo=False)
label(185000, 360000, "deep & fresh", 24, w="Light", col=(255, 255, 255), halo=False)

# ------------------------------------------------------------------ title block
d.text((92, 86), "DAY 23  ·  TASTE", font=pop(24, "Medium"), fill=(150, 70, 60))
tf = lora(96, 700)
d.text((90, 122), "How deep until", font=tf, fill=INK)
d.text((90, 228), "it tastes salty?", font=tf, fill=hexc("#8b2a3c"))
for i, l in enumerate(["Depth below ground level at which the",
                       "groundwater turns brackish (1000 mg",
                       "chloride per litre)."]):
    d.text((94, 362 + i * 38), l, font=pop(27, "Light"), fill=INK)

# key figures
def figure(x, y, big, col, lines):
    d.text((x, y), big, font=lora(78, 700), fill=col)
    bw = d.textlength(big, font=lora(78, 700))
    for i, l in enumerate(lines):
        d.text((x + bw + 16, y + 16 + i * 32), l, font=pop(23, "Light"), fill=INK)
figure(92, 500, "8%", hexc("#8b2a3c"), ["of the Netherlands: brackish", "within 5 m of the surface"])
figure(92, 600, "63%", hexc("#2f6fa6"), ["stays fresh deeper", "than 100 m"])
figure(92, 700, "51%", hexc("#b8433f"), ["of surveyed Zeeland: brackish", "within 5 m (FRESHEM)"])

# ------------------------------------------------------------------ inset: Schouwen-Duiveland (FRESHEM)
ins = Image.open("/mnt/user-data/uploads/8eb7ba2e-image.jpg").convert("RGB")
IG = (3.75309088501434607, 32853.03009088501858059, 424871.95082913269288838)
ix0, ix1, iy0, iy1 = 34000, 62500, 404800, 420300      # RD extent of the crop
crop = ins.crop((int((ix0 - IG[1]) / IG[0]), int((IG[2] - iy1) / IG[0]),
                 int((ix1 - IG[1]) / IG[0]), int((IG[2] - iy0) / IG[0])))
IW = 590; IH = round(IW * crop.height / crop.width)
crop = crop.resize((IW, IH), Image.LANCZOS)
IX, IY = 92, 900
d.text((IX, IY - 52), "ZOOM: SCHOUWEN-DUIVELAND", font=pop(23, "Medium"), fill=MUTED)
d.text((IX, IY - 22), "50 m airborne survey (FRESHEM)", font=pop(19, "Light"), fill=MUTED)
poster.paste(crop, (IX, IY + 14))
d.rectangle((IX, IY + 14, IX + IW, IY + 14 + IH), outline=(150, 140, 125), width=2)
def IP(x, y): return IX + (x - ix0) / (ix1 - ix0) * IW, IY + 14 + (iy1 - y) / (iy1 - iy0) * IH
# section line on the inset
s0, s1 = IP(34500, 415000), IP(47500, 417000)
d.line([s0, s1], fill=(255, 255, 255), width=6)
d.line([s0, s1], fill=INK, width=3)
for pnt, t, dx in ((s0, "A", 4), (s1, "B", 0)):
    d.ellipse((pnt[0] - 6, pnt[1] - 6, pnt[0] + 6, pnt[1] + 6), fill=INK, outline=(255, 255, 255), width=2)
    cx, cy = pnt[0] + dx, pnt[1] - 30
    d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(255, 255, 255), outline=INK, width=2)
    d.text((cx, cy), t, font=pop(18, "Medium"), fill=INK, anchor="mm")
lx, ly = IP(38700, 413800)
d.text((IX + 10, ly + 20), "fresh lens under the dunes", font=pop(19, "Medium"), fill=(255, 255, 255), anchor="lt",
       stroke_width=3, stroke_fill=(40, 70, 110))
zx, zy = IP(52300, 409600)
d.text((zx, zy), "Zierikzee", font=pop(18, "Medium"), fill=(255, 255, 255), anchor="lm",
       stroke_width=3, stroke_fill=(70, 20, 35))
# scale bar in the inset (5 km)
km_px = IW / ((ix1 - ix0) / 1000)
sbx, sby = IX + 16, IY + 14 + IH - 22
d.rectangle((sbx - 8, sby - 30, sbx + 5 * km_px + 46, sby + 10), fill=(255, 255, 255))
for i in range(5):
    d.rectangle((sbx + i * km_px, sby - 6, sbx + (i + 1) * km_px, sby), fill=INK if i % 2 == 0 else (255, 255, 255), outline=INK)
for v in (0, 5):
    d.text((sbx + v * km_px, sby - 10), str(v), font=pop(15), fill=INK, anchor="mb")
d.text((sbx + 5 * km_px + 8, sby - 3), "km", font=pop(15), fill=INK, anchor="lm")
# frame on main map + leader
f0 = P(ix0, iy1); f1 = P(ix1, iy0)
d.rectangle((f0[0], f0[1], f1[0], f1[1]), outline=INK, width=2)
d.line([(IX + IW, IY + 14), (f0[0], f0[1])], fill=INK, width=2)
d.line([(IX + IW, IY + 14 + IH), (f0[0], f1[1])], fill=INK, width=2)

# ------------------------------------------------------------------ cross-section A-B
sec = np.genfromtxt("/mnt/user-data/uploads/a3926a04-freshem_section.csv", delimiter=",", names=True)
dist = np.unique(sec["dist_m"]); zz = np.unique(sec["z_nap"])[::-1]
ZTOP, ZBOT = 12.0, -130.0
zz = zz[(zz <= ZTOP) & (zz >= ZBOT)]
grid = np.full((len(zz), len(dist)), np.nan)
di = {v: i for i, v in enumerate(dist)}; zi = {v: i for i, v in enumerate(zz)}
for r in sec:
    if r["z_nap"] in zi:
        grid[zi[r["z_nap"]], di[r["dist_m"]]] = r["chloride"]
# columns where the top voxels are missing (survey gap, e.g. near infrastructure): blank them
surf_arr = np.array([sec["surface_nap"][sec["dist_m"] == dm][0] for dm in dist])
from scipy.ndimage import median_filter
med = median_filter(surf_arr, size=9, mode="nearest")
gap = surf_arr < med - 5
grid[:, gap] = np.nan
SEC_COLS = [(150, hexc("#2f6fa6")), (300, hexc("#5f97c4")), (1000, hexc("#9cc9dc")),
            (1500, hexc("#f3d29a")), (3000, hexc("#e8915a")), (7500, hexc("#b8433f")), (1e9, hexc("#6d1a36"))]
rgb = np.zeros(grid.shape + (4,), np.uint8)
for i in range(grid.shape[0]):
    for j in range(grid.shape[1]):
        v = grid[i, j]
        if np.isnan(v): continue
        for lim, c in SEC_COLS:
            if v < lim: rgb[i, j, :3] = c; rgb[i, j, 3] = 255; break
SX, SY, SW, SH = 92, IY + 14 + IH + 96, 590, 290
secimg = Image.fromarray(rgb, "RGBA").resize((SW, SH), Image.NEAREST)
DMIN, DMAX = 0, dist.max() + 12.5
d.text((SX, SY - 58), "CROSS-SECTION A–B", font=pop(23, "Medium"), fill=MUTED)
d.text((SX, SY - 28), "chloride in the groundwater, 13 km, vertical ×27", font=pop(19, "Light"), fill=MUTED)
# place: x from 0..DMAX over SW px; grid starts at the first dist
def SXp(dm): return SX + (dm - DMIN) / (DMAX - DMIN) * SW
def SYp(z): return SY + (ZTOP - z) / (ZTOP - ZBOT) * SH
x_first = SXp(dist.min() - 12.5)
secimg = Image.fromarray(rgb, "RGBA").resize((int(round(SXp(DMAX) - x_first)), SH), Image.NEAREST)
d.rectangle((SX, SY, SX + SW, SY + SH), fill=(232, 236, 240))
poster.paste(secimg, (int(round(x_first)), SY), secimg)
# 1000 mg/l boundary as white line, ground surface as dark line
surf = {}
for r in sec: surf[r["dist_m"]] = r["surface_nap"]
seg_pts = []
for g_, dm in zip(gap, dist):
    if g_:
        if len(seg_pts) > 1: d.line(seg_pts, fill=INK, width=3)
        seg_pts = []
    else:
        seg_pts.append((SXp(dm), SYp(surf[dm])))
if len(seg_pts) > 1: d.line(seg_pts, fill=INK, width=3)
bnd = []
for j, dm in enumerate(dist):
    col = grid[:, j]; ok = np.where(col >= 1000)[0]
    if len(ok): bnd.append((SXp(dm), SYp(zz[ok[0]] + 0.25)))
    else:
        if len(bnd) > 1: d.line(bnd, fill=(255, 255, 255), width=3)
        bnd = []
if len(bnd) > 1: d.line(bnd, fill=(255, 255, 255), width=3)
d.line([(SX, SYp(0)), (SX + SW, SYp(0))], fill=(120, 120, 130), width=1)
d.text((SX - 12, SY - 4), "m NAP", font=pop(15), fill=MUTED, anchor="rb")
for z in (0, -50, -100):
    d.line([(SX - 8, SYp(z)), (SX, SYp(z))], fill=INK, width=2)
    d.text((SX - 12, SYp(z)), f"{z:+d}" if z else "0", font=pop(16), fill=MUTED, anchor="rm")
d.rectangle((SX, SY, SX + SW, SY + SH), outline=(150, 140, 125), width=2)
for cx, t in ((SX + 20, "A"), (SX + SW - 20, "B")):
    cy = SY + 14
    d.ellipse((cx - 13, cy - 13, cx + 13, cy + 13), fill=(255, 255, 255), outline=INK, width=2)
    d.text((cx, cy), t, font=pop(17, "Medium"), fill=INK, anchor="mm")
d.text((SXp(5500), SYp(-55)), "fresh lens\n> 100 m thick", font=pop(19, "Medium"), fill=(255, 255, 255),
       anchor="mm", align="center")
d.text((SXp(11150), SYp(-62)), "polder: salt just\nbelow the surface", font=pop(18, "Medium"), fill=INK,
       anchor="mm", align="center")
d.text((SXp(500), SYp(-40)), "sea", font=pop(18, "Light"), fill=MUTED, anchor="mm")
# distance along A-B (km)
for km in range(0, int(DMAX // 1000) + 1, 2):
    x = SXp(km * 1000)
    d.line([(x, SY + SH), (x, SY + SH + 7)], fill=INK, width=2)
    d.text((x, SY + SH + 10), f"{km}" if km else "0", font=pop(15), fill=MUTED, anchor="mt")
d.text((SX + SW, SY + SH + 10), "km", font=pop(15), fill=MUTED, anchor="rt")
# chloride mini legend
ly0 = SY + SH + 44
items = [("< 300", "#2f6fa6"), ("300–1000", "#9cc9dc"), ("1000–3000", "#f3d29a"), ("3000–7500", "#e8915a"), ("> 7500 mg/l", "#6d1a36")]
x = SX
for t, c in items:
    d.rectangle((x, ly0, x + 22, ly0 + 22), fill=hexc(c))
    d.text((x + 27, ly0 + 11), t, font=pop(15), fill=INK, anchor="lm")
    x += 27 + d.textlength(t, font=pop(15)) + 12
d.line([(SX, ly0 + 46), (SX + 30, ly0 + 46)], fill=(255, 255, 255), width=5)
d.line([(SX, ly0 + 46), (SX + 30, ly0 + 46)], fill=(150, 140, 125), width=1)
d.text((SX + 38, ly0 + 46), "1000 mg/l: fresh turns brackish", font=pop(17), fill=INK, anchor="lm")

# ------------------------------------------------------------------ borehole legend (lower right)
BX, BY = 2030, 1540
d.text((BX - 30, BY - 84), "DRILL DOWN UNTIL", font=pop(23, "Medium"), fill=MUTED)
d.text((BX - 30, BY - 54), "IT TURNS BRACKISH", font=pop(23, "Medium"), fill=MUTED)
cw, seg = 70, 82
d.rounded_rectangle((BX - 6, BY + 4, BX + cw + 6, BY + 14 + 6 * seg + 10), radius=10, fill=(90, 80, 70))
for i, c in enumerate(CLS):
    y0 = BY + 14 + i * seg
    d.rectangle((BX, y0, BX + cw, y0 + seg), fill=hexc(c))
    d.text((BX + cw + 22, y0 + seg / 2), LAB[i], font=pop(25), fill=INK, anchor="lm")
# drill bit
tip = BY + 14 + 6 * seg + 10
d.polygon([(BX - 6, tip), (BX + cw + 6, tip), (BX + cw / 2, tip + 46)], fill=(90, 80, 70))
# rig on top
d.rectangle((BX + cw / 2 - 4, BY - 16, BX + cw / 2 + 4, BY + 6), fill=(90, 80, 70))
d.text((BX + cw + 22, BY + 14 + 6 * seg + 36), "below ground level", font=pop(19, "Light"), fill=MUTED, anchor="lm")
for i in range(6):
    if i in (0,):
        d.text((BX - 14, BY + 14 + seg / 2), "salty", font=pop(18, "Medium"), fill=hexc("#8b2a3c"), anchor="rm")
d.text((BX - 14, BY + 14 + 5.5 * seg), "fresh", font=pop(18, "Medium"), fill=hexc("#2f6fa6"), anchor="rm")

# ------------------------------------------------------------------ footer
fy = S - 112
d.line([(90, fy - 14), (S - 90, fy - 14)], fill=(214, 206, 190), width=2)
d.text((90, fy), "#30DayMapChallenge 2026  ·  Day 23: Taste  ·  Map: Hans van der Kwast", font=pop(30, "Medium"), fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
d.text((S - 90 - d.textlength(mt, font=pop(24)), fy + 4), mt, font=pop(24), fill=MUTED)
d.text((90, fy + 50), "Data: Beschikbaarheid zoet grondwater © RIVM Atlas Natuurlijk Kapitaal (CC BY 4.0), national scale only  ·  "
       "FRESHEM Zeeland 3D © Provincie Zeeland / Deltares (public domain)  ·  Relief: Copernicus DEM GLO-90", font=pop(20, "Light"), fill=MUTED)

poster.save("how_deep_until_it_tastes_salty.png", optimize=True)
poster.resize((1200, 1200), Image.LANCZOS).save("prev.png")
print("map", MX, MY, MW, MH, "inset", IW, IH)
