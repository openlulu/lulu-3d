exec(open('audit.py').read().split('for f in [30')[0])
import numpy as np
for f in [8,12,16,20]:
 play('Grip',f)
 M=(r.matrix_world@r.pose.bones['HandL'].matrix@r.data.bones['HandL'].matrix_local.inverted()).inverted()
 D,T,F=geometry(['Arm1'])
 P=np.array([M@v for v in D['Arm1']])
 for z in [.25,.26,.27]:
  print(f,z,[round(float(np.hypot(Q[:,0]-.24,Q[:,2]-z).min()),5) for a,c in [(-.2,-.144),(-.144,-.096),(-.096,-.045),(-.045,.01)] if len(Q:=P[(P[:,1]>a)&(P[:,1]<c)])])
play('Expressions',18)
D,T,F=geometry(['Lid1','Gleam1'])
for n in D:print(n,sum(i<j and not set(F[n][i]).intersection(F[n][j]) for i,j in T[n].overlap(T[n])))
