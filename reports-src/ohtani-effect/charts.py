"""Figures for "The Ohtani Effect" (esnupi Publications No. 24).

Reads copies of the shohei project's saved outputs in _work/ and the derived
numbers in results.json (run analysis.py first). No network.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F403

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.dates as mdates  # noqa: E402

HERE = Path(__file__).parent
W = HERE / "_work"
FIG = HERE / "fig"
FIG.mkdir(exist_ok=True)
R = json.loads((HERE / "results.json").read_text())
COST = 7 / 1e4


def out(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


def minus(v, d=2):
    return f"{v:.{d}f}".replace("-", "−")


# ── Figure 1: growth of $1, after and before costs, per asset ────────────────
fs = pd.read_parquet(W / "feature_store.parquet").sort_values(["asset", "signal_date"])
order = sorted(R["reproduction"], key=lambda a: -R["reproduction"][a]["sharpe"])
fig, axes = plt.subplots(2, 4, figsize=(COL_W, 3.1), sharey=True, sharex=True)
for ax, a in zip(axes.flat, order):
    g = fs[fs.asset == a]
    thr = g.ohtani_index_simple.quantile(0.8)
    pos = (g.ohtani_index_simple.values > thr).astype(int)
    r = g.ret_next_close_to_close.fillna(0).values
    turn = np.abs(np.diff(np.r_[0, pos]))
    net = np.cumprod(1 + r * pos - turn * COST)
    gross = np.cumprod(1 + r * pos)
    d = g.signal_date.values
    ax.axhline(1, color=GREY, lw=0.6)
    ax.plot(d, gross, color=ORANGE, lw=1.0)
    ax.plot(d, net, color=BLUE, lw=1.2)
    ax.set_title(f"{a}   {minus(R['reproduction'][a]['sharpe'])}", fontsize=7.5, pad=4)
    ax.xaxis.set_major_locator(mdates.YearLocator(base=2, month=1, day=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("’%y"))
    ax.set_ylim(0.5, 1.6)
    ax.yaxis.set_major_formatter(num(1))
    if a == order[0]:
        from matplotlib.lines import Line2D
        ax.legend(handles=[Line2D([], [], color=ORANGE, lw=1.0, label="before costs"),
                           Line2D([], [], color=BLUE, lw=1.2, label="after 7 bps a trade")],
                  loc="lower right", fontsize=6.3, handlelength=1.4, borderaxespad=0.2)
for ax in axes[:, 0]:
    ax.set_ylabel("Growth of $1")
fig.tight_layout(h_pad=1.2, w_pad=0.6)
out(fig, "equity")

# ── Figure 2: anatomy of the signal ──────────────────────────────────────────
an = R["anatomy"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.55), gridspec_kw=dict(width_ratios=[1, 1.08]))
cats = ["1", "2", "3", "4"]
alld = np.array([an["signal_dates_by_games"].get(c, 0) for c in cats], float)
long_ = np.array([an["long_days_by_games"].get(c, 0) for c in cats], float)
y = np.arange(len(cats))
h = 0.36
a1.barh(y - h / 2, alld / alld.sum(), height=h, color=GREY)
a1.barh(y + h / 2, long_ / long_.sum(), height=h, color=BLUE)
for yi, v, n in zip(y, alld / alld.sum(), alld):
    a1.text(v + 0.012, yi - h / 2, f"{v * 100:.0f}%", va="center", fontsize=6.5, color=MUTED)
for yi, v, n in zip(y, long_ / long_.sum(), long_):
    a1.text(v + 0.012, yi + h / 2, f"{v * 100:.0f}%", va="center", fontsize=6.5, color=INK)
a1.set_yticks(y, [f"{c} game{'s' if c != '1' else ''}" for c in cats])
a1.invert_yaxis()
a1.set_xlim(0, 0.9)
a1.xaxis.set_major_formatter(pct())
a1.grid(axis="x"); a1.grid(axis="y", visible=False)
a1.tick_params(axis="y", length=0)
a1.set_title("Games summed into one signal date", fontsize=7.5)
from matplotlib.patches import Patch
a1.legend(handles=[Patch(color=GREY, label="all 765 signal dates"), Patch(color=BLUE, label="153 days the rule is long")],
          loc="lower right", fontsize=6.4, handlelength=1.0, handleheight=0.8, borderaxespad=0.2)

games = pd.read_parquet(W / "ohtani_games.parquet")
team = 0.8 * games.rbi + 0.8 * games.runs
idx = team + 2 * games.home_runs + 1.2 * games.hits + 0.7 * games.walks - 0.5 * games.strikeouts
a2.scatter(team, idx, s=4, color=BLUE, alpha=0.35, linewidths=0)
a2.set_xlabel("Team-scoring terms, 0.8 × (“rbi” + “runs”)")
a2.set_ylabel("Ohtani index, one game")
a2.set_title("The index follows the scoreboard", fontsize=7.5)
a2.grid(axis="x")
a2.text(0.03, 0.95, f"r = {an['corr_index_team']:.2f}\n{an['team_share_of_index_variance'] * 100:.0f}% of the index’s variance",
        transform=a2.transAxes, va="top", fontsize=6.8, color=INK)
fig.tight_layout(w_pad=2.0)
out(fig, "anatomy")

# ── Figure 3: permutation nulls ──────────────────────────────────────────────
npos = np.load(W / "perm_free_npos.npy")
mx = np.load(W / "perm_free_max.npy")
pf = R["permutation"]["free"]
fig, (b1, b2) = plt.subplots(1, 2, figsize=(COL_W, 2.45))
k = np.arange(9)
share = np.array([(npos == i).mean() for i in k])
cols = [ORANGE if i == pf["observed_npos"] else BLUE for i in k]
b1.bar(k, share, width=0.7, color=cols)
for i, s in zip(k, share):
    b1.text(i, s + 0.008, f"{s * 100:.0f}", ha="center", fontsize=6.3, color=MUTED)
b1.set_xticks(k)
b1.set_xlabel("Assets with a positive Sharpe, of 8")
b1.set_ylabel("Share of 10,000 shuffles")
b1.yaxis.set_major_formatter(pct())
b1.set_ylim(0, 0.48)
b1.set_title("How many of eight come out positive", fontsize=7.5)
b1.annotate("observed", (1, share[1] + 0.035), xytext=(2.3, 0.39), fontsize=6.8, color=INK,
            arrowprops=dict(arrowstyle="-", color=INK, lw=0.6))

obs = pf["observed_max"]
bins = np.r_[np.arange(obs, -1.7, -0.08)[::-1], np.arange(obs + 0.08, 2.1, 0.08)]
b2.hist(mx[mx < obs], bins=bins, color=BLUE, alpha=0.45)
b2.hist(mx[mx >= obs], bins=bins, color=BLUE)
b2.axvline(obs, color=ORANGE, lw=1.4)
b2.set_xlabel("Best Sharpe of the eight, per shuffle")
b2.set_ylabel("Shuffles")
b2.set_title("How good the best of eight looks by chance", fontsize=7.5)
b2.text(0.98, 0.96, f"Observed best: DKNG {obs:.2f}\n{pf['p_max_ge_obs'] * 100:.0f}% of shuffles do\nat least as well (dark bars)",
        transform=b2.transAxes, fontsize=6.6, color=INK, va="top", ha="right")
b2.xaxis.set_major_formatter(num(1))
fig.tight_layout(w_pad=2.0)
out(fig, "permutation")

# ── Figure 4: Angels years vs Dodgers years ──────────────────────────────────
o = R["oos"]["assets"]
assets = sorted(o, key=lambda a: o[a]["train"])
fig, ax = plt.subplots(figsize=(COL_W, 1.9))
yy = np.arange(len(assets))
for yi, a in zip(yy, assets):
    ax.plot([o[a]["train"], o[a]["test"]], [yi, yi], color=GRID, lw=2.2, zorder=1)
ax.scatter([o[a]["train"] for a in assets], yy, s=26, color=BLUE, zorder=3)
ax.scatter([o[a]["test"] for a in assets], yy, s=26, color=ORANGE, zorder=3)
ax.axvline(0, color=GREY, lw=0.7, zorder=0)
ax.set_yticks(yy, assets)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x"); ax.grid(axis="y", visible=False)
ax.set_xlabel("Sharpe ratio after costs (stored convention)")
ax.xaxis.set_major_formatter(num(1))
ax.set_xlim(-2.7, 1.3)
top = assets[-1]
ax.set_ylim(-0.6, len(assets) - 0.2)
ax.annotate("2018–23, Angels years (threshold fitted here)", (o[top]["train"], yy[-1]), xytext=(4, 9),
            textcoords="offset points", ha="right", va="bottom", fontsize=6.6, color=INK)
ax.annotate("2024–25, Dodgers years", (o[top]["test"], yy[-1]), xytext=(-4, 9), textcoords="offset points",
            ha="left", va="bottom", fontsize=6.6, color=INK)
fig.tight_layout()
out(fig, "oos")
print("figures written:", sorted(p.name for p in FIG.glob("*.svg")))
