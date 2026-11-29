"""Clean + merge OSM (Overpass) and Wikidata qanat points with the curated highlights layer.
Usage: python3 -I integrate.py <osm.geojson> <wikidata.geojson> <highlights.geojson> <outdir>
"""
import json, math, sys, collections as C

osm_p, wd_p, hl_p, out = sys.argv[1:5]
osm = json.load(open(osm_p, encoding="utf-8"))["features"]
wd = json.load(open(wd_p, encoding="utf-8"))["features"]
hl = json.load(open(hl_p, encoding="utf-8"))["features"]

def km(a, b):
    (x1, y1), (x2, y2) = a, b
    p = math.pi / 180
    h = math.sin((y2-y1)*p/2)**2 + math.cos(y1*p)*math.cos(y2*p)*math.sin((x2-x1)*p/2)**2
    return 12742 * math.asin(math.sqrt(h))

def in_belt(x, y):          # North Africa / Iberia / Middle East / Central Asia / W. China
    return 20 <= y <= 50 and -20 <= x <= 105

SCHEMA = ["role", "source", "source_id", "name", "name_local", "local_type", "country",
          "status", "start_year", "date_label", "heritage", "wikidata", "qa_note"]
def feat(coords, **kw):
    props = {k: kw.get(k) for k in SCHEMA}
    return {"type": "Feature", "properties": props,
            "geometry": {"type": "Point", "coordinates": [round(coords[0], 6), round(coords[1], 6)]}}

# ---------- OSM ----------
keep, review = [], []
reasons = C.Counter()
for f in osm:
    p = f["properties"]; x, y = f["geometry"]["coordinates"]
    import_pattern = p.get("tunnel") == "flooded" and p.get("layer") == "-3"
    if not in_belt(x, y):
        reasons["outside qanat belt"] += 1
        review.append((f, "outside qanat belt (open canals, hydropower, modern aqueducts)"))
        continue
    if p.get("usage") in ("tailrace", "spillway") or (p.get("width") and float(p["width"].split()[0].replace(",", ".")) >= 5):
        reasons["hydropower/wide open canal"] += 1
        review.append((f, "tailrace/spillway or width >= 5 m"))
        continue
    name_en = p.get("name:en") or p.get("int_name")
    name_loc = p.get("name")
    generic = (name_en or "").strip().lower() in ("", "qanat", "kariz", "karez") and (name_loc or "") in ("", "قنات", "کاریز", "坎儿井")
    note = "bulk import pattern (tunnel=flooded, layer=-3); status default likely 'abandoned'" if import_pattern else None
    keep.append(feat((x, y), role="osm", source="OpenStreetMap (ODbL)", source_id=p["@id"],
                     name=None if generic else (name_en or name_loc), name_local=name_loc,
                     local_type=p.get("canal") or p.get("man_made"), status=p.get("status"),
                     heritage="historic" if p.get("historic") else None,
                     wikidata=p.get("wikidata"), qa_note=note))

# ---------- Wikidata ----------
EG_CANAL = ("ترعة", "بحر", "جنابية", "مصرف", "رياح")
items = C.OrderedDict()
wd_drop = C.Counter()
for f in wd:
    p = f["properties"]; qid = p["item"].rsplit("/", 1)[-1]
    lab = p.get("itemLabel", "")
    x, y = f["geometry"]["coordinates"]
    if p.get("countryLabel") == "Egypt" and (lab.startswith(EG_CANAL) or (y > 29.8 and 29 < x < 33)):
        wd_drop["Egyptian Nile-delta canal (tur'a), not a qanat"] += 1; continue
    it = items.setdefault(qid, {"coords": f["geometry"]["coordinates"], "label": lab, "country": p.get("countryLabel"),
                                "inception": p.get("inception"), "heritage": set()})
    if p.get("heritageLabel"): it["heritage"].add(p["heritageLabel"])
wd_dupe_rows = len(wd) - sum(wd_drop.values()) - len(items)

hl_q = {}
wd_keep = []
for qid, it in items.items():
    near = min(hl, key=lambda h: km(it["coords"], h["geometry"]["coordinates"]))
    d = km(it["coords"], near["geometry"]["coordinates"])
    if it["country"] == near["properties"]["country"] and (d < 1 or (d < 15 and it["country"] == "Iran")):
        hl_q.setdefault(near["properties"]["name"], qid); continue      # same site as a highlight
    yr = int(it["inception"][:5].replace("-", "") or 0) * (-1 if it["inception"].startswith("-") else 1) if it["inception"] else None
    if it["inception"] and it["inception"].startswith("-"): yr = -int(it["inception"][1:5])
    elif it["inception"]: yr = int(it["inception"][:4])
    note = None
    if yr and yr >= 1950: note, yr = f"inception {yr} probably refers to a fountain/park, not the gallery", None
    label = None if it["label"].startswith("Q") and it["label"][1:].isdigit() else it["label"]
    wd_keep.append(feat(it["coords"], role="wikidata", source="Wikidata (CC0)", source_id=qid, name=label,
                        local_type="qanat / mina d'aigua" if it["country"] == "Spain" else "qanat",
                        country=it["country"], start_year=yr, date_label=str(yr) if yr else None,
                        heritage="; ".join(sorted(it["heritage"])) or None, wikidata=qid, qa_note=note))

# ---------- Highlights ----------
hl_out = []
for h in hl:
    p = h["properties"]
    hl_out.append(feat(h["geometry"]["coordinates"], role="highlight", source=p["source"], source_id=None,
                       name=p["name"], local_type=p["local_type"], country=p["country"], status=p["status"],
                       start_year=p["start_year"], date_label=p["date_label"], heritage=p["status"],
                       wikidata=hl_q.get(p["name"]), qa_note=f"date certainty: {p['date_certainty']}; coords: {p['coord_precision']}"))

# ---------- write ----------
def dump(path, feats):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"type": "FeatureCollection", "features": feats}, fh, ensure_ascii=False, separators=(",", ":"))
merged = keep + wd_keep + hl_out          # draw order: bulk first, highlights last
dump(f"{out}/qanats_day1_merged.geojson", merged)
dump(f"{out}/osm_excluded_for_review.geojson",
     [dict(f, properties=dict(f["properties"], review_reason=r)) for f, r in review])

# ---------- report ----------
st = C.Counter(f["properties"]["status"] for f in keep)
# share of OSM points with another point within 250 m (= segments of the same qanat)
grid = C.defaultdict(list)
for f in keep:
    x, y = f["geometry"]["coordinates"]; grid[(int(x*100), int(y*100))].append((x, y))
close = 0
for f in keep:
    x, y = f["geometry"]["coordinates"]; gx, gy = int(x*100), int(y*100)
    if any(km((x, y), q) < 0.25 for dx in (-1,0,1) for dy in (-1,0,1) for q in grid[(gx+dx, gy+dy)] if q != (x, y)):
        close += 1
print(json.dumps({
    "osm_in": len(osm), "osm_kept": len(keep), "osm_review": len(review), "osm_review_reasons": reasons,
    "osm_status": st, "osm_named": sum(1 for f in keep if f["properties"]["name"]),
    "osm_with_neighbour_<250m": close,
    "wd_rows_in": len(wd), "wd_dropped": wd_drop, "wd_duplicate_rows_merged": wd_dupe_rows,
    "wd_matched_to_highlights": hl_q, "wd_kept": len(wd_keep),
    "wd_kept_with_year": sum(1 for f in wd_keep if f["properties"]["start_year"]),
    "highlights": len(hl_out), "merged_total": len(merged)}, ensure_ascii=False, indent=1, default=dict))
