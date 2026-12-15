exec(open('read.py').read())
from mathutils import Vector
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys
exec('def point'+Path('rig.py').read_text().split('def point')[1].split('\nstage(sc)')[0])
stage(sc)
for o in sc.objects:
 if o.type=='MESH' and not o.modifiers:o.hide_render=True
cam=sc.camera;sc.cycles.max_bounces=2
def render(c,f,n=320,close=False):
 play(c,f)
 if close==2:
  from mathutils import Matrix
  M=r.matrix_world@r.pose.bones['HandL'].matrix@r.data.bones['HandL'].matrix_local.inverted()
  if not O.get('Rod'):
   b.ops.mesh.primitive_cylinder_add(vertices=64,radius=.037,depth=.26)
   obj=b.context.object;obj.name='Rod';mat=b.data.materials.new('Teal')
   mat.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.035,.35,.38,1);obj.data.materials.append(mat)
  O['Rod'].matrix_world=M@Matrix.Translation((.24,-.10,.26))@Matrix.Rotation(1.57079633,4,'X')
  v=M@Vector((.287,-.10,.26));cam.location=M@Vector((-.26,-.56,-.9));point(cam,v);cam.data.ortho_scale=.32
 elif close:
  v=r.matrix_world@r.pose.bones['HandL'].tail
  cam.location=v+Vector((-1.4,-2,-.6));point(cam,v);cam.data.ortho_scale=.246
 sc.render.resolution_x=sc.render.resolution_y=n;sc.cycles.samples=4 if n>256 else 2
 sc.render.filepath=str(Path('temp.png').resolve());b.ops.render.render(write_still=True)
 im=Image.open('temp.png').convert('RGB');ImageDraw.Draw(im).text((8,7),f'{c}   {f/20:.2f}s',font=ImageFont.load_default(size=n//21))
 return im
if len(sys.argv)>1:
 Path('frames').mkdir(exist_ok=True);i=0
 for c,N in dict(Idle=64,Walk=24,Wave=48,Nod=36,Expressions=60,Grip=40).items():
  for f in range(0,N,2):
   render(c,f,256).save('frames/%03d.png'%i);i+=1
else:
 board=Image.new('RGB',(1280,1600))
 for i,(c,f) in enumerate([('Expressions',18),('Walk',6),('Nod',9),('Expressions',38),('Wave',15),('Wave',21),('Wave',27),('Wave',33)]+[('Grip',f) for f in [8,12,16,20]]*3):
  board.paste(render(c,f,close=int(i>=12)+int(i>=16)),(320*(i%4),320*(i//4)))
 board.save('poses.jpg',quality=94)
