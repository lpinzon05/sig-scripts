import sys, numpy as np, geopandas as gpd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm; from PIL import Image
B, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2].rstrip('/')+'/'; plt.rcParams['font.family']='serif'
im=np.array(Image.open(B+'datos/raster/orto_1m_circuito.jpg')); x0,y0=437400,4603000
m=gpd.read_file(OUT+'comparacion_vueltas.gpkg',layer='minisectores_PIA_vs_NOR'); f=gpd.read_file(OUT+'comparacion_vueltas.gpkg',layer='frenadas_PIA_NOR')
fig,ax=plt.subplots(figsize=(10,11.5)); ax.imshow((im*0.45).astype('uint8'),extent=[x0,x0+im.shape[1],y0-im.shape[0],y0])
m.plot(ax=ax,column='gana_PIA_s',cmap='RdBu_r',norm=TwoSlopeNorm(0,-0.12,0.12),lw=6,legend=True,
       legend_kwds={'label':'Tiempo que gana PIA a NOR en cada tramo de 100 m (s)   (rojo = PIA más rápido)','orientation':'horizontal','shrink':.6,'pad':.02})
for k,c,mk in [('PIA','#ffb3b3','v'),('NOR','#b3d1ff','^')]:
    g=f[f.piloto==k]; ax.scatter(g.geometry.x,g.geometry.y,c=c,marker=mk,s=40,edgecolor='k',lw=.5,zorder=4,label=f'Inicio de frenada {k}')
ax.legend(loc='upper left',fontsize=9)
ax.set_xlim(437450,438750); ax.set_ylim(4601450,4602950); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel('')
ax.plot([437500,437700],[4601490,4601490],color='w',lw=3); ax.text(437600,4601505,'200 m',color='w',ha='center',fontsize=8)
ax.set_title('Dónde se ganó la vuelta rápida: PIA (1:15.743) contra NOR (1:16.187)',fontsize=12)
ax.text(0,-.14,'Datos: OpenF1, carrera del 1 de junio de 2025 (vueltas 61). Trazada georreferenciada con Helmert 2D sobre OSM; ortofoto ICGC.\nElaboración: Laura Pinzón.',transform=ax.transAxes,fontsize=7.5,va='top')
plt.savefig(OUT+'mapa_minisectores_PIA_NOR.png',dpi=120,bbox_inches='tight')
