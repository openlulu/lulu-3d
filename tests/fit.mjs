import { Ray, Triangle, Vector3 } from "three";
import assert from "node:assert/strict";

const range = (ps, k = "x") => {
  let min = Infinity,
    max = -Infinity;
  for (const p of ps) {
    min = Math.min(min, p[k]);
    max = Math.max(max, p[k]);
  }
  assert.ok(max > min);
  return { min, max, width: max - min };
};
const vertices = (m) =>
  Array.from({ length: m.geometry.attributes.position.count }, (_, i) =>
    m.getVertexPosition(i, new Vector3()).applyMatrix4(m.matrixWorld),
  );

// Preserve the bind-pose classification as the leg rotates.
function surface(mesh, below) {
  const ps = vertices(mesh),
    idx = mesh.geometry.index.array,
    faces = [],
    n = new Vector3();
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i],
      b = idx[i + 1],
      c = idx[i + 2];
    Triangle.getNormal(ps[a], ps[b], ps[c], n);
    const cap =
      mesh.name === "shorts" &&
      n.y < -0.8 &&
      [a, b, c].every((i) => below(ps[i]));
    faces.push({ a, b, c, cap });
  }
  return { mesh, ps, faces };
}

// Index both projections. X rays recover lateral overflow outside the Z silhouette.
function envelope(surfaces, H) {
  const bin = (x) => Math.floor((x * 80) / H);
  const grids = { x: new Map(), z: new Map() };
  const triangles = [];
  for (const { mesh, faces } of surfaces) {
    const ps = vertices(mesh);
    for (const { a, b, c, cap } of faces) {
      const t = new Triangle(ps[a], ps[b], ps[c]);
      t.cap = cap;
      triangles.push(t);
      for (const k of ["x", "z"]) {
        const grid = grids[k];
        const end = bin(Math.max(t.a[k], t.b[k], t.c[k]));
        const top = bin(Math.max(t.a.y, t.b.y, t.c.y));
        for (let i = bin(Math.min(t.a[k], t.b[k], t.c[k])); i <= end; i++)
          for (let j = bin(Math.min(t.a.y, t.b.y, t.c.y)); j <= top; j++) {
            const key = i * 10000 + j;
            if (!grid.has(key)) grid.set(key, []);
            grid.get(key).push(t);
          }
      }
    }
  }
  const ray = new Ray(),
    hit = new Vector3();
  function cast(p, k, d) {
    ray.origin.copy(p);
    ray.origin[d] = -2 * H;
    ray.direction.set(0, 0, 0);
    ray.direction[d] = 1;
    let lo = Infinity,
      hi = -Infinity,
      left,
      right;
    for (const t of grids[k].get(bin(p[k]) * 10000 + bin(p.y)) || []) {
      if (!ray.intersectTriangle(t.a, t.b, t.c, false, hit)) continue;
      if (hit[d] < lo) {
        lo = hit[d];
        left = t;
      }
      if (hit[d] > hi) {
        hi = hit[d];
        right = t;
      }
    }
    if (!left) return null;
    return {
      depth: Math.max(lo - p[d], p[d] - hi) / H,
      cap: (lo - p[d] > p[d] - hi ? left : right).cap,
    };
  }
  return (p) => {
    const z = cast(p, "x", "z");
    if (z) return z;
    const x = cast(p, "z", "x");
    if (x && x.depth > 0) return { ...x, missing: true };
    // Outside both silhouettes or in a gap between legs.
    let dist = Infinity,
      cap = false;
    for (const t of triangles) {
      const d = t.closestPointToPoint(p, hit).distanceToSquared(p);
      if (d < dist) {
        dist = d;
        cap = t.cap;
      }
    }
    return { depth: Math.sqrt(dist) / H, cap, missing: true };
  };
}

