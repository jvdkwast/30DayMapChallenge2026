from PIL import Image, ImageDraw, ImageFont, ImageFilter
FD="/usr/share/fonts/truetype/google-fonts/"
def font(n,sz,var=None):
    f=ImageFont.truetype(FD+n,sz)
    if var: f.set_variation_by_name(var)
    return f
U="/mnt/user-data/uploads/"
FILES={'aer0':'f780f94b-image.png','aer1':'ee8b3cff-image.png','osm0':'bdc9841b-image.png','osm1':'ddd8ba59-image.png'}
PX=1.1172933068391957
BG=(244,241,233); INK=(38,52,46); GREEN=(46,125,80); GREY=(120,120,112); BLUE=(42,110,160)
S=3507; img=Image.new('RGB',(S,S),BG); dr=ImageDraw.Draw(img)
# title
ft=font("Lora-Variable.ttf",168,"Bold")
t1,t2="Runway to ","Neighbourhood"
w1=dr.textlength(t1,font=ft); w2=dr.textlength(t2,font=ft); x=(S-w1-w2)/2
dr.text((x,90),t1,font=ft,fill=INK); dr.text((x+w1,90),t2,font=ft,fill=GREEN)
fsub=font("Poppins-Light.ttf",52)
for i,l in enumerate(["What if Rotterdam The Hague Airport made way for a green neighbourhood",
                      "with mixed housing, social housing and room for water?"]):
    dr.text((S/2,318+i*70),l,font=fsub,fill=INK,anchor='ma')
# panels
W=1660; H=round(W*3163/3948); gap=67; x0=(S-2*W-gap)//2; y0=500
sc=W/3948; ppm=sc/PX
fh=font("Poppins-Medium.ttf",44); fs=font("Poppins-Regular.ttf",34); fsm=font("Poppins-Regular.ttf",30)
def panel(key,col,row,tag,tagcol):
    px=x0+col*(W+gap); py=y0+row*(H+gap)
    im=Image.open(U+FILES[key]).convert('RGB').resize((W,H),Image.LANCZOS)
    sh=Image.new('L',(S,S),0); ImageDraw.Draw(sh).rectangle((px+8,py+14,px+W+8,py+H+14),fill=110)
    img.paste((60,60,50),mask=sh.filter(ImageFilter.GaussianBlur(18)))
    img.paste(im,(px,py)); d=ImageDraw.Draw(img)
    d.rectangle((px-1,py-1,px+W,py+H),outline=(255,255,255),width=6)
    bb=d.textbbox((px+40,py+40),tag,font=fh)
    d.rounded_rectangle((bb[0]-24,bb[1]-16,bb[2]+24,bb[3]+16),14,fill=tagcol)
    d.text((px+40,py+40),tag,font=fh,fill=(255,255,255))
    return px,py
panel('aer0',0,0,"TODAY · aerial photo",INK)
ux,uy=panel('aer1',1,0,"UTOPIA · aerial photo",GREEN)
panel('osm0',0,1,"TODAY · map",INK)
panel('osm1',1,1,"UTOPIA · map",GREEN)
# callouts on utopia aerial (coords in original 3948-px image)
dr=ImageDraw.Draw(img)
def call(xy,text,off):
    X=ux+xy[0]*sc; Y=uy+xy[1]*sc; tx,ty=X+off[0],Y+off[1]
    dr.line((X,Y,tx,ty),fill=(255,255,255),width=4); dr.ellipse((X-10,Y-10,X+10,Y+10),outline=(255,255,255),width=5)
    bb=dr.textbbox((tx,ty),text,font=fs,anchor='mm')
    dr.rounded_rectangle((bb[0]-18,bb[1]-12,bb[2]+18,bb[3]+12),12,fill=(255,255,255),outline=GREEN,width=3)
    dr.text((tx,ty),text,font=fs,fill=INK,anchor='mm')
call((2760,320),"New lake",(-300,150))
call((1850,1180),"Park and water along the old runway",(-420,-330))
call((1300,1700),"Mixed and social housing",(-120,360))
# shared scale bar
fy=y0+2*H+gap+40
bw=1000*ppm; sx=S/2-bw/2; sy=fy+8
for i,(a,b) in enumerate([(0,250),(250,500),(500,1000)]):
    dr.rectangle((sx+a*ppm,sy,sx+b*ppm,sy+14),fill=INK if i%2==0 else BG,outline=INK,width=2)
for m,l in [(0,"0"),(500,"500"),(1000,"1 km")]:
    dr.text((sx+m*ppm,sy+24),l,font=fsm,fill=INK,anchor='ma')
dr.text((S/2,sy+70),"All four panels at the same scale",font=font("Poppins-LightItalic.ttf",30),fill=GREY,anchor='ma')
ff=font("Poppins-Light.ttf",34)
dr.text((x0,fy+5),"#30DayMapChallenge 2026 · Day 8: Utopia",font=ff,fill=GREY)
dr.text((x0,fy+55),"Map: Hans van der Kwast",font=ff,fill=GREY)
dr.text((x0+2*W+gap,fy+5),"Today: aerial photo PDOK · © OpenStreetMap contributors",font=ff,fill=GREY,anchor='ra')
dr.text((x0+2*W+gap,fy+55),"Utopia: AI-generated with the TerraLab AI Edit plugin in QGIS",font=ff,fill=GREY,anchor='ra')
print(fy)
img.save('cleared_for_living.png'); img.resize((1400,1400),Image.LANCZOS).save('preview.jpg',quality=88)
