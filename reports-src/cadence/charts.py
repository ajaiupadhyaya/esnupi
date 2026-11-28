"""Token measurements for the Cadence brief.

Reads the colour tokens from ~/Documents/cadence/Tools/generate_colorsets.py (parsed as text,
not executed, because running it would write into the repo) and computes, for light and dark:
  - OKLCH chroma (how much hue a token carries; ~0 = achromatic)
  - WCAG 2.x contrast ratio of text tokens against chalk (app background) and panel (card).
"""
import ast, json, math, re
from pathlib import Path
SRC = Path.home() / "Documents/cadence/Tools/generate_colorsets.py"
text = SRC.read_text()
block = text[text.index("TOKENS = {"):text.index("}\n", text.index("TOKENS = {")) + 1]
TOKENS = ast.literal_eval(block.split("=", 1)[1].strip())

def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def rgb(h): return [int(h[i:i + 2], 16) for i in (0, 2, 4)]
def lum(h):
    r, g, b = (lin(x) for x in rgb(h)); return 0.2126 * r + 0.7152 * g + 0.0722 * b
def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)
def oklch(h):
    r, g, b = (lin(x) for x in rgb(h))
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    B = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, math.hypot(A, B), math.degrees(math.atan2(B, A)) % 360
out = {}
for name, (lt, dk) in TOKENS.items():
    out[name] = dict(light=lt, dark=dk, C_light=round(oklch(lt)[1], 4), C_dark=round(oklch(dk)[1], 4),
                     on_chalk=(round(contrast(lt, TOKENS["chalk"][0]), 2), round(contrast(dk, TOKENS["chalk"][1]), 2)),
                     on_panel=(round(contrast(lt, TOKENS["panel"][0]), 2), round(contrast(dk, TOKENS["panel"][1]), 2)))
for k, v in out.items(): print(f"{k:14s} C {v['C_light']:.4f}/{v['C_dark']:.4f}  chalk {v['on_chalk']}  panel {v['on_panel']}")
chrome = [k for k in TOKENS if not k.startswith(("data", "state"))]
data = [k for k in TOKENS if k.startswith(("data", "state"))]
print("max chrome C", max(max(out[k]['C_light'], out[k]['C_dark']) for k in chrome))
print("min data C", min(min(out[k]['C_light'], out[k]['C_dark']) for k in data))
here = Path(__file__).parent; (here / "_work").mkdir(exist_ok=True)
json.dump(out, open(here / "_work/tokens.json", "w"), indent=1)
