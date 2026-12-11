import sys, numpy as np, rasterio, geopandas as gpd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LightSource, BoundaryNorm; from pyproj import Transformer
B, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2].rstrip('/')+'/'; plt.rcParams['font.family']='serif'
with rasterio.open(B+'datos/raster/mds_2m_zona.tif') as r: m=r.read(1).astype(float); m[m==-9999]=np.nan; m=np.where(np.isnan(m),np.nanmean(m),m)
with rasterio.open(OUT+'ruido_relativo_25m.tif') as r: n=r.read(1)
ext=[436000,439000,4600000,4604000]; hs=LightSource(315,45).hillshade(m,vert_exag=2,dx=2,dy=2)
S=np.load(OUT+'_ruido_fuentes.npy')
tr=Transformer.from_crs(4326,25831,always_xy=True)
sitios={'Estación de Montmeló':(2.2453803,41.5497166),'Estación de Parets':(2.2259135,41.5560432)}
fig,ax=plt.subplots(figsize=(9.5,12)); ax.imshow(hs,cmap='Greys_r',extent=ext,alpha=.9)
lev=[-60,-40,-35,-30,-25,-20,-15,-10,-5,0]
im=ax.imshow(np.ma.masked_less(n,-40),extent=ext,cmap='inferno',norm=BoundaryNorm(lev[1:],256),alpha=.6)
cs=ax.contour(np.flipud(n),levels=[-30,-20,-10],extent=ext,origin='lower',colors='w',linewidths=.6); ax.clabel(cs,fmt='%d dB',fontsize=7)
ax.plot(S[:,0],S[:,1],color='#7fd3ff',lw=1.2)
out=[]
for k,(lo,la) in sitios.items():
    x,y=tr.transform(lo,la)
    if ext[0]<x<ext[1] and ext[2]<y<ext[3]:
        with rasterio.open(OUT+'ruido_relativo_25m.tif') as r: val=list(r.sample([(x,y)]))[0][0]
        out.append((k,round(float(val),1))); ax.plot(x,y,'s',color='w',ms=6,mec='k')
        ax.annotate(f'{k}\n{val:.0f} dB',(x,y),xytext=(8,-4),textcoords='offset points',fontsize=8,color='w',bbox=dict(fc='#00000099',ec='none'))
cb=fig.colorbar(im,ax=ax,shrink=.5,orientation='horizontal',pad=.02); cb.set_label('dB respecto al punto más expuesto junto a la pista (−10 dB ≈ la mitad de sonoridad)')
ax.set_xticks([]); ax.set_yticks([]); ax.plot([436150,436650],[4600120,4600120],color='k',lw=3); ax.text(436400,4600160,'500 m',color='k',ha='center',fontsize=8)
ax.set_title('Ruido relativo de los coches en carrera sobre el entorno del circuito',fontsize=12)
ax.text(0,-.13,'Modelo simplificado e indicativo: fuentes cada 20 m en la trazada (potencia según velocidad OpenF1 y tiempo en el tramo), divergencia esférica,\n'
        'absorción del aire y barrera del relieve (MDT LiDAR ICGC 2 m). Sin edificios, vegetación, viento ni gradas.\nEl mapa acaba en el límite de las hojas LiDAR descargadas (x = 439 000): al este del circuito el ruido sigue. No sustituye a un mapa de ruido oficial. Elaboración: Laura Pinzón.',
        transform=ax.transAxes,fontsize=7.2,va='top')
plt.savefig(OUT+'mapa_ruido_relativo.png',dpi=120,bbox_inches='tight'); print(out)
