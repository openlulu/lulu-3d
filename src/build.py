"""在项目目录运行，依赖 numpy、scikit-image。坐标 Y 向上，Z 向前。"""

import numpy as np, struct, json, pathlib
from skimage.measure import marching_cubes

p = pathlib.Path("site/assets/lulu.glb")
g = dict(
    asset=dict(version="2.0"),
    scene=0,
    scenes=[dict(nodes=[])],
    nodes=[],
    meshes=[],
    accessors=[],
    bufferViews=[],
    materials=[],
    buffers=[{}],
)
b = bytearray()


def acc(v, index=False):
    data = v.astype("<u4" if index else "<f4").tobytes()
    k = len(g["accessors"])
    g["accessors"].append(
        dict(
            bufferView=k,
            componentType=5125 if index else 5126,
            count=v.size if index else len(v),
            type="SCALAR" if index else "VEC3",
            **({} if index else dict(min=v.min(0).tolist(), max=v.max(0).tolist())),
        )
    )
    g["bufferViews"].append(
        dict(
            buffer=0,
            byteOffset=len(b),
            byteLength=len(data),
            target=34963 if index else 34962,
        )
    )
    b.extend(data)
    return k


def rgb(c):
    return (np.array(list(bytes.fromhex(c))) / 255) ** 2.2


def normals(v, f):
    n = np.zeros_like(v)
    a, d, e = v[f].transpose(1, 0, 2)
    for j in f.T:
        np.add.at(n, j, np.cross(d - a, e - a))
    n /= np.linalg.norm(n, axis=1)[:, None]
    return n


def add(name, v, f, c, n=None):
    if n is None:
        n = normals(v, f)
    k = len(g["nodes"])
    at = dict(POSITION=acc(v), NORMAL=acc(n))
    if callable(c):
        at["COLOR_0"] = acc(c(*v.T))
        c = "ffffff"
    g["materials"].append(
        dict(
            name=name,
            pbrMetallicRoughness=dict(
                baseColorFactor=[*rgb(c), 1],
                metallicFactor=0,
                roughnessFactor=0.27 if "eye" in name else 0.79,
            ),
        )
    )
    g["scenes"][0]["nodes"].append(k)
    g["nodes"].append(dict(name=name, mesh=k))
    g["meshes"].append(
        dict(
            name=name,
            primitives=[dict(attributes=at, indices=acc(f, True), material=k)],
        )
    )


def mix(a, b, k):
    return np.minimum(a, b) - np.maximum(k - abs(a - b), 0) ** 2 / (4 * k)


def ell(x, y, z, a, b, c, r=2):
    return ((abs(x / a) ** r + abs(y / b) ** r + abs(z / c) ** r) ** (1 / r) - 1) * min(
        a, b, c
    )


def sculpt(name, lo, hi, h, fn, c, shape=None):
    xyz = np.ogrid[tuple(slice(a, d, h) for a, d in zip(lo, hi))]
    v, f, _, _ = marching_cubes(fn(*xyz), 0, allow_degenerate=False)
    v = (v * h + lo).astype("f")
    if shape:
        shape(v)
    add(name, v, f, c)


gold = "ffd56a"
from scipy.interpolate import CubicSpline

# 横截面按高度分别拟合半宽、前缘和后缘，避免球形口鼻与脸颊拼接。
profile = np.array(
    [
        [-0.83, 0.001, 0.31, 0.31],
        [-0.819, 0.203, 0.512, 0.105],
        [-0.781, 0.428, 0.72, -0.143],
        [-0.692, 0.683, 0.926, -0.39],
        [-0.56, 0.879, 1.082, -0.574],
        [-0.378, 1.023, 1.19, -0.731],
        [-0.18, 1.08, 1.219, -0.829],
        [0, 1.067, 1.174, -0.865],
        [0.16, 1.014, 1.068, -0.856],
        [0.28, 0.953, 0.942, -0.83],
        [0.42, 0.864, 0.847, -0.767],
        [0.55, 0.756, 0.749, -0.68],
        [0.685, 0.587, 0.577, -0.539],
        [0.782, 0.377, 0.381, -0.356],
        [0.828, 0.171, 0.177, -0.17],
        [0.84, 0.001, 0, 0],
    ]
)
height = 2.273
sections = CubicSpline(np.arcsin((profile[:, 0] - 0.005) / 0.835), profile[:, 1:])


def section(y):
    return np.moveaxis(
        sections(np.arcsin(np.clip((y - height - 0.005) / 0.835, -1, 1))), -1, 0
    )


