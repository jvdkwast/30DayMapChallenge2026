"""Day 27: the four panels as separate square images for an Instagram carousel."""
import math
import numpy as np
from PIL import Image, ImageDraw
exec(open("helpers_src.py").read())          # fonts, ss_text, projections, curved()

N = 2160                                      # output size (Instagram scales cleanly to 1080)
U = "/mnt/user-data/uploads/"
LIGHT, DARK = (232, 236, 240), (14, 15, 18)

SPECS = [
    dict(key="wind", n=1, src=U + "b581b653-image.png", crop=(0, 0, 4000, 4000),
         pgw=(445.75471698113204866, 2808713.44339622650295496, 4491286.55660377349704504),
         proj=lambda lo, la: laea(lo, la, 10, 52, 4321000, 3210000),
         word="WIND", kind="wind barbs", accent="#e6ecf1",
         sub="Storm Eunice  ·  18 Feb 2022, 14:00 CET  ·  10 m wind, isobars every 4 hPa",
         credit="Data: ERA5, Copernicus Climate Change Service / ECMWF  ·  coastlines: Natural Earth"),
    dict(key="water", n=2, src=U + "1851a267-image.png", crop=(60, 400, 1440, 1780),
         pgw=(3582.08955223880593621, -2880298.50746268639340997, 3680298.50746268685907125),
         proj=lambda lo, la: laea(lo, la, -62, 38),
         word="WATER", kind="streamlines", accent="#5fb3d9",
         sub="Gulf Stream surface currents  ·  1 Nov 2026  ·  1/12° model grid",
         credit="Data: Copernicus Marine Service, Global Ocean Physics Analysis and Forecast  ·  Natural Earth"),
    dict(key="fire", n=3, src=U + "8982489b-image.png", crop=(120, 180, 3880, 3940),
         pgw=(4.54627195005563056, 343929.59996609785594046, 3779269.33202082943171263),
         proj=lambda lo, la: utm(lo, la),
         word="FIRE", kind="traces", accent="#fc8d59",
         sub="Palisades fire, Los Angeles  ·  7–12 Jan 2025  ·  spread between satellite fire fronts",
         credit="Data: NASA FIRMS VIIRS 375 m, NIFC WFIGS perimeter, Copernicus DEM GLO-30  ·  © MapTiler © OpenStreetMap contributors"),
    dict(key="earth", n=4, src=U + "170207d6-image.png", crop=(396, 324, 3596, 3524),
         pgw=(11148.24987410663561604, -22248585.68892615288496017, 21451699.46466408297419548),
         proj=lambda lo, la: eqearth(lo, la),
         word="EARTH", kind="arrows", accent="#e0a458",
         sub="Tectonic plate motion  ·  NNR-MORVEL56  ·  speed in cm/yr",
         credit="Data: NNR-MORVEL56 (Argus et al. 2011), PB2002 plates (Bird 2003)  ·  Natural Earth"),
]

