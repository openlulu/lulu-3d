# 水豚噜噜 · 橘子装 V2

![四个视角](views.png)

下载完整压缩包后双击「查看噜噜.html」可离线旋转、缩放。也可将 lulu.glb 导入 Blender。网站部署使用 index.html、viewer.js、viewer-LICENSE.txt、preview.png 和 lulu.glb。

## 造型参考

从 Lulu Media 本地 22 条视频抽帧筛选，优先采用 2026 年 9 月 25 日的正面站姿、9 月 4 日的转身和手部特写、9 月 11 日与 10 月 2 日的眼部近景。参考 Lulu 6.7 的分层截面和贴面五官设计，按原片调整脸宽、眼距和下巴弧度，保留橘子短梗和单点眼神光。

头部由 14 个高度截面控制，分别调整半宽、前缘和后缘。口鼻使用顶点颜色渐变。眼睛和微笑沿脸部曲面铺设。手臂、指尖和短裤采用隐式曲面，裤袋线由顶点色绘制。

这是静态分件造型，未绑定骨骼或表情控制器。足底和被遮挡区域为估计，灯光和地面只用于展示图。

## 重建

在本目录使用 Python 3.12，安装 numpy、scipy、scikit-image 后运行 `python build.py`。修改后运行 `python offline.py` 生成离线页。重新渲染需另装 mitsuba，运行 `python render.py 980 0.36 64 preview.png`。参数依次为图像边长、水平弧度、每像素采样数与输出路径。展示图另做降噪和缩放。

v1.sculta 仅保留旧版基础形体。V2 使用 Python 直接构造网格并写入 GLB。
