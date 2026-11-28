"""Figures for Note No. 22, "When ChatGPT Went Dark".

Reads only saved outputs of ~/Documents/italy-chatgpt-ban (read-only):
  data/derived/placebos.parquet  placebo betas per (outcome, block start, country), written by
                                 `python -m wikiban.power` on sealed 2017-2022 data
  docs/power.md                  the generated MDE tables (topic-split rows are copied below)
Recomputes the headline MDEs from the placebo file and asserts they match docs/power.md.
"""
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F401

import matplotlib.dates as mdates  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

SRC = Path.home() / "Documents" / "italy-chatgpt-ban"
FIG = Path(__file__).parent / "fig"
FIG.mkdir(exist_ok=True)

p = pd.read_parquet(SRC / "data/derived/placebos.parquet")
it = p[(p.country == "Italy") & (p.kind == "grid")].copy()
it["start"] = pd.to_datetime(it["start"])
it["ban0"] = it["start"] + timedelta(53)


def mde(sd, n):
    return (stats.t.ppf(0.975, n - 1) + stats.t.ppf(0.80, n - 1)) * sd


def pc(x):
    return np.exp(x) - 1


derived = {}
for o in "ABC":
    g = it[(it.outcome == o) & (~it.covid)]
    sd = g.beta.std(ddof=1)
    derived[o] = dict(n=len(g), sd=sd, mde=mde(sd, len(g)), mde_pct=pc(mde(sd, len(g))))
# docs/power.md: A +50.1%, B +41.0%, C +15.3% (sd 0.0498, 50 blocks)
assert round(derived["C"]["sd"], 4) == 0.0498 and derived["C"]["n"] == 50
assert round(100 * derived["C"]["mde_pct"], 1) == 15.3
assert round(100 * derived["A"]["mde_pct"], 1) == 50.1
assert round(100 * derived["B"]["mde_pct"], 1) == 41.0
for o, d in derived.items():
    print(o, {k: round(float(v), 4) for k, v in d.items()})

# ── Figure 1: Italy's placebo "ban effects", concept-matched outcome ───────────────────────
c = it[it.outcome == "C"].sort_values("ban0")
clean, cov = c[~c.covid], c[c.covid]
m = derived["C"]["mde"]

fig, ax = plt.subplots(figsize=(COL_W, 2.2))
ax.axhspan(pc(-0.05), pc(0.05), color=WASH, zorder=0, lw=0)
ax.axhline(0, color=INK, lw=0.6, zorder=1)
for y in (pc(m), pc(-m)):
    ax.axhline(y, color=ORANGE, lw=1.0, ls=(0, (4, 2)), zorder=1)
ax.vlines(clean.ban0, 0, pc(clean.beta), color=BLUE, lw=0.8, alpha=0.55, zorder=2)
ax.scatter(clean.ban0, pc(clean.beta), s=13, color=BLUE, zorder=3, lw=0,
           label="Placebo block used (50)")
ax.scatter(cov.ban0, pc(cov.beta), s=13, facecolor="white", edgecolor=GREY, lw=0.8, zorder=3,
           label="Excluded by the COVID rule (21)")
ax.axvspan(pd.Timestamp("2020-02-21"), pd.Timestamp("2021-06-27"), color="#f4f5f7", zorder=0,
           lw=0)
for y, t in ((pc(m), f"MDE +{100 * pc(m):.1f}%"), (pc(-m), f"MDE {100 * pc(-m):.1f}%"),
             (0.0, "±5% band")):
    ax.annotate(t.replace("-", "−"), (1.0, y), xycoords=("axes fraction", "data"),
                xytext=(5, 0), textcoords="offset points", ha="left", va="center", fontsize=7,
                color=INK if "MDE" in t else MUTED)
ax.text(pd.Timestamp("2020-10-08"), 0.255, "Italy's COVID period", ha="center", va="top",
        fontsize=7, color=MUTED)
ax.set_ylim(-0.30, 0.34)
ax.yaxis.set_major_formatter(pct())
ax.set_ylabel("Placebo effect on Italian views")
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_xlim(pd.Timestamp("2017-01-01"), pd.Timestamp("2023-01-01"))
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.13), ncol=2, handletextpad=0.3,
          columnspacing=1.2)
fig.savefig(FIG / "placebos.png", dpi=220)
save(fig, FIG / "placebos.svg")

# ── Figure 2: minimum detectable effect by design ─────────────────────────────────────────
# Rows A-C recomputed above; the rest copied from the generated tables in docs/power.md
# (diagnostics: min controls 1 -> +13.0%; topic split: MDE ban and floor columns).
rows = [
    ("Aggregate views, all pages", 100 * derived["A"]["mde_pct"], None, "overall"),
    ("Core pages", 100 * derived["B"]["mde_pct"], None, "overall"),
    ("Concept-matched, ≥3 controls", 100 * derived["C"]["mde_pct"], None, "overall"),
    ("Concept-matched, ≥1 control", 13.0, None, "overall"),
    ("Substitutable vs news (primary)", 20.1, 16.2, "topic"),
    ("STEM vs news", 23.3, 16.8, "topic"),
    ("Humanities vs news", 28.8, 23.5, "topic"),
]
fig, ax = plt.subplots(figsize=(COL_W, 2.05))
ax.grid(axis="y", visible=False)
ax.grid(axis="x", visible=True)
ax.axvspan(0, 5, color=WASH, zorder=0, lw=0)
ys = np.arange(len(rows))[::-1]
for y, (lab, v, floor, kind) in zip(ys, rows):
    col = BLUE if kind == "overall" else ORANGE
    ax.barh(y, v, height=0.56, color=col, zorder=2)
    ax.annotate(f"+{v:.1f}%", (v, y), xytext=(4, 0), textcoords="offset points", va="center",
                fontsize=7, color=INK)
    if floor is not None:
        ax.plot([floor, floor], [y - 0.36, y + 0.36], color=INK, lw=1.2, zorder=3)
ax.set_yticks(ys, [r[0] for r in rows])
ax.tick_params(axis="y", length=0, labelsize=7, labelcolor=INK)
ax.set_xlim(0, 60)
ax.xaxis.set_major_formatter(num(0, suffix="%"))
ax.set_xlabel("Smallest effect detectable with 80% power at 5% (two-sided), % change in views")
ax.text(2.5, -0.8, "a few\npercent", ha="center", va="center", fontsize=6.5, color=MUTED,
        linespacing=1.1)
ax.set_ylim(-1.3, len(rows) - 0.4)
ax.annotate("floor with unlimited pages", (16.2, ys[4] + 0.36), xytext=(33, ys[4] + 0.9),
            textcoords="data", fontsize=6.5, color=MUTED, va="center",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5))
ax.spines["left"].set_visible(False)
fig.savefig(FIG / "mde.png", dpi=220)
save(fig, FIG / "mde.svg")
print("ok")
