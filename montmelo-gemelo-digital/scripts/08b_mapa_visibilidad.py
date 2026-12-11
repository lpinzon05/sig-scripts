import sys, numpy as np, pandas as pd, geopandas as gpd, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt; from PIL import Image
B, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2].rstrip('/')+'/'
plt.rcParams['font.family']='serif'
im=np.array(Image.open(B+'datos/raster/orto_1m_circuito.jpg')); x0,y0=437400,4603000
f=gpd.read_file(OUT+'visibilidad_gradas.gpkg',layer='franjas_visibilidad')
p=gpd.read_file(OUT+'visibilidad_gradas.gpkg',layer='pista_cada_10m')
rk=pd.read_csv(OUT+'visibilidad_ranking_gradas.csv'); rk=rk[rk.grada!='Tribuna T1']
fig=plt.figure(figsize=(16,11)); ax=fig.add_axes([0,0.08,0.62,0.86]); bx=fig.add_axes([0.70,0.35,0.28,0.5])
ax.imshow((im*0.6).astype('uint8'),extent=[x0,x0+im.shape[1],y0-im.shape[0],y0])
f[f.grada!='Tribuna T1'].plot(ax=ax,column='pct_pista_visible',cmap='Blues',vmin=0,vmax=40,edgecolor='none')
sc=ax.scatter(p.geometry.x,p.geometry.y,c=p.n_gradas_ven,cmap='magma',vmin=0,vmax=6,s=14,zorder=3)
cb=fig.colorbar(sc,ax=ax,shrink=.45,orientation='horizontal',pad=.02); cb.set_label('Número de gradas desde las que se ve cada tramo de pista (cada 10 m)')
for n,pt in f.dissolve('grada').representative_point().items():
    if n=='Tribuna T1': continue
    ax.annotate(n.replace('Tribuna ','').replace('Graderia principal','Principal'),(pt.x,pt.y),xytext=(10,6),textcoords='offset points',
                fontsize=8,color='w',fontweight='bold',bbox=dict(fc='#00000088',ec='none',pad=1.2))
ax.set_xlim(437450,438750); ax.set_ylim(4601450,4602950); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel('')
ax.plot([437500,437700],[4601490,4601490],color='w',lw=3); ax.text(437600,4601505,'200 m',color='w',ha='center',fontsize=8)
ax.set_title('¿Qué parte de la pista se ve desde cada grada?',fontsize=14)
rk=rk.sort_values('pct_medio_franja')
lab=[n.replace('Graderia principal','Graderia principal').replace('Tribuna ','Tribuna ') for n in rk.grada]
bx.barh(lab,rk.pct_medio_franja,color='#2f5d8a',label='Desde un asiento (media de franjas)')
bx.scatter(rk.pct_union_grada,lab,color='#a61e22',zorder=3,label='Desde toda la grada (alguna franja)')
bx.set_xlabel('% de la vuelta visible (4,66 km)'); bx.legend(fontsize=8,loc='lower right'); bx.set_xlim(0,60)
bx.spines[['top','right']].set_visible(False); bx.set_title('Ranking de gradas',fontsize=12)
fig.text(0.01,0.07,'Línea de visión sobre el MDS LiDAR 0,5 m (ICGC, vuelo 2021; incluye árboles y edificios). Ojo a 1,2 m sobre la grada; coche a 1 m sobre el MDT. '
         'Trazada: telemetría OpenF1 georreferenciada.\nNo se incluyen tribunas temporales o en talud (A, G, L, M) ni la T1 (su huella OSM no encaja con el LiDAR 2021). Pantallas de TV no consideradas. Elaboración: Laura Pinzón.',fontsize=8)
plt.savefig(OUT+'mapa_visibilidad_gradas.png',dpi=120,bbox_inches='tight')
