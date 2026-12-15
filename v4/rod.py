exec(open('audit.py').read().split('for f in [30')[0])
from math import sin,cos,tau
from mathutils import Matrix
V=[Vector((.24+.037*cos(i*tau/64),y,.26+.037*sin(i*tau/64))) for y in [-.23,.03] for i in range(64)]
faces=[[i,(i+1)%64,64+(i+1)%64,64+i] for i in range(64)]+[list(range(64)),list(range(64,128))]
for f in range(8,21):
 play('Grip',f)
 M=r.matrix_world@r.pose.bones['HandL'].matrix@r.data.bones['HandL'].matrix_local.inverted()
 D,T,F=geometry(['Arm1','Cheeks','Body_Shorts'])
 rod=BVHTree.FromPolygons([M@p for p in V],faces)
 print(f,[len(rod.overlap(t)) for t in T.values()])
