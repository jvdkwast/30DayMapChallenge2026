import tifffile, numpy as np
U='/mnt/user-data/uploads/'
F={'road':'a567c4a8-weg_2022_clip.tif','rail':'1a69ff94-trein_2023_clip.tif','industry':'b32f8d8a-industry_clip.tif','air':'1a6a5581-airport_clip.tif','wind':'9e4a00fd-wind_2025_clip.tif'}
def load(f):
    with tifffile.TiffFile(U+f) as t:
        p=t.pages[0]; a=p.asarray().astype(np.float32); tg={x.name:x for x in p.tags.values()}
        nd=tg['GDAL_NODATA'].value if 'GDAL_NODATA' in tg else None
        x0,y0=tg['ModelTiepointTag'].value[3:5]; ps=tg['ModelPixelScaleTag'].value[0]
        if nd is not None: a[a==float(nd)]=np.nan
        return a,x0,y0,ps,tg
ref,X0,Y0,PS,TG=load(F['road']); H,W=ref.shape
xc=X0+PS*(np.arange(W)+0.5); yc=Y0-PS*(np.arange(H)+0.5)
L={}
for k,f in F.items():
    a,x0,y0,ps,_=load(f)
    j=np.floor((xc-x0)/ps).astype(int); i=np.floor((y0-yc)/ps).astype(int)
    out=np.full((H,W),np.nan,np.float32)
    jv=(j>=0)&(j<a.shape[1]); iv=(i>=0)&(i<a.shape[0])
    out[np.ix_(iv,jv)]=a[np.ix_(i[iv],j[jv])]
    out[out<=0]=np.nan          # 0 = no contribution
    L[k]=out
    print(k, 'valid %.1f%%'%(100*np.isfinite(out).mean()), np.nanmin(out), np.nanmax(out))
keys=list(F)
stack=np.stack([L[k] for k in keys])
energy=np.nansum(10**(stack/10),axis=0)
total=np.where(energy>0,10*np.log10(energy),np.nan).astype(np.float32)
dom=np.where(np.isfinite(stack).any(0),np.nanargmax(np.where(np.isfinite(stack),stack,-1e9),axis=0)+1,0).astype(np.uint8)
np.save('total.npy',total); np.save('dom.npy',dom)
# write GeoTIFFs with same georeferencing as road
extra=[(33550,'d',3,(PS,PS,0.0),False),(33922,'d',6,(0.0,0.0,0.0,X0,Y0,0.0),False),
       (34735,'H',len(TG['GeoKeyDirectoryTag'].value),TG['GeoKeyDirectoryTag'].value,False)]
if 'GeoAsciiParamsTag' in TG: extra.append((34737,'s',0,TG['GeoAsciiParamsTag'].value,False))
tifffile.imwrite('lden_total_energetic_sum.tif',np.nan_to_num(total,nan=-9999).astype(np.float32),extratags=extra+[(42113,'s',0,'-9999',False)],compression='deflate')
tifffile.imwrite('dominant_source.tif',dom,extratags=extra+[(42113,'s',0,'0',False)],compression='deflate')
# stats
names={1:'road',2:'rail',3:'industry',4:'air',5:'wind'}
area=H*W*PS*PS/1e6
print('grid',H,W,'area km2',round(area,1))
print('total Lden: min %.1f max %.1f mean %.1f'%(np.nanmin(total),np.nanmax(total),np.nanmean(total)))
for thr in (55,65):
    m=total>=thr; print(f'>= {thr} dB: {100*m.mean():.1f}% of area')
for v,n in names.items():
    m=dom==v; print(f'dominant {n}: {100*m.mean():.1f}% of area; of area >=55 dB: {100*(m&(total>=55)).sum()/(total>=55).sum():.1f}%')
