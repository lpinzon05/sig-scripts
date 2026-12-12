import pyogrio, numpy as np, heapq, math, json
from collections import defaultdict
from pyproj import Transformer
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos
red=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/red_termica.gpkg",columns=['id_tramo'])
ed=pyogrio.read_dataframe(U+"/BOMBEROS_GRL9992/OUTPUT/resultados/edificios_escenarios.gpkg",columns=['pob','pob65','oeste'])
pq=pyogrio.read_dataframe(U+"/INPUT/BOMBEROS/parques_bomberos.gpkg")
cand=pyogrio.read_dataframe(U+"/BOMBEROS_GRL9992/OUTPUT/resultados/parcelas_candidatas_parque_oeste.gpkg")
tr=Transformer.from_crs(4326,25830,always_xy=True)
H={'Virgen del Rocío':(37.36295,-5.97893),'Virgen Macarena':(37.40676,-5.98685),'Virgen de Valme':(37.31967,-5.97123)}
hosp={k:tr.transform(lo,la) for k,(la,lo) in H.items()}
nid={};XY=[];adj=defaultdict(list)
def node(p):
    k=(round(p[0],1),round(p[1],1))
    if k not in nid: nid[k]=len(XY); XY.append(k)
    return nid[k]
for g in red.geometry:
    if g.geom_type=='MultiLineString': g=list(g.geoms)[0]
    c=list(g.coords); a,b=node(c[0]),node(c[-1]); L=g.length
    adj[a].append((b,L)); adj[b].append((a,L))
XYa=np.array(XY)
from scipy.spatial import cKDTree
T=cKDTree(XYa)
def dij(src):
    d={}; hq=[(0.0,s) for s in src]; heapq.heapify(hq)
    while hq:
        t,u=heapq.heappop(hq)
        if u in d: continue
        d[u]=t
        for v,l in adj[u]:
            if v not in d: heapq.heappush(hq,(t+l,v))
    return d
c=ed.geometry.representative_point(); bx=np.c_[c.x,c.y]
dd,nn=T.query(bx)
pob=ed.pob.fillna(0).values; p65=ed.pob65.fillna(0).values
src=[T.query(p)[1] for p in hosp.values()]
D=dij(src); dist=np.array([D.get(n,1e9) for n in nn])+dd
V=27.1/3.6; SAL=60
tA=(dist/V+SAL)/60
gord=cand[cand.etiqueta.str.contains('Gordales',case=False)].geometry.iloc[0].representative_point()
bases=[(r.nombre,r.geometry.x,r.geometry.y) for r in pq.itertuples()]+[('Parque Oeste (Los Gordales)',gord.x,gord.y)]
B=np.array([[b[1],b[2]] for b in bases])
dl=np.sqrt(((bx[:,None,:]-B[None])**2).sum(-1)).min(1)
VD=60/3.6; tD=(dl/VD+60+30)/60
P=pob.sum()
def s(t): return {k:round(float(pob[t<=k].sum()/P*100),1) for k in (4,6,8,10)}|{'media':round(float((t*pob).sum()/P),2)}
print('pob',round(P),'hosp',hosp)
print('ambulancia',s(tA)); print('dron',s(tD))
print('gana dron %',round(float(pob[tD<tA].sum()/P*100),1),'mediana ventaja',round(float(np.median(tA-tD)),2))
json.dump({'bases':bases,'hosp':hosp},open('pts.json','w'),ensure_ascii=False)
np.savez('t1.npz',bx=bx,pob=pob,p65=p65,tA=tA,tD=tD,oeste=ed.oeste.values)
