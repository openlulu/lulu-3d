import { chromium } from "playwright-core";
import fs from "node:fs";
import { createHash } from "node:crypto";
const sha = createHash("sha256")
  .update(fs.readFileSync("Lulu44.glb"))
  .digest("hex");
if (sha !== "9d99645537543f547817b4db94ce8e870c0d9279238a5a3aef0ea03d06a00336")
  throw Error("input");
// Check float weights before GLTFLoader normalizes the skin.
const bytes = fs.readFileSync("Lulu44.glb"),
  len = bytes.readUInt32LE(12);
const doc = JSON.parse(bytes.subarray(20, 20 + len));
let rawError = 0;
for (const m of doc.meshes)
  for (const p of m.primitives) {
    const a = doc.accessors[p.attributes.WEIGHTS_0],
      v = doc.bufferViews[a.bufferView];
    if (
      a.componentType !== 5126 ||
      a.type !== "VEC4" ||
      p.attributes.WEIGHTS_1 != null
    )
      throw Error("unexpected layout");
    for (let i = 0; i < a.count; i++) {
      const offset =
        28 +
        len +
        (v.byteOffset || 0) +
        (a.byteOffset || 0) +
        i * (v.byteStride || 16);
      let sum = 0;
      for (let j = 0; j < 4; j++) {
        const w = bytes.readFloatLE(offset + 4 * j);
        if (!(w >= 0 && w <= 1)) throw Error("weight");
        sum += w;
      }
      rawError = Math.max(rawError, Math.abs(sum - 1));
    }
  }