def relief(x, y, t):
    w, front, back = section(y)
    socket = np.exp(-(((abs(x) - 0.43) / 0.166) ** 2) - ((y - 2.689) / 0.158) ** 2)
    return (
        (front + back) / 2 + (front - back) / 2 * t - 0.024 * socket * np.maximum(t, 0)
    )


def surface(x, y):
    w, _, _ = section(y)
    return relief(x, y, np.sqrt(np.maximum(0, 1 - (x / w) ** 2)))


def paint(x, y, z):
    h = np.hypot(x / 0.921, (y - 2.063) / 0.57)
    t = (1 / (1 + np.exp(24 * (h - 1))) * np.clip((z - 0.27) * 2.1, 0, 1))[:, None]
    return rgb(gold) * (1 - t) + rgb("ff9617") * t


def head():
    q, t = np.mgrid[-np.pi / 2 : np.pi / 2 : 145j, 0 : np.pi * 2 : 225j]
    q, t = q[1:-1, :-1], t[1:-1, :-1]
    y = height + 0.005 + 0.835 * np.sin(q)
    x = section(y)[0] * np.sin(t)
    z = relief(x, y, np.cos(t))
    v = np.vstack(
        (
            np.stack([x, y, z], -1).reshape(-1, 3),
            [0, height - 0.83, 0.31],
            [0, height + 0.84, 0],
        )
    ).astype("f")
    i = np.arange(t.size).reshape(t.shape)
    j = np.roll(i, -1, 1)
    f = (
        np.array([[i[:-1], j[:-1], i[1:]], [j[:-1], j[1:], i[1:]]])
        .reshape(2, 3, -1)
        .transpose(0, 2, 1)
        .reshape(-1, 3)
    )
    f = np.vstack(
        [
            f,
            np.stack([j[0], i[0], i[0] * 0 + t.size], 1),
            np.stack([i[-1], j[-1], i[-1] * 0 + t.size + 1], 1),
        ]
    )
    add("Lulu", v, f, paint)


head()


def oval(name, x, y, z, a, d, e, c, angle=0, depth=None):
    t, q = np.mgrid[0 : np.pi : 29j, 0 : 2 * np.pi : 64j]
    q = q[:, :-1]
    t = t[:, :-1]
    X = a * np.sin(t) * np.cos(q)
    Y = d * np.cos(t)
    Z = e * np.sin(t) * np.sin(q)
    A = np.cos(angle)
    B = np.sin(angle)
    X, Y = x + A * X + B * Y, y - B * X + A * Y
    if name in ("mouth", "teeth"):
        Y += 0.71 * X**2 + 0.005 * np.sin(35 * X)
    if name.startswith("eye"):
        cap = 2.777 - 1.8 * (abs(X) - 0.415) ** 2
        Y = Y - 0.93 * np.maximum(Y - cap, 0)
    if name in ("smile", "tooth"):
        Y += 0.70 * X**2
    Z = z + Z + (0 if depth is None else depth(X, Y))
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(t.size).reshape(t.shape)
    i[0] = 0
    i[-1] = i[-1, 0]
    j = np.roll(i, -1, 1)
    f = (
        np.array([[i[:-1], i[1:], j[:-1]], [i[1:], j[1:], j[:-1]]])
        .reshape(2, 3, -1)
        .transpose(0, 2, 1)
        .reshape(-1, 3)[:, ::-1]
    )
    f = f[(np.diff(np.sort(f), axis=1) != 0).all(1)]
    ids, f = np.unique(f.ravel(), return_inverse=True)
    v = v[ids].astype("f")
    f = f.reshape(-1, 3)
    if name.startswith("eye") or name in ("mouth", "smile", "tooth"):
        # 每个表情在头部曲面上重新计算深度，保留眼睑下方的虹膜弧线。
        def pose(level):
            X, Y, Z = v.T.copy()
            gap = Z - surface(X, Y)
            if name.startswith("eye"):
                if level == 1:
                    if "spark" in name:
                        Y -= 0.068
                    else:
                        Y -= 0.94 * np.maximum(
                            Y - (2.679 - 0.74 * (abs(X) - 0.415) ** 2), 0
                        )
                elif level == 2:
                    Y += 0.013
            elif name == "mouth":
                if level:
                    gap -= 0.006
            else:
                if level == 0:
                    Y = (
                        1.818
                        + 0.71 * X**2
                        + 0.005 * np.sin(35 * X)
                        + 0.047 * (Y - 1.865 - 0.7 * X**2)
                    )
                    gap = 0.12 * gap - (0.008 if name == "tooth" else 0.002)
                if level == 1:
                    X *= 0.72
                    Y = 1.856 + 0.55 * (Y - 1.865)
            return np.stack((X, Y, surface(X, Y) + gap), 1).astype("f")

        rest = pose(0)
        add(name, rest, f, c)
        mesh = g["meshes"][-1]
        mesh.update(weights=[0.0, 0.0], extras=dict(targetNames=["Squint", "Smile"]))
        targets = []
        for level in (1, 2):
            final = pose(level)
            targets.append(
                dict(
                    POSITION=acc(final - rest),
                    NORMAL=acc(normals(final, f) - normals(rest, f)),
                )
            )
        mesh["primitives"][0]["targets"] = targets
    else:
        add(name, v, f, c)


