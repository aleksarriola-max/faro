"""Turn rendered PNG frames into the files the site plays. Usage: python art/pack.py FRAMES_DIR"""
import sys
from pathlib import Path

from PIL import Image

src, out = Path(sys.argv[1]), Path(__file__).parent.parent / "faro/static/art"
total = 0
for i in range(48):
    f = src / f"{i * 2 + 1:03d}.png"
    if f.exists():
        o = out / f"{i:02d}.webp"
        Image.open(f).convert("RGB").save(o, quality=62, method=6)
        total += o.stat().st_size
cover = src / "079.png"
if cover.exists():
    Image.open(cover).convert("RGB").save(out / "cover.jpg", quality=86)
print(len(list(out.glob("*.webp"))), "frames,", total // 1024, "KB")
