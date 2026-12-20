"""Build the web deployment and/or the offline edition with Python 3.9+."""

import argparse
import base64
import gzip
import json
from pathlib import Path
import shutil
import zipfile


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SCRIPTS = ("lib/three.min.js", "ui.js", "world.js")
MODELS = ("city", "monuments")
HTML = "WindwardCitadel.html"
ARCHIVE = "WindwardCitadel-v1.1.0.zip"
GUIDE = """麦风里 · 风起环城  v1.1.0
作者 aib-abc

解压全部文件，使用新版 Chrome 或 Edge 打开 WindwardCitadel.html。
场景和音频均已内嵌，无需联网、安装程序或启动服务器。
若加载失败，请确认浏览器支持 WebGL 和 DecompressionStream，并启用硬件加速。

WASD 或方向键移动，Shift 加速。拖动鼠标或按 IJKL 环视，滚轮缩放。
F 切换步行和飞行，飞行时按 E 或空格上升，按 Q 下降。
G 选择地点，R 回到起点。T 开始 48 秒巡游，轻点画面或按 Esc 接管镜头。1、2、3 分别切换晴昼、落日、星夜。
M 开关环境声，默认静音。H 隐藏或恢复界面，轻点画面也可恢复。
点击相机保存截图，点击问号查看指南或切换画质。
触屏可用左右摇杆移动和环视，双指捏合缩放，飞行时使用右侧升降键。

代码许可与素材归属请参阅随附的 LICENSE 和 NOTICE.md。
"""


def replace_once(source, tag, replacement):
    """Fail loudly if the page structure changes instead of creating a broken file."""
    if source.count(tag) != 1:
        raise ValueError(f"Expected one occurrence of {tag} in web/index.html")
    return source.replace(tag, replacement, 1)


def make_site(out, page, models):
    # Only ship public runtime files. Keep local build files and caches out.
    out.mkdir(parents=True, exist_ok=True)
    for name in (*SCRIPTS, "ui.css", "assets/bells.mp3"):
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(WEB / name, target)
    for name, data in models.items():
        (out / "assets" / f"{name}.bin").write_bytes(data)
    page = replace_once(page, "</head>", "<script>window.packed=true;</script>\n</head>")
    (out / "index.html").write_bytes(page.encode("utf-8"))
    print("Site:", out / "index.html")


def offline_page(page, models):
    page = replace_once(page, '<link rel="stylesheet" href="ui.css">', "")
    css = (WEB / "ui.css").read_text(encoding="utf-8-sig")
    assets = dict(models, bells=(WEB / "assets/bells.mp3").read_bytes())
    encoded = {key: base64.b64encode(data).decode("ascii") for key, data in assets.items()}
    packed = json.dumps(encoded, separators=(",", ":"))
    inline = [f"<style>\n{css}\n</style>", f"<script>window.bundled={packed};</script>"]
    for name in SCRIPTS:
        page = replace_once(page, f'<script defer src="{name}"></script>', "")
        script = (WEB / name).read_text(encoding="utf-8-sig")
        if "</script" in script.lower():
            raise ValueError(f"Unsafe closing script tag in {name}")
        inline.append(f"<script>\n{script}\n</script>")
    return replace_once(page, "</body>", "\n".join(inline) + "\n</body>").encode("utf-8")


def make_release(out, page, models):
    # Read both notices before writing any release files.
    notices = {name: (ROOT / name).read_bytes() for name in ("LICENSE", "NOTICE.md")}
    document = offline_page(page, models)
    out.mkdir(parents=True, exist_ok=True)
    (out / HTML).write_bytes(document)
    files = {HTML: document, "使用说明.txt": GUIDE.encode("utf-8-sig"), **notices}
    with zipfile.ZipFile(out / ARCHIVE, "w") as archive:
        for name, data in files.items():
            # Stable timestamps, no local paths or filesystem metadata.
            entry = zipfile.ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    print("Offline:", out / HTML)
    print("Release:", out / ARCHIVE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, metavar="DIR", help="web deployment directory")
    parser.add_argument("--release", type=Path, metavar="DIR", help="offline HTML and ZIP directory")
    args = parser.parse_args()
    if not (args.site or args.release):
        parser.error("pass --site DIR, --release DIR or both")
    if args.site and args.site.resolve() == WEB.resolve():
        parser.error("--site cannot overwrite the web source directory")
    page = (WEB / "index.html").read_text(encoding="utf-8-sig")
    models = {
        name: gzip.compress((WEB / "assets" / f"{name}.glb").read_bytes(), mtime=0)
        for name in MODELS
    }
    if args.site:
        make_site(args.site, page, models)
    if args.release:
        make_release(args.release, page, models)


if __name__ == "__main__":
    main()
