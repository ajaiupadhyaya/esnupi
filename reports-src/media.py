"""Convert an image (PNG/JPG/SVG-rendered PNG) into a web-ready WebP for the site.

  uv run --quiet --with pillow python reports-src/media.py <src> public/work/<id>/<name>.webp [--max 1600] [--q 82]

Keeps aspect ratio, caps the long edge at --max px, strips metadata. Prints final size.
Use for: report figures (save charts as PNG at 2x alongside the SVG), and product screenshots.
"""
import argparse, os
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--max", type=int, default=1600); ap.add_argument("--q", type=int, default=82)
a = ap.parse_args()
im = Image.open(a.src)
if im.mode in ("RGBA", "LA", "P"):
    bg = Image.new("RGB", im.size, "white"); im = im.convert("RGBA"); bg.paste(im, mask=im.split()[-1]); im = bg
else:
    im = im.convert("RGB")
im.thumbnail((a.max, a.max), Image.LANCZOS)
os.makedirs(os.path.dirname(a.dst), exist_ok=True)
im.save(a.dst, "WEBP", quality=a.q, method=6)
print(f"{a.dst}: {im.size[0]}x{im.size[1]}, {os.path.getsize(a.dst)//1024} KB")
