import os, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GF = "/usr/share/fonts/truetype/google-fonts/"
PAPER = (241, 239, 234); INK = (34, 40, 52); MUTED = (96, 104, 116); NAVY = (8, 48, 107); AMBER = (214, 140, 20)
def lora(sz, w=700, italic=True):
    f = ImageFont.truetype(GF + ("Lora-Italic-Variable.ttf" if italic else "Lora-Variable.ttf"), sz)
    f.set_variation_by_axes([w]); return f
def pop(sz, w="Regular"): return ImageFont.truetype(GF + f"Poppins-{w}.ttf", sz)

S = 1080; M = 840; MX = (S - M) // 2; MY = 132
EXTENT_M = 200.0
FPS = 30
UP = "/mnt/user-data/uploads/"
maps = [Image.open(UP + p).convert("RGB").resize((M, M), Image.LANCZOS) for p in
        ("21139430-image.png", "1e31daa9-image.png", "8955a9c7-image.png")]
d3 = [Image.open(f"in/Day14{n:04d}.jpg").convert("RGB").resize((M, M), Image.LANCZOS) for n in range(1, 182)]

STAGES = [("THE MAP", "BGT: every kerb, tree and lamp post"),
          ("THE IMAGE", "Aerial photo, 8 cm pixels"),
          ("THE MEASUREMENT", "AHN6 LiDAR points, coloured by height"),
          ("THE TERRITORY", "AHN6 in 3D: the map has become the place")]

# ---- static frame chrome, drawn at 3x and downsampled (crisp small text) ----
K = 3
def down(img): return img.resize((S, S), Image.LANCZOS)
FOOT = [("#30DayMapChallenge 2026 · Day 14: Borgesian map · Map: Hans van der Kwast", 17, "Medium", INK),
        ("Made with QGIS · finishing touches with Claude · Inspired by J.L. Borges, \u201cOn Exactitude in Science\u201d (1946)", 13.5, "Light", MUTED),
        ("Data: BGT (Kadaster/PDOK) · Luchtfoto Beeldmateriaal Nederland (PDOK) · AHN6, Actueel Hoogtebestand Nederland (Het Waterschapshuis, ahn.nl)", 13.5, "Light", MUTED)]
big = Image.new("RGB", (S * K, S * K), PAPER); d = ImageDraw.Draw(big)
d.text((MX * K, 30 * K), "The Map Is the Territory", font=lora(50 * K), fill=NAVY)
d.text((MX * K, 92 * K), "Oude Haven & Cube Houses, Rotterdam  ·  200 × 200 m", font=pop(19 * K, "Light"), fill=INK)
fy = MY + M + 18
for i, (t, sz, w, col) in enumerate(FOOT):
    f = pop(int(sz * K), w)
    while d.textlength(t, font=f) > M * K:      # shrink if a line would overflow the map width
        f = pop(f.size - 1, w)
    d.text((MX * K, (fy + [0, 27, 47][i]) * K), t, font=f, fill=col)
base = down(big)

