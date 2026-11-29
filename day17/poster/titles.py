import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
NIGHT = (10, 20, 36)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)
W, H = 1400, 330

def glow(base, mask_img, colour, radius, strength):
    g = Image.new("RGBA", base.size, colour + (0,))
    a = mask_img.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * strength)))
    g.putalpha(a); base.alpha_composite(g)

# ---------- A: neon sign --------------------------------------------------------------------
def neon(text1="WATERWAYS", text2="after dark"):
    im = Image.new("RGBA", (W, H), NIGHT + (255,))
    f1 = pop(118, "Light"); f2 = lora(120, 600)
    m1 = Image.new("L", (W, H), 0); d1 = ImageDraw.Draw(m1)
    d1.text((40, 40), text1, font=f1, fill=0, stroke_width=4, stroke_fill=255)
    x2 = 40 + 160; m2 = Image.new("L", (W, H), 0); d2 = ImageDraw.Draw(m2)
    d2.text((x2 + 250, 150), text2, font=f2, fill=0, stroke_width=4, stroke_fill=255)
    for m, col in ((m1, (150, 220, 255)), (m2, (255, 170, 60))):
        glow(im, m, col, 34, 2.2); glow(im, m, col, 12, 2.6)
        core = Image.new("RGBA", (W, H), (255, 250, 240, 0)); core.putalpha(m); im.alpha_composite(core)
    return im

# ---------- B: title made of lights ---------------------------------------------------------
def dots(text="Waterways After Dark"):
    random.seed(7)
    im = Image.new("RGBA", (W, H), NIGHT + (255,))
    sz = 150
    while ImageDraw.Draw(Image.new("L", (1, 1))).textlength(text, font=pop(sz, "Bold")) > W - 60: sz -= 4
    f = pop(sz, "Bold")
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((30, 70), text, font=f, fill=255)
    a = np.array(m); step = 9
    pts = [(x, y) for y in range(0, H, step) for x in range(0, W, step) if a[y, x] > 128]
    cols = [(255, 236, 196)] * 14 + [(255, 90, 80), (70, 255, 150), (255, 210, 70)]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(core)
    for x, y in pts:
        c = random.choice(cols); r = 3.2
        dl.ellipse([x - 9, y - 9, x + 9, y + 9], fill=c + (230,))
        dc.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 238, 255))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))
    im.alpha_composite(core)
    return im

# ---------- C: lighthouse beam sweeping over the title ---------------------------------------
def beam(text="Waterways After Dark"):
    im = Image.new("RGBA", (W, H), NIGHT + (255,))
    ox, oy = 40, 230                          # the lamp
    yy, xx = np.mgrid[0:H, 0:W]
    ang = np.degrees(np.arctan2(yy - oy, xx - ox)); dist = np.hypot(xx - ox, yy - oy)
    centre, half = -6, 11                          # beam direction (deg, image coords) and half-width
    soft = np.clip(1 - np.abs(ang - centre) / half, 0, 1) ** 1.5
    fall = np.clip(1 - dist / 1500, 0, 1) ** 0.8
    alpha = (soft * fall * 120).astype(np.uint8)
    b = Image.new("RGBA", (W, H), (255, 222, 160, 0)); b.putalpha(Image.fromarray(alpha))
    im.alpha_composite(b.filter(ImageFilter.GaussianBlur(4)))
    f = lora(112, 700)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((110, 80), text, font=f, fill=255)
    glow(im, m, (255, 190, 90), 38, 1.6); glow(im, m, (255, 225, 160), 10, 1.4)
    t = Image.new("RGBA", (W, H), (255, 246, 228, 0)); t.putalpha(m); im.alpha_composite(t)
    d = ImageDraw.Draw(im)
    g = Image.new("L", (W, H), 0); ImageDraw.Draw(g).ellipse([ox - 10, oy - 10, ox + 10, oy + 10], fill=255)
    glow(im, g, (255, 230, 170), 16, 3)
    d.ellipse([ox - 7, oy - 7, ox + 7, oy + 7], fill=(255, 252, 240))
    return im

sheet = Image.new("RGB", (W, 3 * H + 120), (30, 30, 30))
dd = ImageDraw.Draw(sheet)
for i, (lab, fn) in enumerate([("A  Neon sign", neon), ("B  Made of lights", dots), ("C  Lighthouse beam", beam)]):
    sheet.paste(fn().convert("RGB"), (0, 40 + i * (H + 40)))
    dd.text((10, 8 + i * (H + 40)), lab, font=pop(24, "Medium"), fill=(220, 220, 220))
sheet.save("title_options.png")
