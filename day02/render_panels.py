"""Render each stream network as a panel image, styled by Strahler order, and compute network stats."""
import json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from scipy.ndimage import gaussian_filter
from PIL import Image
sys.path.insert(0, ".")
from gpkg_io import read_lines, stream_counts
from flat_filter import flat_mask, split_unflagged
FLAT_FILTER = {"ngorongoro"}   # remove straight flow paths across filled depressions

P = int(sys.argv[1]) if len(sys.argv) > 1 else 1580
SS = 2                                    # supersampling
GP = {"taranaki": "gpkg/e58d2085-channels4.gpkg", "ngorongoro": "gpkg/channels4_Ngoro.gpkg",
      "valley": "gpkg/98e6cc4a-channels5_Valley.gpkg", "yanan": "gpkg/channels5_Yanan.gpkg"}
EXT = json.load(open("extents.json"))

# width and colour are interpolated between the lowest and highest order VISIBLE in each panel
W_MIN, W_MAX = 0.8, 5.6                                                  # px at panel size P=1580
LOW, HIGH = np.array([62, 140, 196]), np.array([235, 251, 255])
BG = np.array([5, 17, 30])

def ramp(o, omax):
    return (o - 1) / max(omax - 1, 1)

def colour_for(omax):
    return lambda o: tuple((LOW * (1 - ramp(o, omax) ** 0.7) + HIGH * ramp(o, omax) ** 0.7) / 255)

def width_for(omax):
    return lambda o: W_MIN + (W_MAX - W_MIN) * ramp(o, omax) ** 1.2

def draw(geoms, order, e, widths, colfun, size, alpha=1.0):
    dpi = 100
    fig = plt.figure(figsize=(size / dpi, size / dpi), dpi=dpi)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    fig.patch.set_alpha(0); ax.patch.set_alpha(0)
    for o in sorted(set(order)):
        sel = [g for g, oo in zip(geoms, order) if oo == o]
        if not sel: continue
        lw = widths(o) * 72 / dpi * size / P
        ax.add_collection(LineCollection(sel, linewidths=lw, colors=[colfun(o)], alpha=alpha,
                                         capstyle="round", joinstyle="round"))
    ax.set_xlim(e["xmin"], e["xmax"]); ax.set_ylim(e["ymin"], e["ymax"])
    fig.canvas.draw()
    img = np.asarray(fig.canvas.buffer_rgba()).astype(np.float32) / 255
    plt.close(fig)
    return img

stats = {}
for key, path in GP.items():
    geoms, order, na, nb, ln, srs = read_lines(path)
    keep = ln > 0                                         # drop zero-length artefacts
    geoms = [g for g, k in zip(geoms, keep) if k]; order, na, nb, ln = order[keep], na[keep], nb[keep], ln[keep]
    e = EXT[key]
    # clip to a margin around the view for speed
    m = (e["xmax"] - e["xmin"]) * 0.05
    vis = [(g[:, 0].max() > e["xmin"] - m) & (g[:, 0].min() < e["xmax"] + m) &
           (g[:, 1].max() > e["ymin"] - m) & (g[:, 1].min() < e["ymax"] + m) for g in geoms]
    vg = [g for g, v in zip(geoms, vis) if v]; vo = order[np.array(vis)]
    if key in FLAT_FILTER:
        from scipy.spatial import cKDTree
        ng, no, removed = [], [], []
        for g, oo in zip(vg, vo):
            m = flat_mask(g)
            if m.any(): removed.append(g[m])
            for piece in split_unflagged(g, m):
                ng.append(piece); no.append(oo)
        tree = cKDTree(np.vstack(removed))
        # drop short pieces that lie on a removed flat path (dashes between removed runs)
        def mono(p):   # share of steps in the single most common D8 direction
            st = np.round(np.diff(p, axis=0), 1)
            _, c = np.unique(st, axis=0, return_counts=True)
            return c.max() / len(st)
        kept = [(p, oo) for p, oo in zip(ng, no)
                if not ((len(p) < 40 and np.median(tree.query(p)[0]) < 100) or (len(p) >= 8 and mono(p) > 0.9))]
        vg, vo = [p for p, _ in kept], np.array([oo for _, oo in kept])
    size = P * SS
    # visible max order (ignore orders with only a sliver in view)
    omax = int(vo.max()); wfun, cfun = width_for(omax), colour_for(omax)
    lines = draw(vg, vo, e, wfun, cfun, size)
    glow_src = draw(vg, vo, e, lambda o: wfun(o) * 1.8,
                    lambda o: (1, 1, 1, float(np.clip(ramp(o, omax) * 1.3 - 0.25, 0, 1))), size)[..., 3]
    g = gaussian_filter(glow_src, 9 * SS) * 1.4 + gaussian_filter(glow_src, 3 * SS) * 0.45
    g = np.clip(g, 0, 1)[..., None]
    base = np.zeros((size, size, 3), np.float32) + BG / 255
    yy, xx = np.mgrid[0:size, 0:size]
    vig = np.clip(np.hypot(xx - size / 2, yy - size / 2) / (size * 0.72), 0, 1)[..., None]
    base = base * (1 - vig * 0.6)
    base = base * (1 - g * 0.5) + np.array([40, 160, 220]) / 255 * g * 0.5
    a = lines[..., 3:4]
    base = base * (1 - a) + lines[..., :3] * a
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).resize((P, P), Image.LANCZOS)
    im.save(f"panel_{key}.png")

    sc = stream_counts(order, na, nb)
    o = np.array(list(sc)); n = np.array(list(sc.values()))
    slope = np.polyfit(o, np.log10(n), 1)[0]
    stats[key] = {"counts": {int(k): int(v) for k, v in sc.items()}, "rb": float(round(10 ** -slope, 2)),
                  "max_order": int(o.max()), "total_km": round(float(ln.sum()) / 1000),
                  "view_km": round((e["xmax"] - e["xmin"]) / 1000, 1), "view_max_order": omax}
    print(key, stats[key])
json.dump(stats, open("stats.json", "w"), indent=1)
