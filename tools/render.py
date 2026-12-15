import mitsuba as mi, sys, numpy as np, struct, json, pathlib

mi.set_variant("scalar_rgb")
raw = pathlib.Path("site/assets/lulu.glb").read_bytes()
end = 20 + struct.unpack_from("<I", raw, 12)[0]
g = json.loads(raw[20:end])
b = raw[end + 8 :]


def read(k):
    a = g["accessors"][k]
    v = g["bufferViews"][a["bufferView"]]
    return np.frombuffer(
        b,
        dtype={5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]],
        count=a["count"] * (3 if a["type"] == "VEC3" else 1),
        offset=v.get("byteOffset", 0),
    ).reshape(-1, 3)


T = mi.ScalarTransform4f
S = int(sys.argv[1])
a = float(sys.argv[2])
scene = dict(
    rim=dict(
        type="rectangle",
        to_world=T.look_at(origin=[4, 6, -3], target=[0, 2, 0], up=[0, 1, 0])
        @ T.scale(1.7),
        emitter=dict(type="area", radiance=7.5),
    ),
    type="scene",
    integrator=dict(type="path", max_depth=3),
    sensor=dict(
        type="perspective",
        fov=25,
        to_world=T.look_at(
            origin=[9 * np.sin(a), 1.78, 9 * np.cos(a)],
            target=[0, 1.74, 0],
            up=[0, 1, 0],
        ),
        film=dict(type="hdrfilm", width=S, height=S),
    ),
    env=dict(type="constant", radiance=0.66),
    key=dict(
        type="rectangle",
        to_world=T.look_at(origin=[-5, 8, 4], target=[0, 1, 0], up=[0, 1, 0])
        @ T.scale(2.6),
        emitter=dict(type="area", radiance=5),
    ),
    floor=dict(
        type="rectangle",
        to_world=T.rotate([1, 0, 0], -90) @ T.scale(10000),
        bsdf=dict(
            type="diffuse", reflectance=dict(type="rgb", value=[0.78, 0.74, 0.88])
        ),
    ),
)
baked = open(sys.argv[6], "rb") if len(sys.argv) > 6 else None
for node in g["nodes"]:
    if "mesh" not in node:
        continue
    m = g["meshes"][node["mesh"]]
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    A = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    R = np.eye(3) + 2 * w * A + 2 * A @ A
    scale = np.array(node.get("scale", [1, 1, 1]))
    q = m["primitives"][0]
    at = q["attributes"]
    v = read(at["POSITION"])
    normal = read(at["NORMAL"])
    state = float(sys.argv[5]) if len(sys.argv) > 5 else 0
    if state and "targets" in q:
        target = q["targets"][int(np.ceil(state)) - 1]
        v = v + min(state, 1) * read(target["POSITION"])
        normal = normal + min(state, 1) * read(target["NORMAL"])
    f = read(q["indices"])
    if baked:
        v = np.fromfile(baked, dtype="<f4", count=v.size).reshape(v.shape)
        a1, a2, a3 = v[f].transpose(1, 0, 2)
        normal = np.zeros_like(v)
        for col in f.T:
            np.add.at(normal, col, np.cross(a2 - a1, a3 - a1))
        normal /= np.maximum(1e-10, np.linalg.norm(normal, axis=1)[:, None])
    c = np.array(
        g["materials"][q["material"]]["pbrMetallicRoughness"]["baseColorFactor"][:3]
    )
    props = mi.Properties()
    props["bsdf"] = mi.load_dict(
        dict(
            type="diffuse",
            reflectance=dict(type="mesh_attribute", name="vertex_color")
            if "COLOR_0" in at
            else dict(type="rgb", value=c.tolist()),
        )
    )
    mesh = mi.Mesh(node["name"], len(v), len(f), props, has_vertex_normals=True)
    if "COLOR_0" in at:
        mesh.add_attribute(
            "vertex_color", 3, (read(at["COLOR_0"]) * c).astype("f").ravel()
        )
    p = mi.traverse(mesh)
    p["vertex_positions"] = (
        ((v * scale) @ R.T + node.get("translation", [0, 0, 0])).astype("f").ravel()
    )
    p["vertex_normals"] = ((normal / scale) @ R.T).astype("f").ravel()
    p["faces"] = f.astype("uint32").ravel()
    p.update()
    scene[node["name"]] = mesh
img = mi.render(mi.load_dict(scene), spp=int(sys.argv[3]))
mi.util.write_bitmap(sys.argv[4], img)
