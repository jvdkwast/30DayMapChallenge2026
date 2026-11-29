from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
from scipy import ndimage as ndi
FD="/usr/share/fonts/truetype/google-fonts/"; FI="/usr/share/fonts/opentype/inter/"
def font(n,sz,var=None):
    f=ImageFont.truetype(FD+n,sz)
    if var: f.set_variation_by_name(var)
    return f
S=3507; BG=(13,19,33); FG=(232,236,242); MUTED=(140,150,170)
YEL=(255,214,64); RED=(198,46,46); AMB=(242,193,78); GRY=(230,236,240)
img=Image.new('RGB',(S,S),BG)
# vertical subtle gradient
g=np.linspace(0,1,S)[:,None]; base=np.array(BG)[None,None,:]*(1-0.35*g[...,None])+np.array((25,35,60))[None,None,:]*0.35*g[...,None]
img=Image.fromarray(np.repeat(base,S,axis=1).astype('uint8'))

def load_map(path):
    a=np.asarray(Image.open(path).convert('RGB')).astype(np.int32)
    a=a[49:2489,723:2793]
    white=a.min(2)>238
    op=ndi.binary_opening(white,iterations=4)
    bg=white&ndi.binary_dilation(op,iterations=5)
    alpha=np.where(bg,0,255).astype(np.float32)
    fringe=ndi.binary_dilation(bg,iterations=2)&~bg
    mn=a.min(2)
    alpha[fringe]=np.clip((255-mn[fringe])*4,0,255)
    rgba=np.dstack([a,alpha]).astype('uint8')
    return Image.fromarray(rgba,'RGBA')
maps=[load_map('/mnt/user-data/uploads/4916f698-image.png'),load_map('/mnt/user-data/uploads/17ef6174-image.png')]
MH=1950; MW=round(maps[0].width*MH/maps[0].height); gap=100
x0=(S-2*MW-gap)//2; my=600
for i,m in enumerate(maps):
    mm=m.resize((MW,MH),Image.LANCZOS)
    # soft glow under country
    gl=Image.new('L',(S,S),0); gl.paste(mm.split()[3].point(lambda v:120 if v>0 else 0),(x0+i*(MW+gap),my))
    img.paste((255,214,64),mask=gl.filter(ImageFilter.GaussianBlur(28)).point(lambda v:int(v*0.35)))
    img.paste(mm,(x0+i*(MW+gap),my),mm)
dr=ImageDraw.Draw(img)

# ---- title with lightning bolt replacing the I in GRID, neon glow
ft=ImageFont.truetype(FI+"InterDisplay-Black.otf",230)
parts=["THE GR",None,"D IS FULL"]
asc=ft.getbbox("H")[1]; capH=ft.getbbox("H")[3]-asc
boltW=int(capH*0.62)
widths=[dr.textlength(p,font=ft) if p else boltW+30 for p in parts]
tx=(S-sum(widths))/2; ty=80
layer=Image.new('L',(S,S),0); ld=ImageDraw.Draw(layer)
x=tx
for p,w in zip(parts,widths):
    if p: ld.text((x,ty),p,font=ft,fill=255)
    else:
        bx=x+15; by=ty+asc; h=capH*1.12; w_=boltW; by-=capH*0.06
        pts=[(0.62,0),(0.10,0.56),(0.46,0.56),(0.28,1.0),(0.92,0.38),(0.54,0.38),(0.80,0)]
        ld.polygon([(bx+px*w_,by+py*h) for px,py in pts],fill=255)
    x+=w
glow=layer.filter(ImageFilter.GaussianBlur(26))
img.paste(YEL,mask=glow.point(lambda v:int(v*0.9)))
img.paste((255,236,150),mask=layer.filter(ImageFilter.GaussianBlur(6)))
img.paste((255,250,225),mask=layer)
dr=ImageDraw.Draw(img)
fs=font("Poppins-Light.ttf",54)
dr.text((S/2,395),"Where the Dutch high-voltage grid has no room left, to take power or to feed it in",font=fs,fill=FG,anchor='ma')

