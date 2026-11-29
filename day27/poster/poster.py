import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

SS = 4
def ss_text(xy, text, size, w="Regular", fill=(0, 0, 0), anchor="la", stroke=0, stroke_fill=None, track=0, font=None):
    """render text at SS x size and downsample: even letter and word spacing at small sizes"""
    f = font_big(font, size) if font else pop(size * SS, w)
    dd = ImageDraw.Draw(Image.new("L", (1, 1)))
    if track:                                             # letter-spaced: lay out glyph by glyph at high resolution
        adv = [dd.textlength(c, font=f) for c in text]
        width = sum(adv) + track * SS * (len(text) - 1)
        asc, desc = f.getmetrics(); pad = 4 * SS + stroke * SS
        lay = Image.new("RGBA", (int(width) + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        x = pad
        for c, a in zip(text, adv):
            ld.text((x, pad), c, font=f, fill=fill); x += a + track * SS
        bx0, by0 = -pad, -pad
        if anchor[0] == "m": bx0 -= width / 2
        elif anchor[0] == "r": bx0 -= width
    else:
        bb = dd.textbbox((0, 0), text, font=f, anchor=anchor, stroke_width=stroke * SS)
        pad = 4 * SS
        lay = Image.new("RGBA", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
        ImageDraw.Draw(lay).text((-bb[0] + pad, -bb[1] + pad), text, font=f, fill=fill, anchor=anchor,
                                 stroke_width=stroke * SS, stroke_fill=stroke_fill)
        bx0, by0 = bb[0] - pad, bb[1] - pad
    small = lay.resize((max(1, round(lay.width / SS)), max(1, round(lay.height / SS))), Image.LANCZOS)
    poster.paste(small, (round(xy[0] + bx0 / SS), round(xy[1] + by0 / SS)), small)
    return small.width
def font_big(f, size):
    return ImageFont.truetype(f.path, size * SS)

S = 2400
PAPER = (247, 245, 240); INK = (16, 40, 72); MUTED = (105, 112, 125)
DARK = (14, 15, 18); LIGHT = (232, 236, 240)
hx = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
U = "/mnt/user-data/uploads/"

# ------------------------------------------------------------------ projections (lon/lat -> map x/y)
A_WGS, F_WGS = 6378137.0, 1 / 298.257223563
def utm(lon, lat, zone=11):
    a, f = A_WGS, F_WGS; e2 = f * (2 - f); ep2 = e2 / (1 - e2); k0 = 0.9996
    lam0 = math.radians(-183 + 6 * zone); phi, lam = math.radians(lat), math.radians(lon)
    N = a / math.sqrt(1 - e2 * math.sin(phi) ** 2); T = math.tan(phi) ** 2; C = ep2 * math.cos(phi) ** 2
    Aa = math.cos(phi) * (lam - lam0)
    M = a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi)
             + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi) - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    x = k0 * N * (Aa + (1 - T + C) * Aa ** 3 / 6 + (5 - 18 * T + T ** 2 + 72 * C - 58 * ep2) * Aa ** 5 / 120) + 500000
    y = k0 * (M + N * math.tan(phi) * (Aa ** 2 / 2 + (5 - T + 9 * C + 4 * C ** 2) * Aa ** 4 / 24
                                        + (61 - 58 * T + T ** 2 + 600 * C - 330 * ep2) * Aa ** 6 / 720))
    return x, y
def laea(lon, lat, lon0, lat0, x0=0.0, y0=0.0, R=6371007.2):     # spherical (authalic) LAEA, ample for labels
    phi, lam, p0, l0 = map(math.radians, (lat, lon, lat0, lon0))
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(phi) + math.cos(p0) * math.cos(phi) * math.cos(lam - l0)))
    return (x0 + R * k * math.cos(phi) * math.sin(lam - l0),
            y0 + R * k * (math.cos(p0) * math.sin(phi) - math.sin(p0) * math.cos(phi) * math.cos(lam - l0)))

