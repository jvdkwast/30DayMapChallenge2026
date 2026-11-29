"""Dune lettering: text as a sand 'DEM' - hillshaded, wind-rippled, grainy, with blown sand.
Usage: python3 dune_lettering.py "Duinpannen" out.png [font_path] [height_px]"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter, map_coordinates

TEXT = sys.argv[1] if len(sys.argv) > 1 else "Duinpannen"
OUT = sys.argv[2] if len(sys.argv) > 2 else "duinpannen_title.png"
FONT = sys.argv[3] if len(sys.argv) > 3 else "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
H = int(sys.argv[4]) if len(sys.argv) > 4 else 700
rng = np.random.default_rng(3)

# 1. text mask
font = ImageFont.truetype(FONT, int(H * 0.72))
tmp = Image.new("L", (10, 10)); d = ImageDraw.Draw(tmp)
l, t, r, b = d.textbbox((0, 0), TEXT, font=font)
pad = int(H * 0.35)
W = r - l + 2 * pad; HH = b - t + 2 * pad
mask = Image.new("L", (W, HH), 0)
ImageDraw.Draw(mask).text((pad - l, pad - t), TEXT, font=font, fill=255)
m = np.asarray(mask, dtype=np.float32) / 255

# 2. wind warp: letters lean downwind and their tops undulate like dune crests
yy, xx = np.mgrid[0:HH, 0:W].astype(np.float32)
base = pad + (b - t)                                    # text baseline (approx)
height_frac = np.clip((base - yy) / (b - t), 0, 1)      # 0 at base, 1 at top
shear = -0.16 * (b - t) * height_frac ** 1.6            # tops pushed to the right (sample from left)
wave = 0.05 * (b - t) * np.sin(xx / (W / 6.5) * 2 * np.pi) * height_frac
m = map_coordinates(m, [yy + wave, xx + shear], order=1, mode="constant")

# 2b. a dune drift along the baseline that half-buries the letters (tapers at the ends)
bh = (b - t)
x0, x1 = pad * 0.5, W - pad * 0.3
u = np.clip((xx[0] - x0) / (x1 - x0), 0, 1)
env = np.clip(np.sin(np.pi * u), 0, 1) ** 0.6                                    # 0 at both ends
hump = 0.30 * bh + 0.07 * bh * np.sin(u * 2 * np.pi * 2.3 + 0.8) + 0.03 * bh * np.sin(xx[0] / 97.0)
bottom = base + 0.16 * bh
crest_y = bottom - env * hump
drift = ((yy > crest_y[None, :]) & (yy < bottom)).astype(np.float32)
drift = (gaussian_filter(drift, 2) > 0.5).astype(np.float32)
fade = np.clip((bottom - yy) / (0.14 * bh), 0, 1) ** 0.8         # fades out towards the bottom
m_letters = m.copy()
m = np.maximum(m, drift)

# 3. treat the letters as a DEM: rounded mounds with a gentle windward and steep lee side
dem = gaussian_filter(m, H * 0.035) * m
dem = dem + 0.25 * gaussian_filter(m, H * 0.012) * m
gy, gx = np.gradient(dem * H * 0.9)
az, alt = np.deg2rad(300), np.deg2rad(38)                # sun from the north-west, like a hillshade
slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
shade = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
shade = np.clip(shade, 0, 1)

# 4. sand colours + wind ripples + grain
sand_light, sand_mid, sand_dark = np.array([246, 222, 170]), np.array([226, 187, 120]), np.array([170, 120, 62])
ripple = np.sin((yy * 0.32 + 9 * np.sin(xx / 70.0) + 2.5 * np.sin(xx / 23.0 + yy / 50.0)) * (700 / H))
ripple = np.clip(ripple, 0, 1) ** 6 * 0.6
grain = rng.normal(0, 1, (HH, W)).astype(np.float32)
s = np.clip(shade * 1.15 - ripple * 0.18 + grain * 0.05, 0, 1)[..., None]
col = np.where(s > 0.55, sand_mid + (sand_light - sand_mid) * ((s - 0.55) / 0.45),
               sand_dark + (sand_mid - sand_dark) * (s / 0.55))
col = col + grain[..., None] * 6

# 5. alpha: letters + blown sand streaming downwind from the crests + soft shadow
alpha = np.clip(np.maximum(m_letters, drift * fade), 0, 1)
crest = np.clip(m - map_coordinates(m, [yy - 6, xx], order=1), 0, 1)     # upper edges
blow = np.zeros_like(m)
for k in range(1, 26):                                                    # smear crests downwind
    blow += map_coordinates(crest, [yy + k * 0.6, xx - k * 7], order=1) * (1 - k / 26)
blow = gaussian_filter(blow, 2.5)
speck = (rng.random((HH, W)) < 0.35).astype(np.float32)
blown = np.clip(blow * 0.55, 0, 0.75) * speck * (1 - m)
shadow = np.clip(gaussian_filter(map_coordinates(m, [yy - H * 0.015, xx - H * 0.025], order=1), H * 0.02) * 0.22, 0, 1) * (1 - m)

rgba = np.zeros((HH, W, 4), np.float32)
rgba[..., :3] = col * m[..., None] + sand_mid * blown[..., None] / np.maximum(blown[..., None] + shadow[..., None], 1e-6) * (1 - m[..., None])
rgba[..., :3] += np.array([90, 60, 25]) * (shadow[..., None] / np.maximum(blown[..., None] + shadow[..., None], 1e-6)) * (1 - m[..., None])
rgba[..., 3] = np.clip(alpha + blown + shadow, 0, 1) * 255
img = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA")
img = img.crop(img.getbbox())
img.save(OUT)
print("saved", OUT, img.size)
