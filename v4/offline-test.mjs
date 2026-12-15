import { chromium } from "playwright-core";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const browser = await chromium.launch({channel:"chrome", args:["--enable-unsafe-swiftshader"]});
try {
  const page = await browser.newPage({offline:true});
  const errors = [];
  page.on("pageerror", e => errors.push(String(e)));
  page.on("request", r => { if (/^https?:/.test(r.url())) errors.push(r.url()); });
  await page.goto(new URL("Lulu-V4.html", import.meta.url).href);
  await page.waitForFunction(() => document.querySelector("#v").loaded);
  const data = await page.locator("#v").getAttribute("src");
  assert.deepEqual(Buffer.from(data.split(",")[1],"base64"), await readFile("Lulu44.glb"));
  for (const clip of ["Idle","Walk","Wave","Nod","Expressions","Grip"]) {
    await page.click('[data-clip="'+clip+'"]');
    await page.waitForFunction(name => {
      const v = document.querySelector("#v");
      return v.animationName === name && v.availableAnimations.includes(name) && v.currentTime > .25;
    }, clip);
  }
  await page.click("#toggle");
  assert.ok(await page.locator("#v").evaluate(v => v.paused));
  await page.screenshot({path:"offline.png"});
  assert.deepEqual(errors, []);
  console.log("离线六段播放与暂停通过");
} finally {
  await browser.close();
}
