import os  # carpetas de trabajo: definir SIG_RAIZ (y TFG_RAIZ) como variables de entorno
RAIZ = os.environ.get("SIG_RAIZ", r"C:\SIGs"); TFG = os.environ.get("TFG_RAIZ", r"C:\TFG_TRIANA")
import geopandas as gpd, numpy as np, heapq, json, sys
from collections import defaultdict
import shapely
U=RAIZ + '/'; OUT=sys.argv[1]
red=gpd.read_file(U+'INPUT/REFUGIOS/red_termica.gpkg',layer='red').explode(index_parts=False)
pq=gpd.read_file(U+'INPUT/BOMBEROS/parques_bomberos.gpkg',layer='parques')
ed=gpd.read_file(U+'BOMBEROS/OUTPUT/resultados/edificios_escenarios.gpkg',layer='escenarios',columns=['pob','pob65','oeste'])
ed=ed[ed.pob>0].copy()
key=lambda c:(round(c[0],1),round(c[1],1)); nid={}; XY=[]
def node(c):
    k=key(c)
    if k not in nid: nid[k]=len(XY); XY.append(k)
    return nid[k]
adj=defaultdict(list); E=[]
for g in red.geometry:
    cs=list(g.coords); a,b=node(cs[0]),node(cs[-1]); L=g.length; E.append((a,b)); adj[a].append((b,L)); adj[b].append((a,L))
XY=np.array(XY); _pts=shapely.points(XY); _tr=shapely.STRtree(_pts)
class KD:
    def query(self,P):
        P=np.atleast_2d(P); q=shapely.points(P); idx=_tr.nearest(q); d=shapely.distance(q,_pts[idx])
        return (d,idx) if len(P)>1 else (d[0],idx[0])
kd=KD()
def dij(srcs):
    d={}; lab={}; hq=[(o,s,l) for s,o,l in srcs]; heapq.heapify(hq)
    while hq:
        t,u,l=heapq.heappop(hq)
        if u in d: continue
        d[u]=t; lab[u]=l
        for v,L in adj[u]:
            if v not in d: heapq.heappush(hq,(t+L,v,l))
    return d,lab
names=list(pq.nombre)
src=[(int(kd.query([p.x,p.y])[1]),0.0,n) for p,n in zip(pq.geometry,names)]
GORD='Parque Oeste (Los Gordales)'
srcG=src+[(int(kd.query([233463.3,4140589.5])[1]),126.0,GORD)]
c=ed.geometry.representative_point(); P=np.c_[c.x,c.y]; dd,ii=kd.query(P)
V=27.1/3.6
res={}
for sc,S in [('base',src),('gordales',srcG)]:
    d,lab=dij(S)
    dist=np.array([d.get(i,1e9) for i in ii])+dd
    t=np.minimum((dist/V+60)/60,30); ed['t_'+sc]=t.round(2); ed['p_'+sc]=[lab.get(i,'sin acceso') for i in ii]
    tab=[]
    for n,g in ed.groupby('p_'+sc):
        w=g.pob; tab.append(dict(parque=n,pob=round(w.sum()),pob65=round(g.pob65.sum()),t_medio=round(float((g['t_'+sc]*w).sum()/w.sum()),2),pct6=round(float(w[g['t_'+sc]<=6].sum()/w.sum()*100),1)))
    res[sc]=dict(media_ciudad=round(float((t*ed.pob).sum()/ed.pob.sum()),3),parques=tab)
    # edges labelled
    el=[lab.get(a) if lab.get(a)==lab.get(b) else lab.get(a) for a,b in E]
    red['p_'+sc]=el
# mean centres
def mc(g,w): return float((g.geometry.representative_point().x*w).sum()/w.sum()), float((g.geometry.representative_point().y*w).sum()/w.sum())
cent={}
for nm,g,w in [('Ciudad, toda la población',ed,ed.pob),('Ciudad, 65 años o más',ed,ed.pob65),('Oeste (Triana y Los Remedios)',ed[ed.oeste==1],ed[ed.oeste==1].pob)]:
    x,y=mc(g,w); dist_eu={n:float(np.hypot(p.x-x,p.y-y)) for p,n in zip(pq.geometry,names)}; dist_eu[GORD]=float(np.hypot(233437.0-x,4140369.8-y))
    near=min(dist_eu,key=lambda k:dist_eu[k] if k!=GORD else 1e18)
    cent[nm]=dict(x=round(x,1),y=round(y,1),parque_mas_cercano_hoy=near,dist_m=round(dist_eu[near]),dist_gordales_m=round(dist_eu[GORD]))
res['centros']=cent
json.dump(res,open(OUT+'/areas_resumen.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(res,ensure_ascii=False,indent=1))
red[['p_base','p_gordales','geometry']].to_file(OUT+'/areas_influencia.gpkg',layer='red_por_parque',driver='GPKG')
gpd.GeoDataFrame([dict(nombre=k,**{kk:vv for kk,vv in v.items() if kk not in('x','y')}) for k,v in cent.items()],geometry=gpd.points_from_xy([v['x'] for v in cent.values()],[v['y'] for v in cent.values()]),crs=red.crs).to_file(OUT+'/areas_influencia.gpkg',layer='centros_medios',driver='GPKG')
