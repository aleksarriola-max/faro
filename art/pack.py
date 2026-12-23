"""Turn rendered PNG frames into the files the site plays. Usage: python art/pack.py FRAMES_DIR (with street, wide and tall inside)"""
import sys
from pathlib import Path

from PIL import Image

src, out = Path(sys.argv[1]), Path(__file__).parent.parent / "faro/static/art"
total = 0
names = {"closed": "street-no", "crack": "street-part", "open": "street-yes"}
for f in sorted(src.glob("*/*.png")):
    name = names[f.stem] if f.parent.name == "street" else f"{f.parent.name}-{f.stem}"
    o = out / f"{name}.webp"
    Image.open(f).convert("RGB").save(o, quality=74, method=6)
    total += o.stat().st_size
print(len(list(out.glob("*.webp"))), "pictures,", total // 1024, "KB")
