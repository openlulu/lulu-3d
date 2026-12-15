// Adapted from CHAR-31 seam.mjs. C/D rim geometry in bind coordinates.
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { LoopOnce, AnimationMixer, Vector3, Ray } from "three";

import assert from "node:assert/strict";
export async function seamTest(bytes) {
  const { scene, animations } = await new GLTFLoader().parseAsync(
    bytes.buffer,
    "",
  );
  const mixer = new AnimationMixer(scene);
  const parts = ["shorts", "waist", "belly"].map((name) => {
    const m = scene.getObjectByName(name),
      g = m.geometry,
      ps = Array.from({ length: g.attributes.position.count }, (_, i) =>
        new Vector3().fromBufferAttribute(g.attributes.position, i),
      );
    const ids = ps.flatMap((p, i) => (p.y > 0.73 && p.y < 0.89 ? [i] : []));
    const faces = [];
    for (let i = 0; i < g.index.count; i += 3) {
      const f = Array.from(g.index.array.slice(i, i + 3), (j) => ps[j]);
      if (f.every((p) => p.y > 0.73 && p.y < 0.89)) faces.push(f);
    }
    return { m, ids, ps, faces };
  });
  const map = new Map(
    parts[0].ids.map((i) => [parts[0].ps[i].toArray().join(), parts[0].ps[i]]),
  );
  const pairs = parts[1].ps.flatMap((p) =>
    map.has(p.toArray().join()) ? [[p, map.get(p.toArray().join())]] : [],
  );
  assert.equal(pairs.length, 493);
  const rays = Array.from({ length: 72 }, (_, i) => {
    const a = (i * Math.PI) / 36,
      x = Math.sin(a),
      z = Math.cos(a),
      r = 1 / Math.hypot(x / 0.78, z / 0.59);
    const y = 0.818 + 0.025 * ((r * x) / 0.79) ** 2 - 0.016;
    const ray = new Ray(new Vector3(0, y, -0.038), new Vector3(x, 0, z));
    return {
      ray,
      sets: parts.map(({ faces }) =>
        faces.filter((f) =>
          f.some(
            (p) =>
              Math.abs(p.y - y) < 0.035 &&
              // No radial cutoff: D changed depth along Z.
              Math.abs(p.x * z - (p.z + 0.038) * x) < 0.07,
          ),
        ),
      ),
    };
  });
  const hit = new Vector3();
  for (const clip of animations.filter((c) =>
    ["Idle", "Walk", "Wave"].includes(c.name),
  )) {
    mixer.clipAction(clip).setLoop(LoopOnce, 1).play().clampWhenFinished = true;
    for (const q of rays) delete q.prev;
    let min = Infinity,
      max = 0,
      jump = 0,
      gap = 0;
    for (let f = 0; f <= 120; f++) {
      mixer.setTime((clip.duration * f) / 120);
      scene.updateMatrixWorld(true);
      for (const { m, ps, ids } of parts)
        for (const i of ids) m.getVertexPosition(i, ps[i]);
      if (process.env.FAULT === "seam" && f === 30) pairs[0][0].x += 0.001;
      for (const [a, b] of pairs) gap = Math.max(gap, a.distanceTo(b));
      let low = Infinity,
        high = 0;
      for (const q of rays) {
        const [s, w, b] = q.sets.map((set) => {
          let d = 0;
          for (const t of set)
            if (q.ray.intersectTriangle(...t, false, hit))
              d = Math.max(d, hit.distanceTo(q.ray.origin));
          return d;
        });
        const delta = Math.max(s, w) - b;
        const measured = process.env.FAULT === "gap" && f === 30 && q === rays[0]
          ? delta + 0.03 : delta;
        assert(b > 0.5 && measured > 0 && measured < 0.03,
          JSON.stringify({ clip: clip.name, f, measured }));
        low = Math.min(low, delta);
        high = Math.max(high, delta);
        min = Math.min(min, delta);
        max = Math.max(max, delta);
        jump = Math.max(jump, Math.abs(delta - (q.prev ?? delta)));
        q.prev = delta;
      }
      if (process.env.REPORT)
        console.log([clip.name, f, low, high, gap, jump].join(","));
    }
    console.log(clip.name, { pairs: pairs.length, gap, min, max, jump });
    assert(gap < 1e-6 && jump < 0.001);
    mixer.stopAllAction();
  }
}
