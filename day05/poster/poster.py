import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from geo import PX
FD="/usr/share/fonts/truetype/google-fonts/"
def font(n,sz,var=None):
    f=ImageFont.truetype(FD+n,sz)
    if var: f.set_variation_by_name(var)
    return f
BG=(22,12,43); FG=(217,212,234); C2=(94,224,255); C6=(255,138,61); MUTED=(150,140,185)
S=3507; img=Image.new('RGB',(S,S),BG); dr=ImageDraw.Draw(img)
# title
ft=font("Lora-Variable.ttf",170,"Bold"); fsub=font("Poppins-Light.ttf",54)
t1,t2="Rotterdam ","Reaches Up"
w1=dr.textlength(t1,font=ft); w2=dr.textlength(t2,font=ft); x=(S-w1-w2)/2
dr.text((x,95),t1,font=ft,fill=C2); dr.text((x+w1,95),t2,font=ft,fill=C6)
sub="Two national LiDAR surveys, AHN2 and AHN6, show how the city centre grew vertically"
dr.text(((S-dr.textlength(sub,font=fsub))/2,325),sub,font=fsub,fill=FG)
# map
src=Image.open('/mnt/user-data/uploads/fff42a33-image.png').convert('RGB')
MW=3200; sc=MW/src.width; MH=round(src.height*sc); mx=(S-MW)//2; my=440
mp=src.resize((MW,MH),Image.LANCZOS)
sh=Image.new('L',(S,S),0); ImageDraw.Draw(sh).rectangle((mx+10,my+18,mx+MW+10,my+MH+18),fill=160)
img.paste((5,2,12),mask=sh.filter(ImageFilter.GaussianBlur(22)))
img.paste(mp,(mx,my)); dr=ImageDraw.Draw(img)
dr.rectangle((mx-2,my-2,mx+MW+1,my+MH+1),outline=(90,77,128),width=3)
P=np.load('trans_P.npy')*sc+np.array([mx,my])
seg=np.diff(np.load('trans_P.npy'),axis=0); L=np.hypot(*seg.T)*PX; f=2296.35/L.sum()
def at(dist):
    dd=dist/f; P0=np.load('trans_P.npy')
    p=P0[0]+seg[0]*dd/L[0] if dd<L[0] else P0[1]+seg[1]*(dd-L[0])/L[1]
    return p*sc+np.array([mx,my])
# glow line
gl=Image.new('L',(S,S),0); g=ImageDraw.Draw(gl); g.line([tuple(p) for p in P],fill=255,width=22,joint='curve')
img.paste((255,255,255),mask=gl.filter(ImageFilter.GaussianBlur(14)).point(lambda v:v*0.45))
dr=ImageDraw.Draw(img)
dr.line([tuple(p) for p in P],fill=(255,255,255),width=7,joint='curve')
fl=font("Poppins-Medium.ttf",50); fs=font("Poppins-Regular.ttf",40); fi=font("Lora-Italic-Variable.ttf",46,"Italic")
for p,lab,off in [(P[0],'A',(-70,10)),(P[-1],'B',(30,-80))]:
    x,y=p; dr.ellipse((x-22,y-22,x+22,y+22),fill=(255,255,255),outline=BG,width=5)
    bx,by=x+off[0],y+off[1]
    dr.rounded_rectangle((bx-6,by-4,bx+50,by+64),10,fill=BG,outline=(255,255,255),width=3)
    dr.text((bx+22,by+30),lab,font=fl,fill=(255,255,255),anchor='mm')
def label(xy,text,col,off,fnt=fs,dot=True):
    x,y=xy; tx,ty=x+off[0],y+off[1]
    w=dr.textlength(text,font=fnt); 
    if dot:
        dr.line((x,y,tx+(w/2 if off[0]<0 else 0) if False else tx,ty),fill=col,width=3)
        dr.ellipse((x-9,y-9,x+9,y+9),outline=col,width=4)
    bb=dr.textbbox((tx,ty),text,font=fnt,anchor='lm')
    dr.rounded_rectangle((bb[0]-16,bb[1]-12,bb[2]+16,bb[3]+12),10,fill=(22,12,43),outline=col,width=3)
    dr.text((tx,ty),text,font=fnt,fill=col,anchor='lm')
