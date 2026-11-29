from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD="/usr/share/fonts/truetype/google-fonts/"
def font(n,sz,var=None):
    f=ImageFont.truetype(FD+n,sz)
    if var: f.set_variation_by_name(var)
    return f
S=3507; BG=(14,13,18); FG=(232,228,236); MUTED=(150,145,160)
ROAD=(228,87,46); RAIL=(123,94,167); IND=(46,134,171); AIR=(242,193,78); WIND=(111,191,115)
img=Image.new('RGB',(S,S),BG); dr=ImageDraw.Draw(img)
src=Image.open('/mnt/user-data/uploads/8b128b67-image.png').convert('RGB')
C=(90,69,3426,2615); src=src.crop(C)
MW=3300; sc=MW/src.width; MH=round(src.height*sc); mx=(S-MW)//2; my=410
img.paste(src.resize((MW,MH),Image.LANCZOS),(mx,my)); dr=ImageDraw.Draw(img)
dr.rectangle((mx-2,my-2,mx+MW+1,my+MH+1),outline=(70,66,80),width=3)
# title
ft=font("Lora-Variable.ttf",176,"Bold")
t1,t2="The Sound of ","Rotterdam"
w1=dr.textlength(t1,font=ft); w2=dr.textlength(t2,font=ft); x=(S-w1-w2)/2
dr.text((x,70),t1,font=ft,fill=FG); dr.text((x+w1,70),t2,font=ft,fill=ROAD)
fsub=font("Poppins-Light.ttf",54)
dr.text((S/2,300),"Which noise dominates where: road, rail, port industry, planes or wind turbines?",font=fsub,fill=FG,anchor='ma')
# place labels (RD -> pixel)
PX=7.875; X0=72649.6875; Y0=447279.3125
def P(x,y): return (mx+((x-X0)/PX-C[0])*sc, my+((Y0-y)/PX-C[1])*sc)
fl=font("Poppins-Medium.ttf",40)
def lab(xy,t,col,off):
    X,Y=xy; tx,ty=X+off[0],Y+off[1]
    sh=Image.new('L',img.size,0); d=ImageDraw.Draw(sh); d.text((tx,ty),t,font=fl,fill=255,anchor='mm')
    img.paste((0,0,0),mask=sh.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(4)))
    ImageDraw.Draw(img).text((tx,ty),t,font=fl,fill=col,anchor='mm')
lab(P(90180,441530),"Rotterdam The Hague Airport",AIR,(-60,-120))
lab(P(93000,436300),"City centre",FG,(0,0))
lab(P(82084,433442),"Port & industry",(120,190,225),(0,130))
dr=ImageDraw.Draw(img)
# scale bar
mpp=PX/sc; L=2000; w=L/mpp; fsb=font("Poppins-Regular.ttf",32)
sx0=mx+50; sy0=my+MH-95
ov=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((sx0-24,sy0-26,sx0+w+40,sy0+62),10,fill=(14,13,18,200))
img.paste(ov,(0,0),ov); dr=ImageDraw.Draw(img)
dr.rectangle((sx0,sy0,sx0+w/2,sy0+12),fill=FG,outline=FG,width=2); dr.rectangle((sx0+w/2,sy0,sx0+w,sy0+12),fill=BG,outline=FG,width=2)
for v,l in [(0,"0"),(0.5,"1"),(1,"2 km")]:
    dr.text((sx0+v*w,sy0+22),l,font=fsb,fill=FG,anchor='ma')
# --- bottom panel
by=my+MH+60
fh=font("Poppins-Medium.ttf",46); fs=font("Poppins-Regular.ttf",38); fsm=font("Poppins-Light.ttf",34)
# legend: dominant source
lx=mx
dr.text((lx,by),"Loudest source",font=fh,fill=FG)
items=[(ROAD,"Road traffic"),(RAIL,"Rail traffic"),(IND,"Port & industry"),(AIR,"Aircraft"),(WIND,"Wind turbines")]
for i,(c,t) in enumerate(items):
    yy=by+80+i*56
    dr.rectangle((lx,yy,lx+56,yy+36),fill=c); dr.text((lx+80,yy+18),t,font=fs,fill=FG,anchor='lm')
# loudness ramp
rx=lx+620; dr.text((rx,by),"Total noise (Lden)",font=fh,fill=FG)
rw=520
for i in range(rw):
    v=int(15+225*i/(rw-1)); c=tuple(int(ch*v/255) for ch in ROAD)
    dr.line((rx+i,by+90,rx+i,by+140),fill=c)
for v,l in [(0,"35 dB"),(0.5,"57"),(1,"80+ dB")]:
    dr.text((rx+v*rw,by+155),l,font=fsm,fill=MUTED,anchor='ma')
dr.text((rx,by+215),"brightness = loudness, energy sum",font=fsm,fill=MUTED)
dr.text((rx,by+258),"of all five sources",font=fsm,fill=MUTED)
# stats bar
sx=rx+700; sw=mx+MW-sx
dr.text((sx,by),"Loudest source where Lden ≥ 55 dB",font=fh,fill=FG)
dr.text((sx,by+62),"38% of the mapped area is above 55 dB, 12% above 65 dB",font=fsm,fill=MUTED)
parts=[(77.9,ROAD,"Road 78%"),(13.8,IND,"Port 14%"),(5.6,RAIL,"Rail 6%"),(2.4,AIR,"Air 2%"),(0.3,WIND,"")]
X=sx; Y=by+130
for p,c,t in parts:
    w=sw*p/100; dr.rectangle((X,Y,X+w,Y+56),fill=c); X+=w
X=sx
labs=[("Road 78%",ROAD),("  ·  ",MUTED),("Port & industry 14%",IND),("  ·  ",MUTED),("Rail 6%",RAIL),("  ·  ",MUTED),("Air 2%",AIR),("  ·  ",MUTED),("Wind <1%",WIND)]
for t,c in labs:
    dr.text((X,Y+80),t,font=fsm,fill=c); X+=dr.textlength(t,font=fsm)
dr.text((sx,Y+150),"Lden = day-evening-night level: evening +5 dB, night +10 dB.",font=fsm,fill=MUTED)
dr.text((sx,Y+192),"Industry and aircraft contours start at 55 dB.",font=fsm,fill=MUTED)
# footer
fy=S-120; ff=font("Poppins-Light.ttf",32)
dr.line((mx,fy-24,mx+MW,fy-24),fill=(50,48,58),width=2)
dr.text((mx,fy),"#30DayMapChallenge 2026 · Day 11: Sound · Map: Hans van der Kwast",font=ff,fill=MUTED)
dr.text((mx,fy+46),"Made with QGIS · finishing touches with Claude",font=ff,fill=MUTED)
dr.text((mx+MW,fy),"Data: RIVM noise maps road 2022, rail 2023, wind turbines 2025 (10 m)",font=ff,fill=MUTED,anchor='ra')
dr.text((mx+MW,fy+46),"EU noise map agglomerations 2021: industry, aircraft (RIVM/CVGG) · CC0 / public domain",font=ff,fill=MUTED,anchor='ra')
print(by, fy)
img.save('sound_of_rotterdam.png'); img.resize((1400,1400),Image.LANCZOS).save('preview.jpg',quality=88)