if (rawError > 1e-5) throw Error("raw normalization");
const browser = await chromium.launch({
  channel: "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const p = await browser.newPage(),
    log = [];
  p.on("pageerror", (e) => log.push(String(e)));
  p.on("console", (m) => {
    if (["warning", "error"].includes(m.type())) log.push(m.text());
  });
  await p.route("**/*", (route) => {
    const path = new URL(route.request().url()).pathname.slice(1);
    if (!path)
      return route.fulfill({
        contentType: "text/html",
        body: '<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script>',
      });
    return route.fulfill({
      path,
      contentType: path.endsWith(".js")
        ? "text/javascript"
        : "model/gltf-binary",
    });
  });
  await p.goto("http://localhost/");
  const { shots, ...data } = await p.evaluate(async () => {
    const T = await import("three"),
      { GLTFLoader } = await import(
        "/node_modules/three/examples/jsm/loaders/GLTFLoader.js"
      );
    const g = await new GLTFLoader().loadAsync("/Lulu44.glb"),
      root = g.scene;
    const check = (v, s) => {
      if (!v) throw Error(s);
    };
    const renderer = new T.WebGLRenderer({
      antialias: true,
      preserveDrawingBuffer: true,
    });
    renderer.setSize(520, 520);
    document.body.append(renderer.domElement);
    const scene = new T.Scene(),
      light = new T.DirectionalLight(0xfff6eb, 2.1);
    light.position.set(3, 5, 4);
    scene.background = new T.Color(0xe2edf5);
    scene.add(root, light, new T.HemisphereLight(0xffffff, 0xffe3d5, 1.55));
    const meshes = [],
      bones = {},
      materials = new Set(),
      morph = {},
      shots = {},
      results = {};
    let vertices = 0,
      error = 0;
    root.traverse((o) => {
      if (!o.isSkinnedMesh) return;
      meshes.push(o);
      const a = o.geometry.attributes;
      materials.add(o.material.name);
      check(
        o.material.isMeshStandardMaterial &&
          Number.isFinite(o.material.roughness + o.material.metalness),
        "PBR",
      );
      for (const [name, i] of Object.entries(o.morphTargetDictionary || {})) {
        check(
          o.geometry.morphAttributes.position[i].array.some((x) => x !== 0),
          name,
        );
        (morph[name] ??= []).push(
          o.parent.isGroup && o.parent !== root ? o.parent.name : o.name,
        );
      }
      for (let i = 0; i < a.position.count; i++) {
        vertices++;
        let sum = 0;
        for (let j = 0; j < 4; j++) {
          const w = a.skinWeight.getComponent(i, j),
            b = o.skeleton.bones[a.skinIndex.getComponent(i, j)];
          check(b && w >= 0 && w <= 1, "weights");
          bones[b.name] = (bones[b.name] || 0) + (w > 0 ? 1 : 0);
          sum += w;
        }
        error = Math.max(error, Math.abs(sum - 1));
      }
    });
    const sk = meshes[0].skeleton,
      face = root.getObjectByName("Cheeks");
    const colorCount = new Set(face.geometry.attributes.color.array).size;
    check(face.material.vertexColors && colorCount > 10, "gradient");
    check(
      sk.bones.length === 37 &&
        error < 1e-5 &&
        sk.bones.every(
          (b) => bones[b.name] || ["Root", "Neck"].includes(b.name),
        ),
      "skin",
    );
    for (const s of ["L", "R"])
      for (const d of ["Thumb", "Index", "Middle", "Pinky"]) {
        const b = sk.getBoneByName(d + s);
        check(
          b.parent.name === "Hand" + s &&
            sk.getBoneByName(d + "Tip" + s).parent === b,
          d + s,
        );
      }
    check(
      materials.size === 11 &&
        new Set(morph.Smile).size === 7 &&
        new Set(morph.Squint).size === 4,
      JSON.stringify(morph),
    );
    const mixer = new T.AnimationMixer(root),
      vec = new T.Vector3();
    function draw(id, x = 0, y = 0.54, h = 1.23, angle = 0) {
      const c = new T.OrthographicCamera(-h / 2, h / 2, h / 2, -h / 2, 0.01, 8);
      c.position.set(x + 3 * Math.sin(angle), y, 3 * Math.cos(angle));
      c.lookAt(x, y, 0);
      renderer.render(scene, c);
      const gl = renderer.getContext();
      check(
        !gl.isContextLost() &&
          gl.getError() === 0 &&
          renderer.info.render.triangles > 0,
        "WebGL",
      );
      if (id) shots[id] = renderer.domElement.toDataURL().split(",")[1];
    }
    for (const [name, n] of Object.entries({
      Idle: 64,
      Walk: 24,
      Wave: 48,
      Nod: 36,
      Expressions: 60,
      Grip: 40,
    })) {
      const clip = T.AnimationClip.findByName(g.animations, name);
      check(clip.validate() && Math.abs(clip.duration - n / 20) < 1e-5, name);
      const action = mixer.clipAction(clip);
      action.setLoop(T.LoopOnce, 1);
      action.clampWhenFinished = true;
      action.play();
      let start,
        peak = 0,
        loop = 0;
      const frames = [];
      for (let f = 0; f <= n; f++) {
        await new Promise(requestAnimationFrame);
        mixer.update(f === 0 ? 0 : f === n ? 0.05001 : 0.05);
        root.updateMatrixWorld(true);
        const points = [];
        for (const o of meshes) {
          const stride = f === 0 || f === n ? 1 : 31;
          for (
            let i = 0;
            i < o.geometry.attributes.position.count;
            i += stride
          ) {
            o.localToWorld(o.getVertexPosition(i, vec));
            points.push(...vec.toArray());
          }
        }
        if (!f) start = points;
        if (f === n)
          for (let i = 0; i < points.length; i++)
            loop = Math.max(loop, Math.abs(points[i] - start[i]));
        const vals = (k) =>
          meshes
            .filter((o) => o.morphTargetDictionary?.[k] != null)
            .map((o) => o.morphTargetInfluences[o.morphTargetDictionary[k]]);
        const [sm, sq] = ["Smile", "Squint"].map((k) => {
          const v = vals(k);
          check(
            Math.max(...v) - Math.min(...v) < 1e-6 &&
              v[0] >= -1e-6 &&
              v[0] <= 1.00001,
            k,
          );
          return v[0];
        });
        check(points.every(Number.isFinite), "vertices");
        const hand = sk.getBoneByName("HandL").getWorldPosition(vec).toArray();
        frames.push({ f, hand, sm, sq });
        const id = name + "-" + f;
        draw(
          {
            Idle: [0, 32],
            Walk: [6, 12],
            Wave: [6, 15, 21, 24],
            Grip: [0, 10, 20],
            Expressions: [18, 30, 38],
            Nod: [18],
          }[name].includes(f)
            ? id
            : null,
        );
        if (name === "Expressions" && [18, 30, 38].includes(f))
          draw(id + "face", 0, 0.68, 0.62, 0.55);
        if (name === "Grip" && [0, 10, 20].includes(f))
          draw(id + "hand", hand[0] - 0.085, hand[1], 0.44, 0.55);
        if ((name === "Walk" && f === 6) || (name === "Wave" && f === 24))
          draw(id + "waist", 0, 0.28, 0.55, 1.15);
        if (!f) continue;
        // Compare sampled vertices against their matching full-resolution start indices
        let a = 0,
          b = 0;
        for (const o of meshes) {
          for (
            let i = 0;
            i < o.geometry.attributes.position.count;
            i += f === n ? 1 : 31
          ) {
            for (let k = 0; k < 3; k++)
              peak = Math.max(
                peak,
                Math.abs(points[a++] - start[b + i * 3 + k]),
              );
          }
          b += 3 * o.geometry.attributes.position.count;
        }
      }
      check(
        loop < 1e-5 && peak > 0.0001,
        name + JSON.stringify({ loop, peak }),
      );
      if (name === "Expressions")
        check(
          Math.abs(frames[30].sm - 0.5) + Math.abs(frames[30].sq - 0.5) <
            1e-5 &&
            frames[18].sq > 0.99 &&
            frames[38].sm > 0.99,
          "blend",
        );
      results[name] = { loop, peak, frames };
      action.stop();
    }
    return {
      shots,
      vertices,
      error,
      bones,
      morph,
      colorCount,
      materials: [...materials],
      three: T.REVISION,
      results,
    };
  });
  fs.mkdirSync("shots", { recursive: true });
  for (const [id, b] of Object.entries(shots))
    fs.writeFileSync("shots/" + id + ".png", Buffer.from(b, "base64"));
  fs.writeFileSync(
    "browser.json",
    JSON.stringify(
      { sha, rawError, chrome: browser.version(), log, ...data },
      null,
      2,
    ),
  );
  console.log(data.vertices, data.error, data.morph, log);
  if (log.some((x) => !x.includes("GPU stall"))) process.exitCode = 1;
} finally {
  await browser.close();
}
