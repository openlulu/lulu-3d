"""沿用 V3 的播放器与许可证，生成可直接打开的单文件。"""
from pathlib import Path
from base64 import b64encode

root = Path(__file__).resolve().parents[1]
html = (root / "index.html").read_text()
html = (html.replace("V3", "V4").replace("Lulu ·", "Lulu V4 ·")
        .replace("21 根骨骼", "37 根骨骼").replace("5 段动画", "6 段动画")
        .replace('download="lulu.glb"', 'download="Lulu44.glb"')
        .replace("表情变化</button>", '表情变化</button><button data-clip="Grip">抓握</button>')
        .replace('lulu-3d"', 'lulu-3d/tree/lulu-v4/v4"')
        .replace('          poster="site/assets/preview.png"\n', ''))
html = html.replace("site/assets/lulu.glb", "data:model/gltf-binary;base64," +
                    b64encode(Path("Lulu44.glb").read_bytes()).decode())
for file in ("vendor/viewer.js", "app.js"):
    script = (root / "site" / file).read_text().replace("</script>", r"<\/script>")
    html = html.replace(f'src="site/{file}">', f">\n{script}\n")
css = (root / "site/style.css").read_text()
html = html.replace('<link rel="stylesheet" href="site/style.css" />', f"<style>{css}</style>")
license_text = (root / "site/vendor/viewer-LICENSE.txt").read_text().replace("--", "—")
Path("Lulu-V4.html").write_text(html + f"\n<!--\n{license_text} -->\n")
