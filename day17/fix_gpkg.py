"""Add the major Dutch lighthouses (Brandaris etc.) to Day17_data.gpkg.
Light characters and nominal ranges: English Wikipedia, List of lighthouses in the Netherlands
(active lighthouses with an all-round white light). Positions: approximate WGS84 coordinates."""
import math, shutil, sqlite3, struct
from datetime import datetime, timezone

SRC, OUT = "/mnt/user-data/uploads/Day17_data.gpkg", "/home/claude/day17p/Day17_data_fixed.gpkg"
shutil.copy(SRC, OUT)
NM, RINGS, SRS = 1852.0, 40, 28992

# name, lat, lon, character, range (NM)
LIGHTS = [
    ("Brandaris", 53.3617, 5.2150, "Fl W 5s", 29),
    ("Bornrif (Ameland)", 53.4489, 5.6247, "Fl(3) W 15s", 30),
    ("Noordertoren (Schiermonnikoog)", 53.4881, 6.1514, "Fl(4) W 20s", 28),
    ("Vuurduin (Vlieland)", 53.2961, 5.0594, "Iso W 4s", 20),
    ("Eierland (Texel)", 53.1828, 4.8547, "Fl(2) W 10s", 29),
    ("Lange Jaap (Den Helder)", 52.9586, 4.7489, "Fl(4) W 20s", 30),
    ("J.C.J. van Speijk (Egmond aan Zee)", 52.6181, 4.6206, "Iso WR 10s", 18),
    ("Hoge vuurtoren IJmuiden", 52.4636, 4.5794, "Fl W 5s", 29),
    ("Noordwijk", 52.2481, 4.4339, "Oc(3) W 20s", 18),
    ("Scheveningen", 52.1047, 4.2647, "Fl(2) W 10s", 29),
    ("Maasvlakte", 51.9706, 4.0136, "Fl(5) W 20s", 28),
    ("Westhoofd (Ouddorp)", 51.8136, 3.8597, "Fl(3) W 15s", 30),
    ("Westerlichttoren (Haamstede)", 51.7097, 3.6908, "Fl(2+1) W 15s", 30),
    ("Hoge vuurtoren Westkapelle", 51.5292, 3.4436, "Fl W 3s", 28),
    ("Urk", 52.6614, 5.5978, "Fl W 5s", 18),
    ("Stavoren", 52.8833, 5.3550, "Iso W 4s", 12),
    ("Paard van Marken", 52.4583, 5.1500, "Oc W 8s", 9),
    ("De Ven (Enkhuizen)", 52.6842, 5.2589, "LFl W 10s", 11),
    ("Vuurtoreneiland (Durgerdam)", 52.3797, 5.0039, "Oc WR 5s", 14),
]

def rd(lat, lon):
    """WGS84 -> RD New (Schreutelkamp & Strang van Hees approximation, ~1 m)."""
    dp, dl = 0.36 * (lat - 52.15517440), 0.36 * (lon - 5.38720621)
    R = {(0, 1): 190094.945, (1, 1): -11832.228, (2, 1): -114.221, (0, 3): -32.391, (1, 0): -0.705,
         (3, 1): -2.340, (1, 3): -0.608, (0, 2): -0.008, (2, 3): 0.148}
    S = {(1, 0): 309056.544, (0, 2): 3638.893, (2, 0): 73.077, (1, 2): -157.984, (3, 0): 59.788,
         (0, 1): 0.433, (2, 2): -6.439, (1, 1): -0.032, (0, 4): 0.092, (1, 4): -0.054}
    x = 155000 + sum(v * dp ** p * dl ** q for (p, q), v in R.items())
    y = 463000 + sum(v * dp ** p * dl ** q for (p, q), v in S.items())
    return x, y

def gp(wkb, env):
    return b"GP" + bytes([0, 0b011]) + struct.pack("<i4d", SRS, *env) + wkb