def eqearth(lon, lat):                                      # EPSG:8857 Equal Earth (ellipsoidal, authalic latitude)
    A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
    e2 = 0.00669437999014; phi = math.radians(lat)
    beta = phi - (e2 / 3 + 31 * e2 * e2 / 180) * math.sin(2 * phi) + (17 * e2 * e2 / 360) * math.sin(4 * phi)
    R = 6371007.180918475; th = math.asin(math.sqrt(3) / 2 * math.sin(beta)); t2 = th * th; t6 = t2 ** 3
    return (2 * math.sqrt(3) * R * math.radians(lon) * math.cos(th) / (3 * (A1 + 3 * A2 * t2 + t6 * (7 * A3 + 9 * A4 * t2))),
            R * th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2)))

# ------------------------------------------------------------------ panels: source, georef, crop
# crop = (x0, y0, x1, y1) in source pixels; every crop has the panel aspect PW:PH
PW, PH = 1090, 930
AR = PW / PH
def crop_box(cx, cy, w):
    h = w / AR; return (int(round(cx - w / 2)), int(round(cy - h / 2)), int(round(cx + w / 2)), int(round(cy + h / 2)))
PANELS = {
    "wind":  dict(src=U + "b581b653-image.png", pgw=(445.75471698113204866, 2808713.44339622650295496, 4491286.55660377349704504),
                  proj=lambda lo, la: laea(lo, la, 10, 52, 4321000, 3210000), crop=crop_box(2000, 2000, 4000)),
    "water": dict(src=U + "1851a267-image.png", pgw=(3582.08955223880593621, -2880298.50746268639340997, 3680298.50746268685907125),
                  proj=lambda lo, la: laea(lo, la, -62, 38), crop=(60, 520, 1440, 520 + round(1380 / AR))),
    "fire":  dict(src=U + "8982489b-image.png", pgw=(4.54627195005563056, 343929.59996609785594046, 3779269.33202082943171263),
                  proj=lambda lo, la: utm(lo, la), crop=(100, 400, 3900, 400 + round(3800 / AR))),
    "earth": dict(src=U + "170207d6-image.png", pgw=(11148.24987410663561604, -22248585.68892615288496017, 21451699.46466408297419548),
                  proj=lambda lo, la: eqearth(lo, la), crop=crop_box(1996, 1924, 3170)),
}

poster = Image.new("RGB", (S, S), PAPER)
d = ImageDraw.Draw(poster)

GX0, GY0, GAP = 90, 300, 40
POS = {"wind": (GX0, GY0), "water": (GX0 + PW + GAP, GY0),
       "fire": (GX0, GY0 + PH + GAP), "earth": (GX0 + PW + GAP, GY0 + PH + GAP)}

def place(name):
    p = PANELS[name]; im = Image.open(p["src"]).convert("RGB")
    x0, y0, x1, y1 = p["crop"]
    tile = im.crop((x0, y0, x1, y1)).resize((PW, PH), Image.LANCZOS)
    ox, oy = POS[name]; poster.paste(tile, (ox, oy))
    sc = PW / (x1 - x0)
    def to_px(lon, lat):
        X, Y = p["proj"](lon, lat); px_, gx, gy = p["pgw"]
        return ox + ((X - gx) / px_ - x0) * sc, oy + ((gy - Y) / px_ - y0) * sc
    return to_px, sc, im, (x0, y0)

def label(xy, t, size=24, w="Medium", fill=LIGHT, halo=DARK, anchor="mm", sw=4, font=None):
    ss_text(xy, t, font.size if font else size, w, fill=fill, anchor=anchor, stroke=sw, stroke_fill=halo, font=font)

def caption(name, word, kind, sub, accent):
    ox, oy = POS[name]
    f2, f3 = pop(30, "Light"), pop(19, "Light")
    tr = 7
    w_word = sum(d.textlength(c, font=pop(30, "Bold")) for c in word) + tr * (len(word) - 1)
    w = max(w_word + d.textlength("  ·  " + kind, font=f2), d.textlength(sub, font=f3)) + 48
    box = Image.new("RGBA", (int(w), 96), (14, 15, 18, 200))
    poster.paste(box, (ox + 22, oy + PH - 118), box)
    x = ox + 44; y = oy + PH - 104
    ss_text((x, y), word, 30, "Bold", fill=accent, track=tr)
    ss_text((x + w_word, y), "  ·  " + kind, 30, "Light", fill=LIGHT)
    ss_text((x, y + 50), sub, 19, "Light", fill=(190, 198, 206))

