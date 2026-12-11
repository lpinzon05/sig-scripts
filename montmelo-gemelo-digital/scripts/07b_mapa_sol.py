import sys, numpy as np, geopandas as gpd, rasterio, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt; from PIL import Image; import pandas as pd
B, OUT = sys.argv[1].rstrip('/')+'/', sys.argv[2].rstrip('/')+'/'
plt.rcParams['font.family']='serif'
im=np.array(Image.open(B+'datos/raster/orto_1m_circuito.jpg')); x0,y0=437400,4603000
ext=[x0,x0+im.shape[1],y0-im.shape[0],y0]
with rasterio.open(OUT+'horas_sol_carrera.tif') as r: s=r.read(1); b=r.bounds
f=gpd.read_file(OUT+'sol_sombra_gradas.gpkg'); g=pd.read_csv(OUT+'sol_sombra_por_grada.csv')
tr=gpd.read_file(B+'resultados/recinto.gpkg',layer='trazada_3d')
fig,ax=plt.subplots(figsize=(11,12.5))
ax.imshow((im*0.7).astype("uint8"), extent=ext); ax.imshow(np.ma.masked_where(s>50,s), extent=[b.left,b.right,b.bottom,b.top], cmap='Greys_r', vmin=0, vmax=100, alpha=.45)
tr.plot(ax=ax,color='#444',alpha=.6,lw=0)
f.plot(ax=ax,column='pct_sol_carrera',cmap='YlOrRd',vmin=0,vmax=100,edgecolor='none',legend=True,
       legend_kwds={'label':'% del tiempo al sol durante la carrera (15:00-16:30)','shrink':.5,'orientation':'horizontal','pad':.04})
cen=f.dissolve('grada').centroid
for n,p in cen.items():
    v=g.set_index('grada').loc[n]; t=f"{n.replace('Tribuna ','Trib. ')}\n{'cubierta' if v.cubierta=='si' else str(int(round(v.pct_sol_carrera)))+'% sol'}"
    ax.annotate(t,(p.x,p.y),xytext=(18,8),textcoords='offset points',fontsize=8,color='white',fontweight='bold',
                arrowprops=dict(arrowstyle='-',color='white',lw=.6),bbox=dict(fc='#00000088',ec='none',pad=1.5))
ax.set_xlim(437450,438750); ax.set_ylim(4601450,4602950); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel('')
ax.plot([437500,437700],[4601490,4601490],color='w',lw=3); ax.text(437600,4601505,'200 m',color='w',ha='center',fontsize=8)
ax.annotate('N',xy=(438700,4602920),xytext=(438700,4602850),color='w',ha='center',fontsize=11,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color='w'))
ax.set_title('Circuito de Montmeló: sol en las gradas el día de carrera (1 de junio de 2025)',fontsize=12)
ax.text(0,-.16,'Sombras calculadas sobre el MDS LiDAR 0,5 m (ICGC, vuelo 2021) con la posición solar cada 15 min; cielo despejado supuesto.\n'
        'Gradas: OpenStreetMap. Ortofoto: ICGC. Las tribunas temporales o en talud (A, G, L, M) no se incluyen. Elaboración: Laura Pinzón.',
        transform=ax.transAxes,fontsize=7.5,va='top')
plt.savefig(OUT+'mapa_sol_gradas.png',dpi=130,bbox_inches='tight')
