import pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
FD="/usr/share/fonts/truetype/google-fonts/"
for f in ["Poppins-Light.ttf","Poppins-Medium.ttf","Poppins-Regular.ttf"]: fm.fontManager.addfont(FD+f)
plt.rcParams['font.family']='Poppins'
BG='#160c2b'; C2='#5ee0ff'; C6='#ff8a3d'; FG='#d9d4ea'
d=pd.read_csv('/mnt/user-data/uploads/table.csv')
a2=d[d.layer.str.startswith('AHN2')]; a6=d[d.layer.str.startswith('AHN6')]
W,H=3200,820; dpi=200
fig=plt.figure(figsize=(W/dpi,H/dpi),dpi=dpi,facecolor=BG)
ax=fig.add_axes([0.06,0.14,0.925,0.78],facecolor=BG)
ax.scatter(a6.distance,a6.elevation,s=0.35,c=C6,lw=0,alpha=0.55,rasterized=True)
ax.scatter(a2.distance,a2.elevation,s=0.35,c=C2,lw=0,alpha=0.55,rasterized=True)
ax.set_xlim(-10,2306); ax.set_ylim(-8,240)
for s in ['top','right']: ax.spines[s].set_visible(False)
for s in ['left','bottom']: ax.spines[s].set_color('#5a4d80')
ax.tick_params(colors=FG,labelsize=9.5,length=3,color='#5a4d80')
ax.set_yticks([0,50,100,150,200]); ax.set_xticks(range(0,2301,250))
ax.set_xticklabels([f'{x:,} m' if x else '0 m' for x in range(0,2301,250)])
ax.set_ylabel('Height (m NAP)',color=FG,fontsize=10)
ax.grid(axis='y',color='#3a2d5e',lw=0.5); ax.set_axisbelow(True)
kw=dict(color=FG,fontsize=11,ha='left',va='center')
ax.annotate('Zalmhaven tower, 215 m',xy=(2090,214),xytext=(1530,195),
            arrowprops=dict(arrowstyle='-',color=FG,lw=0.6),**kw)
ax.annotate('New towers, 80 m\nwhere AHN2 saw ~5 m',xy=(25,80),xytext=(170,160),
            arrowprops=dict(arrowstyle='-',color=FG,lw=0.6),**kw)
ax.annotate('A construction crane\ncaught in AHN2',xy=(170,60),xytext=(250,118),arrowprops=dict(arrowstyle='-',color=FG,lw=0.6),**kw)
ax.text(0,1.0,'A',color='white',fontsize=13,ha='center',va='bottom',weight='medium',transform=ax.get_xaxis_transform())
ax.text(2296,1.0,'B',color='white',fontsize=13,ha='center',va='bottom',weight='medium',transform=ax.get_xaxis_transform())
ax.annotate('SAWA, ~50 m',xy=(405,55),xytext=(640,112),arrowprops=dict(arrowstyle='-',color=FG,lw=0.6),**kw)
ax.text(0,-30,'A',color='white',fontsize=10,ha='center',weight='medium',transform=ax.get_xaxis_transform(),clip_on=False) if False else None
fig.savefig('profile.png',facecolor=BG,dpi=dpi)
