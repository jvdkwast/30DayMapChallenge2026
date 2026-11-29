"""Find the map extent of each exported PNG inside its GeoPackage by FFT cross-correlation."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from scipy.ndimage import gaussian_filter
sys.path.insert(0, ".")
from gpkg_io import read_lines

UP = "/mnt/user-data/uploads/"
CASES = {  # png, gpkg, scale-bar metres, measured bar px
    "taranaki": ("73da47fe-image.png", "gpkg/e58d2085-channels4.gpkg", 5000, 499),
    "ngorongoro": ("902db8ac-image.png", "gpkg/channels4_Ngoro.gpkg", 2000, 465),
    "valley": ("0ba9357f-image.png", "gpkg/98e6cc4a-channels5_Valley.gpkg", 10000, 370),
    "yanan": ("b7178b44-image.png", "gpkg/channels5_Yanan.gpkg", 10000, 321),
}
F = 6  # coarse factor (PNG pixels per coarse pixel)

def png_lines(path, f):
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    al = np.clip((255 - a[..., 0]) / 224, 0, 1)
    al[3100:, 2600:] = 0                      # mask scale bar
    n = al.shape[0] // f
    return al[:n * f, :n * f].reshape(n, f, n, f).mean((1, 3))

def raster(geoms, x0, y1, res, w, h):
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for g in geoms:
        px = (g[:, 0] - x0) / res; py = (y1 - g[:, 1]) / res
        d.line(list(zip(px, py)), fill=255, width=1)
    return np.asarray(im, dtype=np.float32) / 255

out = {}
for key, (png, gp, bar_m, bar_px) in CASES.items():
    geoms, *_ = read_lines(gp)
    allx = np.concatenate([g[:, 0] for g in geoms]); ally = np.concatenate([g[:, 1] for g in geoms])
    x0, x1, y0, y1 = allx.min(), allx.max(), ally.min(), ally.max()
    t = png_lines(UP + png, F); t = gaussian_filter(t, 1); t -= t.mean()
    best = None
    for s in np.linspace(0.96, 1.04, 9):
        mpp = bar_m / bar_px * s                    # metres per PNG pixel
        res = mpp * F
        w, h = int((x1 - x0) / res) + 1, int((y1 - y0) / res) + 1
        r = gaussian_filter(raster(geoms, x0, y1, res, w, h), 1)
        num = fftconvolve(r, t[::-1, ::-1], mode="valid")
        ones = np.ones_like(t)
        loc_sum = fftconvolve(r, ones, mode="valid"); loc_sq = fftconvolve(r * r, ones, mode="valid")
        var = np.maximum(loc_sq - loc_sum ** 2 / t.size, 1e-6)
        ncc = num / np.sqrt(var * (t ** 2).sum())
        iy, ix = np.unravel_index(np.argmax(ncc), ncc.shape)
        if best is None or ncc[iy, ix] > best[0]:
            best = (float(ncc[iy, ix]), float(mpp), int(ix), int(iy), res)
    score, mpp, ix, iy, res = best
    ext = 3507 * mpp
    left = x0 + ix * res; top = y1 - iy * res
    out[key] = {"xmin": left, "xmax": left + ext, "ymin": top - ext, "ymax": top, "mpp": mpp, "ncc": score}
    print(key, {k: round(v, 3) for k, v in out[key].items()})
json.dump(out, open("extents.json", "w"), indent=1)