def curved(path, text, font, fill, halo, offset, start_frac=0.5, sw=4):
    pts = np.array(path, float)
    for _ in range(3):                                     # Chaikin smoothing
        q = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]): q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        pts = np.array(q + [pts[-1]])
    seg = np.diff(pts, axis=0); L = np.r_[0, np.cumsum(np.hypot(*seg.T))]
    widths = [d.textlength(c, font=font) * 1.06 for c in text]
    s = L[-1] * start_frac - sum(widths) / 2
    glyphs = []
    for c, w in zip(text, widths):
        sm = s + w / 2; i = int(np.clip(np.searchsorted(L, sm) - 1, 0, len(seg) - 1))
        t = (sm - L[i]) / max(L[i + 1] - L[i], 1e-9); p = pts[i] + t * seg[i]
        ang = math.atan2(seg[i][1], seg[i][0]); nrm = np.array([-math.sin(ang), math.cos(ang)])
        glyphs.append((c, p + nrm * offset, ang)); s += w
    for layer in ("halo", "fill"):
        for c, p, ang in glyphs:
            tl = Image.new("RGBA", (font.size * 2, font.size * 2), (0, 0, 0, 0))
            kw = dict(fill=halo, stroke_width=sw, stroke_fill=halo) if layer == "halo" else dict(fill=fill)
            ImageDraw.Draw(tl).text((tl.width / 2, tl.height / 2), c, font=font, anchor="mm", **kw)
            tl = tl.rotate(-math.degrees(ang), resample=Image.BICUBIC)
            poster.paste(tl, (int(p[0] - tl.width / 2), int(p[1] - tl.height / 2)), tl)

# ------------------------------------------------------------------ WIND
P, sc, _, _ = place("wind")
label(P(4.0, 55.6), "North Sea", font=pop(26, "LightItalic"), fill=LIGHT)
label(P(6.3, 52.45), "Netherlands", size=22, w="Medium")
caption("wind", "WIND", "wind barbs", "Storm Eunice  ·  18 Feb 2022, 14:00 CET  ·  ERA5 10 m wind, isobars every 4 hPa", hx("#e6ecf1"))

# ------------------------------------------------------------------ WATER
P, sc, wim, (cx0, cy0) = place("water")
ox, oy = POS["water"]
core = [(490, 1072), (540, 1043), (590, 1018), (640, 1008), (700, 1001)]   # Gulf Stream core in the export (traced)
path = [(ox + (x - cx0) * sc, oy + (y - cy0) * sc) for x, y in core]
curved(path, "Gulf Stream", pop(28, "MediumItalic"), hx("#c8f0ff"), DARK, offset=30)
label(P(-81.5, 28.2), "Florida", size=22)
hp = P(-75.53, 35.25)
d.ellipse((hp[0] - 5, hp[1] - 5, hp[0] + 5, hp[1] + 5), fill=LIGHT, outline=DARK, width=2)
label((hp[0] - 12, hp[1]), "Cape Hatteras", size=20, anchor="rm")
label(P(-56.3, 48.6), "Newfoundland", size=20)
caption("water", "WATER", "streamlines", "Gulf Stream surface currents  ·  1 Nov 2026  ·  Copernicus Marine, 1/12°", hx("#5fb3d9"))

# ------------------------------------------------------------------ FIRE
P, sc, _, _ = place("fire")
label(P(-118.528, 34.047), "Pacific Palisades", size=20)
label(P(-118.602, 34.093), "Topanga", size=20)
label(P(-118.655, 34.037), "Malibu", size=20)
label((POS["fire"][0] + 665, POS["fire"][1] + 778), "Pacific Ocean", font=pop(24, "LightItalic"), fill=(170, 178, 188))
caption("fire", "FIRE", "traces", "Palisades fire, Los Angeles  ·  7–12 Jan 2025  ·  spread between satellite fire fronts", hx("#fc8d59"))