export function fit(meshes, sha, siteModel) {
  const part = (name) => meshes.find((m) => m.name === name);
  const H = range(vertices(part("Lulu"))).width;

  const legs = [part("foot-1"), part("foot1")];
  // Match the seam in src/build.py. Override all three parameters for a new cut.
  const thin =
    siteModel || // 跨平台重建的浮点字节可能变化，站点模型始终执行薄腰断言。
    sha ===
      "3f60f28caae58b9695bc050516085b18f4e3fbaba7b4fd097905ea70944f1b36" ||
    sha === "4ce9eb6316612dd11b57df6d0684811731765fb0a9a71263abdedbe4cbe69b5c";
  const B = thin || sha === "cc5bef3e53b3005f13e61753e07738e656d7d729aea73e0ce9970eab6c8e712c";
  const oldCut = [
    "0a5e4985a8ff4cc9ee643aaa9b1cbf91d606e3bba82499b7f6eeb94977db4669",
    "d949add6242a3e37cae5ed0febf1a37015f1accb275a894484071302cb6a6184",
  ].includes(sha);
  assert.ok(
    B || oldCut || process.env.CUFF,
    "New GLB: supply CUFF=y,slope,center from src/build.py",
  );
  const seam =
    process.env.CUFF?.split(",").map(Number) ??
    (B ? [0.257, 0.17, 0.597] : [0.249, 0.1, 0.554]);
  const [y, slope, center] = seam;
  assert.ok(seam.length === 3 && seam.every(Number.isFinite));
  const shorts = surface(
      part("shorts"),
      (p) => p.y < y - slope * (Math.abs(p.x) - center),
    ),
    waist = surface(part("waist"));
  assert.ok(shorts.faces.some((t) => t.cap));
  const band = shorts.ps.filter(
    (p) => Math.abs(p.y - y + slope * (Math.abs(p.x) - center)) < 0.008,
  );
  const ratio = {
    waist: range(waist.ps).width / H,
    shorts: range(shorts.ps).width / H,
    cuff: range(band).width / H,
    gap: (range(vertices(legs[1])).min - range(vertices(legs[0])).max) / H,
  };
  if (thin) assert.ok(Math.abs(ratio.waist - 0.741278) < 0.001, "waist");
  if (B)
    for (const [k, v] of Object.entries({
      shorts: 0.832883,
      cuff: 0.762881,
      gap: 0.337385,
    }))
      assert.ok(Math.abs(ratio[k] - v) < 0.001, k);
  const belt = range(waist.ps, "y"),
    line = (belt.min + belt.max) / 2;
  console.log({ sha, H, seam, ratio, line });
  for (const [k, v] of Object.entries({
    waist: 0.815287,
    shorts: 0.8703,
    cuff: 0.776447,
  }))
    assert.ok(ratio[k] <= v + 0.001, k);
  // Belt centre marks the garment seam. Above it the torso may be exposed.
  const probes = [...legs, part("belly")].map((m) => {
    const rest = vertices(m),
      belly = m.name === "belly";
    const ids = rest.flatMap((p, i) =>
      (belly ? p.y <= line : p.y > 0.31) ? [i] : [],
    );
    assert.ok(ids.length && (!belly || ids.some((i) => rest[i].y > 0.77)));
    return { m, rest, ids, belly };
  });
  const rows = [];
  function sample(clip, frame, floors) {
    if (!["Walk", "Idle", "Wave"].includes(clip) || frame === 60) return;
    if (clip === "Walk") {
      for (const [i, leg] of legs.entries()) {
        const floor =
          floors[meshes.filter((m) => m.name.startsWith("foot")).indexOf(leg)];
        const expected =
          0.109 *
          Math.max(0, (2 * i - 1) * Math.cos((frame * Math.PI) / 30)) ** 2;
        assert.ok(
          Math.abs(floor - expected) < 0.005,
          JSON.stringify({ frame, leg: leg.name, floor, expected }),
        );
      }
    }
    const check = envelope([shorts, waist], H);
    const hem = Math.min(...vertices(shorts.mesh).map((p) => p.y));
    assert.ok(hem > 0, JSON.stringify({ clip, frame, hem }));
    for (const { m, rest, ids, belly } of probes) {
      if (!belly && clip !== "Walk") continue;
      const row = {
        clip,
        frame,
        mesh: m.name,
        hem,
        floors,
        total: ids.length,
        bad: 0,
        cap: 0,
        missing: 0,
        peak: 0,
        move: 0,
      };
      for (const i of ids) {
        const p = m
          .getVertexPosition(i, new Vector3())
          .applyMatrix4(m.matrixWorld);
        row.move = Math.max(row.move, p.distanceTo(rest[i]));
        // Negative controls affect probes only, never the asset.
        if (frame === 0 && clip === "Walk") {
          if (process.env.FAULT === "foot" && m.name === "foot1") p.z += 0.45;
          if (process.env.FAULT === "waist" && belly && rest[i].y >= 0.76)
            p.x /= 0.85;
        }
        const { depth, cap, missing } = check(p);
        assert.ok(Number.isFinite(depth));
        if (!belly && cap) {
          if (depth > 0.003) row.cap++;
          continue;
        }
        if (missing) row.missing++;
        if (depth > 0.003 || missing) row.bad++;
        if (depth > row.peak) {
          row.peak = depth;
          row.vertex = i;
        }
      }
      row.fail =
        row.missing > 2 || row.bad / row.total > 0.005 || row.peak > 0.01;
      rows.push(row);
    }
  }
  function finish() {
    if (process.env.REPORT) console.log(JSON.stringify(rows));
    for (const key of new Set(rows.map((r) => r.clip + r.mesh))) {
      const group = rows.filter((r) => r.clip + r.mesh === key);
      assert.equal(group.length, 60);
      const worst = (k) => group.reduce((a, b) => (a[k] >= b[k] ? a : b));
      console.log(
        key,
        JSON.stringify({
          total: group[0].total,
          cap: group.reduce((n, r) => n + r.cap, 0),
          minHem: Math.min(...group.map((r) => r.hem)),
          move: worst("move").move,
          ...Object.fromEntries(
            ["bad", "peak", "missing"].map((k) => [
              k,
              [worst(k)[k], worst(k).frame],
            ]),
          ),
        }),
      );
    }
    const failed = rows.filter((r) => r.fail);
    assert.equal(failed.length, 0, JSON.stringify(failed));
  }
  return { sample, finish, thin };
}
