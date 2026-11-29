"""Install a new résumé PDF on the site.

Run this again whenever the résumé changes:

    uv run --with pymupdf --with pillow scripts/render-resume.py path/to/Resume.pdf

It copies the PDF to public/reports/ajai-upadhyaya-resume.pdf (the download and
print target) and renders the page to src/assets/resume/resume-{1275,2550}.webp
(what /resume shows). The résumé must be a single US Letter page.
"""

import io
import shutil
import sys
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PDF_OUT = ROOT / "public" / "reports" / "ajai-upadhyaya-resume.pdf"
IMG_DIR = ROOT / "src" / "assets" / "resume"
WIDTHS = {1275: 88, 2550: 76}  # width -> WebP quality (keeps the 3x file small)
LETTER_PT = (612, 792)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    src = Path(sys.argv[1]).expanduser()
    doc = pymupdf.open(src)
    if doc.page_count != 1:
        print(f"error: expected 1 page, found {doc.page_count}", file=sys.stderr)
        return 1
    page = doc[0]
    w, h = page.rect.width, page.rect.height
    if abs(w - LETTER_PT[0]) > 1 or abs(h - LETTER_PT[1]) > 1:
        print(f"error: page is {w:.0f}x{h:.0f} pt, expected US Letter 612x792", file=sys.stderr)
        return 1

    PDF_OUT.parent.mkdir(parents=True, exist_ok=True)
    if src.resolve() != PDF_OUT.resolve():  # re-rendering the installed PDF: nothing to copy
        shutil.copyfile(src, PDF_OUT)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for width, quality in WIDTHS.items():
        zoom = width / w
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        img = img.resize((width, round(width * h / w)), Image.LANCZOS)
        out = IMG_DIR / f"resume-{width}.webp"
        img.save(out, "WEBP", quality=quality, method=6)
        print(f"wrote {out.relative_to(ROOT)} {img.size[0]}x{img.size[1]} {out.stat().st_size // 1024} KB")
    print(f"wrote {PDF_OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
