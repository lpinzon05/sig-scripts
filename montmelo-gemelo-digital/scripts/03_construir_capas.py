import json, numpy as np, pandas as pd, geopandas as gpd, sys
from shapely.geometry import Point, LineString
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from importlib import import_module; _g=import_module('02_georreferenciar'); globals().update({k:getattr(_g,k) for k in dir(_g) if not k.startswith('_')})
# 03_construir_capas.py · une posición + telemetría, georreferencia (ICP) y escribe el GeoPackage.
# Requiere geopandas y pyproj.
# Uso: python 03_construir_capas.py <carpeta datos> <carpeta resultados>
U=sys.argv[1].rstrip('/')+'/' if len(sys.argv)>1 else 'datos/'
O=sys.argv[2].rstrip('/')+'/' if len(sys.argv)>2 else 'resultados/'
from pyproj import Transformer
_osm=json.load(open(U+'osm/raceway_overpass.json')); _tr=Transformer.from_crs(4326,25831,always_xy=True)
eje=np.vstack([densificar(np.array([_tr.transform(q['lon'],q['lat']) for q in w['geometry']]),1.0)
               for w in _osm['elements'] if w['tags'].get('sport') not in ('karting','motocross')
               and w['tags'].get('name') not in ('Junior track','Karting','Flat track','Cross track')])
loc=pd.DataFrame(json.load(open(U+'telemetria/location_81_vuelta61.json')))
car=pd.DataFrame(json.load(open(U+'telemetria/car_data_81_vuelta61.json')))
for d in (loc,car): d['date']=pd.to_datetime(d['date'],format='ISO8601')
loc=loc.sort_values('date'); car=car.sort_values('date')
p=ajustar_icp(loc[['x','y']].values,eje)
df=pd.merge_asof(loc,car[['date','speed','n_gear','throttle','brake','drs','rpm']],on='date',direction='nearest',tolerance=pd.Timedelta('400ms'))
t0=pd.Timestamp('2025-06-01T14:28:36.370Z'); t1=t0+pd.Timedelta(seconds=75.743)
df=df[(df.date>=t0-pd.Timedelta('1s'))&(df.date<=t1+pd.Timedelta('1s'))].copy()
utm=aplicar_helmert(df[['x','y']].values,p)
df['x_25831']=utm[:,0].round(2); df['y_25831']=utm[:,1].round(2)
df['z_rel_m']=((df.z-df.z.min())/10).round(1)
df['t_s']=((df.date-t0).dt.total_seconds()).round(3)
d=np.r_[0,np.hypot(*np.diff(utm,axis=0).T)]; df['dist_m']=d.cumsum().round(1)
df['hora_utc']=df.date.dt.strftime('%Y-%m-%dT%H:%M:%S.%f').str[:-3]
df['piloto']='PIA'; df['vuelta']=61
cols=['piloto','vuelta','hora_utc','t_s','dist_m','speed','n_gear','throttle','brake','drs','rpm','x','y','z','z_rel_m','x_25831','y_25831']
df=df[cols].rename(columns={'speed':'vel_kmh','n_gear':'marcha','throttle':'acelerador','brake':'freno','x':'x_f1','y':'y_f1','z':'z_f1'})
g=gpd.GeoDataFrame(df,geometry=[Point(a,b) for a,b in utm[:len(df)] ] if False else gpd.points_from_xy(df.x_25831,df.y_25831),crs=25831)
g.to_file(O+'montmelo_gemelo.gpkg',layer='telemetria_PIA_v61_puntos',driver='GPKG')
seg=[]
pts=g.geometry.values
for i in range(len(g)-1):
    seg.append(dict(t_s=g.t_s.iloc[i],vel_kmh=(g.vel_kmh.iloc[i]+g.vel_kmh.iloc[i+1])/2,marcha=g.marcha.iloc[i],freno=g.freno.iloc[i],geometry=LineString([pts[i],pts[i+1]])))
gpd.GeoDataFrame(seg,crs=25831).to_file(O+'montmelo_gemelo.gpkg',layer='telemetria_PIA_v61_tramos',driver='GPKG')
df.to_csv(O+'telemetria_PIA_v61_25831.csv',index=False)
# eje OSM
from pyproj import Transformer
osm=json.load(open(U+'osm/raceway_overpass.json')); tr=Transformer.from_crs(4326,25831,always_xy=True)
rows=[]
for w in osm['elements']:
    rows.append(dict(osm_id=w['id'],nombre=w['tags'].get('name',''),deporte=w['tags'].get('sport',''),geometry=LineString([tr.transform(q['lon'],q['lat']) for q in w['geometry']])))
gpd.GeoDataFrame(rows,crs=25831).to_file(O+'montmelo_gemelo.gpkg',layer='osm_raceway',driver='GPKG')
par={k:float(v) for k,v in p.items() if k!='residuos_m'}
par.update(metodo='Helmert 2D por ICP contra highway=raceway de OSM (sin karting/motocross)',origen='OpenF1 location, sesion 9971, piloto 81, vuelta 61',crs_destino='EPSG:25831')
json.dump(par,open(O+'parametros_helmert.json','w'),indent=2,ensure_ascii=False)
print(len(df), df.vel_kmh.describe()[['min','max','mean']].to_dict(), df.dist_m.iloc[-1], par['dist_media_m'], df.z_rel_m.max())
