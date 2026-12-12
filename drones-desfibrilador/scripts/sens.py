import pyogrio, numpy as np, heapq, json
from collections import defaultdict
from scipy.spatial import cKDTree
from pyproj import Transformer
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos
tw=Transformer.from_crs(4326,25830,always_xy=True)
CS={'Los Bermejales':(37.34638,-5.97292),'El Cachorro':(37.3865,-6.0110),'María Fuensanta':(37.40028,-5.92652),'Torreblanca':(37.38714,-5.91423),'Pino Montano B':(37.41948,-5.96904),'Ronda Histórica':(37.39860,-5.97897),'Amate':(37.37667,-5.95276),'Alcosa':(37.41313,-5.92771),'El Greco':(37.39003,-5.96749)}
cs={k:tw.transform(lo,la) for k,(la,lo) in CS.items()}
red=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/red_termica.gpkg",columns=['id_tramo'])
nid={};XY=[];adj=defaultdict(list)
def node(p):
    k=(round(p[0],1),round(p[1],1))
    if k not in nid: nid[k]=len(XY); XY.append(k)
    return nid[k]
for g in red.geometry:
    if g.geom_type=='MultiLineString': g=list(g.geoms)[0]
    c=list(g.coords); a,b=node(c[0]),node(c[-1]); L=g.length; adj[a].append((b,L)); adj[b].append((a,L))
T=cKDTree(np.array(XY))
def dij(src):
    d={}; hq=[(0.0,s) for s in src]; heapq.heapify(hq)
    while hq:
        t,u=heapq.heappop(hq)
        if u in d: continue
        d[u]=t
        for v,l in adj[u]:
            if v not in d: heapq.heappush(hq,(t+l,v))
    return d
z=np.load('t1.npz'); bx=z['bx']; p=z['pob']; p65=z['p65']; P=p.sum(); tD=z['tD']
dd,nn=T.query(bx); pts=json.load(open('pts.json'))
src=[T.query(v)[1] for v in list(pts['hosp'].values())+list(cs.values())]
D=dij(src); tF=np.minimum((np.array([D.get(n,1e9) for n in nn])+dd)/(27.1/3.6)/60+1,30)
np.save('tA_favorable.npy',tF)
w=(p-p65+3*p65); w=w/w.sum(); dt=np.clip(tF-tD,0,10); mdt=(w*dt).sum()
r={'amb4':p[tF<=4].sum()/P*100,'amb6':p[tF<=6].sum()/P*100,'media':(tF*p).sum()/P,'dron_antes':p[tD<tF].sum()/P*100,'mediana_ventaja':float(np.median(tF-tD)),'vidas_lo':98.9*.25*.07*mdt*.982*.33,'vidas_hi':98.9*.25*.10*mdt*.982*.33,'vidas_max':98.9*.25*.10*mdt*.982}
print({k:round(v,2) for k,v in r.items()})
json.dump({'favorable':{k:round(v,2) for k,v in r.items()},'cs':cs},open('favorable.json','w'),ensure_ascii=False)
# sensibilidad dron (5 bases actuales)
B=np.array([[b[1],b[2]] for b in pts['bases']]); dl=np.sqrt(((bx[:,None]-B[None])**2).sum(-1)).min(1)
S={}
for v in (40,50,60,70,80):
    for s in (60,90,120):
        t=(dl/(v/3.6)+s)/60; S[f'{v}_{s}']=[round(float(p[t<=4].sum()/P*100),1),round(float((t*p).sum()/P),2)]
print(S); json.dump(S,open('sens_dron.json','w'))