def stage_layer(i):
    L = Image.new("RGBA", (S * K, S * K), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    k, sub = STAGES[i]
    f1, f2 = pop(18 * K, "Medium"), pop(15 * K, "Light")
    num = f"{i + 1}/4  "
    tw = dl.textlength(num, font=f1) + sum(dl.textlength(c, font=f1) + 4 * K for c in k)
    bw = max(tw, dl.textlength(sub, font=f2)) + 36 * K
    x0, y0 = (MX + 18) * K, (MY + 18) * K
    dl.rounded_rectangle([x0, y0, x0 + bw, y0 + 72 * K], 10 * K, fill=PAPER + (232,))
    x = x0 + 18 * K
    dl.text((x, y0 + 12 * K), num, font=f1, fill=MUTED + (255,)); x += dl.textlength(num, font=f1)
    for c in k:
        dl.text((x, y0 + 12 * K), c, font=f1, fill=AMBER + (255,)); x += dl.textlength(c, font=f1) + 4 * K
    dl.text((x0 + 18 * K, y0 + 40 * K), sub, font=f2, fill=INK + (255,))
    return down(L)
STG = [stage_layer(i) for i in range(4)]

def scalebar():
    L = Image.new("RGBA", (S * K, S * K), (0, 0, 0, 0)); dl = ImageDraw.Draw(L)
    px50 = M / EXTENT_M * 50 * K
    x1 = (MX + M - 22) * K; x0 = x1 - px50; y = (MY + M - 34) * K
    dl.rounded_rectangle([x0 - 14 * K, y - 16 * K, x1 + 14 * K, y + 26 * K], 8 * K, fill=PAPER + (225,))
    for k in range(2):
        a = x0 + k * px50 / 2
        dl.rectangle([a, y, a + px50 / 2, y + 7 * K], fill=(INK if k == 0 else (251, 250, 247)) + (255,),
                     outline=INK + (255,), width=K)
    f = pop(12 * K)
    for k, t in [(0, "0"), (1, "25"), (2, "50 m")]:
        tw = dl.textlength(t, font=f)
        dl.text((x0 + k * px50 / 2 - (tw if k == 2 else tw / 2), y + 9 * K), t, font=f, fill=INK + (255,))
    return down(L)
SB = scalebar()

def frame(mapimg, stage_w, sb_alpha):
    im = base.copy(); im.paste(mapimg, (MX, MY))
    for i, w in enumerate(stage_w):
        if w > 0.001:
            L = STG[i].copy(); L.putalpha(L.split()[3].point(lambda v: int(v * w))); im.paste(L, (0, 0), L)
    dp = ImageDraw.Draw(im); cur = int(np.argmax(stage_w))
    for j in range(4):
        xs = MX + M - 4 * 40 + 6 + j * 40
        dp.rounded_rectangle([xs, 104, xs + 32, 110], 3, fill=AMBER if j <= cur else (205, 200, 190))
    if sb_alpha > 0.001:
        L = SB.copy(); L.putalpha(L.split()[3].point(lambda v: int(v * sb_alpha))); im.paste(L, (0, 0), L)
    return im

def ease(t): return t * t * (3 - 2 * t)
seq = []
def hold(img, st, n, sb=1):
    w = [0] * 4; w[st] = 1
    for _ in range(n): seq.append((img, w, sb))
def fade(a, b, sa, sb_, n, sba=1, sbb=1):
    for k in range(n):
        t = ease((k + 1) / n); w = [0] * 4; w[sa] += max(0, 1 - 2 * t); w[sb_] += max(0, 2 * t - 1)
        seq.append((Image.blend(a, b, t), w, sba * (1 - t) + sbb * t))

hold(maps[0], 0, 15)
fade(maps[0], maps[1], 0, 1, 45); hold(maps[1], 1, 15)
# morph: zoom/tilt the static AHN6 into the first 3D frame (homography from SIFT registration)
import cv2
H = np.load("H.npy"); Hinv = np.linalg.inv(H)
st_np = np.array(maps[1]); f1_np = np.array(d3[0])   # aerial photo (aligned with static AHN6) -> first 3D frame
NM = 45
for k in range(NM):
    t = ease((k + 1) / NM)
    Ht = (1 - t) * np.eye(3) + t * H; Ht /= Ht[2, 2]
    a = cv2.warpPerspective(st_np, Ht, (M, M), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    G = Ht @ Hinv; G /= G[2, 2]
    b = cv2.warpPerspective(f1_np, G, (M, M), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    vm = cv2.warpPerspective(np.full((M, M), 1.0, np.float32), G, (M, M), flags=cv2.INTER_LINEAR)
    vm = cv2.erode(vm, np.ones((7, 7), np.uint8))
    vm = cv2.GaussianBlur(vm, (0, 0), 5)[..., None]          # feathered edge of the 3D frame
    al = np.clip((t - 0.15) / 0.75, 0, 1)       # photo dissolves into points while zooming
    ae = al
    mix = a.astype(float) * (1 - ae) + b.astype(float) * ae
    w = [0] * 4; w[1] = max(0, 1 - 2 * t); w[2] = max(0, 2 * t - 1)
    seq.append((Image.fromarray(mix.astype(np.uint8)), w, 1 - t))
hold(d3[0], 2, 15, 0)                         # first 3D frame = the measurement
NL = 20                                       # label: measurement -> territory as the camera starts
for i, im in enumerate(d3):
    t = min(1, i / NL)
    seq.append((im, [0, 0, max(0, 1 - 2 * t), max(0, 2 * t - 1) if i < NL else 1], 0))
hold(d3[-1], 3, 20, 0)
fade(d3[-1], maps[0], 3, 0, 45, 0, 1)   # loop back to the map

out = "frames"; shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
for i, (img, w, sb) in enumerate(seq):
    frame(img, w, sb).save(f"{out}/f{i:04d}.png")
print(len(seq), "frames,", len(seq) / FPS, "s")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{out}/f%04d.png",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "the_map_is_the_territory.mp4"], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "the_map_is_the_territory.mp4", "-vf",
                "fps=12,scale=480:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=sierra2_4a",
                "the_map_is_the_territory.gif"], check=True)
