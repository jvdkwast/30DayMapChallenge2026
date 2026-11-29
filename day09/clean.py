import openpyxl, csv, re, collections
SRC='/mnt/user-data/uploads/715d8795-Data_synthesis_for_map_Prepared_03112026.xlsx'
ws=openpyxl.load_workbook(SRC)['Combined']
GREY={11,64,95,98,116,118,147,210}
ISO={'India':'IND','Kenya':'KEN','China':'CHN','Australia':'AUS','Tanzania':'TZA','USA':'USA','Argentina':'ARG','Colombia':'COL',
'Cameroon':'CMR','Mexico':'MEX','Spain':'ESP','Nigeria':'NGA','Sweden':'SWE','Hong Kong':'HKG','Mozambique':'MOZ','Indonesia':'IDN',
'Cambodia':'KHM','Brazil':'BRA','Morocco':'MAR','Ethiopia':'ETH','Portugal':'PRT','Thailand':'THA','Bangladesh':'BGD','Sri Lanka':'LKA',
'Chile':'CHL','Italy':'ITA','Netherlands':'NLD','South Africa':'ZAF','Malaysia':'MYS','France':'FRA','Somalia':'SOM','Uganda':'UGA',
'Haiti':'HTI','Estonia':'EST','Ghana':'GHA','Canada':'CAN','Denmark':'DNK','United Kingdom':'GBR','South Korea':'KOR','Iran':'IRN',
'New Zealand':'NZL','Taiwan':'TWN','Turkey':'TUR','Norway':'NOR','Laos':'LAO','Algeria':'DZA','Malawi':'MWI','Greece':'GRC',
'São Tomé and Príncipe':'STP','Lebanon':'LBN','Senegal':'SEN','Ecuador':'ECU','Finland':'FIN','Papua New Guinea':'PNG','Puerto Rico':'PRI'}
FIXC={'South africa':'South Africa','England':'United Kingdom','Korea':'South Korea','Republic of São Tomé and Príncipe':'São Tomé and Príncipe',
'Morocco ':'Morocco',' Indonesia':'Indonesia'}
# UN M49 'developed regions' convention: Europe, Northern America, Australia, New Zealand, Japan = Global North
NORTH={'USA','Canada','Australia','New Zealand','Spain','Sweden','Portugal','Italy','Netherlands','France','Estonia','Denmark',
'United Kingdom','Finland','Norway','Greece'}
TYPO={'Kolakta':'Kolkata','kolkata':'Kolkata','Banglore':'Bengaluru','Bengaluru ':'Bengaluru','Bejing':'Beijing','Peneng':'Penang',
'Mombassa':'Mombasa','santuary':'sanctuary','Santuary':'Sanctuary','Ci´enegas':'Ciénegas','Bhubaneshwar':'Bhubaneswar','Benin':'Benin City'}
NATURAL_KW=['wetland','mangrove','delta','estuar','coastal','bay','tidal','marsh','island','floodplain','watershed','ecological region','agro-ecological','saltmar']
ADMIN_KW=['city','town','municipal','district','neighbourhood','village','peri-urban area','regency','region near']
AREA_TYPES={'region','country','state','global'}
# manual overrides per Excel row: place, query, scale, class
OV={
 99:('Chatra wetland','Chatra wetland, English Bazar, India','point','natural'),
 26:('Chatra wetland','Chatra wetland, English Bazar, India','point','natural'),
 126:('Chatra wetland','Chatra wetland, English Bazar, India','point','natural'),
 192:('Gazi Bay','Gazi Bay, Kenya','point','natural'),
 203:('Gazi Bay','Gazi Bay, Kenya','point','natural'),
 30:('Kachiwani Singaram','Kachiwani Singaram, Hyderabad, India','point','natural'),
 33:('Heshu','Heshu, Jiangsu, China','point','administrative'),
 34:("Pu'an",None,'point','administrative'),
 39:('Delhi','Delhi, India','point','administrative'),
 40:('Bengaluru','Bengaluru, India','point','administrative'),
 45:('Okhla Bird Sanctuary','Okhla Bird Sanctuary, India','point','natural'),
 46:('Khazan lands, Goa','Panaji, Goa, India','region','natural'),
 47:('Yamuna floodplain, Delhi','Yamuna, Delhi, India','region','natural'),
 48:('Chuabo Dembe, Quelimane','Quelimane, Mozambique','point','administrative'),
 57:('Bortianor','Bortianor, Ghana','point','administrative'),
 62:('Okhla Bird Sanctuary','Okhla Bird Sanctuary, India','point','natural'),
 65:('Adelaide International Bird Sanctuary','Adelaide International Bird Sanctuary, Australia','region','natural'),
 66:('Adelaide Dolphin Sanctuary','Adelaide Dolphin Sanctuary, Australia','region','natural'),
 100:('Aotearoa New Zealand',None,'area',''),
 101:('New Guinea',None,'area',''),
 102:('Sleman Regency','Sleman, Yogyakarta, Indonesia','region','administrative'),
 106:('Jinan','Jinan, China','point','administrative'),
 107:('Southern Los Angeles','South Los Angeles, USA','point','administrative'),
 115:('Okhla Bird Sanctuary','Okhla Bird Sanctuary, India','point','natural'),
 120:('Benin City','Benin City, Nigeria','point','administrative'),
 125:('Pampean plain',None,'area','natural'),
 131:('Gulf of California','Gulf of California, Mexico','region','natural'),
 133:('Vanga to Ishakani coast','Vanga, Kenya','region','natural'),
 136:('West Bengal',None,'area',''),
 137:('Wouri River Estuary','Wouri, Douala, Cameroon','region','natural'),
 140:('Urabá Gulf','Golfo de Urabá, Colombia','region','natural'),
 141:('Atrato River Delta','Atrato, Colombia','region','natural'),
 142:('Urabá Gulf','Golfo de Urabá, Colombia','region','natural'),
 143:('Njewa catchment, Lilongwe','Njewa, Lilongwe, Malawi','point','natural'),
 144:('West Bengal',None,'area',''),
 146:('Middle Paraná River wetlands','Santa Fe, Argentina','region','natural'),
 151:('Urabá Gulf','Golfo de Urabá, Colombia','region','natural'),
 152:('Unguja Island','Unguja, Zanzibar, Tanzania','region','natural'),
 157:('Pearl River Delta','Pearl River Delta, China','region','natural'),
 161:('Niayes zone','Niayes, Senegal','region','natural'),
 166:('Greater Vitória estuarine system','Vitória, Espírito Santo, Brazil','region','natural'),
 167:('Pampean plain',None,'area','natural'),
 168:('Fargo','Fargo, North Dakota, USA','point','administrative'),
 169:('West Fargo','West Fargo, North Dakota, USA','point','administrative'),
 170:('Nowra','Nowra, New South Wales, Australia','point','administrative'),
 188:('Puerto Rico',None,'area','natural'),
 200:('Puerto Rico',None,'area','natural'),
 207:('Niger Delta','Niger Delta, Nigeria','region','natural'),
 211:('Prairie Pothole Region',None,'area','natural'),
}
SPLIT={150:(['Douala','Limbe','Tiko','Mouanko','Kribi','Londji'],'Cameroon','natural'),
       153:(['Lamu','Kilifi','Mombasa','Tana River Delta'],'Kenya','natural')}