for s in [-1, 1]:

    def side(n, x, *args, **kw):
        oval(n + str(s), s * x, *args, **kw)

    side("ear", 0.784, 2.86, -0.055, 0.132, 0.202, 0.089, gold, s * 0.61)
    side("inner", 0.804, 2.883, 0.007, 0.079, 0.119, 0.029, "ffc258", s * 0.61)

    def eye(n, x, y, z, a, d, e, c):
        side("eye" + n, x, y, z, a, d, e, c, depth=surface)

    eye("white", 0.415, 2.678, 0.001, 0.14, 0.127, 0.012, "fff4fa")
    eye("iris", 0.408, 2.675, 0.011, 0.117, 0.115, 0.008, "6878a6")
    eye("pupil", 0.401, 2.685, 0.019, 0.089, 0.088, 0.005, "100e19")
    eye("spark", 0.401 + s * 0.037, 2.72, 0.025, 0.019, 0.019, 0.002, "ffffff")
    sculpt(
        "foot" + str(s),
        [s * 0.612 - 0.31, -0.08, -0.32],
        [s * 0.612 + 0.31, 0.56, 0.564],
        0.014,
        lambda x, y, z: ell(
            x - s * 0.612, y - 0.184, z - 0.069, 0.247, 0.184, 0.316, 2.85
        ),
        gold,
    )

    def arm(x, y, z):
        x = x * s
        w = ell(
            x - 0.839 + 0.28 * (y - 1.16) + 1.54 * np.maximum(y - 1.17, 0) ** 2,
            y - 1.182,
            z - 0.046 + 0.22 * (y - 1.16),
            0.179,
            0.386,
            0.178,
        )
        w = mix(w, ell(x - 0.918, y - 0.914, z - 0.127, 0.155, 0.17, 0.172), 0.062)
        for j in range(-1, 2):
            w = mix(
                w,
                ell(
                    x - 0.927,
                    y - 0.798 - 0.024 * j * j,
                    z - 0.151 - 0.107 * j,
                    0.112,
                    0.114,
                    0.062,
                ),
                0.018,
            )
        return mix(w, ell(x - 0.859, y - 0.937, z - 0.284, 0.094, 0.113, 0.088), 0.036)

    sculpt(
        "arm" + str(s),
        [min(0.35 * s, 1.16 * s), 0.63, -0.24],
        [max(0.35 * s, 1.16 * s), 1.65, 0.44],
        0.011,
        arm,
        gold,
    )
oval("mandarin", 0, 3.229, 0.006, 0.289, 0.181, 0.254, "ff9233")
oval("stem", 0.008, 3.438, 0, 0.029, 0.071, 0.026, "749343", 0.22)
oval("mouth", 0, 1.818, 0.002, 0.18, 0.008, 0.003, "c56a20", depth=surface)
oval("smile", 0, 1.865, 0.003, 0.205, 0.084, 0.008, "3a161d", depth=surface)
oval("tooth", 0, 1.922, 0.013, 0.137, 0.022, 0.004, "fff7ee", depth=surface)
def belly(x, y, z):
    return ell(
        x / (1 - 0.31 * (y - 1.1)),
        y - 1.137,
        (z + 0.038) / (1 - 0.26 * (y - 1.1)),
        0.801,
        0.695,
        0.613,
    )


# Shape the sagittal profile before computing normals. The two surfaces
# retain their own edge roll, vertex layout and lateral measurements.
def depth_profile(v, knots):
    _, y, z = v.T
    heights, gains = np.array(knots).T
    scale = CubicSpline(heights, gains, bc_type="clamped")
    z += (z + 0.038) * scale(np.clip(y, heights[0], heights[-1]))


def round_abdomen(v):
    depth_profile(v, [
        (0.58, 0), (0.72, 0.047), (0.80, 0.092), (0.818, 0.089), (0.85, 0.068),
        (0.90, 0.035), (1.00, 0.004), (1.13, 0),
    ])


sculpt("belly", [-0.96, 0.1, -0.75], [0.96, 1.93, 0.75], 0.023, belly, gold, round_abdomen)


def rim(x):
    return 0.818 + 0.025 * (x / 0.79) ** 2


