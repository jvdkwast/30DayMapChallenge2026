# Qanats, foggaras, karez & co. for #30DayMapChallenge Day 1 (Points)

## Files
| File | What it is |
|---|---|
| `ancient_water_systems_highlights.geojson` / `.csv` | 34 curated, sourced sites with name, type, country, date (EPSG:4326) |
| `osm_qanats_overpass.overpassql` | Overpass query for every qanat-type waterway in OpenStreetMap, as centre points |
| `wikidata_qanats.rq` | SPARQL for Wikidata items of these types, with coordinates and inception dates |

## Attributes in the highlights layer
- `local_type`: qanat, falaj, foggara, khettara, karez/kariz/kahriz, puquio, viaje de agua, socavón, galería filtrante
- `start_year`: signed integer, negative = BCE. **Approximate**, meant for symbology only. Empty = undated
- `date_label`: the date as the source gives it (use this for labels)
- `date_certainty`: high / medium / low / unknown. Many dates are traditions or contested
- `era`, `age_years` (relative to 2026): precomputed for classed or graduated styling
- `coord_precision`: "official" = UNESCO/Wikipedia coordinates. "approx." = town/oasis/site centroid
- `source`: where the name, date and coordinates come from

## Bulk data sources (thousands of points)
1. **OpenStreetMap**: `canal=qanat` (+ deprecated `man_made=qanat`), shafts as `excavation=qanat_shaft`. Coverage is patchy but dense in places.
2. **Pakistan Kareze Inventory (935 points)**, PCRWR via UNESCO IHP-WINS, WFS:
   `http://ihp-wins.unesco.org/geoserver/ows?service=WFS&version=1.0.0&request=GetFeature&typename=geonode%3AKarezes_Inventory_Pakistan_935_Wins0&outputFormat=json&srsName=EPSG%3A4326`
   (or add it in QGIS as a WFS layer from `http://ihp-wins.unesco.org/geoserver/ows`)
3. **Wikidata**: few items but often has `inception`.
4. Not open as GIS data, but worth citing: Lightfoot, *Qanat: Stream of Wells* (2024) for global distribution maps; Algerian ANRH foggara inventory (903 functioning in 1998, about 1,400 in 2012); Iran's national inventory of about 37,000-41,000 qanats.

## QGIS symbology ideas
- Colour: Categorized on `local_type` (or merge the karez/kariz/kahriz spellings into one class).
- Size by age: `scale_linear("age_years", 0, 3100, 3, 14)`. Undated points get a hollow ring: rule `"start_year" IS NULL`.
- Label: `"name" || '\n' || "date_label"`, or a short label `if("start_year"<0, -"start_year" || ' BCE', "start_year" || ' CE')`.
- Draw the OSM/Pakistan bulk points underneath as tiny dots (0.4 mm, 30% opacity) and the highlights on top.
- Timeline inset: plot `start_year` on the x axis with points coloured by type (DataPlotly).
