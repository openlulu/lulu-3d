import json,struct
b=open('Lulu44.glb','rb').read();g=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
for a in g['animations']:print(a['name'],g['accessors'][a['samplers'][0]['input']]['max'],len(a['channels']),[g['nodes'][c['target']['node']]['name'] for c in a['channels']])
print(len(g['skins']),g['meshes'][0]['primitives'][0]['attributes'])