def ring(cx, cy, r, n=180, rev=False):
    pts = [(cx + r * math.sin(2 * math.pi * k / n), cy + r * math.cos(2 * math.pi * k / n)) for k in range(n)]
    if rev: pts.reverse()
    pts.append(pts[0]); return pts

def polygon(rings):
    b = struct.pack("<BII", 1, 3, len(rings))
    for rg in rings:
        b += struct.pack("<I", len(rg)) + b"".join(struct.pack("<2d", *p) for p in rg)
    xs = [p[0] for p in rings[0]]; ys = [p[1] for p in rings[0]]
    return gp(b, (min(xs), max(xs), min(ys), max(ys)))

def point(x, y):
    return gp(struct.pack("<BI2d", 1, 1, x, y), (x, x, y, y))

c = sqlite3.connect(OUT)
now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

def register(table, gtype, rows_bbox, n):
    c.execute("INSERT INTO gpkg_contents (table_name, data_type, identifier, description, last_change, min_x, max_x, min_y, max_y, srs_id) "
              "VALUES (?, 'features', ?, '', ?, ?, ?, ?, ?, ?)", (table, table, now, *rows_bbox, SRS))
    c.execute("INSERT INTO gpkg_geometry_columns VALUES (?, 'geom', ?, ?, 0, 0)", (table, gtype, SRS))
    c.execute("INSERT INTO gpkg_ogr_contents VALUES (?, ?)", (table, n))

# 1. lighthouse points
c.execute('CREATE TABLE "lighthouses" ("fid" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, "geom" POINT, '
          '"name" TEXT, "stype" TEXT, "colour" TEXT, "range_nm" REAL, "charac" TEXT)')
xs, ys = [], []
for name, lat, lon, ch, rng in LIGHTS:
    x, y = rd(lat, lon); xs.append(x); ys.append(y)
    c.execute("INSERT INTO lighthouses (geom, name, stype, colour, range_nm, charac) VALUES (?,?,?,?,?,?)",
              (point(x, y), name, "lighthouse", "white", rng, ch))
register("lighthouses", "POINT", (min(xs), min(ys), max(xs), max(ys)), len(LIGHTS))

# 2. all beams in one layer: the existing OSM beams (40 rings) + the lighthouses
c.execute('CREATE TABLE "light_beams_all" ("fid" INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL, "geom" POLYGON, '
          '"name" TEXT, "stype" TEXT, "colour" TEXT, "range_nm" REAL, "charac" TEXT, "ring" MEDIUMINT, "rings" MEDIUMINT)')
# lighthouses first, so the smaller OSM beams draw on top
for name, lat, lon, ch, rng in LIGHTS:
    x, y = rd(lat, lon); R = rng * NM
    for k in range(RINGS):
        r0, r1 = R * k / RINGS, R * (k + 1) / RINGS
        rings = [ring(x, y, r1)] + ([ring(x, y, r0, rev=True)] if k else [])
        c.execute("INSERT INTO light_beams_all (geom, name, stype, colour, range_nm, charac, ring, rings) "
                  "VALUES (?,?,?,?,?,?,?,?)", (polygon(rings), name, "lighthouse", "white", rng, ch, k, RINGS))
c.execute("INSERT INTO light_beams_all (geom, name, stype, colour, range_nm, charac, ring, rings) "
          "SELECT geom, name, stype, colour, range_nm, charac, ring, rings FROM light_beams_2")
n = c.execute("SELECT count(*) FROM light_beams_all").fetchone()[0]
bb = c.execute("SELECT min(min_x), min(min_y), max(max_x), max(max_y) FROM gpkg_contents WHERE table_name='light_beams_2'").fetchone()
R30 = 30 * NM
register("light_beams_all", "POLYGON",
         (min(bb[0], min(xs) - R30), min(bb[1], min(ys) - R30), max(bb[2], max(xs) + R30), max(bb[3], max(ys) + R30)), n)
c.commit()
for name, lat, lon, ch, rng in LIGHTS[:3]:
    print(name, [round(v) for v in rd(lat, lon)])
print("light_beams_all features:", n)
c.close()
