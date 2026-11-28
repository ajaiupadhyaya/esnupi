"""Figures for the news-dashboard brief: walk-forward window scheme (from the repo's own
build_walkforward_windows, imported from a read-only copy) and backend test counts by area."""
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

HERE = Path(__file__).parent
SRC = Path.home() / "Documents" / "news-dashboard"
sys.path.insert(0, str(HERE / "_work" / "be"))
from app.quant.walkforward import build_walkforward_windows  # noqa: E402

OUT = HERE / "fig"; OUT.mkdir(exist_ok=True)


def both(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=220)
    save(fig, OUT / f"{name}.svg")


# ── walk-forward windows: inception 2015-01-02 → live start 2025-01-02, 3y/1y/6m (orchestration defaults)
dates = pd.bdate_range("2015-01-02", "2025-01-01")
wins = build_walkforward_windows(dates, train_years=3, test_years=1, step_months=6)
print("windows", len(wins), wins[0], wins[-1])
fig, ax = plt.subplots(figsize=(COL_W, 2.6))
for i, w in enumerate(wins):
    y = len(wins) - i
    ts, te = pd.Timestamp(w.train_start), pd.Timestamp(w.train_end)
    vs, ve = pd.Timestamp(w.test_start), pd.Timestamp(w.test_end)
    ax.barh(y, (te - ts).days, left=ts, height=0.62, color=WASH, edgecolor=BLUE, linewidth=0.5)
    ax.barh(y, (ve - vs).days, left=vs, height=0.62, color=ORANGE)
ax.set_yticks([])
ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, lw=0.5)
ax.spines["left"].set_visible(False)
ax.xaxis.set_major_locator(mdates.YearLocator(2)); ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_xlim(pd.Timestamp("2014-10-01"), pd.Timestamp("2025-06-01"))
ax.text(pd.Timestamp(wins[0].train_start), len(wins) + 0.75, "train 3 years: sweep the grid, pick best Sharpe", fontsize=6.5, color=BLUE, va="bottom")
ax.annotate("test 1 year out of sample", (pd.Timestamp(wins[0].test_end), len(wins)), xytext=(6, 0), textcoords="offset points", fontsize=6.5, color=INK, va="center")
ax.set_ylim(0.3, len(wins) + 1.6)
ax.set_title(f"{len(wins)} walk-forward windows, stepped every 6 months; the test years are stitched into one curve")
fig.tight_layout()
both(fig, "walkforward")

# ── backend tests by area (counted from tests/*.py)
groups = {"Quant Lab": 0, "Platform (DB, auth, scheduler, cache)": 0, "Finance": 0, "Economics": 0, "News": 0}
for f in sorted((SRC / "backend" / "tests").glob("test_*.py")):
    n = len(re.findall(r"^\s*(?:async\s+)?def test_", f.read_text(), re.M))
    s = f.stem
    if s.startswith("test_quant"): g = "Quant Lab"
    elif any(k in s for k in ("econ", "fred")): g = "Economics"
    elif any(k in s for k in ("news", "rss", "embed")): g = "News"
    elif any(k in s for k in ("finance", "yfinance", "metrics", "watchlist")): g = "Finance"
    else: g = "Platform (DB, auth, scheduler, cache)"
    groups[g] += n
total = sum(groups.values()); print(groups, total)
assert total == 293
fig, ax = plt.subplots(figsize=(COL_W, 1.7))
items = sorted(groups.items(), key=lambda kv: kv[1])
ax.barh([k for k, _ in items], [v for _, v in items], color=BLUE, height=0.6)
for i, (k, v) in enumerate(items):
    ax.text(v + 1.5, i, str(v), va="center", fontsize=7, color=INK)
ax.grid(axis="y", visible=False); ax.grid(axis="x", color=GRID, lw=0.5)
ax.tick_params(axis="y", length=0)
ax.set_xlim(0, max(groups.values()) * 1.12)
ax.set_title(f"{total} backend test functions by area")
fig.tight_layout()
both(fig, "tests")
