"""Timing figure for the Vitrine brief, from the saved live-verification doc and the design spec."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa
import matplotlib.pyplot as plt

OUT = Path(__file__).parent / "fig"; OUT.mkdir(exist_ok=True)
# docs/verification/2026-10-plan1.md (timings row) and the spec's serial measurement (5.3 s)
rows = [
    ("Home painted from cache, reload 1", 38, BLUE),
    ("Home painted from cache, reload 2", 103, BLUE),
    ("Fully refreshed from Canvas, reload 1", 1575, ORANGE),
    ("Fully refreshed from Canvas, reload 2", 2145, ORANGE),
    ("Same data fetched one request at a time (spec)", 5300, GREY),
]
fig, ax = plt.subplots(figsize=(COL_W, 2.05))
labels = [r[0] for r in rows][::-1]; vals = [r[1] for r in rows][::-1]; cols = [r[2] for r in rows][::-1]
ax.barh(labels, vals, color=cols, height=0.58)
ax.set_xscale("log"); ax.set_xlim(20, 12000)
for i, v in enumerate(vals):
    if 1000 < v < 3000:
        ax.text(v / 1.08, i, f"{v:,} ms", va="center", ha="right", fontsize=7, color="white")
    else:
        ax.text(v * 1.08, i, f"{v:,} ms", va="center", fontsize=7, color=INK)
for t, lab in ((300, "target 300 ms"), (3000, "target 3 s")):
    ax.axvline(t, color=INK, lw=0.6, ls=(0, (3, 2)))
    ax.text(t * 1.05, 4.55, lab, fontsize=6.5, color=MUTED, va="bottom")
ax.set_xticks([30, 100, 300, 1000, 3000, 10000]); ax.set_xticklabels(["30", "100", "300", "1,000", "3,000", "10,000"])
ax.set_xlabel("milliseconds (log scale)")
ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, lw=0.5)
ax.tick_params(axis="y", length=0)
ax.set_ylim(-0.6, 5.1)
fig.tight_layout()
fig.savefig(OUT / "timings.png", dpi=220)
save(fig, OUT / "timings.svg")