# ---- map headers
fh=font("Poppins-Medium.ttf",62); fsm=font("Poppins-Light.ttf",40)
for i,(h,sub) in enumerate([("Taking power","consumption · 190 of 271 TenneT stations full"),("Feeding in","feed-in · 198 of 271 TenneT stations full")]):
    cx=x0+i*(MW+gap)+MW/2
    dr.text((cx,505),h,font=fh,fill=YEL if i==0 else YEL,anchor='ma')
    dr.text((cx,my+MH+10),sub,font=fsm,fill=FG,anchor='ma')

# ---- legend + numbers
ly=my+MH+120
fl=font("Poppins-Regular.ttf",40); fb=font("Poppins-Medium.ttf",46)
lx=x0
dr.text((lx,ly),"Grid capacity",font=fb,fill=FG)
for k,(c,t) in enumerate([(RED,"Full: waiting list"),(AMB,"Limited capacity"),(GRY,"Capacity available")]):
    yy=ly+80+k*62; dr.rectangle((lx,yy,lx+60,yy+40),fill=c); dr.text((lx+85,yy+20),t,font=fl,fill=FG,anchor='lm')
yy=ly+80+3*62+10
dr.rectangle((lx,yy,lx+60,yy+40),fill=RED); dr.line((lx,yy+20,lx+60,yy+20),fill=(34,34,34),width=7); dr.text((lx+85,yy+20),"High-voltage grid 110–380 kV",font=fl,fill=FG,anchor='lm')
yy+=62; dr.rectangle((lx,yy,lx+60,yy+40),fill=RED); dr.ellipse((lx+18,yy+8,lx+42,yy+32),fill=(30,30,30),outline=(255,255,255),width=3); dr.text((lx+85,yy+20),"TenneT substation",font=fl,fill=FG,anchor='lm')
# big numbers
fn=ImageFont.truetype(FI+"InterDisplay-Black.otf",120); fcap=font("Poppins-Light.ttf",36)
blocks=[("8.6 GW","waiting to take power","at TenneT (consumption queue)"),
        ("6.0 GW","waiting to feed in","at TenneT (feed-in queue)"),
        ("2036","last regions solved","expected end of congestion")]
bx0=lx+900; bw=(x0+2*MW+gap-bx0)/3
for k,(n,a,b) in enumerate(blocks):
    cx=bx0+k*bw
    gl=Image.new('L',(S,S),0); ImageDraw.Draw(gl).text((cx,ly+20),n,font=fn,fill=255)
    img.paste(YEL,mask=gl.filter(ImageFilter.GaussianBlur(14)).point(lambda v:int(v*0.6)))
    dr=ImageDraw.Draw(img); dr.text((cx,ly+20),n,font=fn,fill=(255,246,200))
    dr.text((cx,ly+190),a,font=fb,fill=FG); dr.text((cx,ly+250),b,font=fcap,fill=MUTED)
dr.text((bx0,ly+330),"Regional grid operators add ~7.9 GW (consumption) and ~6.1 GW (feed-in) of queued requests.",font=fcap,fill=MUTED)
dr.text((bx0,ly+378),"Areas approximated as the nearest TenneT substation (Voronoi), not official service-area boundaries.",font=fcap,fill=MUTED)
# footer
fy=S-115; ff=font("Poppins-Light.ttf",32)
dr.line((x0,fy-24,x0+2*MW+gap,fy-24),fill=(45,55,80),width=2)
dr.text((x0,fy),"#30DayMapChallenge 2026 · Day 12: Power · Map: Hans van der Kwast",font=ff,fill=MUTED)
dr.text((x0,fy+45),"Made with QGIS · finishing touches with Claude",font=ff,fill=MUTED)
dr.text((x0+2*MW+gap,fy),"Data: Netbeheer Nederland capaciteitskaart (export Nov 2026), TenneT",font=ff,fill=MUTED,anchor='ra')
dr.text((x0+2*MW+gap,fy+45),"Grid lines and substations: © OpenStreetMap contributors",font=ff,fill=MUTED,anchor='ra')
img.save('the_grid_is_full.png'); img.resize((1400,1400),Image.LANCZOS).save('preview.jpg',quality=88)
print(MW,MH,x0,ly)
