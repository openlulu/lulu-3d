import { seamTest } from "./seam.mjs";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { fit } from "./fit.mjs";
import { createHash } from "node:crypto";
import { AnimationMixer, LoopOnce, Vector3 } from "three";
import fs from "node:fs";
import assert from "node:assert/strict";
import validator from "gltf-validator";

const bytes = new Uint8Array(
  fs.readFileSync(process.argv[2] || "site/assets/lulu.glb"),
);
const { issues } = await validator.validateBytes(bytes);
assert.equal(
  issues.numErrors + issues.numWarnings,
  0,
  JSON.stringify(issues.messages.slice(0, 3)),
);
const { scene, animations } = await new GLTFLoader().parseAsync(
  bytes.buffer,
  "",
);
const meshes = scene.children.filter((o) => o.isSkinnedMesh);
assert.equal(meshes.length, scene.children.length - 1);
assert.equal(meshes[0].skeleton.bones.length, 21);
console.log({ errors: issues.numErrors, warnings: issues.numWarnings, joints: meshes[0].skeleton.bones.length });
const point = new Vector3();
scene.updateMatrixWorld(true);
for (const mesh of meshes) {
  const { position, skinWeight } = mesh.geometry.attributes;
  for (let i = 0; i < position.count; i++) {
    const w = skinWeight.array.subarray(i * 4, i * 4 + 4);
    assert.ok(Math.abs(w.reduce((a, b) => a + b) - 1) < 1e-5);
    const p = point.fromBufferAttribute(position, i);
    assert.ok(mesh.getVertexPosition(i, new Vector3()).distanceTo(p) < 1e-5);
  }
}
assert.deepEqual(
  animations.map((a) => a.name),
  ["Expressions", "Idle", "Walk", "Wave", "Nod"],
);
const mixer = new AnimationMixer(scene);
const feet = meshes.filter((m) => m.name.startsWith("foot"));
const audit = fit(meshes, createHash("sha256").update(bytes).digest("hex"), !process.argv[2]);
for (const clip of animations) {
  const action = mixer.clipAction(clip).setLoop(LoopOnce, 1).play();
  action.clampWhenFinished = true;
  let maxLift = 0,
    minFloor = Infinity;
  const rest = new Map();
  let maxMove = 0;
  for (let frame = 0; frame <= 60; frame++) {
    mixer.setTime((frame * clip.duration) / 60);
    scene.updateMatrixWorld(true);
    for (const m of meshes) {
      const p = m.getVertexPosition(0, new Vector3());
      if (!frame) rest.set(m, p);
      const d = p.distanceTo(rest.get(m));
      if (frame === 60) assert.ok(d < 1e-4);
      maxMove = Math.max(maxMove, d);
      if (
        clip.name === "Expressions" &&
        m.morphTargetInfluences &&
        frame % 20 === 0
      )
        assert.deepEqual(m.morphTargetInfluences, [
          +(frame === 20),
          +(frame === 40),
        ]);
    }
    const floors = feet.map((m) => {
      let low = Infinity;
      for (let j = 0; j < m.geometry.attributes.position.count; j++)
        low = Math.min(low, m.getVertexPosition(j, point).y);
      return low;
    });
    assert.ok(Math.abs(Math.min(...floors)) < 0.002);
    audit.sample(clip.name, frame, floors);
    minFloor = Math.min(minFloor, ...floors);
    maxLift = Math.max(maxLift, ...floors);
    if (
      process.env.BAKE &&
      { Wave: 32, Walk: 5, Nod: 15, Idle: 30 }[clip.name] === frame
    ) {
      const stream = fs.openSync(
        process.env.BAKE + "/" + clip.name + ".bin",
        "w",
      );
      for (const m of meshes) {
        const out = new Float32Array(
          m.geometry.attributes.position.array.length,
        );
        for (let j = 0; j < out.length / 3; j++)
          m.getVertexPosition(j, point).toArray(out, j * 3);
        fs.writeSync(stream, out);
      }
      fs.closeSync(stream);
    }
  }
  action.stop();
  assert.ok(maxMove > 0.01);
  if (clip.name === "Walk") assert.ok(maxLift > 0.1);
  console.log(clip.name, { minFloor, maxLift, maxMove });
}
audit.finish();
if (audit.thin || process.env.THIN === "1")
  await seamTest(bytes);
const html = fs.readFileSync("index.html", "utf8");
for (const [, file] of html.matchAll(/(?:src|href|poster)="(site\/[^"]+)"/g))
  assert.ok(fs.existsSync(file), file);
for (const clip of animations)
  assert.ok(html.includes('data-clip="' + clip.name + '"'));