def build(sp):
    global poster, d
    x0, y0, x1, y1 = sp["crop"]; sc = N / (x1 - x0)
    poster = Image.open(sp["src"]).convert("RGB").crop((x0, y0, x1, y1)).resize((N, N), Image.LANCZOS)
    d = ImageDraw.Draw(poster)
    def P(lon, lat):
        X, Y = sp["proj"](lon, lat); px_, gx, gy = sp["pgw"]
        return ((X - gx) / px_ - x0) * sc, ((gy - Y) / px_ - y0) * sc
    def lab(xy, t, size=40, w="Medium", fill=LIGHT, italic=False, anchor="mm"):
        ss_text(xy, t, size, "LightItalic" if italic else w, fill=fill, anchor=anchor, stroke=6, stroke_fill=DARK)

    k = sp["key"]
    if k == "wind":
        lab(P(4.0, 55.6), "North Sea", 48, italic=True)
        lab(P(6.3, 52.45), "Netherlands", 40)
    if k == "water":
        core = [(490, 1072), (540, 1043), (590, 1018), (640, 1008), (700, 1001)]
        curved([((x - x0) * sc, (y - y0) * sc) for x, y in core], "Gulf Stream", pop(52, "MediumItalic"),
               hx("#c8f0ff"), DARK, offset=52, sw=6)
        lab(P(-81.5, 28.2), "Florida", 40)
        hp = P(-75.53, 35.25)
        d.ellipse((hp[0] - 9, hp[1] - 9, hp[0] + 9, hp[1] + 9), fill=LIGHT, outline=DARK, width=3)
        lab((hp[0] - 22, hp[1]), "Cape Hatteras", 36, anchor="rm")
        lab(P(-56.3, 48.6), "Newfoundland", 36)
    if k == "fire":
        lab(P(-118.528, 34.047), "Pacific Palisades", 38)
        lab(P(-118.602, 34.093), "Topanga", 38)
        lab(P(-118.655, 34.037), "Malibu", 38)
    if k == "earth":
        for (lo, la), (ax, ay), name, sub in [((-118.25, 34.05), (260, 300), "Los Angeles", "on the Pacific plate  ·  5.0 cm/yr"),
                                              ((5.0, 52.0), (None, 300), "Netherlands", "2.2 cm/yr")]:
            dx, dy = P(lo, la); ax = dx if ax is None else ax
            d.line([(dx, dy), (ax, ay)], fill=DARK, width=8); d.line([(dx, dy), (ax, ay)], fill=LIGHT, width=3)
            d.ellipse((dx - 10, dy - 10, dx + 10, dy + 10), fill=LIGHT, outline=DARK, width=3)
            ss_text((ax, ay - 60), name, 40, "Medium", fill=LIGHT, anchor="ms")
            ss_text((ax, ay - 14), sub, 32, "Light", fill=(190, 198, 206), anchor="ms")

    # ---- series tag (top left)
    tag = "Four elements, one renderer"
    tf = lora(52)
    tw = d.textlength(tag, font=tf) + d.textlength(f"   {sp['n']} / 4", font=pop(34, "Light")) + 70
    box = Image.new("RGBA", (int(tw), 92), (14, 15, 18, 205)); poster.paste(box, (40, 40), box)
    d.text((72, 52), tag, font=tf, fill=LIGHT)
    ss_text((72 + d.textlength(tag, font=tf), 66), f"   {sp['n']} / 4", 34, "Light", fill=(190, 198, 206))

    # ---- caption + credits (bottom left)
    tr = 12
    w_word = sum(d.textlength(c, font=pop(58, "Bold")) for c in sp["word"]) + tr * (len(sp["word"]) - 1)
    lines_w = max(w_word + d.textlength("  ·  " + sp["kind"], font=pop(58, "Light")),
                  d.textlength(sp["sub"], font=pop(34, "Light")), d.textlength(sp["credit"], font=pop(24, "Light")))
    bw, bh = int(lines_w + 80), 250
    if bw > N - 80: bw = N - 80
    box = Image.new("RGBA", (bw, bh), (14, 15, 18, 210)); poster.paste(box, (40, N - 40 - bh), box)
    bx, by = 80, N - 40 - bh + 26
    ss_text((bx, by), sp["word"], 58, "Bold", fill=hx(sp["accent"]), track=tr)
    ss_text((bx + w_word, by), "  ·  " + sp["kind"], 58, "Light", fill=LIGHT)
    ss_text((bx, by + 96), sp["sub"], 34, "Light", fill=(205, 212, 219))
    ss_text((bx, by + 150), "#30DayMapChallenge 2026  ·  Day 27: A new tool  ·  Map: Hans van der Kwast  ·  Made with QGIS",
            24, "Regular", fill=(170, 178, 188))
    ss_text((bx, by + 184), sp["credit"], 24, "Light", fill=(150, 158, 168))

    if k == "fire":                                   # "Pacific Ocean": search an all-sea spot above the caption box
        a = np.asarray(poster).astype(int)
        sea = (np.abs(a - np.array([14, 15, 18])).max(-1) < 12) | (np.abs(a - np.array([9, 10, 13])).max(-1) < 12)
        sea[N - 40 - bh - 10:, :] = False
        I = np.pad(sea.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
        ww, wh = 360, 70; best = None
        for y in range(int(N * 0.6), N - wh, 6):
            for x in range(0, N - ww, 6):
                c = I[y + wh, x + ww] - I[y, x + ww] - I[y + wh, x] + I[y, x]
                if c >= ww * wh * 0.99:
                    sc_ = y - abs(x + ww / 2 - N * 0.45) * 0.2
                    if best is None or sc_ > best[0]: best = (sc_, x, y)
        if best: lab((best[1] + ww / 2, best[2] + wh / 2), "Pacific Ocean", 44, italic=True, fill=(170, 178, 188))

    out = f"day27_{sp['n']}_{k}.png"
    poster.save(out, optimize=True); print(out)

for sp in SPECS:
    build(sp)
