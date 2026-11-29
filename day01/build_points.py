"""Build a curated point layer of qanat-type water systems (GeoJSON + CSV)."""
import csv, json

def dms(d, m=0, s=0, neg=False):
    v = d + m / 60 + s / 3600
    return round(-v if neg else v, 5)

# fields: name, local_type, country, region, lat, lon, start_year, date_label,
#         date_certainty, status, coord_precision, source
R = []
def add(*a):
    R.append(dict(zip(["name","local_type","country","region","lat","lon","start_year",
                       "date_label","date_certainty","status","coord_precision","source"], a)))

U1506 = "UNESCO WHC 1506 (map table + ICOMOS evaluation)"
add("Qasabeh Gonabad (Kariz-e Kay Khosrow)","qanat","Iran","Razavi Khorasan",dms(34,17,24),dms(58,39,16),-350,
    "3rd-4th c. BCE (ICOMOS); tradition: Achaemenid","medium","UNESCO World Heritage (2016)","official",U1506)
add("Qanat of Baladeh","qanat","Iran","South Khorasan (Ferdows)",dms(34,8,7.86),dms(58,22,25.21),1600,
    "c. 1600 CE (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Qanat of Zarch","qanat","Iran","Yazd",dms(31,54,26.68),dms(54,22,8.86),1250,
    "1200-1300 CE (ICOMOS); popularly claimed ~3000 yrs","medium","UNESCO World Heritage (2016)","official",U1506)
add("Hasan Abad-e Moshir Qanat","qanat","Iran","Yazd (Mehriz)",dms(31,34,56.93),dms(54,24,45.73),1400,
    "c. 1400 CE (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Ebrahim Abad Qanat","qanat","Iran","Markazi",dms(34,5,39),dms(50,1,31),1100,
    "1000-1200 CE (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Qanat of Vazvan","qanat","Iran","Isfahan",dms(33,25,54.27),dms(51,10,41.79),1200,
    "c. 1200 CE (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Mozd Abad Qanat","qanat","Iran","Isfahan (Meymeh)",dms(33,15,32.69),dms(51,36,2.42),600,
    "c. 600 CE (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Qanat of the Moon (Mah)","qanat","Iran","Isfahan (Ardestan)",dms(33,22,45),dms(52,22,30),578,
    "possibly 578 CE (ICOMOS); two-level qanat","low","UNESCO World Heritage (2016)","official",U1506)
