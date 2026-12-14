# 水豚噜噜 · 橘子装

静态研究稿，基于 lulu-media 的 20 期历史样本。重点参考 7681641545045695601 中走路转身的头身比例、耳位和短裤，7692035836686442097 的眼睛近景。背部、足底、细节深度与材质均为估计。未绑定骨骼，未复原不同服装和表情。

直接查看 lulu.glb。启动 python3 -m http.server 8000 后打开本地 8000 端口，或在 GitHub Pages 选择 main 根目录。预览器使用 Google model-viewer，许可见 viewer-LICENSE.txt。

重建需要 Python、NumPy、Node.js。运行 python3 build.py，调用 Sculta 0.4.7 生成 lulu.sculta 和基础网格，再对头部、身体和短裤塑形、重算法线并写入口鼻渐变。单独执行 sculta 文件仅得到基础形体。更新造型后需另行渲染封面。