NOTES={71:'Global review (48 wetlands, 24 countries), not greyed: countries used for Map 1 only; check with colleague',
 101:'"New Guinea" assumed Papua New Guinea; check',
 188:'Puerto Rico listed as USA in source; ISO3 PRI so it joins to its own polygon. M49: Latin America & Caribbean, so Global South',
 200:'Puerto Rico listed as USA in source; ISO3 PRI. M49: Latin America & Caribbean, so Global South',
 65:'Country missing in source; set to Australia (Adelaide)',66:'Country missing in source; set to Australia',
 100:'Region row (Oceania); no point',46:'Large area; place point by hand',47:'Large area; place point by hand',
 120:'"Benin" = Benin City, Nigeria (not the country)',
 107:'Source: "Southern LA"; assumed South Los Angeles, California',
 34:"Village in Yangtze River Delta; geocoding likely fails, place by hand near Heshu",
 33:'Village in Yangtze River Delta; verify geocode (several places called Heshu)',
 30:'Micro-watershed in peri-urban Hyderabad; verify geocode',
 211:'Large region spanning USA/Canada; no point',
 2:'Regional review (Western Indian Ocean); Map 1 only'}
def fix(s):
    s=(s or '').replace('\n',' ').strip()
    s=re.sub(r'\s+',' ',s)
    for a,b in TYPO.items(): s=s.replace(a,b)
    return s
rows=[]; pid=0; cur=None
for r in range(2,ws.max_row+1):
    v=[ws.cell(r,c).value for c in range(1,8)]
    if all(x in (None,'') for x in v): continue
    if v[2]:
        pid+=1; cur=dict(pid=pid,year=v[0],authors=fix(v[1]),title=fix(v[2]),type='',country=None,grey=r in GREY)
    t=fix(v[3]) or cur['type']; cur['type']=t
    c=fix(v[6]); c=FIXC.get(c,c) if c else c
    if c: cur['country']=c
    country=c or cur['country']
    if r in (65,66): country='Australia'
    if r in (188,200): country='Puerto Rico'
    if r==100: country='New Zealand'
    if r==101: country='Papua New Guinea'
    base=dict(paper_id=cur['pid'],excel_row=r,pub_year=cur['year'],authors=cur['authors'],title=cur['title'],
              type_raw=t,case_raw=fix(v[4]),region_raw=fix(v[5]),country=country or '',excluded_grey='yes' if cur['grey'] else 'no')
    if r in SPLIT:
        names,ctry,cl=SPLIT[r]
        for n in names:
            d=dict(base); d.update(place=n,geocode_query=f'{n}, {ctry}',scale='region',case_class=cl,
                   note=f'Split from row {r} ("{t}")'); rows.append(d)
        continue
    tl=t.lower()
    if r in OV:
        place,q,scale,cl=OV[r]
        q=q if q is not None else ''
        if scale!='area' and not q: q=f'{place}, {country}'
    else:
        place=fix(v[4]).strip(' ,')
        if not place or tl in AREA_TYPES or tl.startswith('country') and not place:
            scale='area'; cl=''; q=''
            if not place: place=country if tl!='region' else (fix(v[5]) or country)
        else:
            scale='point'
            if any(k in tl for k in NATURAL_KW) and not tl.startswith('city') and 'town' not in tl: cl='natural'
            elif any(k in tl for k in ADMIN_KW) or tl in ('state',): cl='administrative'
            elif 'wetland' in place.lower() or 'beel' in place.lower(): cl='natural'
            else: cl='administrative'
            q=f'{place}, {country}'
    if base['excluded_grey']=='yes': scale='excluded'; cl=''; q=''
    d=dict(base); d.update(place=place,geocode_query=q,scale=scale,case_class=cl,note=NOTES.get(r,''))
    rows.append(d)
