import os, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

GF = "/usr/share/fonts/truetype/google-fonts/"
def lora(sz, w=700):
    f = ImageFont.truetype(GF + "Lora-Italic-Variable.ttf", sz); f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

N = 1080; FPS = 30
mp = Image.open("map_crop.png").convert("RGB").resize((N, N), Image.LANCZOS)
ph = Image.open("photo_crop.png").convert("RGB").resize((N, N), Image.LANCZOS)
A = np.asarray(mp).astype(np.float32); B = np.asarray(ph).astype(np.float32)
water = ((A[..., 2] - A[..., 0]) > 60).astype(np.uint8) * 255
wm = np.asarray(Image.fromarray(water).filter(ImageFilter.GaussianBlur(2))).astype(np.float32)[..., None] / 255

def overlay(caption, sub):
    K = 3
    o = Image.new("RGBA", (N * K, N * K), (0, 0, 0, 0)); d = ImageDraw.Draw(o)
    d.rectangle((0, (N - 150) * K, N * K, N * K), fill=(20, 22, 26, 185))
    d.text((40 * K, (N - 118) * K), caption, font=lora(50 * K, 700), fill=(255, 255, 255))
    d.text((40 * K, (N - 46) * K), sub, font=pop(19 * K), fill=(220, 220, 220))
    return np.asarray(o.resize((N, N), Image.LANCZOS)).astype(np.float32)

FOOT = "#30DayMapChallenge 2026 · Day 25: Is this a map? · Map: Hans van der Kwast · Made with QGIS"
OV1 = overlay("Is this a map?", FOOT)
OV2 = overlay("No – it's a tree.", "Photographed in a park in Groningen. Branches became rivers; the rest is invented.")
ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))

def frame(t_land, t_water, ov, ov_a):
    w = (1 - wm) * t_land + wm * t_water
    img = A * (1 - w) + B * w
    if ov is not None and ov_a > 0:
        a = ov[..., 3:4] / 255 * ov_a
        img = img * (1 - a) + ov[..., :3] * a
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

out = "frames"; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
seq = []
seq += [(0, 0, OV1, 1)] * int(2.5 * FPS)                       # map
T = int(3.0 * FPS)
for i in range(T):                                              # land fades first, rivers linger
    u = i / (T - 1)
    seq.append((ss(u / 0.65), ss((u - 0.35) / 0.65), OV1 if u < 0.5 else OV2, abs(1 - 2 * u) ** 0.7))
seq += [(1, 1, OV2, 1)] * int(2.5 * FPS)                       # tree
T2 = int(1.5 * FPS)
for i in range(T2):                                             # quick crossfade back
    u = ss(i / (T2 - 1))
    seq.append((1 - u, 1 - u, OV2 if u < 0.5 else OV1, abs(1 - 2 * u)))
seq += [(0, 0, OV1, 1)] * int(1.0 * FPS)
for n, (tl, tw, ov, oa) in enumerate(seq):
    frame(tl, tw, ov, oa).save(f"{out}/f{n:04d}.png")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{out}/f%04d.png",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                "is_this_a_map.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{out}/f%04d.png",
                "-vf", "fps=15,scale=640:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse",
                "is_this_a_map.gif"], check=True)
print(len(seq) / FPS, "s")
frame(0.5, 0.1, OV1, 0).save("/tmp/mid.png")
