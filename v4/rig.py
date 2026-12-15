import bpy as b,math,numpy as np
from math import *
from mathutils import Vector,Euler
from pathlib import Path
b.ops.wm.open_mainfile(filepath=str(Path('source/Lulu43.blend').resolve()))
O=b.data.objects
b.data.objects.remove(O['Reference_B'],do_unlink=True)
sc=b.context.scene;sc.render.fps=20;sc.frame_start=0;sc.frame_end=272
obs=list(sc.objects)
for o in obs:
 o.select_set(True)
b.ops.object.transform_apply(location=True,rotation=True,scale=True)
for m in b.data.materials:
 if m.name in ('Twill','Binding','Sun','Clementine','Gradient'):
  p=m.node_tree.nodes['Principled BSDF'];p.inputs['Roughness'].default_value={'Clementine':.4,'Twill':.85,'Binding':.76}.get(m.name,.63)
  if m.name=='Clementine':p.inputs['Coat Weight'].default_value=.16
for o in obs:
 if o.name.startswith(('Lid','Gleam')):
  k=o.shape_key_add(name='Squint',from_mix=False)
  for v,w in zip(k.data,o.data.shape_keys.key_blocks['Smile'].data):v.co=v.co.lerp(w.co,1.38)
b.ops.object.select_all(action='DESELECT')
A=b.data.armatures.new('Skeleton');r=O.new('Lulu',A);sc.collection.objects.link(r);b.context.view_layer.objects.active=r;r.select_set(True)
A.display_type='STICK';r.show_in_front=True
b.ops.object.mode_set(mode='EDIT')
def bone(n,parent,h,t):
 e=A.edit_bones.new(n);e.head=h;e.tail=t
 if parent:e.parent=A.edit_bones[parent]
def chain(ns,p,pts):
 for n,h,t in zip(ns,pts,pts[1:]):bone(n,p,h,t);p=n
chain('Root Hips Spine Chest Neck Head Crown'.split(),None,[(0,0,z) for z in [0,.12,.245,.36,.50,.56,.995,1.12]])
sides=[(1,'L'),(-1,'R')]
fingers=['Pinky','Middle','Index','Thumb']
for s,l in sides:
 bone('Ear'+l,'Head',(.226*s,0,.888),(.287*s,0,.95))
 chain([n+l for n in ['Thigh','Shin','Foot']],'Hips',[(s*.154,y,z) for y,z in [(0,.192),(-.009,.13),(0,.064),(-.1,.026)]])
 chain([n+l for n in ['UpperArm','Forearm','Hand']],'Chest',[(s*x,y,z) for x,y,z in [(.218,-.012,.47),(.312,-.04,.38),(.341,-.063,.315),(.332,-.07,.264)]])
 arm=O['Arm'+str(s)]
 for j,n in enumerate(fingers):
  def ring(k):
   a=129+64*j+8*k
   return sum((v.co for v in arm.data.vertices[a:a+8]),Vector())/8
  chain([n+l,n+'Tip'+l],'Hand'+l,[ring(i) for i in (0,4,7)])
b.ops.object.mode_set(mode='OBJECT')
def ramp(x,a,c):
 t=min(1,max(0,(x-a)/(c-a)));return t*t*(3-2*t)
