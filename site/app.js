const v = document.querySelector("#v"),
  toggle = document.querySelector("#toggle");
const bar = document.querySelector("#progress"),
  status = document.querySelector("#status");
const clips = [...document.querySelectorAll("[data-clip]")];
function label() {
  toggle.textContent = v.paused ? "播放" : "暂停";
}
function choose(b, play = true) {
  v.animationName = b.dataset.clip;
  v.currentTime = 0;
  if (play) v.play();
  else v.pause();
  clips.forEach((c) => c.setAttribute("aria-pressed", String(b === c)));
  status.textContent = b.textContent + "　·　" + v.duration.toFixed(1) + " 秒";
  label();
}
function loaded() {
  if (!v.loaded) return;
  toggle.disabled = false;
  choose(clips[0], !matchMedia("(prefers-reduced-motion: reduce)").matches);
}
v.addEventListener("load", loaded);
if (v.loaded) loaded();
v.addEventListener(
  "error",
  () => (status.textContent = "加载失败，请刷新或下载 GLB。"),
);
clips.forEach(
  (b) =>
    (b.onclick = () => {
      if (v.loaded) choose(b);
    }),
);
toggle.onclick = () => {
  if (v.paused) v.play();
  else v.pause();
  label();
};
bar.oninput = () => {
  if (v.loaded) {
    v.pause();
    v.currentTime = v.duration * bar.value;
    label();
  }
};
function update() {
  if (v.loaded && !v.paused && v.duration)
    bar.value = v.currentTime / v.duration;
  requestAnimationFrame(update);
}
update();
document.querySelectorAll("[data-angle]").forEach(
  (b) =>
    (b.onclick = () => {
      v.cameraOrbit = b.dataset.angle + "deg 87deg 110%";
      v.cameraTarget = "auto auto auto";
      v.fieldOfView = "auto";
    }),
);
