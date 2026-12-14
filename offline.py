from pathlib import Path
from base64 import b64encode

html = Path("index.html").read_text()
for name, mime in [("lulu.glb", "model/gltf-binary"), ("preview.png", "image/png")]:
    html = html.replace(
        '="' + name + '"',
        '="data:'
        + mime
        + ";base64,"
        + b64encode(Path(name).read_bytes()).decode()
        + '"',
    ).replace(
        'download="data:'
        + mime
        + ";base64,"
        + b64encode(Path(name).read_bytes()).decode()
        + '"',
        'download="' + name + '"',
    )
js = Path("viewer.js").read_text().replace("</script>", r"<\/script>")
Path("查看噜噜.html").write_text(html.replace('src="viewer.js">', ">\n" + js + "\n"))