def weights(name,v):
 x,y,z=v.co;l='L' if x>0 else 'R'
 if name=='Body_Shorts':
  if z>.245:
   u=ramp(z,.245,.37);w=ramp(z,.345,.49)
   return {'Hips':1-u,'Spine':u*(1-w),'Chest':u*w}
  a=ramp(z,.211,.106)*ramp(abs(x),.003,.065);k=ramp(z,.15,.085)
  return {'Hips':1-a,'Thigh'+l:a*(1-k),'Shin'+l:a*k}
 if name.startswith('Arm'):
  i=v.index
  if 129<=i<385:
   j,h=divmod(i-129,64);n=fingers[j];u=ramp(h//8,-2,5);w=ramp(h//8,1,8)
   return {'Hand'+l:1-u,n+l:u*(1-w),n+'Tip'+l:u*w}
  a=ramp(abs(x)*.84-z*.54,-.15,.032);u=ramp(.52*(abs(x)-.312)-.85*(z-.38),-.076,.078);w=ramp(z,.37,.272)
  return {'Chest':1-a,'UpperArm'+l:a*(1-u),'Forearm'+l:a*u*(1-w),'Hand'+l:a*u*w}
 if name.startswith('Foot'):return {'Foot'+l:1}
 if name.startswith('Ear'):return {'Ear'+l:1}
 return {'Crown' if name in ['Stem','Clementine'] else 'Head':1}
for o in obs:
 for v in o.data.vertices:
  for n,w in weights(o.name,v).items():
   if w>0:(o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([v.index],w,'REPLACE')
 o.parent=r;o.modifiers.new('Skin','ARMATURE').object=r
def point(o,target):
 o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
def stage(sc):
 sc.world=b.data.worlds.new('Studio');sc.world.color=(.29,.33,.42)
 for loc,power,size,color in [((-1.4,-1.8,2.5),100,1.7,(1,.88,.74)),((1.8,-1,1.4),62,1.6,(.78,.88,1)),((.5,1.4,2.1),123,1.1,(1,.83,.55))]:
  d=b.data.lights.new('Softbox','AREA');d.energy=power;d.size=size;d.color=color
  a=O.new('Softbox',d);sc.collection.objects.link(a);a.location=loc;point(a,(0,0,.55))
 cam=O.new('Portrait',b.data.cameras.new('Portrait'));sc.collection.objects.link(cam);cam.location=(0,-3,.59);point(cam,(0,0,.56));cam.data.type='ORTHO';cam.data.ortho_scale=1.33;sc.camera=cam
 sc.render.engine='CYCLES';sc.cycles.samples=16;sc.cycles.use_denoising=True;sc.render.resolution_x=sc.render.resolution_y=768
stage(sc)
def rotate(n,x=0,y=0,z=0,move=(0,0,0)):
 p=r.pose.bones[n];q=p.bone.matrix_local.to_quaternion()
 p.rotation_quaternion=q.inverted()@Euler(tuple(map(radians,(x,y,z)))).to_quaternion()@q
 p.keyframe_insert('rotation_quaternion',frame=f)
 if (clip=="Wave" and n=="ForearmL") or (clip=="Grip" and n[:-1] in fingers) or n.startswith(('Thigh','Chest')):
  p.location=q.inverted()@Vector(move);p.keyframe_insert('location',frame=f)
def strip(obj,name,start):
 ad=obj.animation_data;act=ad.action;act.name=name if obj==r else name+'_'+obj.name
 ad.action=None;tr=ad.nla_tracks.new();tr.name=name
 st=tr.strips.new(name,start,act);st.extrapolation='NOTHING'
offset=0
clips=dict(Idle=64,Walk=24,Wave=48,Nod=36,Expressions=60,Grip=40)
for clip,N in clips.items():
 sc.timeline_markers.new(clip,frame=offset)
 for f in range(N+1):
  t=tau*f/N;a=sin(t);c=cos(t);u=(1-c)/2
  if clip=='Expressions':
   for o in obs:
    if (keys:=o.data.shape_keys):
     for k in keys.key_blocks[1:]:
      k.value=float(np.interp(f,[0,5,17,23,37,43,55,60],[0,0,1,1,0,0,0,0] if k.name=='Squint' else [0,0,0,0,1,1,0,0]))
      k.keyframe_insert('value',frame=f)
  elif clip=='Idle':
   rotate('Chest',move=(0,-.004*u,.009*u));rotate('Head',1.6*a,0,3*a)
   for s,l in sides:rotate('Ear'+l,y=s*6*u**12)
  elif clip=='Walk':
   rotate('Chest',z=5*a);rotate('Head',2*a*a,3*c,-4*a)
   for s,l in sides:
    h=17*s*a;k=22*max(0,s*c)**2;d=h-k/2
    rotate('Thigh'+l,d,move=(0,0,.026*k/22-.064*(2-cos(radians(d))-cos(radians(h+k/2)))))
    rotate('Shin'+l,k);rotate('Foot'+l,-h-k/2)
    rotate('UpperArm'+l,-21*s*a,-6*s);rotate('Forearm'+l,-6-6*s*a)
  elif clip=='Nod':
   rotate('Neck',4*a*a);rotate('Head',9*a*a);rotate('Crown',-5*sin(2*t))
  elif clip=='Wave':
   m=min(1,2.6*u)
   rotate('UpperArmL',-23*m,-57*m);rotate('ForearmL',-8*m,(-49-12*sin(4*t))*m,36*m,move=(.015*m,0,-.018*m))
   rotate('HandL',0,-11*sin(4*t-.4)*m,36*m);rotate('Spine',y=-2*m);rotate('Head',0,-3*m,6*m)
   for j,n in enumerate(fingers):rotate(n+'L',[9,0,-8,-12][j]*m,-9*m)
  else:
   m=min(1,3*u);g=ramp(u,.36,.92)
   for s,l in sides:
    rotate('UpperArm'+l,-44*m,-6*s*m);rotate('Forearm'+l,-35*m,0,12*s*m);rotate('Hand'+l,0,4*s*m,18*s*m)
    for j,n in enumerate(fingers):
     rotate(n+l,[7,0,-5,-10][j]*(m-g)+[0,0,1,13][j]*g,s*(-10*m+[39,43,40,29][j]*g),s*(9*g if j==3 else 0),move=(-s*[.017,.025,.013,.013][j]*g,0,0))
     rotate(n+'Tip'+l,0,s*[18,21,19,14][j]*g)
 if clip=='Expressions':
  for o in obs:
   if o.data.shape_keys:strip(o.data.shape_keys,clip,offset)
 else:strip(r,clip,offset)
 offset+=N
sc.frame_set(0);b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(Path('Lulu44.blend').resolve()),compress=True)
# Evaluate cage and individual shape targets before deformation.
for o in obs:
 o.modifiers[-1].show_viewport=False
 old=o.data.shape_keys
 if old:old.animation_data.use_nla=False
 def bake():
  o.data.update();b.context.view_layer.update()
  return b.data.meshes.new_from_object(o.evaluated_get(b.context.evaluated_depsgraph_get()),preserve_all_data_layers=True,depsgraph=b.context.evaluated_depsgraph_get())
 mesh=bake();targets={}
 if old:
  for k in old.key_blocks[1:]:
   k.value=1;targets[k.name]=bake();k.value=0
 mesh.validate();o.data=mesh;o.modifiers.remove(o.modifiers[0]);o.modifiers[-1].show_viewport=True
 if old:
  o.shape_key_add(name='Basis')
  for n,m in targets.items():
   key=o.shape_key_add(name=n,from_mix=False)
   for v,w in zip(key.data,m.vertices):v.co=w.co
  act=old.animation_data.nla_tracks[0].strips[0].action
  ad=o.data.shape_keys.animation_data_create();tr=ad.nla_tracks.new();tr.name='Expressions';tr.strips.new('Expressions',172,act).extrapolation='NOTHING'
 o.select_set(True)
b.ops.export_scene.gltf(filepath=str(Path('Lulu44.glb').resolve()),use_selection=True,export_animation_mode='ACTIONS',export_merge_animation='NLA_TRACK',export_anim_single_armature=False,export_frame_range=False,export_optimize_animation_keep_anim_armature=False)
# identity parent: promote skin nodes to scene roots
import json,struct
path=Path('Lulu44.glb');raw=path.read_bytes();end=20+struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:end])
root=g['nodes'][g['scenes'][0]['nodes'][0]]
assert set(root)=={'name','children'}
for i in root['children'][:]:
 if 'skin' in g['nodes'][i]:
  root['children'].remove(i);g['scenes'][0]['nodes'].append(i)
buf=json.dumps(g,separators=(',',':')).encode();buf+=b' '*(-len(buf)%4)
path.write_bytes(raw[:8]+struct.pack('<II',len(raw)-end+20+len(buf),len(buf))+b'JSON'+buf+raw[end:])
