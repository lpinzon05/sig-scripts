# Exporta todas las capas de resultados del trabajo de drones a un GeoPackage para QGIS
import pyogrio, geopandas as gpd, numpy as np, json
from shapely.geometry import Point, Polygon, LineString
from pyproj import Transformer
import os; U=os.environ.get("SIG_RAIZ", "C:/SIGs")  # carpeta raíz de los datos; G='resultados/resultados_drones.gpkg'
import os; os.makedirs('resultados',exist_ok=True)
if os.path.exists(G): os.remove(G)
ed=pyogrio.read_dataframe(U+"/BOMBEROS_GRL9992/OUTPUT/resultados/edificios_escenarios.gpkg",columns=['pob','pob65'])
z=np.load('t1.npz'); bx=z['bx']; assert len(ed)==len(bx)
pts=json.load(open('pts.json')); B=np.array([b[1:] for b in pts['bases']]); O=np.array(json.load(open('optimas.json'))[:4])
def td(bb): d=np.sqrt(((bx[:,None]-bb[None])**2).sum(-1)); return d.argmin(1),np.round(1.5+d.min(1)/1000,2)
_,t4=td(B[:4]); _,t5=td(B); ko,to=td(O)
nom=['B1 Nervión','B2 Sevilla Este','B3 Distrito Sur','B4 Distrito Norte']
r=lambda a:np.round(a,2)
out=gpd.GeoDataFrame({'pob':ed.pob.round(1),'pob65':ed.pob65.round(1),'oeste':z['oeste'].astype(int),
  'tA_normal':r(np.load('tA_normal.npy')),'tA_madruga':r(np.load('tA_madruga.npy')),'tA_puentes':r(np.load('tA_sin_puentes.npy')),'tA_favorable':r(np.load('tA_favorable.npy')),
  'tD_4parques':t4,'tD_5bases':t5,'tD_optimas':to,'ganancia':r(np.load('tA_normal.npy')-t5),'base_optima':[nom[i] for i in ko]},geometry=ed.geometry,crs=25830)
out.to_file(G,layer='edificios_tiempos',driver='GPKG')
tipos=['existente']*4+['propuesta']
gpd.GeoDataFrame({'nombre':[b[0].replace('Parque Oeste (Los Gordales)','Parque Oeste propuesto (Los Gordales)') for b in pts['bases']],'tipo':tipos},geometry=[Point(*b) for b in B],crs=25830).to_file(G,layer='bases_drones',driver='GPKG')
A=json.load(open('areas_bases.json'))
gpd.GeoDataFrame({'nombre':nom,'poblacion':[a[1] for a in A],'pob65':[a[2] for a in A],'paradas_ano':[a[3] for a in A],'pct_4min':[a[4] for a in A],'alcance_km':[a[5] for a in A]},geometry=[Point(*o) for o in O],crs=25830).to_file(G,layer='bases_optimas',driver='GPKG')
gpd.GeoDataFrame({'nombre':list(pts['hosp'])},geometry=[Point(*v) for v in pts['hosp'].values()],crs=25830).to_file(G,layer='hospitales',driver='GPKG')
F=json.load(open('favorable.json'))['cs']
gpd.GeoDataFrame({'nombre':list(F)},geometry=[Point(*v) for v in F.values()],crs=25830).to_file(G,layer='centros_salud_favorable',driver='GPKG')
Z=json.load(open('zonas_enaire.json'))
cat={'Aeropuerto (anillo exterior, 45 m)':'Coordinación por encima de 45 m'}
gpd.GeoDataFrame({'zona':list(Z),'condicion':[cat.get(k,'No permitido salvo coordinación') for k in Z]},geometry=[Polygon(c) for c in Z.values()],crs=25830).to_file(G,layer='zonas_enaire_uas',driver='GPKG')
# círculos de alcance a 4 min (2,5 km) de las bases
gpd.GeoDataFrame({'nombre':[b[0] for b in pts['bases']],'radio_m':2500},geometry=[Point(*b).buffer(2500) for b in B],crs=25830).to_file(G,layer='alcance_4min_bases',driver='GPKG')
# rutas de la carrera de Triana (visor)
tw=Transformer.from_crs(4326,25830,always_xy=True); K=json.load(open('visor/escenas.json'))
rows=[]
for key,v in K['amb'].items():
    if v: rows.append(('ambulancia',key.split('|')[0],key.split('|')[1],v['hosp'],round(v['t'][-1]/60,2),LineString([tw.transform(*p) for p in v['path']])))
for key,v in K['dron'].items():
    rows.append(('dron',key.split('|')[0],key.split('|')[1],v['base'],round(v['t'][-1]/60,2),LineString([tw.transform(p[0],p[1]) for p in v['path']])))
gpd.GeoDataFrame(rows,columns=['vehiculo','destino','escenario_o_red','origen','minutos','geometry'],crs=25830).to_file(G,layer='rutas_visor',driver='GPKG')
gpd.GeoDataFrame({'destino':[d['nom'] for d in K['dest']]},geometry=[Point(tw.transform(*d['p'])) for d in K['dest']],crs=25830).to_file(G,layer='paradas_visor',driver='GPKG')
print(pyogrio.list_layers(G)); print(os.path.getsize(G)/1e6,'MB')
