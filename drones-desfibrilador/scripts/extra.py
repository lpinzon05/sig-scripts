import pyogrio, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Circle, Polygon as MP
from matplotlib.lines import Line2D
from matplotlib.colors import ListedColormap
plt.rcParams.update({'font.family':'Liberation Serif','font.size':10})
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos
ed=pyogrio.read_dataframe(U+"/BOMBEROS_GRL9992/OUTPUT/resultados/edificios_escenarios.gpkg",columns=['pob'])
dis=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/distritos.gpkg").to_crs(25830)
agua=pyogrio.read_dataframe(U+"/INPUT/BOMBEROS/agua.gpkg").to_crs(25830)
xmin,ymin,xmax,ymax=dis.total_bounds; pad=600; agua=agua.clip((xmin-3000,ymin-3000,xmax+3000,ymax+3000))
z=np.load('t1.npz'); bx=z['bx']; p=z['pob']; p65=z['p65']; P=p.sum()
O=np.array(json.load(open('optimas.json'))[:4]); D=np.sqrt(((bx[:,None]-O[None])**2).sum(-1)); k=D.argmin(1); t=(D.min(1)/(60/3.6)+90)/60
nom=['B1 Nervión','B2 Sevilla Este','B3 Distrito Sur','B4 Distrito Norte']
w=(p-p65+3*p65)/(p-p65+3*p65).sum()
rows=[]
for i in range(4):
    m=k==i; rows.append([nom[i],int(round(p[m].sum())),int(round(p65[m].sum())),round(98.9*w[m].sum(),1),round(p[m&(t<=4)].sum()/p[m].sum()*100,1),round(float(D.min(1)[m].max())/1000,1)])
print(rows); json.dump(rows,open('areas_bases.json','w'),ensure_ascii=False)
SRC='Fuente: elaboración propia. Catastro, LiDAR PNOA 2024, CDAU, INE 2025, ENAIRE 2026. ETRS89 UTM 30N.'
def base(sub):
    fig,ax=plt.subplots(figsize=(8.27,7.4),dpi=150); fig.subplots_adjust(left=0.02,right=0.98,top=0.95,bottom=0.05)
    ax.set_facecolor('#f4f1ec'); agua.plot(ax=ax,color='#bcd6e6',lw=0); ax.set_xlim(xmin-pad,xmax+pad); ax.set_ylim(ymin-pad,ymax+pad); ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([]); ax.set_title(sub,fontsize=10.5,color='#444'); return fig,ax
def fin(fig,ax,name):
    dis.boundary.plot(ax=ax,color='#555',lw=0.6); ax.set_xlabel(''); ax.set_ylabel('')
    x0,y0=xmin-pad+500,ymin-pad+500; ax.plot([x0,x0+2000],[y0,y0],color='k',lw=3); ax.text(x0+1000,y0+180,'2 km',ha='center',fontsize=9)
    ax.annotate('N',xy=(xmax+pad-500,ymax+pad-300),xytext=(xmax+pad-500,ymax+pad-1200),ha='center',fontsize=12,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color='k',lw=1.5))
    fig.text(0.02,0.01,SRC,fontsize=7.5,color='#444'); fig.savefig(f'mapas/{name}.png',dpi=300,bbox_inches='tight'); fig.savefig(f'mapas/{name}.pdf',bbox_inches='tight'); plt.close(fig)
cols=['#C2457A','#2a9d8f','#e9c46a','#3a6ea5']
fig,ax=base('Área de influencia de cada base óptima: edificios a los que llega antes. Tono claro: más de 4 minutos')
cc=np.array([matplotlib.colors.to_rgba(cols[i]) for i in k]); cc[t>4,3]=0.35
ed.plot(ax=ax,color=cc,edgecolor=cc,lw=0.25)
for i,(x,y) in enumerate(O): ax.plot(x,y,marker='^',ms=13,color=cols[i],mec='k',mew=1); ax.text(x+250,y+250,nom[i].split()[0],fontsize=11,fontweight='bold')
ax.legend(handles=[Patch(color=cols[i],label=f'{nom[i]} · {rows[i][1]:,} hab.'.replace(',','.')) for i in range(4)],title='Área de influencia',loc='lower right',fontsize=8.5,title_fontsize=9)
fin(fig,ax,'mapa5_areas_influencia')
Z=json.load(open('zonas_enaire.json')); pts=json.load(open('pts.json'))
fig,ax=base('Zonas geográficas UAS de ENAIRE: dónde un vuelo de emergencia necesita coordinación')
ed.plot(ax=ax,color='#9aa3ad',edgecolor='#9aa3ad',lw=0.2)
sty={'Aeropuerto (anillo exterior, 45 m)':('#f4a261',0.10,'--'),'Aeropuerto de Sevilla (zona interior)':('#e63946',0.22,'-'),'Helipuerto Isla de la Cartuja':('#7b2cbf',0.22,'-'),'Helipuerto Hospital Muñoz Cariñanos':('#7b2cbf',0.22,'-'),'Helipuerto El Copero':('#7b2cbf',0.22,'-')}
for n,c in Z.items():
    col,a,ls=sty[n]; ax.add_patch(MP(c,closed=True,facecolor=col,alpha=a,edgecolor=col,lw=1.4,ls=ls))
for b in pts['bases']: ax.plot(b[1],b[2],marker='^',ms=10,color='#0077b6',mec='white',mew=1)
ax.legend(handles=[Patch(facecolor='#e63946',alpha=.4,label='Aeropuerto: no permitido salvo coordinación (54 % de la población)'),Patch(facecolor='#7b2cbf',alpha=.4,label='Helipuertos: no permitido salvo coordinación'),Patch(facecolor='#f4a261',alpha=.3,edgecolor='#f4a261',ls='--',label='Aeropuerto: coordinación por encima de 45 m'),Line2D([],[],marker='^',color='#0077b6',ls='',ms=9,label='Base de drones (parques)')],loc='lower right',fontsize=8,title='ENAIRE, diciembre de 2026',title_fontsize=8.5)
fin(fig,ax,'mapa6_espacio_aereo')
S=json.load(open('sens_dron.json'))
fig,ax=plt.subplots(figsize=(7.5,4),dpi=150); 
for s,c in zip((60,90,120),('#90e0ef','#0077b6','#03045e')):
    ax.plot([40,50,60,70,80],[S[f'{v}_{s}'][0] for v in (40,50,60,70,80)],marker='o',color=c,lw=2,label=f'{s} s de despegue y aterrizaje')
ax.plot(60,87.0,marker='*',ms=16,color='#C2457A',zorder=5,label='Valor usado (60 km/h, 90 s)')
ax.axhline(15.7,color='#d62828',ls='--',lw=1); ax.text(40.3,17.5,'Ambulancia desde hospitales: 15,7 %',color='#d62828',fontsize=9)
ax.axhline(64.0,color='#f77f00',ls='--',lw=1); ax.text(40.3,65.8,'Ambulancia en escenario favorable: 64,0 %',color='#f77f00',fontsize=9)
ax.set_xlabel('Velocidad de crucero del dron (km/h)'); ax.set_ylabel('% de población a ≤ 4 min'); ax.set_ylim(0,100); ax.spines[['top','right']].set_visible(False); ax.legend(frameon=False,fontsize=9,loc='lower right')
fig.tight_layout(); fig.savefig('mapas/grafico4_sensibilidad.png',dpi=300); fig.savefig('mapas/grafico4_sensibilidad.pdf'); plt.close(fig)
