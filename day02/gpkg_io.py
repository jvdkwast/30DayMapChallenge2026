"""Minimal GeoPackage LineString reader (no GDAL needed)."""
import sqlite3, struct
import numpy as np

ENV = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}

def parse_gpb(b):
    flags = b[3]
    off = 8 + ENV[(flags >> 1) & 7]
    w = b[off:]
    bo = "<" if w[0] == 1 else ">"
    gtype = struct.unpack(bo + "I", w[1:5])[0]
    base = gtype % 1000
    dims = 2
    if gtype >= 3000: dims = 4
    elif gtype >= 1000: dims = 3
    if gtype & 0x80000000: dims = 3; base = gtype & 0xFF
    assert base == 2, f"not a LineString: {gtype}"
    n = struct.unpack(bo + "I", w[5:9])[0]
    a = np.frombuffer(w[9:9 + n * dims * 8], dtype=bo + "f8").reshape(n, dims)
    return a[:, :2]

def read_lines(path):
    c = sqlite3.connect(path)
    t, srs = c.execute("select table_name, srs_id from gpkg_contents").fetchone()
    rows = c.execute(f'select geom, "ORDER", NODE_A, NODE_B, LENGTH from "{t}"').fetchall()
    geoms = [parse_gpb(r[0]) for r in rows]
    order = np.array([r[1] for r in rows]); na = np.array([r[2] for r in rows])
    nb = np.array([r[3] for r in rows]); ln = np.array([r[4] for r in rows])
    return geoms, order, na, nb, ln, srs

def stream_counts(order, na, nb):
    """Strahler stream counts: a stream of order u starts at a segment with no
    upstream segment (NODE_B == its NODE_A) of the same order."""
    up = {}
    for o, b in zip(order, nb):
        up.setdefault(b, set()).add(o)
    counts = {}
    for o, a in zip(order, na):
        if o not in up.get(a, set()):
            counts[o] = counts.get(o, 0) + 1
    return dict(sorted(counts.items()))
