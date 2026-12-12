# Datos del visor con opciones: varios destinos, tres redes de drones y tres escenarios de ambulancia
import pyogrio, numpy as np, json, heapq, math
from collections import defaultdict
from pyproj import Transformer
from scipy.spatial import cKDTree
from shapely import contains_xy
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos; OUT='visor/'
t=Transformer.from_crs(25830,4326,always_xy=True); tw=Transformer.from_crs(4326,25830,always_xy=True)
LON0,LAT0=-5.975,37.385; KX=math.cos(math.radians(LAT0))*111320; KY=110574
def ll(c):
    x,y=t.transform(*zip(*c)); return [[round(a,6),round(b,6)] for a,b in zip(x,y)]
def enc(c):  # lon/lat -> metros enteros con deltas
    x,y=t.transform(*zip(*c)); q=[(round((a-LON0)*KX),round((b-LAT0)*KY)) for a,b in zip(x,y)]
    out=[q[0][0],q[0][1]]
    for i in range(1,len(q)): out+= [q[i][0]-q[i-1][0],q[i][1]-q[i-1][1]]
    return out
# ---- red
red=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/red_termica.gpkg",columns=['id_tramo'])
dis=pyogrio.read_dataframe(U+"/INPUT/REFUGIOS/distritos.gpkg").to_crs(25830)
casco=dis[dis.name.str.contains('Casco')].geometry.union_all()
oeste=dis[dis.name.isin(['Triana','Los Remedios'])].geometry.union_all()
nid={};XY=[];E=[]
def node(p):
    k=(round(p[0],1),round(p[1],1))
    if k not in nid: nid[k]=len(XY); XY.append(k)
    return nid[k]
for g in red.geometry:
    if g.geom_type=='MultiLineString': g=list(g.geoms)[0]
    c=list(g.coords); m=g.interpolate(0.5,normalized=True)
    E.append((node(c[0]),node(c[-1]),g.length,casco.contains(m),c))
XYa=np.array(XY); T=cKDTree(XYa); OE=contains_xy(oeste,XYa[:,0],XYa[:,1])
V=27.1/3.6; VC=6/3.6
def build(sc):
    adj=defaultdict(list)
    for ei,(a,b,L,c,_) in enumerate(E):
        if sc=='puentes' and OE[a]!=OE[b]: continue
        tt=L/(VC if (sc=='madruga' and c) else V); adj[a].append((b,tt,ei,False)); adj[b].append((a,tt,ei,True))
    return adj
pts=json.load(open('pts.json'))
H={k:T.query(v)[1] for k,v in pts['hosp'].items()}; HN={v:k for k,v in H.items()}
def dij(adj):
    d={};prev={};hq=[(0.0,s,None) for s in H.values()]; heapq.heapify(hq)
    while hq:
        tt,u,pr=heapq.heappop(hq)
        if u in d: continue
        d[u]=tt; prev[u]=pr
        for v,l,ei,rev in adj[u]:
            if v not in d: heapq.heappush(hq,(tt+l,v,(u,ei,rev,l)))
    return d,prev
# ---- destinos: se ajustan al edificio residencial más cercano
z=np.load('t1.npz'); bx=z['bx']; pob=z['pob']; res_i=np.where(pob>0)[0]; TB=cKDTree(bx[res_i])
DEST=[('triana','Triana · calle Pagés del Corro',-6.0050,37.3832),
      ('remedios','Los Remedios · calle Asunción',-5.9985,37.3770),
      ('casco','Casco Antiguo · Plaza del Salvador',-5.9925,37.3900),
      ('este','Sevilla Este',-5.9280,37.3970),
      ('torreblanca','Torreblanca',-5.9140,37.3870),
      ('pino','Pino Montano',-5.9690,37.4230),
      ('heliopolis','Heliópolis · junto al Virgen del Rocío',-5.9820,37.3550)]
dests=[]
for k,nm,lo,la in DEST:
    x,y=tw.transform(lo,la); j=res_i[TB.query((x,y))[1]]; dests.append((k,nm,bx[j]))
