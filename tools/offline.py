from pathlib import Path
from base64 import b64encode


def read(path):
    return Path("site", path).read_text()


html = Path("index.html").read_text()
for name, mime in [("lulu.glb", "model/gltf-binary"), ("preview.png", "image/png")]:
    path = Path("site/assets", name)
    html = html.replace(
        str(path), "data:" + mime + ";base64," + b64encode(path.read_bytes()).decode()
    )
for file in ["vendor/viewer.js", "app.js"]:
    html = html.replace(
        'src="site/' + file + '">',
        ">\n" + read(file).replace("</script>", r"<\/script>") + "\n",
    )
html = html.replace(
    '<link rel="stylesheet" href="site/style.css" />',
    "<style>" + read("style.css") + "</style>",
)
Path("dist").mkdir(exist_ok=True)
Path("dist/Lulu.html").write_text(html)
