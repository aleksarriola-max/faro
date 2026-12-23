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
for way, frame in {"yes": "s11", "part": "s02", "no": "s00"}.items():  # the three answers, cut from the same window
    im = Image.open(src / "wide" / f"{frame}.png").convert("RGB")
    w, h = im.size
    im.crop((int(w * .012), int(h * .305), int(w * .632), int(h * .99))).resize((640, 398)).save(out / f"way-{way}.webp", quality=76, method=6)
print(len(list(out.glob("*.webp"))), "pictures,", total // 1024, "KB")
