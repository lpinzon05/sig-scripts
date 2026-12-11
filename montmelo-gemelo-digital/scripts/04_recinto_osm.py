# 04_recinto_osm.py · gradas, edificios, aparcamientos y puertas del recinto desde OpenStreetMap (Overpass).
# Uso: python 04_recinto_osm.py <recinto_overpass.json> <salida recinto.gpkg>
import sys, json, geopandas as gpd, pandas as pd
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union, polygonize
d=json.load(open(sys.argv[1], encoding='utf-8'))
G=sys.argv[2]
polys=[];pts=[]
def ring(geom): return [(g['lon'],g['lat']) for g in geom]
for e in d['elements']:
    t=e['tags']
    if e['type']=='node':
        pts.append(dict(osm_id=e['id'],tipo=t.get('barrier') or t.get('entrance') or t.get('amenity'),nombre=t.get('name',''),geometry=Point(e['lon'],e['lat']))); continue
    if e['type']=='way':
        c=ring(e['geometry'])
        if len(c)>=4 and c[0]==c[-1]: g=Polygon(c)
        elif t.get('barrier')=='gate': pts.append(dict(osm_id=e['id'],tipo='gate',nombre=t.get('name',''),geometry=LineString(c).centroid)); continue
        else: continue
    else:
        outers=[LineString(ring(m['geometry'])) for m in e.get('members',[]) if m.get('role')=='outer' and m.get('geometry')]
        ps=list(polygonize(unary_union(outers)));
        if not ps: continue
        g=unary_union(ps)
    if 'building' in t: cl='grada' if (t.get('building')=='grandstand' or t.get('leisure')=='bleachers') else 'edificio'
    elif t.get('amenity')=='parking': cl='aparcamiento'
    else: continue
    polys.append(dict(osm_id=e['id'],clase=cl,nombre=t.get('name',''),osm_building=t.get('building',''),geometry=g))
P=gpd.GeoDataFrame(polys,crs=4326).to_crs(25831); Q=gpd.GeoDataFrame(pts,crs=4326).to_crs(25831)
# recorte: recinto ampliado
from shapely.geometry import box
bb=box(436000,4600000,439000,4604000)
P=P[P.intersects(bb)]; Q=Q[Q.intersects(bb)]
P['area_m2']=P.area.round(0)
for c in ['grada','edificio','aparcamiento']:
    P[P.clase==c].to_file(G,layer={'grada':'gradas','edificio':'edificios','aparcamiento':'aparcamientos'}[c],driver='GPKG')
Q.to_file(G,layer='puertas_osm',driver='GPKG')
print(P.clase.value_counts().to_dict(), len(Q))
print(P[P.clase=='grada'][['nombre','area_m2']].sort_values('nombre').to_string())
print(Q[Q.nombre!=''][['tipo','nombre']].to_string())
print(P[P.clase=='aparcamiento'][['nombre','area_m2']].sort_values('area_m2',ascending=False).head(15).to_string())