z=at(2090); label(z,'Zalmhaven, 215 m',FG,(-560,-150))
label(at(20),'Lloydkwartier',FG,(60,-190))
label(at(400),'SAWA',FG,(120,190))
def I(x,y): return (mx+x*sc,my+y*sc)
for (x,y),t in [((2469,1700),'Nieuwe Maas'),((2050,1180),'Erasmusbrug'),((3050,420),'Willemsbrug'),((1150,1880),'Het Park')]:
    pass
# italic water/place names without boxes
for (x,y),t in [((2280,1760),'Nieuwe Maas')]:
    X,Y=I(x,y); dr.text((X,Y),t,font=fi,fill=(170,160,220),anchor='mm')
label(I(2540,1385),'Erasmusbrug',FG,(170,90))
label(I(1106,1769),'Euromast',FG,(-330,120))
label(I(1437,815),'Depot Boijmans',FG,(120,-150))
label(I(2650,1850),'Wilhelminapier',FG,(220,170))
# legend for map
lx,ly=mx+60,my+60; lw,lh=900,270
ov=Image.new('RGBA',(S,S),(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((lx,ly,lx+lw,ly+lh),18,fill=(22,12,43,225),outline=(90,77,128,255),width=3)
img.paste(ov,(0,0),ov); dr=ImageDraw.Draw(img)
fh=font("Lora-Variable.ttf",50,"SemiBold"); ft2=font("Poppins-Light.ttf",36)
dr.text((lx+40,ly+30),"Surface height, AHN6",font=fh,fill=FG)
import matplotlib; cm=matplotlib.colormaps['turbo']
for i in range(lw-80):
    c=tuple(int(v*255) for v in cm(i/(lw-81))[:3]); dr.line((lx+40+i,ly+120,lx+40+i,ly+160),fill=c)
dr.text((lx+40,ly+180),"Low",font=ft2,fill=FG); dr.text((lx+lw-40,ly+180),"High",font=ft2,fill=FG,anchor='ra')
dr.text((lx+lw/2,ly+180),"triangulated point cloud",font=ft2,fill=MUTED,anchor='ma')

# scale bar
ppm=sc/PX; seg_m=[0,100,250,500]; bw=ppm*500
sx1=mx+MW-60-bw-90; sy1=my+MH-60-150
ov=Image.new('RGBA',(S,S),(0,0,0,0)); ImageDraw.Draw(ov).rounded_rectangle((sx1-40,sy1,sx1+bw+110,sy1+150),18,fill=(22,12,43,225),outline=(90,77,128,255),width=3)
img.paste(ov,(0,0),ov); dr=ImageDraw.Draw(img)
bx0=sx1+20; by0=sy1+40
for i in range(len(seg_m)-1):
    a=bx0+seg_m[i]*ppm; b=bx0+seg_m[i+1]*ppm
    dr.rectangle((a,by0,b,by0+18),fill=(255,255,255) if i%2==0 else BG,outline=(255,255,255),width=3)
for m_ in seg_m:
    lab=f"{m_} m" if m_==500 else str(m_)
    dr.text((bx0+m_*ppm,by0+34),lab,font=ft2,fill=FG,anchor='ma')
# profile
py=my+MH+60
fp=font("Lora-Variable.ttf",56,"SemiBold")
dr.text((mx,py),"Transect from A to B, 2.3 km",font=fp,fill=FG)
lx2=mx+MW
items=[(C6,"AHN6 (2025–2027)"),(C2,"AHN2 (2007–2012)")]
fx=lx2
for c,t in items:
    w=dr.textlength(t,font=fs); fx-=w; dr.text((fx,py+14),t,font=fs,fill=c); fx-=60
    dr.ellipse((fx+10,py+26,fx+40,py+56),fill=c); fx-=60
pr=Image.open('profile.png').convert('RGB'); img.paste(pr,(mx,py+80)); dr=ImageDraw.Draw(img)
# footer
fy=py+80+pr.height+30; ff=font("Poppins-Light.ttf",38)
dr.text((mx,fy),"#30DayMapChallenge 2026 · Day 5: Sight · Map: Hans van der Kwast",font=ff,fill=MUTED)
dr.text((mx+MW,fy),"Data: AHN2 and AHN6 point clouds (ahn.nl) · Made with QGIS, finishing touches with Claude",font=ff,fill=MUTED,anchor='ra')
print('footer y',fy, S)
img.save('rotterdam_reaches_up.png'); img.resize((1400,1400),Image.LANCZOS).save('preview.jpg',quality=88)
