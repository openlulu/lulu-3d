exec(open('audit.py').read().split('for f in [30')[0])
for clip,N in [('Walk',24),('Wave',48),('Grip',40),('Nod',36)]:
 rows=[]
 for f in range(0,N+1,2):
  play(clip,f)
  D,T,F=geometry(['Arm1','Arm-1','Cheeks','Foot1','Foot-1','Body_Shorts'])
  rows.append([min((obs[n].data.vertices[k].co.z for i,j in T[n].overlap(T['Cheeks']) for k in F[n][i]),default=1) for n in ['Arm1','Arm-1']]+[min(v.z for v in D[n]) for n in ['Foot1','Foot-1']]+[max((D['Body_Shorts'][k].z for i,j in T['Body_Shorts'].overlap(T[n]) for k in F['Body_Shorts'][i]),default=0) for n in ['Foot1','Foot-1']])
 print(clip,[(round(min(x),6),round(max(x),6)) for x in zip(*rows)])
