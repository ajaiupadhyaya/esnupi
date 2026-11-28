#!/bin/zsh
# Render reports-src/<id>/index.html → reports-src/<id>/<id>.pdf with headless Chrome,
# copy it to public/reports/<id>.pdf, and print the page count.
#   ./render.sh <id> [<id> ...]
set -e
here=${0:A:h}
for id in "$@"; do
  src="$here/$id/index.html"; out="$here/$id/$id.pdf"
  [[ -f "$src" ]] || { echo "missing $src" >&2; exit 1; }
  rm -f "$out"
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer \
    --allow-file-access-from-files --run-all-compositor-stages-before-draw --virtual-time-budget=8000 \
    --print-to-pdf="$out" "file://$src" >/dev/null 2>&1 &
  pid=$!
  # Chrome sometimes lingers after writing the PDF; give it 90 s, then stop it.
  for _ in {1..90}; do kill -0 $pid 2>/dev/null || break; sleep 1; done
  kill $pid 2>/dev/null || true; wait $pid 2>/dev/null || true
  [[ -s "$out" ]] || { echo "$id: Chrome produced no PDF" >&2; exit 1; }
  cp "$out" "$here/../public/reports/$id.pdf"
  pages=$(uv run --quiet --with pypdf python -c "import sys,pypdf;print(len(pypdf.PdfReader(sys.argv[1]).pages))" "$out")
  echo "$id: $pages pages, $(du -h "$out" | cut -f1) → public/reports/$id.pdf"
done
