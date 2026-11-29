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