for d in rows:
    d['iso3']=ISO.get(d['country'],'') ; d['north_south']=('North' if d['country'] in NORTH else 'South') if d['country'] else ''
    if d['country'] and not d['iso3']: print('NO ISO',d['excel_row'],d['country'])
    d['place_key']=re.sub(r'[^a-z]','',d['place'].lower().replace('wetlands','wetland').replace('birdsanctuary','')) if d['scale'] in('point','region') else ''
    d['map1']='yes' if d['excluded_grey']=='no' and d['iso3'] else 'no'
    d['map2']='yes' if d['scale'] in ('point','region') else 'no'
# site frequency
cnt=collections.Counter(d['place_key'] for d in rows if d['map2']=='yes')
for d in rows: d['site_count']=cnt[d['place_key']] if d['map2']=='yes' else ''
COLS=['paper_id','excel_row','pub_year','authors','title','type_raw','case_raw','region_raw','place','country','iso3','north_south',
      'case_class','scale','geocode_query','place_key','site_count','map1','map2','excluded_grey','note']
with open('cases_clean.csv','w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,COLS); w.writeheader(); [w.writerow({k:d[k] for k in COLS}) for d in rows]
# per country papers
pc=collections.defaultdict(set)
for d in rows:
    if d['map1']=='yes': pc[d['iso3']].add(d['paper_id'])
cn={d['iso3']:(d['country'],d['north_south']) for d in rows if d['iso3']}
with open('countries_papers.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['iso3','country','north_south','n_papers'])
    for k,s in sorted(pc.items(),key=lambda x:(-len(x[1]),x[0])): w.writerow([k,cn[k][0],cn[k][1],len(s)])
# per paper NS
pp=collections.defaultdict(set); meta={}
for d in rows:
    meta[d['paper_id']]=(d['pub_year'],d['authors'],d['title'],d['excluded_grey'])
    if d['map1']=='yes': pp[d['paper_id']].add(d['north_south'])
with open('papers_north_south.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['paper_id','pub_year','authors','title','excluded_grey','focus'])
    for p,(y,a,t,g) in meta.items():
        s=pp.get(p,set()); foc='Both' if len(s)>1 else (next(iter(s)) if s else '')
        w.writerow([p,y,a,t,g,foc])
# sites summary
sites={}
for d in rows:
    if d['map2']!='yes': continue
    k=d['place_key']; s=sites.setdefault(k,dict(place=d['place'],country=d['country'],iso3=d['iso3'],north_south=d['north_south'],
        case_class=d['case_class'],scale=d['scale'],geocode_query=d['geocode_query'],n_cases=0,papers=set(),classes=set()))
    s['n_cases']+=1; s['papers'].add(d['paper_id']); s['classes'].add(d['case_class'])
with open('sites_for_geocoding.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['site_key','place','country','iso3','north_south','case_class','scale','geocode_query','n_cases','n_papers','paper_ids','lat','lon'])
    for k,s in sorted(sites.items(),key=lambda x:(-x[1]['n_cases'],x[1]['place'])):
        cl=s['case_class'] if len(s['classes'])==1 else 'mixed: '+'/'.join(sorted(s['classes']))
        w.writerow([k,s['place'],s['country'],s['iso3'],s['north_south'],cl,s['scale'],s['geocode_query'],s['n_cases'],len(s['papers']),
                    ';'.join(map(str,sorted(s['papers']))),'',''])
inc=[p for p,m in meta.items() if m[3]=='no']
foc=collections.Counter(('Both' if len(pp[p])>1 else next(iter(pp[p]))) if pp.get(p) else 'none' for p in inc)
print('papers',len(meta),'included',len(inc),foc)
print('countries',len(pc),'sites',len(sites),'map2 cases',sum(1 for d in rows if d['map2']=='yes'))
print(collections.Counter(s['case_class'] for s in sites.values()))