add("Qanat of Gowhariz","qanat","Iran","Kerman (Jupar)",dms(30,2,38.36),dms(57,6,51.08),600,
    "c. 600 CE (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Ghasem Abad Qanat","qanat","Iran","Kerman (Bam)",dms(29,5,25),dms(58,23,56),1915,
    "~100 years old at nomination (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)
add("Akbar Abad Qanat","qanat","Iran","Kerman (Bam)",dms(29,5,21.99),dms(58,23,54.99),1915,
    "~100 years old at nomination (ICOMOS)","medium","UNESCO World Heritage (2016)","official",U1506)

U1207 = "UNESCO WHC 1207 nomination (coordinates)"
for n, lat, lon, reg in [
    ("Falaj Al-Khatmeen", dms(22,56,15.5), dms(57,40,32.8), "Ad Dakhiliyah (Nizwa)"),
    ("Falaj Al-Malki", dms(22,44,22.3), dms(57,46,35.6), "Ad Dakhiliyah (Izki)"),
    ("Falaj Daris", dms(22,59,56.0), dms(57,32,9.8), "Ad Dakhiliyah (Nizwa)"),
    ("Falaj Al-Jeela", dms(22,47,15.9), dms(59,10,26.1), "Ash Sharqiyah (Sur)"),
    ("Falaj Al-Muyassar", dms(23,21,8.2), dms(57,27,57.6), "Al Batinah (Rustaq)")]:
    add(n,"falaj","Oman",reg,lat,lon,500,"system often dated from c. 500 CE; individual dates uncertain",
        "low","UNESCO World Heritage (2006)","official",U1207)

add("Hili 15 falaj","falaj","United Arab Emirates","Al Ain",24.288,55.794,-1000,
    "Iron Age II, 1000-600 BCE; among the oldest known","medium","UNESCO World Heritage (Cultural Sites of Al Ain, 2011)",
    "approx. (site area)","UNESCO WHC 1343 ICOMOS evaluation; Abu Dhabi DCT")

add("Foggara of Tamentit","foggara","Algeria","Adrar (Touat)",27.76722,-0.26778,1050,
    "tradition: first foggara of the Touat, c. 11th c. CE","low","in use","approx. (oasis)",
    "Remini & Achour 2008; IGRAC field report; Ramsar RIS DZ1061")
add("Foggaras of Timimoun","foggara","Algeria","Timimoun (Gourara)",29.26,0.24,1000,
    "Touat-Gourara foggaras dug over >10 centuries","low","in use","approx. (oasis)","Remini & Achour 2016 (Larhyss J. 26)")
add("Foggaras of Aoulef","foggara","Algeria","Tidikelt",26.97,1.08,None,
    "undated; branched gallery network","unknown","in use","approx. (oasis)","Remini et al. (Univ. Blida thesis)")

add("Khettaras of Fezna-Jorf-Hannabou","khettara","Morocco","Tafilalet (Errachidia)",31.49028,-4.40139,1375,
    "Tafilalet khettara network begun late 14th c.","medium","partly in use","approx. (town)",
    "waterhistory.org (Lightfoot); Built Heritage 2022")

add("Qanats of Ayn Manawir","qanat","Egypt","Kharga Oasis",24.60,30.68,-450,
    "qanat MQ4 built mid-5th c. BCE (Achaemenid)","high","archaeological","approx. (site area)",
    "Wuttmann, Gonon & Thiers 2000 (IFAO); Iran Gazetteer UCLA")

add("Persian qanat of Kition (Larnaca)","qanat","Cyprus","Larnaca",34.92,33.63,-400,
    "classical period, 480-300 BCE; reused into Venetian times","medium","archaeological","approx. (city)",
    "HYDRIA project: Larnaca case study")

add("Raschpëtzer Qanat","qanat (Roman)","Luxembourg","Walferdange",49.66896,6.14273,140,
    "Gallo-Roman, c. 130-150 CE; used ~120 years","high","archaeological / visitable","official (Wikipedia)",
    "Wikipedia; Atlas Obscura (wood dated ~140 CE); Visit Luxembourg")

add("Qanat Gesuitico Alto, Palermo","qanat","Italy","Sicily",38.105636,13.323079,1200,
    "dating debated: 12th-13th c. vs 16th c. (re)construction","low","visitable","site entrance",
    "showcaves.com; Balarm; Corrao et al. 2021 (ISPRS)")

add("Viaje de agua de Amaniel, Madrid","viaje de agua","Spain","Madrid",40.4645,-3.7155,1613,
    "ordered by Philip III, managed from 1613; Madrid's qanat tradition goes back to the 9th c.","high",
    "partly preserved","approx. (Arca Vieja, Dehesa de la Villa)","Ayuntamiento de Madrid; esMadrid")

add("Puquios of Nasca (Cantalloc)","puquio","Peru","Ica (Nazca)",-14.82667,-74.91028,500,
    "Middle Nasca, c. 500 CE (contested)","low","in use","official (Wikipedia)",
    "Wikipedia; Schreiber & Lancho Rojas 1995; Clarkson & Dorn 1995")

add("Socavones of Pica-Matilla","socavón (filtration gallery)","Chile","Tarapacá",-20.49,-69.33,1650,
    "mid-17th c.; 24 galleries mapped","medium","mostly abandoned","approx. (town)",
    "Lictevout et al. 2020 (Andean Geology); WAMU-NET")

add("Galerías filtrantes of Tehuacán","galería filtrante","Mexico","Puebla",18.46,-97.39,1850,
    "mostly 19th-20th c. (early-colonial origin questioned)","medium","in use","approx. (valley)",
    "Palerm-Viqueira (dialnet); Granados-Sánchez et al. 2005")

add("Turpan karez","karez","China","Xinjiang (Turpan)",42.873,89.398,1430,
    "oldest radiocarbon-dated >600 yrs; one well ~577 yrs; >1,100 karez","medium",
    "UNESCO Tentative List (2008)","approx. (Wikipedia)","Wikipedia; UNESCO TL 5347; Remote Sens. 2022/2023")

add("Kahriz of Ordubad","kahriz","Azerbaijan","Nakhchivan",38.90806,46.02778,None,
    "medieval town water supply; date not established","unknown","partly in use","approx. (town)",
    "Guliyev & Gambarova (civilica); MNTV/ICESCO")

add("Karez of Balochistan (Quetta region)","karez","Pakistan","Balochistan",30.19,67.01,None,
    "centuries old; >1,000 functional; 935 in PCRWR inventory","unknown","UNESCO Tentative List (6110)",
    "approx. (region)","UNESCO TL 6110; PCRWR / UNESCO IHP-WINS")

add("Karez of Ghazni","kariz","Afghanistan","Ghazni",33.55,68.42,None,
    "undated; ~1,500 karez in the province","unknown","in use / threatened","approx. (region)","Dawn / AFP")

add("Qanats of the Erbil Plain","kahriz","Iraq","Kurdistan Region",36.19,44.01,None,
    "undated; mapped from CORONA imagery","unknown","mostly abandoned","approx. (region)",
    "Soroush et al. 2020 (Remote Sensing 12:500)")

# --- write outputs ---
feats = []
for r in R:
    props = {k: v for k, v in r.items() if k not in ("lat", "lon")}
    sy = r["start_year"]
    props["era"] = ("unknown" if sy is None else "BCE" if sy < 0 else
                    "1-999 CE" if sy < 1000 else "1000-1499 CE" if sy < 1500 else "1500 CE +")
    props["age_years"] = None if sy is None else 2026 - sy
    feats.append({"type": "Feature", "properties": props,
                  "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]}})

with open("ancient_water_systems_highlights.geojson", "w", encoding="utf-8") as f:
    json.dump({"type": "FeatureCollection", "name": "ancient_water_systems_highlights",
               "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
               "features": feats}, f, ensure_ascii=False, indent=1)

cols = list(feats[0]["properties"].keys()) + ["lat", "lon"]
with open("ancient_water_systems_highlights.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for ft in feats:
        row = dict(ft["properties"]); row["lon"], row["lat"] = ft["geometry"]["coordinates"]
        w.writerow(row)
print(len(feats), "features")
