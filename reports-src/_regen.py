"""Re-run an existing report's charts.py, saving a PNG next to every SVG (for site images)."""
import runpy, sys, os
from pathlib import Path
here = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(here.parent))
import chartstyle
_orig = chartstyle.save
def save(fig, path):
    p = Path(path)
    fig.savefig(p.with_suffix(".png"), dpi=220)
    _orig(fig, path)
chartstyle.save = save
os.chdir(here)
sys.argv = ["charts.py"]
runpy.run_path(str(here / "charts.py"), run_name="__main__")