# ---- ambulancia por escenario
amb={}
for sc in ['normal','madruga','puentes']:
    d,prev=dij(build(sc))
    for k,nm,p in dests:
        dn=T.query(p)[1]
        if dn not in d: amb[k+'|'+sc]=None; continue
        segs=[];u=dn
        while prev[u] is not None:
            pu,ei,rev,l=prev[u]; c=E[ei][4]; c=c[::-1] if rev else c; segs.append((c,l)); u=pu
        hosp=HN[u]; segs=segs[::-1]; path=[];ts=[];tt=60.0
        for c,l in segs:
            seg=np.array(c); Ls=np.r_[0,np.cumsum(np.hypot(*np.diff(seg,axis=0).T))]; tot=Ls[-1] or 1
            for i,q in enumerate(c):
                if path and i==0: continue
                path.append(q); ts.append(tt+l*Ls[i]/tot)
            tt+=l
        if not path: path=[tuple(XYa[dn])]; ts=[60.0]
        path=[tuple(XYa[H[hosp]])]+path; ts=[0.0]+ts
        amb[k+'|'+sc]={'hosp':hosp,'path':ll(path),'t':[round(x,1) for x in ts]}
        print(sc,k,hosp,round(ts[-1]/60,2))
# ---- redes de drones
B=pts['bases']; opt=json.load(open('optimas.json'))[:4]
NETS={'parques':[(b[0],b[1],b[2],'existente') for b in B[:4]],
      'gordales':[(b[0],b[1],b[2],'existente') for b in B[:4]]+[('Parque Oeste propuesto · Los Gordales',B[4][1],B[4][2],'propuesta')],
      'optimas':[(n,o[0],o[1],'propuesta') for n,o in zip(['B1 Nervión','B2 Sevilla Este','B3 Distrito Sur','B4 Distrito Norte'],opt)]}
VD=60/3.6; HV=60; dron={}; stats={}
oe=z['oeste'].astype(bool); P=pob.sum()
for net,bs in NETS.items():
    bb=np.array([[b[1],b[2]] for b in bs])
    dd=np.min(np.hypot(bx[:,0,None]-bb[:,0],bx[:,1,None]-bb[:,1]),axis=1); td=1.5+dd/1000
    stats[net]={'c4':round(float(pob[td<=4].sum()/P*100),1),'media':round(float((td*pob).sum()/P),1),'oeste4':round(float(pob[oe&(td<=4)].sum()/pob[oe].sum()*100),1)}
    for k,nm,p in dests:
        j=int(np.argmin(np.hypot(bb[:,0]-p[0],bb[:,1]-p[1]))); o=bb[j]; D=float(np.hypot(*(p-o))); tc=D/VD
        pp=[[o[0],o[1],0,0],[o[0],o[1],HV,45]]+[[o[0]+(p[0]-o[0])*f,o[1]+(p[1]-o[1])*f,HV,45+tc*f] for f in np.linspace(0.05,1,20)]+[[p[0],p[1],0,90+tc]]
        L=ll([(q[0],q[1]) for q in pp])
        dron[k+'|'+net]={'base':bs[j][0],'path':[[a,b,q[2]] for (a,b),q in zip(L,pp)],'t':[round(q[3],1) for q in pp]}
print(stats)
esc={'dest':[{'id':k,'nom':nm,'p':ll([tuple(p)])[0]} for k,nm,p in dests],
     'hosp':[{'nom':k,'p':ll([tuple(v)])[0]} for k,v in pts['hosp'].items()],
     'nets':{n:[{'nom':b[0],'p':ll([(b[1],b[2])])[0],'tipo':b[3]} for b in bs] for n,bs in NETS.items()},
     'stats':stats,'amb':amb,'dron':dron,'origen':[LON0,LAT0,KX,KY]}
json.dump(esc,open(OUT+'escenas.json','w'),separators=(',',':'),ensure_ascii=False)
# ---- edificios de toda la ciudad (enteros en metros, deltas)
e=pyogrio.read_dataframe(U+"/BOMBEROS_GRL9992/OUTPUT/resultados/edificios_alturas.gpkg",columns=['altura','numberOfFloorsAboveGround'])
out=[]
for h,f,g in zip(e.altura,e.numberOfFloorsAboveGround,e.geometry):
    if g is None: continue
    h=h if h and h==h and h>0 else (f or 1)*3.2
    for pg in getattr(g,'geoms',[g]):
        if pg.area<15: continue
        pg=pg.simplify(1.0)
        c=enc(list(pg.exterior.coords)[:-1])
        if len(c)>=6: out.append([round(float(h))]+c)
json.dump(out,open(OUT+'edificios.json','w'),separators=(',',':'))
print('edif',len(out))
cl=[enc(E[i][4]) for i in range(len(E))]
json.dump(cl,open(OUT+'calles.json','w'),separators=(',',':'))
a=pyogrio.read_dataframe(U+"/INPUT/BOMBEROS/agua.gpkg").to_crs(25830).geometry.union_all()
rio=[enc(list(p.simplify(3).exterior.coords)) for p in getattr(a,'geoms',[a]) if p.area>2000]
json.dump(rio,open(OUT+'rio.json','w'),separators=(',',':'))
print('rio',len(rio))
