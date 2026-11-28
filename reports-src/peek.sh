#!/bin/zsh
# Rasterise every page of reports-src/<id>/<id>.pdf to reports-src/<id>/_peek/p<NN>.png
# (and a contact sheet _peek/sheet.png) so you can LOOK at each page before calling it done.
#   ./peek.sh <id>
set -e
here=${0:A:h}; id=$1; pdf="$here/$id/$id.pdf"; dir="$here/$id/_peek"
rm -rf "$dir"; mkdir -p "$dir"
uv run --quiet --with pypdfium2 --with pillow python - "$pdf" "$dir" <<'PY'
import sys, pypdfium2 as pdfium
from PIL import Image
pdf, out = sys.argv[1], sys.argv[2]
doc = pdfium.PdfDocument(pdf)
thumbs = []
for i, page in enumerate(doc):
    im = page.render(scale=1.4).to_pil()
    im.save(f"{out}/p{i+1:02d}.png")
    t = im.copy(); t.thumbnail((360, 470)); thumbs.append(t)
cols = 4; rows = (len(thumbs) + cols - 1) // cols
w, h = 360, 470
sheet = Image.new("RGB", (cols * (w + 12) + 12, rows * (h + 12) + 12), "#d8dbe2")
for i, t in enumerate(thumbs):
    sheet.paste(t, (12 + (i % cols) * (w + 12), 12 + (i // cols) * (h + 12)))
sheet.save(f"{out}/sheet.png")
print(f"{len(thumbs)} pages → {out}")
PY
