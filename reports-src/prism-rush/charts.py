"""Timing figure for the PRISM RUSH brief.

Every value is read from the repository (read-only), not measured here:
  PrismRush/Core/FixedStepLoop.swift   sim step 1/120 s
  PrismRush/Sim/MusicTime.swift        128 BPM grid
  PrismRush/Sim/World.swift            perfectWindow 0.045 s
  PrismRush/App/GameController.swift   resync threshold 0.025 s
  PrismRush/Audio/AudioEngine.swift    pluck snap ≤ 0.040 s, stem start lead 0.1 s
  PrismRush/Feedback (DECISIONS.md M3) hit-stop 40–80 ms; HANDOFF §5.2 PERFECT double tap 40 ms
  DECISIONS.md M5                      measured frame-interval p95 8.34 ms (120 Hz floor) and 12.5 ms (80 Hz floor)
"""
import sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)

beat = 60 / 128 * 1000
rows = [  # label, lo ms, hi ms, kind
    ("Sim step (fixed 120 Hz)", 1000 / 120, None, "design"),
    ("Frame interval p95, 120 Hz floor", 8.34, None, "measured"),
    ("Frame interval p95, 80 Hz floor", 12.5, None, "measured"),
    ("Sim–audio drift before resync", 25, None, "design"),
    ("Collect pluck held for the next 1/16", 2, 40, "design"),
    ("PERFECT haptic: second tap", 40, None, "design"),
    ("Perfect window, ± around the 1/8 tick", 45, None, "design"),
    ("Hit-stop (tier-up, Nova, death)", 40, 80, "design"),
    ("One 1/16 note at 128 BPM", beat / 4, None, "design"),
    ("One beat", beat, None, "design"),
]
fig, ax = plt.subplots(figsize=(COL_W, 3.0))
ax.set_xscale("log")
for i, (lab, lo, hi, kind) in enumerate(rows):
    y = len(rows) - 1 - i
    col = BLUE if kind == "measured" else ORANGE
    if hi:
        ax.plot([lo, hi], [y, y], color=col, lw=5, solid_capstyle="butt", alpha=0.85)
        txt = f"{lo:g}–{hi:g} ms" if lo >= 10 else f"≤ {hi:g} ms"
        ax.annotate(txt, (hi, y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=7, color=INK)
    else:
        ax.plot([lo], [y], "o", color=col, ms=6)
        ax.annotate(f"{lo:.3g} ms" if lo < 100 else f"{lo:.0f} ms", (lo, y), xytext=(7, 0), textcoords="offset points", va="center", fontsize=7, color=INK)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=7, color=INK)
ax.set_xlim(1.5, 1200)
ax.set_xticks([2, 5, 10, 20, 50, 100, 200, 500, 1000]); ax.set_xticklabels(["2", "5", "10", "20", "50", "100", "200", "500", "1000"])
ax.set_xlabel("Milliseconds (log scale)")
ax.grid(axis="x", color=GRID, lw=0.5); ax.grid(axis="y", visible=False)
ax.axvline(1000 / 120, color=GREY, lw=0.6, ls=(0, (2, 2)), zorder=0)
ax.plot([], [], "o", color=BLUE, label="Measured on iPhone 15 Pro Max (13 Oct 2026)")
ax.plot([], [], "o", color=ORANGE, label="Design constant in the code")
ax.legend(loc="upper right", fontsize=7)
fig.savefig(FIG / "timing.png", dpi=220)
save(fig, FIG / "timing.svg")
print("ok")
