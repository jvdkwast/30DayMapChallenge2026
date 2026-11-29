"""Build a clean backdrop (land/water) and blend the heat maps on top. Output: map_square.png"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HEAT = "/mnt/user-data/uploads/3a90a880-image.png"
CROP = (1351, 180, 3911, 2740)
# world file (RD New, EPSG:28992)
PX, X0, Y0 = 127.77790207674052, -190438.75304896163, 648540.9371633505
def rd2px(x, y): return (x - X0) / PX, (Y0 - y) / PX

old_water = np.asarray(Image.open("water_mask.png")) > 127
nl_a = np.asarray(Image.open("nl_land.png")).astype(np.float32) / 255     # rasterised Nederland.gpkg (anti-aliased)
nl = nl_a > 0.5
heat = np.asarray(Image.open(HEAT).convert("RGB")).astype(np.float32)
H, W = nl.shape

# foreign land: non-water outside NL that connects to the image edge (Germany, Belgium, UK)
cand = (~old_water) & ~ndi.binary_dilation(nl, iterations=4)
lab, n = ndi.label(cand)
edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
foreign = np.isin(lab, edge[edge > 0])
foreign = ndi.binary_opening(foreign, iterations=2)
# close the gap between NL and its neighbours (left by the dilation above)
foreign |= ndi.binary_dilation(foreign, iterations=8) & ~nl & ~old_water
foreign_a = ndi.gaussian_filter(foreign.astype(np.float32), 1.2) * (1 - nl_a)
land_a = np.clip(nl_a + foreign_a, 0, 1)
water = land_a < 0.5

LAND_NL, LAND_OTHER = np.array([250, 247, 241]), np.array([234, 233, 229])
SEA_NEAR, SEA_FAR = np.array([214, 228, 238]), np.array([196, 214, 228])
# ignore tiny islands for the water lines (avoids 'bubbles')
lab2, n2 = ndi.label(~water)
sz = ndi.sum(np.ones_like(lab2), lab2, range(1, n2 + 1))
big_land = np.isin(lab2, np.where(sz >= 400)[0] + 1)
dist_land = ndi.distance_transform_edt(~big_land)
t = np.clip(dist_land / 220, 0, 1)[..., None]
sea = SEA_NEAR * (1 - t) + SEA_FAR * t
img = sea * (1 - land_a[..., None]) + (LAND_NL * nl_a[..., None] + LAND_OTHER * foreign_a[..., None])
img = np.where(land_a[..., None] > 0, img / np.maximum(1, 1), img)

# coastal water lines
for dpx, a in [(6, 0.45), (16, 0.30), (30, 0.20), (50, 0.12)]:
    ring = np.exp(-((dist_land - dpx) ** 2) / (2 * 1.1 ** 2)) * water * (ndi.distance_transform_edt(water) > 3)
    img = img * (1 - ring[..., None] * a) + np.array([150, 178, 200]) * ring[..., None] * a
# coastline + national border
coast = ndi.gaussian_filter((ndi.binary_dilation(~water, iterations=1) & water).astype(np.float32), 0.7)
img = img * (1 - coast[..., None] * 0.65) + np.array([115, 138, 160]) * coast[..., None] * 0.65
border = ndi.binary_dilation(nl, iterations=2) & ndi.binary_dilation(foreign, iterations=2)
border = ndi.gaussian_filter(border.astype(np.float32), 0.8)
img = img * (1 - border[..., None] * 0.55) + np.array([150, 140, 130]) * border[..., None] * 0.55

# heat maps: multiply blend, slightly boosted
mult = 1 - (1 - heat / 255) * 1.25
img = img * np.clip(mult, 0, 1)

im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).crop(CROP)
im.save("map_square.png")
print("saved map_square.png", im.size)