def shorts(x, y, z):
    z = z + 0.035
    base = ell(x, y - 0.675, z, 0.876, 0.321, 0.678, 2.6)
    leg = ell(
        abs(x) - 0.597, y - 0.473 + 0.17 * (abs(x) - 0.597), z, 0.278, 0.282, 0.522, 3.12
    )
    u = np.clip((0.815 - y) / 0.218, 0, 1)
    d = np.hypot(abs(x) - (0.543 + 0.164 * u + 0.089 * u**2), y - (0.815 - 0.218 * u))
    welt = 0.004 * np.exp(-((d / 0.016) ** 2)) * np.clip(z * 6, 0, 1)
    cuff = 0.005 * np.exp(-(((y - 0.257 + 0.17 * (abs(x) - 0.597)) / 0.013) ** 2))
    # Soften only the inner corners of the crotch.
    inner = np.clip((0.48 - abs(x)) / 0.20, 0, 1) * np.clip((0.52 - y) / 0.15, 0, 1)
    cloth = mix(base, leg, 0.098 + 0.093 * inner) + welt + cuff
    # Follow the unchanged abdomen up to a thin rolled-off edge.
    t = np.clip((y - 0.60) / (rim(x) - 0.60), 0, 1)
    cloth += t*t*(3 - 2*t) * (belly(x, rim(x), z - 0.035) - 0.011 - cloth)
    return -mix(-cloth, rim(x) - y, 0.014)


def cotton(x, y, z):
    # 正面袋口沿裤身曲面走线
    u = np.clip((0.815 - y) / 0.218, 0, 1)
    d = np.hypot(abs(x) - (0.543 + 0.164 * u + 0.089 * u**2), y - (0.815 - 0.218 * u))
    line = np.exp(-((d / 0.012) ** 2)) * (z > 0.055)
    return rgb("df7946") * (1 - 0.13 * line[:, None])


def trousers():
    # Split a single surface for the named waistband, sharing seam normals.
    h = 0.01361
    lo = [-0.97992, 0.09, -0.8]
    xyz = np.ogrid[-0.97992:0.97992:h, 0.09:0.9:h, -0.8:0.8:h]
    v, f, _, _ = marching_cubes(shorts(*xyz), 0, allow_degenerate=False)
    v = (v * h + lo).astype("f")
    # Ease the hip into the lower abdomen, leaving the cuffs untouched.
    depth_profile(v, [
        (0.45, 0), (0.50, -0.017), (0.55, -0.045), (0.60, -0.056),
        (0.62, -0.052), (0.65, -0.032), (0.70, 0.013), (0.75, 0.053),
        (0.79, 0.068), (0.82, 0.074), (0.85, 0.074),
    ])
    n = normals(v, f)
    x, y, z = v.T
    edge = rim(x) - y
    band = edge[f].mean(axis=1) < 0.025
    color = cotton(x, y, z)
    color += np.clip((0.024 - edge) / 0.016, 0, 1)[:, None] * (rgb("e88450") - color)
    for name, faces in [("shorts", f[~band]), ("waist", f[band])]:
        ids, indices = np.unique(faces.ravel(), return_inverse=True)
        add(name, v[ids], indices.reshape(-1, 3), lambda *_: color[ids], n[ids])


trousers()


# 一条可定位的表情轨道，0 秒自然，1 秒半眯，2 秒露齿笑。
def scalar(values):
    data = np.array(values, dtype="<f4")
    k = len(g["accessors"])
    g["accessors"].append(
        dict(
            bufferView=k,
            componentType=5126,
            count=len(data),
            type="SCALAR",
            min=[min(values)],
            max=[max(values)],
        )
    )
    g["bufferViews"].append(dict(buffer=0, byteOffset=len(b), byteLength=data.nbytes))
    b.extend(data.tobytes())
    return k


sampler = dict(
    input=scalar([0, 0.25, 0.85, 1.15, 1.85, 2.15, 2.75, 3]),
    output=scalar([0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 0]),
)
g["animations"] = [
    dict(
        name="Expressions",
        samplers=[sampler],
        channels=[
            dict(sampler=0, target=dict(node=i, path="weights"))
            for i, m in enumerate(g["meshes"])
            if "weights" in m
        ],
    )
]
from skeleton import bind
bind(g,b)
g["buffers"][0]["byteLength"] = len(b)
j = json.dumps(g).encode()
j += b" " * (-len(j) % 4)
p.write_bytes(
    struct.pack("<4sIII4s", b"glTF", 2, len(j) + len(b) + 28, len(j), b"JSON")
    + j
    + struct.pack("<I4s", len(b), b"BIN\0")
    + b
)
