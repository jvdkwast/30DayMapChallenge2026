from PIL import Image, ImageDraw, ImageFont
FD="/usr/share/fonts/truetype/google-fonts/"
def font(n,sz,var=None):
    f=ImageFont.truetype(FD+n,sz)
    if var: f.set_variation_by_name(var)
    return f
src=Image.open('/mnt/user-data/uploads/8c98e08f-image.png').convert('RGB')
S=src.width; K=1.8346; MM=S/300
img=src.copy(); dr=ImageDraw.Draw(img)
BG=(247,245,240); INK=(51,51,51); GREY=(120,118,112); TEAL=(0,121,107); NAT=(67,166,156); ADM=(87,77,99)
URB=(140,140,140)
# --- title
ft=font("Lora-Variable.ttf",190,"Bold")
t1,t2="Where Cities Meet ","Wetlands"
w1=dr.textlength(t1,font=ft); w2=dr.textlength(t2,font=ft); x=(S-w1-w2)/2
dr.text((x,95),t1,font=ft,fill=(70,70,70)); dr.text((x+w1,95),t2,font=ft,fill=TEAL)
fs=font("Poppins-Light.ttf",64)
dr.text((S/2,345),"Where peri-urban wetlands have been studied: 130 papers, 84% from the Global South",font=fs,fill=INK,anchor='ma')
# --- numbered markers at overview frames (display coords * K)
fn=font("Poppins-Medium.ttf",42)
def badge(xy,n):
    X,Y=xy[0]*K,xy[1]*K; r=32
    dr.ellipse((X-r,Y-r,X+r,Y+r),fill=(51,51,51),outline=(255,255,255),width=5)
    dr.text((X,Y-2),str(n),font=fn,fill=(255,255,255),anchor='mm')
badge((1445,585),1); badge((905,800),2); badge((1170,885),3); badge((1600,655),4)
# --- legend: countries (South Pacific)
fh=font("Poppins-Medium.ttf",44); fl=font("Poppins-Regular.ttf",38); fsm=font("Poppins-Light.ttf",34)
lx,ly=70,1650
dr.text((lx,ly),"Countries studied",font=fh,fill=INK)
dr.text((lx,ly+56),"number of papers",font=fsm,fill=GREY)
south=["#fde0c5","#fbb983","#f08a4b","#c95a1e"]; north=["#d4e4f4","#94bfe3","#4f8fcc",None]
labs=["1","2–3","4–8","34"]; sw=88; sh=46; gx=lx+260; gy=ly+130
dr.text((lx,gy+6),"Global South",font=fl,fill=INK); dr.text((lx,gy+sh+20+6),"Global North",font=fl,fill=INK)
for i,(cs,cn,l) in enumerate(zip(south,north,labs)):
    X=gx+i*(sw+10)
    dr.rectangle((X,gy,X+sw,gy+sh),fill=cs)
    if cn: dr.rectangle((X,gy+sh+20,X+sw,gy+2*sh+20),fill=cn)
    dr.text((X+sw/2,gy+2*sh+36),l,font=fsm,fill=INK,anchor='ma')
yy=gy+2*sh+100
dr.rectangle((lx,yy,lx+sw,yy+sh),fill="#ececec"); dr.text((lx+sw+20,yy+4),"Not studied",font=fl,fill=INK)
X2=lx+sw+330
dr.rectangle((X2,yy,X2+sw,yy+sh),fill="#d9d9d9")
for k in range(-sh,sw,14): dr.line((X2+max(k,0),yy+max(0,-k) if k<0 else yy, X2+min(k+sh,sw), yy+min(sh,sw-k) if k+sh>sw else yy+sh),fill=(140,140,140),width=3)
dr.text((X2+sw+20,yy+4),"Disputed",font=fl,fill=INK)
# --- N/S bar (South Atlantic)
bx,by=1150,2040; bw=560
dr.text((bx,by),"Focus of the 130 papers",font=fh,fill=INK)
parts=[(84,"#e07a3c"),(13,"#4f8fcc"),(3,"#9e9ac8")]; X=bx; Y=by+70
for p,c in parts:
    w=bw*p/100; dr.rectangle((X,Y,X+w,Y+44),fill=c); X+=w
dr.text((bx,Y+60),"South 84%",font=fl,fill=(201,90,30))
dr.text((bx+bw,Y+60),"North 13% · Both 3%",font=fl,fill=(60,110,170),anchor='ra')
# --- case study legend (Indian Ocean)
cx,cy=2190,1630
dr.text((cx,cy),"Case studies",font=fh,fill=INK)
for i,(c,l,sub) in enumerate([(NAT,"Natural area","wetland, mangrove, delta"),(ADM,"Administrative area","city, town, village")]):
    Y=cy+100+i*100; d=38
    dr.ellipse((cx,Y-d/2,cx+d,Y+d/2),fill=c,outline=(255,255,255),width=3)
    dr.text((cx+60,Y-14),l,font=fl,fill=INK,anchor='lm')
    dr.text((cx+60,Y+26),sub,font=fsm,fill=GREY,anchor='lm')
