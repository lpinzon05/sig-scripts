import pyogrio, numpy as np, heapq, json
from collections import defaultdict
from scipy.spatial import cKDTree
from shapely.geometry import Point
from shapely import contains_xy
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos
red=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/red_termica.gpkg",columns=['id_tramo'])
dis=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/distritos.gpkg").to_crs(25830)
print(dis.name.tolist())
casco=dis[dis.name.str.contains('Casco')].geometry.union_all()
oeste=dis[dis.name.isin(['Triana','Los Remedios'])].geometry.union_all()
nid={};XY=[];E=[]
def node(p):
    k=(round(p[0],1),round(p[1],1))
    if k not in nid: nid[k]=len(XY); XY.append(k)
    return nid[k]
for g in red.geometry:
    if g.geom_type=='MultiLineString': g=list(g.geoms)[0]
    c=list(g.coords); m=g.interpolate(0.5,normalized=True); E.append((node(c[0]),node(c[-1]),g.length,casco.contains(m)))
XYa=np.array(XY); T=cKDTree(XYa); OE=contains_xy(oeste,XYa[:,0],XYa[:,1])
V=27.1/3.6; VC=6/3.6
def build(madruga=False,sinpuentes=False):
    adj=defaultdict(list)
    for a,b,L,c in E:
        if sinpuentes and OE[a]!=OE[b]: continue
        t=L/(VC if (madruga and c) else V); adj[a].append((b,t)); adj[b].append((a,t))
    return adj
def dij(src,adj):
    d={}; hq=[(0.0,s) for s in src]; heapq.heapify(hq)
    while hq:
        t,u=heapq.heappop(hq)
        if u in d: continue
        d[u]=t
        for v,l in adj[u]:
            if v not in d: heapq.heappush(hq,(t+l,v))
    return d
z=np.load('t1.npz'); bx=z['bx']; p=z['pob']; p65=z['p65']; tD=z['tD']; P=p.sum()
dd,nn=T.query(bx)
pts=json.load(open('pts.json')); src=[T.query(v)[1] for v in pts['hosp'].values()]
inC=contains_xy(casco,bx[:,0],bx[:,1]); inO=z['oeste'].astype(bool)
res={}
w=(p-p65+3*p65); w=w/w.sum()
for nm,kw in [('normal',{}),('madruga',{'madruga':True}),('sin_puentes',{'sinpuentes':True})]:
    D=dij(src,build(**kw))
    walk=dd/(VC if kw.get('madruga') else V)
    tA=np.array([D.get(n,1e9) for n in nn])+walk; tA=(tA+60)/60; tA=np.minimum(tA,30)
    dt=np.clip(tA-tD,0,10); mdt=(w*dt).sum()
    r={'amb_4':p[tA<=4].sum()/P*100,'dron_4':p[tD<=4].sum()/P*100,'amb_media':(tA*p).sum()/P,'dron_media':(tD*p).sum()/P,
       'casco_amb_media':(tA*p)[inC].sum()/p[inC].sum(),'oeste_amb_media':(tA*p)[inO].sum()/p[inO].sum(),'oeste_sin_acceso':p[inO&(tA>=30)].sum(),
       'vidas_33':98.9*0.25*0.07*mdt*0.982*0.33,'vidas_33_hi':98.9*0.25*0.10*mdt*0.982*0.33,'vidas_100_hi':98.9*0.25*0.10*mdt*0.982}
    res[nm]={k:round(float(v),2) for k,v in r.items()}; print(nm,res[nm])
    np.save(f'tA_{nm}.npy',tA)
json.dump(res,open('escenarios.json','w'),indent=1)
print('pob casco',p[inC].sum(),'oeste',p[inO].sum())
