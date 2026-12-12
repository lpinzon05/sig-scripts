import pyogrio, numpy as np, json, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch, Circle
from matplotlib.lines import Line2D
import geopandas as gpd
from shapely.geometry import Point, LineString
plt.rcParams.update({'font.family':'Liberation Serif','font.size':10})
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos
ed=pyogrio.read_dataframe(U+"/BOMBEROS_GRL9992/OUTPUT/resultados/edificios_escenarios.gpkg",columns=['pob'])
dis=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/distritos.gpkg").to_crs(25830)
agua=pyogrio.read_dataframe(U+"/INPUT/BOMBEROS/agua.gpkg").to_crs(25830)
z=np.load('t1.npz'); tD=z['tD']; tA=np.load('tA_normal.npy'); p=z['pob']
pts=json.load(open('pts.json')); opt=json.load(open('optimas.json'))
xmin,ymin,xmax,ymax=dis.total_bounds; pad=600
agua=agua.clip((xmin-3000,ymin-3000,xmax+3000,ymax+3000))
SRC='Fuente: elaboración propia. Catastro, LiDAR PNOA 2024, CDAU, INE 2025.'
def base(title,sub=None):
    fig,ax=plt.subplots(figsize=(8.27,7.4),dpi=150); fig.subplots_adjust(left=0.02,right=0.98,top=0.95,bottom=0.05)
    ax.set_facecolor('#f4f1ec'); agua.plot(ax=ax,color='#bcd6e6',lw=0)
    ax.set_xlim(xmin-pad,xmax+pad); ax.set_ylim(ymin-pad,ymax+pad); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel('')
    pass
    if sub: ax.set_title(sub,fontsize=10.5,color='#444')
    return fig,ax
def fin(fig,ax,name,src=SRC):
    dis.boundary.plot(ax=ax,color='#555',lw=0.6); ax.set_xlabel(''); ax.set_ylabel('')
    # escala y norte
    x0,y0=xmin-pad+500,ymin-pad+500
    ax.plot([x0,x0+2000],[y0,y0],color='k',lw=3); ax.text(x0+1000,y0+180,'2 km',ha='center',fontsize=9)
    ax.annotate('N',xy=(xmax+pad-500,ymax+pad-300),xytext=(xmax+pad-500,ymax+pad-1200),ha='center',fontsize=12,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color='k',lw=1.5))
    fig.text(0.02,0.01,src+' ETRS89 UTM 30N.',fontsize=7.5,color='#444')
    fig.savefig(f'mapas/{name}.png',dpi=300,bbox_inches='tight'); fig.savefig(f'mapas/{name}.pdf',bbox_inches='tight'); plt.close(fig)
bins=[0,2,3,4,5,6,8,10,15,31]; cols=['#1a9850','#66bd63','#a6d96a','#d9ef8b','#fee08b','#fdae61','#f46d43','#d73027','#7f0000']
cm=ListedColormap(cols); nm=BoundaryNorm(bins,cm.N)
labs=['< 2','2-3','3-4','4-5','5-6','6-8','8-10','10-15','> 15']
def leg(ax,t='Minutos hasta el desfibrilador'):
    ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(cols,labs)],title=t,loc='lower right',fontsize=8,title_fontsize=8.5,frameon=True)
H=pts['hosp']; B=pts['bases']
def hosp(ax): 
    for k,(x,y) in H.items(): ax.plot(x,y,marker='P',ms=11,color='#c00000',mec='white',mew=1)
def bases(ax,BB,lab=True):
    for b in BB: x,y=(b[1],b[2]) if len(b)==3 else b; ax.plot(x,y,marker='^',ms=10,color='#0077b6',mec='white',mew=1)
