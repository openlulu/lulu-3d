# Lulu V3 · 全身绑定版

[打开动作放映室](https://openlulu.github.io/lulu-3d/) · [下载 GLB](https://github.com/openlulu/lulu-3d/raw/main/site/assets/lulu.glb) · [表情](docs/expressions.png) · [四视图](docs/views.png)

![待机、原地走路、挥手和点头](docs/motion.png)

## 模型

保留 V3 橘子装的网格和 Squint、Smile 两组面部变形。21 个关节共用一套蒙皮，Y 轴向上、Z 轴向前。Root 下挂 Hips，躯干依次连接 Spine、Chest、Neck、Head。双臂由上臂、前臂和手掌组成，双腿由大腿、小腿和脚组成。耳朵和橘子跟随头部。手指随掌运动，无独立指骨。

| 动作 | 时长 | 用途 |
|---|---:|---|
| Idle | 3.2 秒 | 呼吸、转头和耳朵轻动 |
| Walk | 1.2 秒 | 原地循环，交替抬脚，根节点不前移 |
| Wave | 2.4 秒 | 抬臂、屈肘、摆手 |
| Nod | 1.8 秒 | 头颈点动，橘子跟随 |
| Expressions | 3 秒 | 0、1、2 秒分别为自然、半眯眼和露齿笑 |

## 工程与验证

从项目根目录执行，使用 Python 3.12 和 Node.js 22。

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
npm ci
npm run build
npm test
npm run offline
```

- src 包含几何生成和骨骼权重算法。site 包含网页、模型、封面及本地查看器依赖，根目录 index.html 为站点入口。
- tests/model.mjs 使用 glTF Validator 与 Three.js 检查绑定姿势、权重归一化、表情、循环动作、足底接地和站点资源路径。每段取 61 帧。tests/fit.mjs 复核裤身比例、脚距和动态穿插，tests/seam.mjs 对待机、行走和挥手各取 121 个时刻检查腰边接缝与布腹间距。测试不覆盖任意自定义姿态下的穿模。
- tools 包含离线打包与渲染工具。离线页为 dist/Lulu.html。另装 mitsuba 后可执行 `BAKE=dist npm test`，再用 `python tools/render.py 720 0.3 32 dist/wave.png 0 dist/Wave.bin` 渲染动作样帧。
- docs 保存对照图与历史文件。造型依据 Lulu Media 原片与 Lulu 6.7，背面及足底部分形状为估计。

## 发布

GitHub Pages 从 main 根目录自动发布。提交前应重建并提交 site/assets/lulu.glb，Pages 直接使用该文件。站点与模型均采用相对路径。

本地完整校验使用 `sh ci/check.sh`。GitHub Actions 工作流位于 `.github/workflows/ci.yml`，在推送到 main、提交拉取请求或手动触发时校验已提交的模型，重建并再次测试，随后上传 Lulu-offline 离线包。Pages 独立从 main 根目录发布，部署不以测试成功为前提。