dr.text((cx,cy+320),"Cases per location",font=fl,fill=INK)
VMIN,VMAX,SMIN,SMAX=1,14,2.5,9.0     # QGIS size assistant (Flannery)
def dia(v): v=min(v,VMAX); return (SMIN+(SMAX-SMIN)*((v-VMIN)/(VMAX-VMIN))**0.57)*MM
base=cy+500; X=cx+5
for v,l in [(1,"1"),(7,"7"),(14,"14")]:
    d=dia(v); dr.ellipse((X,base-d,X+d,base),outline=(110,110,110),width=3)
    dr.text((X+d/2,base+12),l,font=fsm,fill=INK,anchor='ma'); X+=d+50
# --- inset badges + captions
caps=["Bengal delta","Cameroon coast","East African coast","Hong Kong"]
xs=[(25,444),(516,936),(1008,1427),(1500,1918)]
fc=font("Poppins-Medium.ttf",46)
for i,((a,b),c) in enumerate(zip(xs,caps)):
    pass
    tw=dr.textlength(c,font=fc); cxm=(a+b)/2*K
    X0=cxm-(tw+80)/2
    r=30; dr.ellipse((X0,3190-r,X0+2*r,3190+r),fill=(51,51,51))
    dr.text((X0+r,3188),str(i+1),font=fn,fill=(255,255,255),anchor='mm')
    dr.text((X0+80,3190),c,font=fc,fill=INK,anchor='lm')
# --- inset scale bars (km per px measured from known site positions)
KMPX=[0.6688,0.5370,0.7466,0.0836]; BARS=[(100,[0,50,100]),(100,[0,50,100]),(100,[0,50,100]),(10,[0,5,10])]
fsb=font("Poppins-Regular.ttf",30)
for (a,b),kmpx,(L,ticks) in zip(xs,KMPX,BARS):
    w=L/kmpx; lab=f"{L} km"; tw=dr.textlength(lab,font=fsb)
    x1=b*K-40-tw-20; x0=x1-w; yb=1708*K-55
    ov=Image.new('RGBA',img.size,(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((x0-22,yb-24,x1+tw+38,yb+34),10,fill=(255,255,255,215))
    img.paste(ov,(0,0),ov); dr=ImageDraw.Draw(img)
    h=w/2
    dr.rectangle((x0,yb,x0+h,yb+12),fill=INK,outline=INK,width=2); dr.rectangle((x0+h,yb,x1,yb+12),fill=(255,255,255),outline=INK,width=2)
    dr.text((x1+16,yb+6),lab,font=fsb,fill=INK,anchor='lm')
# inset background legend
ly2=3265; fl2=font("Poppins-Regular.ttf",36)
items=[((242,217,166),"Peri-urban (GHS-SMOD)"),(URB,"Urban (GHS-SMOD)"),((120,190,180),"Wetland (GLWD v2)")]
tot=sum(60+dr.textlength(t,font=fl2)+70 for _,t in items); X=(S-tot)/2
for c,t in items:
    dr.rectangle((X,ly2,X+44,ly2+36),fill=c); dr.text((X+60,ly2+18),t,font=fl2,fill=INK,anchor='lm'); X+=60+dr.textlength(t,font=fl2)+70
# footer
ff=font("Poppins-Light.ttf",34); fy=3400
dr.line((60,fy-25,S-60,fy-25),fill=(215,212,205),width=2)
dr.text((60,fy),"#30DayMapChallenge 2026 · Day 9: Urban–Rural · Map: Hans van der Kwast",font=ff,fill=GREY)
dr.text((60,fy+50),"Data: literature synthesis by Sharlene L. Gomes & Lucy Gwen Gillis",font=ff,fill=GREY)
dr.text((S-60,fy),"Boundaries: United Nations · Geocoding: © OpenStreetMap contributors · Projection: Equal Earth",font=ff,fill=GREY,anchor='ra')
dr.text((S-60,fy+50),"Settlement type: GHS-SMOD R2023A (EC JRC) · Wetlands: GLWD v2 (Lehner et al. 2025)",font=ff,fill=GREY,anchor='ra')
img.save('where_cities_meet_wetlands.png'); img.resize((1400,1400),Image.LANCZOS).save('preview.jpg',quality=88)
