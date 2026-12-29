#!/usr/bin/env python3
"""一次性脚本：给首页补 OG/Twitter 大图标签，并用真实首屏渲染生成 1200×630 分享封面。"""
import os
import pathlib
import shutil
import subprocess
import sys

IMG = "https://neurotracee.github.io/heart-health-public/og-cover.jpg"
ALT = "冠心病和心梗的差别：一个血管慢慢变窄，一个斑块破裂后血栓突然堵死"

META_LINES = [
    '<meta property="og:image" content="%s">' % IMG,
    '<meta property="og:image:type" content="image/jpeg">',
    '<meta property="og:image:width" content="1200">',
    '<meta property="og:image:height" content="630">',
    '<meta property="og:image:alt" content="%s">' % ALT,
    '<meta name="twitter:card" content="summary_large_image">',
    '<meta name="twitter:image" content="%s">' % IMG,
    '<meta name="twitter:image:alt" content="%s">' % ALT,
]

COVER_STYLE = (
    "<style>.topbar{display:none!important}"
    ".hero{padding-top:26px!important}"
    "html{zoom:.78}</style></head>"
)


def patch_html() -> str:
    p = pathlib.Path("index.html")
    d = p.read_text(encoding="utf-8")

    tw = '<meta name="twitter:card" content="summary">'
    if d.count(tw) != 1:
        sys.exit("unexpected twitter:card count: %d" % d.count(tw))
    d = d.replace(tw, "\n".join(META_LINES))

    old = '"dateModified": "2026-12-27",'
    if d.count(old) != 1:
        sys.exit("dateModified anchor not found")
    d = d.replace(old, '"dateModified": "2026-12-29",\n  "image": "%s",' % IMG)

    p.write_text(d, encoding="utf-8")
    return d


def patch_sitemap() -> None:
    p = pathlib.Path("sitemap.xml")
    s = p.read_text(encoding="utf-8")
    s = s.replace("<lastmod>2026-12-27</lastmod>", "<lastmod>2026-12-29</lastmod>")
    p.write_text(s, encoding="utf-8")


def render_cover(html: str) -> None:
    build = pathlib.Path(".ogbuild.html")
    build.write_text(html.replace("</head>", COVER_STYLE), encoding="utf-8")

    chrome = os.environ.get("CHROME_BIN") or shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        sys.exit("no chrome binary found")

    png = "og-cover.png"
    cmd = [
        chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
        "--hide-scrollbars", "--force-device-scale-factor=1",
        "--window-size=1200,630", "--virtual-time-budget=6000",
        "--screenshot=" + png, build.resolve().as_uri(),
    ]
    print("run:", " ".join(cmd[:-1]), cmd[-1])
    subprocess.run(cmd, check=True)

    from PIL import Image

    im = Image.open(png).convert("RGB")
    print("shot size", im.size)
    if im.size != (1200, 630):
        canvas = Image.new("RGB", (1200, 630), (245, 243, 236))
        cropped = im.crop((0, 0, min(im.width, 1200), min(im.height, 630)))
        canvas.paste(cropped, (0, 0))
        im = canvas
    im.save("og-cover.jpg", "JPEG", quality=90, optimize=True, progressive=True)
    print("wrote og-cover.jpg")


def main() -> None:
    html = patch_html()
    patch_sitemap()
    render_cover(html)
    pathlib.Path(".ogbuild.html").unlink(missing_ok=True)
    pathlib.Path("og-cover.png").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