# Mapa 1 ambulancia
fig,ax=base('Mapa 1. Tiempo de llegada de la ambulancia (ex ante)','Desde los hospitales Virgen del Rocío, Virgen Macarena y Virgen de Valme. 27,1 km/h + 60 s de salida')
ed.plot(ax=ax,color=(_c:=cm(nm(np.minimum(tA,30)))),edgecolor=_c,lw=0.25); hosp(ax); leg(ax)
ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(cols,labs)]+[Line2D([],[],marker='P',color='#c00000',ls='',ms=9,label='Hospital con urgencias')],title='Minutos hasta el desfibrilador',loc='lower right',fontsize=8,title_fontsize=8.5)
fin(fig,ax,'mapa1_ambulancia')
# Mapa 2 dron
fig,ax=base('Mapa 2. Tiempo de llegada del dron con desfibrilador','Bases en los 4 parques de bomberos y el Parque Oeste propuesto (Los Gordales). 60 km/h + 90 s de despegue y aterrizaje')
ed.plot(ax=ax,color=(_c:=cm(nm(tD))),edgecolor=_c,lw=0.25); bases(ax,B)
for b in B: ax.add_patch(Circle((b[1],b[2]),2500,fill=False,ls='--',lw=0.8,color='#0077b6'))
ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(cols,labs)]+[Line2D([],[],marker='^',color='#0077b6',ls='',ms=9,label='Base de drones'),Line2D([],[],color='#0077b6',ls='--',label='Alcance en 4 min (2,5 km)')],title='Minutos hasta el desfibrilador',loc='lower right',fontsize=8,title_fontsize=8.5)
fin(fig,ax,'mapa2_dron')
# Mapa 3 ganancia
g=np.clip(tA-tD,-2,12); gb=[-2,0,2,4,6,8,10,12.1]; gc=['#bdbdbd','#fde0c5','#facba6','#f59e72','#e8604c','#c8394a','#7a1338']
gcm=ListedColormap(gc); gnm=BoundaryNorm(gb,gcm.N)
fig,ax=base('Mapa 3. Minutos que gana el dron frente a la ambulancia','Diferencia entre el Mapa 1 y el Mapa 2, por edificio residencial')
ed.plot(ax=ax,color=(_c:=gcm(gnm(g))),edgecolor=_c,lw=0.25); hosp(ax); bases(ax,B)
ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(gc,['La ambulancia llega antes','0-2','2-4','4-6','6-8','8-10','> 10'])],title='Minutos ganados',loc='lower right',fontsize=8,title_fontsize=8.5)
fin(fig,ax,'mapa3_ganancia')
# Mapa 4 bases optimas
from scipy.spatial import cKDTree
O=np.array(opt[:4]); d=np.sqrt(((z['bx'][:,None]-O[None])**2).sum(-1)).min(1); tO=(d/(60/3.6)+90)/60
fig,ax=base('Mapa 4. Red óptima de 4 bases de drones (ex post)','Localización-asignación por máxima cobertura a 4 minutos: 91,8 % de la población cubierta')
ed.plot(ax=ax,color=(_c:=cm(nm(tO))),edgecolor=_c,lw=0.25)
for i,(x,y) in enumerate(O,1):
    ax.add_patch(Circle((x,y),2500,fill=False,ls='--',lw=1,color='#0077b6')); ax.plot(x,y,marker='^',ms=12,color='#0077b6',mec='white',mew=1.2); ax.text(x+250,y+250,f'B{i}',fontsize=11,fontweight='bold',color='#003f5c')
ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(cols,labs)]+[Line2D([],[],marker='^',color='#0077b6',ls='',ms=9,label='Base óptima'),Line2D([],[],color='#0077b6',ls='--',label='Alcance en 4 min')],title='Minutos hasta el desfibrilador',loc='lower right',fontsize=8,title_fontsize=8.5)
fin(fig,ax,'mapa4_bases_optimas')
json.dump({'B%d'%i:[float(x),float(y)] for i,(x,y) in enumerate(O,1)},open('bases_optimas_xy.json','w'))
# Mapa 5 puentes cortados
tS=np.load('tA_sin_puentes.npy'); tM=np.load('tA_madruga.npy')
fig,axs=plt.subplots(1,2,figsize=(11.7,5.4),dpi=150); fig.subplots_adjust(left=0.01,right=0.99,top=0.93,bottom=0.05,wspace=0.03)
for ax,t,tt in [(axs[0],tS,'a) Puentes cortados: ambulancia'),(axs[1],tM,'b) Madrugá (Casco Antiguo a 6 km/h): ambulancia')]:
    ax.set_facecolor('#f4f1ec'); agua.plot(ax=ax,color='#bcd6e6',lw=0); ed.plot(ax=ax,color=(_c:=cm(nm(np.minimum(t,30)))),edgecolor=_c,lw=0.25); dis.boundary.plot(ax=ax,color='#555',lw=0.5); hosp(ax)
    ax.set_xlim(xmin-pad,xmax+pad); ax.set_ylim(ymin-pad,ymax+pad); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel(''); ax.set_title(tt,fontsize=11)
[a.set_xlabel('') or a.set_ylabel('') for a in axs]
axs[1].legend(handles=[Patch(color=c,label=l) for c,l in zip(cols,labs)],title='Minutos',loc='lower right',fontsize=7.5,title_fontsize=8)

fig.text(0.02,0.01,SRC+' ETRS89 UTM 30N.',fontsize=7.5,color='#444')
fig.savefig('mapas/mapa7_escenarios.png',dpi=300,bbox_inches='tight'); fig.savefig('mapas/mapa7_escenarios.pdf',bbox_inches='tight'); plt.close(fig)
print('ok')
