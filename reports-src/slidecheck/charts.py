"""Figures for the SlideCheck technical brief.

Uses two pure modules copied verbatim from ~/Documents/slidecheck/pptx_a11y into
_work/ (color.py -> sc_color.py, standards.py -> sc_standards.py). No deck is
processed, no server is started, nothing is written into the source repo.

  cd reports-src/slidecheck && PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg \
    uv run --quiet --python 3.12 --with matplotlib python charts.py
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403
import matplotlib.patches as mp  # noqa: E402

REPO = Path.home() / "Documents" / "slidecheck"
WORK = HERE / "_work"; WORK.mkdir(exist_ok=True)
shutil.copy(REPO / "pptx_a11y/color.py", WORK / "sc_color.py")
shutil.copy(REPO / "pptx_a11y/standards.py", WORK / "sc_standards.py")
sys.path.insert(0, str(WORK))
from sc_color import contrast_ratio, relative_luminance, suggest_compliant_color  # noqa: E402
from sc_standards import NEEDS_REVIEW_SC, SC_CATALOG  # noqa: E402

FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
out = {}


def hexrgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgbhex(c):
    return "#%02X%02X%02X" % tuple(c)


# ── 1. Contrast fix walk ────────────────────────────────────────────────────
# Same stepping rule as color.suggest_compliant_color: move the text colour
# toward black (light background) or white (dark background) in 5% steps and
# stop at the first step that meets the target.
cases = [
    ("#A6A6A6", "#FFFFFF", 4.5, "Grey body text on white"),
    ("#ED7D31", "#FFFFFF", 4.5, "Orange body text on white"),
    ("#5B9BD5", "#FFFFFF", 4.5, "Light-blue body text on white"),
    ("#FFC000", "#FFFFFF", 3.0, "Gold large text (18 pt+) on white"),
    ("#7F7F7F", "#1F1F1F", 4.5, "Grey body text on a dark slide"),
]
rows = []
for fg_h, bg_h, target, label in cases:
    fg, bg = hexrgb(fg_h), hexrgb(bg_h)
    toward = (0, 0, 0) if relative_luminance(bg) > 0.5 else (255, 255, 255)
    steps = []
    for k in range(0, 21):
        c = tuple(round(fg[i] + (toward[i] - fg[i]) * k / 20) for i in range(3))
        r = contrast_ratio(c, bg)
        steps.append((k, c, r))
        if r >= target:
            break
    final = suggest_compliant_color(fg, bg, target)
    assert tuple(final) == tuple(steps[-1][1]), (fg_h, final, steps[-1])
    rows.append(dict(label=label, fg=fg_h, bg=bg_h, target=target, steps=steps))
    out.setdefault("contrast", []).append(dict(
        fg=fg_h, bg=bg_h, target=target, start_ratio=round(steps[0][2], 2),
        fixed=rgbhex(final), fixed_ratio=round(contrast_ratio(final, bg), 2),
        steps=len(steps) - 1))

maxk = max(len(r["steps"]) for r in rows)
fig, ax = plt.subplots(figsize=(COL_W, 2.3))
ax.set_xlim(-3.05, maxk + 0.35); ax.set_ylim(len(rows) - 0.35, -0.75)
ax.axis("off")
W, H = 0.86, 0.62
for y, r in enumerate(rows):
    ax.text(-3.05, y - 0.12, r["label"], fontsize=7, color=INK, va="center", fontweight="bold")
    ax.text(-3.05, y + 0.17, f"{r['fg']} on {r['bg']} · {r['target']:.1f}:1",
            fontsize=6.3, color=MUTED, va="center", family="Courier New")
    bg = r["bg"]
    for k, c, ratio in r["steps"]:
        last = k == r["steps"][-1][0]
        ax.add_patch(mp.Rectangle((k - W / 2, y - H / 2), W, H, facecolor=bg,
                                  edgecolor=BLUE if last else "#c9ccd4",
                                  linewidth=1.6 if last else 0.5))
        ax.text(k, y - 0.08, "Aa", color=rgbhex(c), fontsize=10.5, fontweight="bold",
                ha="center", va="center")
        ax.text(k, y + 0.19, f"{ratio:.2f}", fontsize=5.8, ha="center", va="center",
                color=(INK if relative_luminance(hexrgb(bg)) > 0.5 else "#ffffff"))
    kf, cf, rf = r["steps"][-1]
    ax.text(kf + 0.55, y, f"→ {rgbhex(cf)}", fontsize=6.6, color=BLUE, va="center",
            family="Courier New")
for k in range(maxk):
    ax.text(k, -0.6, "start" if k == 0 else f"+{k * 5}%", fontsize=6, color=MUTED,
            ha="center", va="center")
fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
fig.savefig(FIG / "contrast.png", dpi=220)
save(fig, FIG / "contrast.svg")

# ── 2. Coverage by design ───────────────────────────────────────────────────
# SCs that some registered check cites (grep of sc_refs in pptx_a11y/checks/).
DETECTED = {"1.1.1", "1.2.2", "1.3.1", "1.3.2", "1.3.3", "1.4.1", "1.4.3", "1.4.4",
            "2.2.2", "2.4.2", "2.4.4", "2.4.6", "3.1.1"}
for sc in DETECTED:
    assert sc in SC_CATALOG, sc


def key(sc):
    return tuple(int(p) for p in sc.split("."))


cols = {"pass": [], "flag": [], "review": [], "na": []}
for sc in sorted(SC_CATALOG, key=key):
    e = SC_CATALOG[sc]
    if not e["static_applicable"]:
        cols["na"].append(sc)
    elif sc in DETECTED and sc not in NEEDS_REVIEW_SC:
        cols["pass"].append(sc)
    elif sc in DETECTED:
        cols["flag"].append(sc)
    else:
        assert sc in NEEDS_REVIEW_SC, sc
        cols["review"].append(sc)
out["coverage"] = {k: v for k, v in cols.items()}
out["coverage_counts"] = {k: len(v) for k, v in cols.items()}
out["sc_total"] = len(SC_CATALOG)
out["section508_true"] = sum(1 for e in SC_CATALOG.values() if e["section508"])

SHORT = {
    "Three Flashes or Below Threshold": "Three Flashes",
    "Focus Not Obscured (Minimum)": "Focus Not Obscured",
    "Accessible Authentication (Minimum)": "Accessible Auth.",
    "Link Purpose (In Context)": "Link Purpose",
    "Captions (Prerecorded)": "Captions (Prerecorded)",
    "Target Size (Minimum)": "Target Size",
}
spec = [
    ("pass", "Checked · can pass", BLUE, "#ffffff", BLUE),
    ("flag", "Flagged · pass needs a person", ORANGE, INK, ORANGE),
    ("review", "Review only · no detector", "#ffffff", INK, ORANGE),
    ("na", "Not applicable to slides", "#eef0f3", MUTED, "#eef0f3"),
]
fig, ax = plt.subplots(figsize=(COL_W, 2.45))
ax.axis("off")
nrows = max(len(v) for v in cols.values())
cw, gap, th = 1.6, 0.07, 0.205
ax.set_xlim(0, 4 * cw + 3 * gap); ax.set_ylim(nrows * th + 0.42, -0.02)
for ci, (k, head, face, txt, edge) in enumerate(spec):
    x0 = ci * (cw + gap)
    ax.text(x0, 0.08, head, fontsize=7, fontweight="bold", color=INK, va="center")
    ax.text(x0, 0.25, f"{len(cols[k])} criteria", fontsize=6.3, color=MUTED, va="center")
    for ri, sc in enumerate(cols[k]):
        y0 = 0.38 + ri * th
        e = SC_CATALOG[sc]
        ax.add_patch(mp.Rectangle((x0, y0), cw, th - 0.035, facecolor=face, edgecolor=edge,
                                  linewidth=0.7))
        title = SHORT.get(e["title"], e["title"])
        ax.text(x0 + 0.05, y0 + (th - 0.035) / 2, sc, fontsize=6.4, color=txt, va="center",
                fontweight="bold", family="Courier New")
        ax.text(x0 + 0.43, y0 + (th - 0.035) / 2, title, fontsize=6.2, color=txt, va="center")
        ax.text(x0 + cw - 0.05, y0 + (th - 0.035) / 2, e["version"], fontsize=5.6, color=txt,
                va="center", ha="right", family="Courier New")
fig.subplots_adjust(left=0.005, right=0.995, top=0.99, bottom=0.01)
fig.savefig(FIG / "coverage.png", dpi=220)
save(fig, FIG / "coverage.svg")

(HERE / "_work" / "derived.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=1))
