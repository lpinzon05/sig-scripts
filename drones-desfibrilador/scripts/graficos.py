import numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'Liberation Serif','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
z=np.load('t1.npz'); p=z['pob']; P=p.sum(); tD=z['tD']
T={'Ambulancia (normal)':np.load('tA_normal.npy'),'Ambulancia (Madrugá)':np.load('tA_madruga.npy'),'Ambulancia (puentes cortados)':np.load('tA_sin_puentes.npy'),'Ambulancia (favorable: + 9 centros de salud)':np.load('tA_favorable.npy'),'Dron (5 bases actuales)':tD}
C={'Ambulancia (normal)':'#d62828','Ambulancia (Madrugá)':'#f77f00','Ambulancia (puentes cortados)':'#6a040f','Ambulancia (favorable: + 9 centros de salud)':'#9d4edd','Dron (5 bases actuales)':'#0077b6'}
x=np.linspace(0,20,401)
fig,ax=plt.subplots(figsize=(8,4.6),dpi=150)
for k,t in T.items():
    o=np.argsort(t); cum=np.cumsum(p[o])/P*100; ax.plot(x,np.interp(x,t[o],cum,left=0),lw=2.4 if 'Dron' in k else 1.8,color=C[k],ls='-' if 'normal' in k or 'Dron' in k else (':' if 'favorable' in k else '--'),label=k)
ax.axvline(4,color='#555',lw=1,ls=':'); ax.text(4.15,4,'4 minutos',color='#555')
ax.set_xlabel('Minutos hasta que llega el desfibrilador'); ax.set_ylabel('% de la población acumulada'); ax.set_xlim(0,20); ax.set_ylim(0,101); ax.legend(frameon=False,loc='lower right'); ax.grid(axis='y',alpha=.3)
fig.tight_layout(); fig.savefig('mapas/grafico2_cobertura.png',dpi=300); fig.savefig('mapas/grafico2_cobertura.pdf'); plt.close(fig)
# bases
k=[1,2,3,4,5,6]; c=[46.4,65.5,79.9,91.8,96.8,98.8]
fig,ax=plt.subplots(figsize=(7,4),dpi=150)
ax.bar(k,c,color=['#9ecae1']*3+['#0077b6']+['#9ecae1']*2); [ax.text(a,b+1.5,f'{b:.1f} %'.replace('.',','),ha='center') for a,b in zip(k,c)]
ax.axhline(87.0,color='#555',ls='--',lw=1); ax.text(0.55,88.5,'5 parques actuales: 87,0 %',color='#555',fontsize=10)
ax.axhline(15.7,color='#d62828',ls='--',lw=1); ax.text(0.55,17.2,'Ambulancia desde hospitales: 15,7 %',color='#d62828',fontsize=10); ax.axhline(64.0,color='#9d4edd',ls=':',lw=1.2); ax.text(0.55,58.5,'Ambulancia favorable: 64,0 %',color='#9d4edd',fontsize=10)
ax.set_xlabel('Número de bases de drones (localización óptima)'); ax.set_ylabel('% de población a ≤ 4 min'); ax.set_ylim(0,105)
fig.tight_layout(); fig.savefig('mapas/grafico3_bases.png',dpi=300); fig.savefig('mapas/grafico3_bases.pdf'); plt.close(fig)
# operabilidad
mes=['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']; v=[97.4,98.2,94.0,98.8,99.3,99.5,100,100,99.6,95.7,97.3,98.9]
fig,ax=plt.subplots(figsize=(7.5,3.8),dpi=150)
ax.bar(mes,v,color='#0077b6'); ax.set_ylim(90,100.8); ax.set_ylabel('% de horas en que se puede volar')
for i,a in enumerate(v): ax.text(i,a+0.15,str(a).replace('.',','),ha='center',fontsize=9)
ax.axhline(98.2,color='#555',ls='--',lw=1); ax.text(11.4,98.35,'Media 98,2 %',ha='right',fontsize=9,color='#555')
fig.tight_layout(); fig.savefig('mapas/grafico5_operabilidad.png',dpi=300); fig.savefig('mapas/grafico5_operabilidad.pdf'); plt.close(fig)
# vidas
E=json.load(open('escenarios.json')); F=json.load(open('favorable.json'))['favorable']; E['fav']={'vidas_33':F['vidas_lo'],'vidas_33_hi':F['vidas_hi'],'vidas_100_hi':F['vidas_max']}; n=['fav','normal','madruga','sin_puentes']; lab=['Ambulancia\nfavorable','Día normal','Madrugá','Puentes\ncortados']
lo=[E[s]['vidas_33'] for s in n]; hi=[E[s]['vidas_33_hi'] for s in n]; mx=[E[s]['vidas_100_hi'] for s in n]
fig,ax=plt.subplots(figsize=(7.5,4),dpi=150); xx=np.arange(4)
ax.bar(xx-0.2,[(a+b)/2 for a,b in zip(lo,hi)],0.4,yerr=[[ (b-a)/2 for a,b in zip(lo,hi)]]*2,color='#0077b6',capsize=4,label='Uso real del desfibrilador (1 de cada 3 casos)')
ax.bar(xx+0.2,mx,0.4,color='#9ecae1',label='Máximo teórico (uso en todos los casos)')
ax.set_xticks(xx,lab); ax.set_ylabel('Vidas salvables al año (escenario permanente)'); ax.legend(frameon=False,fontsize=9.5)
fig.tight_layout(); fig.savefig('mapas/grafico6_vidas.png',dpi=300); fig.savefig('mapas/grafico6_vidas.pdf'); plt.close(fig)
print('ok')
