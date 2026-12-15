"""绑定空间采用 Y 向上，骨骼位置和网格均以站姿为基准。"""

import numpy as np
from scipy.spatial.transform import Rotation


def bind(g, b):
    def write(values, kind, dtype="<f4", vertex=False):
        a = np.asarray(values, dtype=dtype)
        view = dict(buffer=0, byteOffset=len(b), byteLength=a.nbytes)
        if vertex:
            view["target"] = 34962
        acc = dict(
            bufferView=len(g["bufferViews"]),
            componentType=5121 if dtype == "u1" else 5126,
            count=len(a),
            type=kind,
        )
        if kind == "SCALAR":
            acc.update(min=[float(a.min())], max=[float(a.max())])
        g["bufferViews"].append(view)
        g["accessors"].append(acc)
        b.extend(a.tobytes())
        return len(g["accessors"]) - 1

    nodes = g["nodes"]
    start = len(nodes)
    pivots = {}

    def idx(name):
        return list(pivots).index(name)

    def bone(name, parent, x, y, z=0):
        pivots[name] = np.array([x, y, z])
        pos = pivots[name].copy()
        if parent:
            pos = pos - pivots[parent]
            nodes[start + idx(parent)].setdefault("children", []).append(len(nodes))
        nodes.append(dict(name=name, translation=pos.tolist()))

    bone("Root", None, 0, 0)
    bone("Hips", "Root", 0, 0.72)
    bone("Spine", "Hips", 0, 0.94)
    bone("Chest", "Spine", 0, 1.23)
    bone("Neck", "Chest", 0, 1.46)
    bone("Head", "Neck", 0, 1.69)
    bone("Crown", "Head", 0, 3.11)
    for s, side in [(1, "L"), (-1, "R")]:
        bone("Ear" + side, "Head", s * 0.72, 2.79, -0.05)
        bone("UpperArm" + side, "Chest", s * 0.724, 1.393, 0.015)
        bone("Forearm" + side, "UpperArm" + side, s * 0.868, 1.122, 0.05)
        bone("Hand" + side, "Forearm" + side, s * 0.916, 0.937, 0.13)
        bone("Thigh" + side, "Hips", s * 0.612, 0.643)
        bone("Shin" + side, "Thigh" + side, s * 0.612, 0.416)
        bone("Foot" + side, "Shin" + side, s * 0.612, 0.184)
    g["scenes"][0]["nodes"].append(start)
    mats = np.tile(np.eye(4), (len(pivots), 1, 1))
    mats[:, 3, :3] = -np.array(list(pivots.values()))
    g["skins"] = [
        dict(
            name="LuluRig",
            joints=list(range(start, len(nodes))),
            skeleton=start,
            inverseBindMatrices=write(mats, "MAT4"),
        )
    ]
    for node in nodes[:start]:
        node["skin"] = 0
        name = node["name"]
        side = "R" if name.endswith("-1") else "L"
        at = g["meshes"][node["mesh"]]["primitives"][0]["attributes"]
        a = g["accessors"][at["POSITION"]]
        n = a["count"]
        x, y, z = (
            np.frombuffer(
                b,
                "<f4",
                count=n * 3,
                offset=g["bufferViews"][a["bufferView"]]["byteOffset"],
            )
            .copy()
            .reshape(-1, 3)
            .T
        )
        joints = np.zeros((n, 4), dtype="u1")
        weights = np.zeros((n, 4))

        def smooth(lo, hi):
            t = np.clip((y - lo) / (hi - lo), 0, 1)
            return t * t * (3 - 2 * t)

        def assign(*pairs):
            for k, (joint, w) in enumerate(pairs):
                weights[:, k] = w
                joints[:, k] = np.where(weights[:, k] > 0, idx(joint), 0)

        if name.startswith("arm"):
            upper = smooth(1.025, 1.218)
            hand = 1 - smooth(0.87, 1.01)
            shoulder = smooth(1.38, 1.53)
            assign(
                ("Chest", shoulder),
                ("UpperArm" + side, upper - shoulder),
                ("Forearm" + side, 1 - upper - hand),
                ("Hand" + side, hand),
            )
        elif name.startswith("foot"):
            # Keep the sole level, but let the upper foot bend with the trouser leg.
            bend = smooth(0.14, 0.31)
            leg = bend * (1 - smooth(0.24, 0.706))
            shin = leg * (1 - smooth(0.22, 0.46)) * 0.56
            assign(("Foot" + side, 1 - bend), ("Hips", bend - leg),
                   ("Thigh" + side, leg - shin), ("Shin" + side, shin))
        elif name == "belly":
            a1 = smooth(0.77, 1.09)
            a2 = smooth(1.1, 1.38)
            assign(("Hips", 1 - a1), ("Spine", a1 - a2), ("Chest", a2))
        elif name == "shorts":
            leg = (1 - smooth(0.24, 0.706)) * np.clip((abs(x) - 0.08) / 0.32, 0, 1)
            shin = leg * (1 - smooth(0.22, 0.46)) * 0.56
            # Limit rotation at the projecting hem to keep the heel visible.
            t = np.clip((abs(z + 0.035) - 0.035) / 0.25, 0, 1)
            support = 1 - 0.53 * t*t*(3 - 2*t) * (1 - smooth(0.28, 0.51))
            leg *= support
            shin *= support
            assign(
                ("Hips", 1 - leg),
                ("ThighL", (leg - shin) * (x > 0)),
                ("ThighR", (leg - shin) * (x <= 0)),
                ("ShinL", shin),
            )
            joints[(x < 0) & (shin > 0), 3] = idx("ShinR")
            upper = y > 0.77
            weights[upper, 1] = smooth(0.77, 1.09)[upper]
            weights[upper, 0] = 1 - weights[upper, 1]
            joints[upper, 1] = idx("Spine")
        elif name == "waist":
            spine = smooth(0.77, 1.09)
            assign(("Hips", 1 - spine), ("Spine", spine))
        elif name.startswith(("inner", "ear")):
            assign(("Ear" + side, 1))
        elif name in ("stem", "mandarin"):
            assign(("Crown", 1))
        else:
            assign(("Head", 1))
        at.update(
            JOINTS_0=write(joints, "VEC4", "u1", True),
            WEIGHTS_0=write(weights, "VEC4", vertex=True),
        )

    for clip, duration in [("Idle", 3.2), ("Walk", 1.2), ("Wave", 2.4), ("Nod", 1.8)]:
        time = np.linspace(0, duration, 61)
        angle = 2 * np.pi * time / duration
        swing = np.sin(angle)
        pulse = (1 - np.cos(angle)) / 2
        clock = write(time, "SCALAR")
        anim = dict(name=clip, channels=[], samplers=[])

        def track(joint, path, values):
            anim["channels"].append(
                dict(
                    sampler=len(anim["samplers"]),
                    target=dict(node=start + idx(joint), path=path),
                )
            )
            anim["samplers"].append(
                dict(
                    input=clock,
                    output=write(values, "VEC4" if path == "rotation" else "VEC3"),
                )
            )

        def rotate(joint, x=0, y=0, z=0):
            angles = np.column_stack(np.broadcast_arrays(x, y, z, time)[:3])
            track(
                joint,
                "rotation",
                Rotation.from_euler("xyz", angles, degrees=True).as_quat(),
            )

        if clip == "Idle":
            track(
                "Spine",
                "scale",
                np.stack((1 + 0.016 * pulse, 1 + 0.045 * pulse, 1 + 0.03 * pulse), 1),
            )
            # 头部保持原尺寸
            track(
                "Neck",
                "scale",
                1
                / np.stack((1 + 0.016 * pulse, 1 + 0.045 * pulse, 1 + 0.03 * pulse), 1),
            )
            rotate("Head", 1.6 * swing, 3 * swing)
            for side, s in [("L", 1), ("R", -1)]:
                rotate("Ear" + side, z=s * 6 * pulse**12)
        elif clip == "Walk":
            rotate("Chest", y=6 * swing)
            rotate("Head", x=2 * swing**2, y=-4 * swing, z=3 * np.cos(angle))
            for side, s in [("L", 1), ("R", -1)]:
                a = -23 * s * swing
                k = 36 * np.maximum(0, s * np.cos(angle)) ** 2
                rotate("Thigh" + side, a - k * 0.5)
                rotate("Shin" + side, k)
                rotate("Foot" + side, -a - k * 0.5)
                # 补偿两段腿的旋转高度，支撑脚贴地，摆动脚抬起。
                lift = 0.109 * np.maximum(0, s * np.cos(angle)) ** 2
                dy = (
                    lift
                    - 0.227 * (1 - np.cos(np.radians(a - k * 0.5)))
                    - 0.232 * (1 - np.cos(np.radians(a + k * 0.5)))
                )
                track(
                    "Thigh" + side,
                    "translation",
                    np.column_stack([s * 0.612 + time * 0, -0.077 + dy, time * 0]),
                )
                rotate("UpperArm" + side, 24 * s * swing, z=s * 5)
                rotate("Forearm" + side, -8 - 7 * s * swing)
        elif clip == "Wave":
            up = np.minimum(1, 2.6 * pulse)
            rotate("UpperArmL", -16 * up, z=71 * up)
            rotate("ForearmL", -9 * up, z=(58 + 24 * np.sin(4 * angle)) * up)
            rotate("HandL", z=17 * up * np.sin(4 * angle - 0.4))
            rotate("Spine", z=3 * up)
            rotate("Head", y=7 * up, z=4 * up)
        else:
            nod = np.sin(angle) ** 2
            rotate("Neck", 4 * nod)
            rotate("Head", 9 * nod)
            rotate("Crown", -5 * np.sin(2 * angle))
        g["animations"].append(anim)
