# CHAR44 r1 GLB importer and NLA selection helper
exec(open("read.py").read())
import json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

body = "Body_Shorts"
rows = []
for clip, end in dict(
    Walk=24, Wave=48, Grip=40, Nod=36, Idle=64, Expressions=60
).items():
    for f in range(end + 1):
        play(clip, f)
        graph = b.context.evaluated_depsgraph_get()
        D, T, F = {}, {}, {}
        row = dict(clip=clip, f=f, selfHits={}, rod={}, lowContact={})
        for n in [body, "Arm1", "Arm-1"] + (["Cheeks"] if clip == "Grip" else []):
            obj = obs[n].evaluated_get(graph)
            V = D[n] = [obj.matrix_world @ v.co for v in obj.data.vertices]
            faces = F[n] = [tuple(p.vertices) for p in obj.data.polygons]
            t = T[n] = BVHTree.FromPolygons(V, faces, all_triangles=True)
            row["selfHits"][n] = sum(
                i < j and set(faces[i]).isdisjoint(faces[j]) for i, j in t.overlap(t)
            )
            if n == body:
                belt = [
                    v.z
                    for p in obj.data.polygons
                    if obj.data.materials[p.material_index].name == "Binding"
                    for v in [V[k] for k in p.vertices]
                ]
                row["belt"] = [min(belt), max(belt)]
            if n.startswith("Arm"):
                row["lowContact"][n] = min(
                    (V[k].z for i, j in t.overlap(T[body]) for k in faces[i]),
                    default=None,
                )
        if clip == "Grip" and 8 <= f <= 20:
            for side, s in [("L", 1), ("R", -1)]:
                name = "Hand" + side
                M = (
                    r.matrix_world
                    @ r.pose.bones[name].matrix
                    @ r.data.bones[name].matrix_local.inverted()
                )
                N = 128
                verts = [
                    M
                    @ Vector(
                        (s * 0.24 + 0.037 * math.cos(a), y, 0.26 + 0.037 * math.sin(a))
                    )
                    for y in [-0.23, 0.03]
                    for a in [math.tau * i / N for i in range(N)]
                ]
                cyl = BVHTree.FromPolygons(
                    verts,
                    [[i, (i + 1) % N, N + (i + 1) % N, N + i] for i in range(N)]
                    + [list(range(N)), list(range(N, 2 * N))],
                )
                row["rod"][side] = {n: len(t.overlap(cyl)) for n, t in T.items()}
                row["gap" + side] = min(
                    cyl.find_nearest(v)[3] for v in D["Arm" + str(s)]
                )
        rows.append(row)
json.dump(rows, open("contact.json", "w"), indent=1)
print(
    len(rows),
    max(x["belt"][1] for x in rows),
    min(z for x in rows for z in x["lowContact"].values() if z != None),
)
assert all(
    not any(x["selfHits"].values())
    and all(z == None or z > x["belt"][1] for z in x["lowContact"].values())
    and not any(v for d in x["rod"].values() for v in d.values())
    for x in rows
)
assert len(rows) == 278
