import math
from PIL import Image, ImageDraw, ImageFont
GF = "/usr/share/fonts/truetype/google-fonts/"
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)
RAW = "0:2.2, 10:1.6, 20:1.5, 30:1.7, 40:2.7, 50:3.6, 60:2.7, 70:2.0, 80:1.9, 90:2.3, 100:2.1, 110:1.6, 120:1.1, 130:0.9, 140:1.0, 150:1.6, 160:2.8, 170:3.2, 180:3.8, 190:5.6, 200:3.9, 210:4.4, 220:5.6, 230:4.5, 240:4.9, 250:3.9, 260:3.7, 270:3.4, 280:3.1, 290:2.2, 300:1.7, 310:1.5, 320:1.5, 330:1.8, 340:2.3, 350:2.6"
W = {int(k): float(v) for k, v in (p.split(":") for p in RAW.split(", "))}
def windrose(size=520, ink=(34, 40, 52), fill=(170, 160, 20), bg=None):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0) if bg is None else bg)
    d = ImageDraw.Draw(im); c = size / 2; R = size * 0.38; m = max(W.values())
    for p in (2, 4, 6):
        r = R * p / m; d.ellipse([c - r, c - r, c + r, c + r], outline=(200, 196, 188), width=2)
        tx, ty = c + r * math.sin(math.radians(135)), c - r * math.cos(math.radians(135)); d.text((tx + 4, ty), f"{p}%", font=pop(16), fill=(140, 140, 140))
    for deg, v in W.items():
        r = R * v / m; pts = [(c, c)]
        for a in (deg - 4.5, deg + 4.5):
            t = math.radians(a); pts.append((c + r * math.sin(t), c - r * math.cos(t)))
        d.polygon(pts, fill=fill + (230,), outline=tuple(int(x * .7) for x in fill))
    for lab, a in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
        t = math.radians(a); x, y = c + (R + 34) * math.sin(t), c - (R + 34) * math.cos(t)
        w = d.textlength(lab, font=pop(24, "Medium")); d.text((x - w / 2, y - 16), lab, font=pop(24, "Medium"), fill=ink)
    return im
if __name__ == "__main__":
    im = windrose(); bg = Image.new("RGB", im.size, (241, 239, 234)); bg.paste(im, (0, 0), im); bg.save("windrose_preview.png")
    sw = sum(v for k, v in W.items() if 180 <= k <= 270); ne = sum(v for k, v in W.items() if 0 <= k <= 90)
    print("from S–W (180–270):", round(sw, 1), "%  from N–E (0–90):", round(ne, 1), "%  total dir:", round(sum(W.values()), 1))
