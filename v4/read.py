import bpy as b
b.ops.wm.read_factory_settings(use_empty=True);sc=b.context.scene;sc.render.fps=20
b.ops.import_scene.gltf(filepath='Lulu44.glb',merge_vertices=True)
O=b.data.objects
r=next(o for o in sc.objects if o.type=='ARMATURE')
obs={o.name.split('.')[0]:o for o in sc.objects if o.type=='MESH' and o.modifiers}
def play(clip,f):
 for x in [r]+[o.data.shape_keys for o in obs.values() if o.data.shape_keys]:
  ad=x.animation_data;ad.action=None
  for tr in ad.nla_tracks:tr.mute=tr.name!=clip
 for p in r.pose.bones:p.matrix_basis.identity();p.location=(0,0,0);p.rotation_quaternion=(1,0,0,0);p.scale=(1,1,1)
 for o in obs.values():
  if o.data.shape_keys:
   for k in o.data.shape_keys.key_blocks[1:]:k.value=0
 sc.frame_set(f+1)
