exec(open('read.py').read())
import numpy as np
from pathlib import Path
def bounds():
 result=[]
 for n in sorted(obs):
  o=obs[n];m=o.evaluated_get(b.context.evaluated_depsgraph_get()).data
  a=np.array([o.matrix_world@v.co for v in m.vertices])
  result.extend([a.min(0),a.max(0)])
 return np.array(result)
checks=[('Idle',32,32),('Walk',6,70),('Wave',15,103),('Nod',9,145),('Expressions',30,202),('Grip',20,252)]
data={}
for c,f,_ in checks:play(c,f);data[c]=bounds()
b.ops.wm.open_mainfile(filepath=str(Path('Lulu44.blend').resolve()))
sc=b.context.scene;obs={o.name:o for o in sc.objects if o.type=='MESH'}
for c,_,f in checks:
 sc.frame_set(f);error=abs(bounds()-data[c]).max();print(c,error);assert error < 2e-6
