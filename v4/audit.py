exec(open('read.py').read())
import json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
out={}
assert len(obs)==16
out['weight_error']=max(abs(sum(g.weight for g in v.groups)-1) for o in obs.values() for v in o.data.vertices)
def geometry(names):
 D={};T={};F={}
 for n in names:
  o=obs[n];m=o.evaluated_get(b.context.evaluated_depsgraph_get()).data
  V=D[n]=[o.matrix_world@v.co for v in m.vertices];faces=F[n]=[tuple(p.vertices) for p in m.polygons]
  T[n]=BVHTree.FromPolygons(V,faces,all_triangles=True)
 return D,T,F
for f in [30,37]:
 play('Expressions',f);s=obs['Cheeks'].data.shape_keys.key_blocks['Smile'].value
 assert all(o.data.shape_keys.key_blocks['Smile'].value==s for o in obs.values() if o.data.shape_keys)
 D,T,F=geometry(['Cheeks','Tooth'])
 from math import sin,cos,radians
 cheek=D['Cheeks'];tooth=D['Tooth']
 edges=[tuple(e.vertices) for e in obs['Cheeks'].evaluated_get(b.context.evaluated_depsgraph_get()).data.edges]
 def section(V,edges,z):
  return [V[i].lerp(V[j],(z-V[i].z)/(V[j].z-V[i].z)) for i,j in edges if min(V[i].z,V[j].z)<=z<max(V[i].z,V[j].z)]
 from numpy import array,interp
 zmin=min(v.z for v in tooth);zmax=max(v.z for v in tooth)
 edges=[(i,j) for i,j in edges if min(cheek[i].z,cheek[j].z)<=zmax and max(cheek[i].z,cheek[j].z)>=zmin]
 levels=[zmin+(zmax-zmin)*k/160 for k in range(161)]
 sections=[section(cheek,edges,z) for z in levels]
 margins={}
 for angle in [60,75,90,105]:
  right=Vector((cos(radians(angle)),sin(radians(angle)),0))
  front=[min(v.dot(right) for v in row) for row in sections]
  margins[angle]=float(min(array([v.dot(right) for v in tooth])-interp([v.z for v in tooth],levels,front)))
 out['tooth_clearance_'+str(s)]=margins
for clip,frames in dict(Wave=range(49),Walk=range(25),Grip=range(41),Nod=[9],Idle=[32]).items():
 rows=out[clip]={}
 for f in frames:
  play(clip,f);B='Body_Shorts';names=[B,'Arm1','Arm-1']
  D,T,F=geometry(names)
  def selfhits(n):
   return sum(i<j and not set(F[n][i]).intersection(F[n][j]) for i,j in T[n].overlap(T[n]))
  def contact(n):
   return round(min((D[n][k].z for i,j in T[n].overlap(T[B]) for k in F[n][i]),default=1),4)
  row=rows[f]=[selfhits(n) for n in names]+[contact(n) for n in names[1:]]
  print(clip,f,row,flush=True)
Path('audit.json').write_text(json.dumps(out,indent=2))
