"""The gallery cover, designed to be read at 290 pixels. Usage: python art/cover.py FONT_DIR (npm pack @fontsource/atkinson-hyperlegible-next)"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

here = Path(__file__).parent
html = (here / "cover.html").read_text()
art = here.parent / "faro/static/art"
fonts = Path(sys.argv[1]).resolve()
for k, v in {"F800": fonts / "atkinson-hyperlegible-next-latin-800-normal.woff2", "F600": fonts / "atkinson-hyperlegible-next-latin-600-normal.woff2",
             "url(YES)": art / "street-yes.webp", "url(NO)": art / "street-no.webp"}.items():
    html = html.replace(k, f"url(file://{v})" if k.startswith("url") else f"file://{v}")
tmp = here / "_cover.html"
tmp.write_text(html)
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1600, "height": 900})
    pg.goto(f"file://{tmp.resolve()}")
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(art / "cover.jpg"), type="jpeg", quality=88)
    b.close()
tmp.unlink()