# ------------------------------------------------------------------ EARTH
P, _, _, _ = place("earth")
eox, eoy = POS["earth"]
def callout(lonlat, anchor, name, sub):
    (dx, dy), (ax, ay) = P(*lonlat), anchor
    d.line([(dx, dy), (ax, ay)], fill=DARK, width=5); d.line([(dx, dy), (ax, ay)], fill=LIGHT, width=2)
    d.ellipse((dx - 6, dy - 6, dx + 6, dy + 6), fill=LIGHT, outline=DARK, width=2)
    ss_text((ax, ay - 34), name, 21, "Medium", fill=LIGHT, anchor="ms")
    ss_text((ax, ay - 8), sub, 17, "Light", fill=(190, 198, 206), anchor="ms")
callout((-118.25, 34.05), (eox + 160, eoy + 150), "Los Angeles", "on the Pacific plate  ·  5.0 cm/yr")
callout((5.0, 52.0), (P(5.0, 52.0)[0], eoy + 150), "Netherlands", "2.2 cm/yr")
caption("earth", "EARTH", "arrows", "Tectonic plate motion  ·  NNR-MORVEL56  ·  speed in cm/yr", hx("#e0a458"))

# ------------------------------------------------------------------ title
TF = lora(118)
TX, TY = 90, 52
def textured(word_groups, x, y):
    """draw letter groups filled with map textures, with a thin ink outline"""
    for text, src, box in word_groups:
        w = d.textlength(text, font=TF)
        m = Image.new("L", (int(w) + 20, TF.size + 60), 0)
        ImageDraw.Draw(m).text((10, 10), text, font=TF, fill=255)
        bb = m.getbbox()
        tex = Image.open(src).convert("RGB").crop(box)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        sc_ = max(tw / tex.width, th / tex.height)
        tex = tex.resize((max(tw, int(tex.width * sc_)), max(th, int(tex.height * sc_))), Image.LANCZOS)
        full = Image.new("RGB", m.size, DARK); full.paste(tex.crop((0, 0, tw, th)), bb[:2])
        d.text((x, y), text, font=TF, fill=INK, stroke_width=3, stroke_fill=INK)     # outline
        poster.paste(full, (int(x) - 10, int(y) - 10), m)
        x += w
    return x
x = TX
d.text((x, TY), "Four ", font=TF, fill=INK); x += d.textlength("Four ", font=TF)
x = textured([("el", U + "b581b653-image.png", (1750, 2950, 2300, 3330)),     # wind barbs at the Channel
              ("em", U + "1851a267-image.png", (700, 880, 1000, 1060)),       # Gulf Stream meanders
              ("en", U + "8982489b-image.png", (900, 2450, 1700, 2950)),      # fire traces
              ("ts", U + "348be201-image.png", (2700, 1990, 3020, 2260))], x, TY)   # Indo-Australian plate arrows
d.text((x, TY), ", one renderer", font=TF, fill=INK)
ss_text((92, 206), "New in QGIS 4.4: the raster vector field renderer  ·  one tool, four symbol types: "
        "wind barbs, streamlines, traces and arrows", 28, "Light", fill=INK)

# ------------------------------------------------------------------ footer
fy = GY0 + 2 * PH + GAP + 30
d.line([(90, fy - 12), (S - 90, fy - 12)], fill=(214, 210, 200), width=2)
ss_text((90, fy), "#30DayMapChallenge 2026  ·  Day 27: A new tool  ·  Map: Hans van der Kwast", 30, "Medium", fill=INK)
mt = "Made with QGIS  ·  finishing touches with Claude"
ss_text((S - 90, fy + 4), mt, 24, "Regular", fill=MUTED, anchor="ra")
ss_text((90, fy + 48), "Wind: ERA5 (Copernicus Climate Change Service / ECMWF)  ·  Water: Copernicus Marine Service, Global Ocean Physics "
       "Analysis and Forecast  ·  Fire: NASA FIRMS VIIRS 375 m (S-NPP, NOAA-20, NOAA-21), perimeter NIFC WFIGS",
        19, "Light", fill=MUTED)
ss_text((90, fy + 76), "Earth: NNR-MORVEL56 (Argus et al. 2011), PB2002 plates (Bird 2003)  ·  Copernicus DEM GLO-30 via OpenTopography  ·  "
       "roads and water © MapTiler © OpenStreetMap contributors  ·  coastlines and land: Natural Earth",
        19, "Light", fill=MUTED)
print("footer bottom", fy + 76 + 26)

poster.save("four_elements_one_renderer.png", optimize=True)
