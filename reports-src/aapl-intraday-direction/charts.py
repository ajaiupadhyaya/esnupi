"""Figures for Note No. 21, "Three Rounds, No Edge".

Inputs:
  ~/Documents/AAPLagent/reports/...           saved metric tables and training summaries
  _work/curves.csv, window.json, mix.json     written by _work/recompute.py, which re-scores the
                                              four saved models on their own test windows and
                                              asserts nothing new (it only reads saved artifacts)
Run _work/recompute.py first.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F401

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).parent
SRC = Path.home() / "Documents" / "AAPLagent"
FIG = HERE / "fig"
FIG.mkdir(exist_ok=True)
W = json.loads((HERE / "_work/window.json").read_text())

# Cross-check the re-scored metrics against the project's own saved outputs.
m1 = pd.read_csv(SRC / "reports/improvement_round_1/metric_table.csv").set_index("model")
r2 = json.loads((SRC / "reports/round2_training_summary.json").read_text())["test_metrics"]
r3 = json.loads((SRC / "reports/round3_training_summary.json").read_text())["test_metrics"]
assert abs(W["baseline"]["auc"] - m1.loc["baseline", "ovr_auc"]) < 1e-9
assert abs(W["baseline"]["ret"] - m1.loc["baseline", "return"]) < 1e-9
assert abs(W["round1"]["ret"] - m1.loc["enhanced_policy", "return"]) < 1e-9
assert abs(W["round2"]["return"] - r2["strategy_return"]) < 1e-9
assert abs(W["round3"]["return"] - r3["strategy_return"]) < 1e-9
assert abs(W["round3"]["auc"] - r3["ovr_auc"]) < 1e-9

c = pd.read_csv(HERE / "_work/curves.csv", parse_dates=["Datetime"])
c["et"] = c["Datetime"].dt.tz_convert("America/New_York")
c["day"] = c["et"].dt.date
x = np.arange(len(c))
first = c.groupby("day").head(1).index.to_numpy()

# ── Figure 1: growth of $1 over the test window, one panel per round ─────────────────────
panels = [
    ("baseline", "Baseline", W["baseline"]["ret"], W["baseline"]["bh"]),
    ("round1", "Round 1: class weights, confidence gate", W["round1"]["ret"], W["round1"]["bh"]),
    ("round2", "Round 2: purged CV, calibration", W["round2"]["return"], W["round2"]["bh"]),
    ("round3", "Round 3: regularisation, regime features", W["round3"]["return"], W["round3"]["bh"]),
]
fig, axes = plt.subplots(2, 2, figsize=(COL_W, 3.1), sharex=True, sharey=True)
for ax, (col, title, ret, bh) in zip(axes.flat, panels):
    y = c[col].to_numpy()
    ok = ~np.isnan(y)
    # buy-and-hold rebased to the round's own first bar (round 3 starts a day later)
    i0 = int(np.argmax(ok))
    bh_all = c["buy_hold"].to_numpy()
    bh_line = np.where(ok, bh_all / bh_all[i0 - 1] if i0 else bh_all, np.nan)
    assert abs(bh_line[ok][-1] - 1 - bh) < 1e-9, (col, bh_line[ok][-1] - 1, bh)
    ax.axhline(1.0, color=INK, lw=0.6, zorder=1)
    ax.plot(x, bh_line, color=GREY, lw=1.1, zorder=2)
    ax.plot(x, y, color=BLUE, lw=1.3, zorder=3)
    ax.set_title(title, fontsize=7.5, pad=5)
    xe = x[ok][-1]
    close = abs(y[ok][-1] - bh_line[ok][-1]) < 0.012
    up = 4 if (close and y[ok][-1] >= bh_line[ok][-1]) else (-4 if close else 0)
    ax.annotate(f"{100 * ret:+.1f}%".replace("-", "−"), (xe, y[ok][-1]), xytext=(3, up),
                textcoords="offset points", va="center", fontsize=7, color=INK, weight="bold")
    ax.annotate(f"{100 * bh:+.1f}%".replace("-", "−"), (xe, bh_line[ok][-1]), xytext=(3, -up),
                textcoords="offset points", va="center", fontsize=7, color=MUTED)
    ax.set_xlim(0, len(c) + 70)
    ax.set_ylim(0.86, 1.06)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{100 * (v - 1):+.0f}%".replace("-", "−").replace("+0%", "0%")))
ticks = first[1::2]
for ax in axes[1]:
    ax.set_xticks(ticks, [pd.Timestamp(c["day"][i]).strftime("%-d %b") for i in ticks])
axes[0, 0].annotate("Strategy, after costs", (25, 0.925), fontsize=6.8, color=BLUE)
axes[0, 0].annotate("Buy and hold", (40, 1.035), fontsize=6.8, color=MUTED)
for ax in axes[:, 0]:
    ax.set_ylabel("Return")
fig.tight_layout(h_pad=1.0, w_pad=1.2)
fig.savefig(FIG / "curves.png", dpi=220)
save(fig, FIG / "curves.svg")

# ── Figure 2: AUC by round against chance; class mix train vs test vs predicted ───────────
mix = json.loads((HERE / "_work/mix.json").read_text())
fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 2.0), gridspec_kw=dict(width_ratios=[1, 1.25]))
rounds = ["Baseline", "Round 1", "Round 2", "Round 3"]
auc = [W["baseline"]["auc"], W["round1"]["auc"], W["round2"]["auc"], W["round3"]["auc"]]
a.grid(axis="y", visible=False); a.grid(axis="x", visible=True)
yy = np.arange(4)[::-1]
a.axvline(0.5, color=GREY, lw=1.0, ls=(0, (3, 2)))
a.hlines(yy, 0.5, auc, color=BLUE, lw=1.0, alpha=0.5)
a.scatter(auc, yy, color=BLUE, s=22, zorder=3)
for v, y_ in zip(auc, yy):
    a.annotate(f"{v:.3f}", (v, y_), xytext=(-5, 0), textcoords="offset points", ha="right",
               va="center", fontsize=7)
a.set_yticks(yy, rounds); a.tick_params(axis="y", length=0, labelcolor=INK)
a.set_xlim(0.40, 0.56)
a.annotate("chance", (0.5, 3.45), xytext=(3, 0), textcoords="offset points", fontsize=6.8,
           color=MUTED, va="center")
a.set_ylim(-0.5, 3.7)
a.set_title("Test ROC AUC (one-vs-rest)")
a.spines["left"].set_visible(False)

tr, te = W["baseline"]["train_class_share"], W["baseline"]["class_share"]
pr = mix["baseline"]
cls = ["Down", "Flat", "Up"]
vals = [[tr["0"], tr["1"], tr["2"]], [te["0"], te["1"], te["2"]],
        [pr["short"], pr["flat"], pr["long"]]]
labs = ["Training labels", "Test labels", "Baseline predictions"]
cols = [GREY, BLUE, ORANGE]
w = 0.26
for k, (v, lab, col) in enumerate(zip(vals, labs, cols)):
    xs = np.arange(3) + (k - 1) * w
    b.bar(xs, v, width=w * 0.92, color=col, label=lab, zorder=2)
    for xi, vi in zip(xs, v):
        b.annotate(f"{100 * vi:.0f}", (xi, vi), xytext=(0, 2), textcoords="offset points",
                   ha="center", va="bottom", fontsize=6.3, color=INK)
b.set_xticks(np.arange(3), cls); b.tick_params(axis="x", length=0, labelcolor=INK)
b.yaxis.set_major_formatter(pct()); b.set_ylim(0, 0.86)
b.set_title("Class mix, baseline (±0.30% over 1 hour)")
b.legend(loc="upper left", bbox_to_anchor=(0.0, 1.0), handlelength=0.9, fontsize=6.5)
fig.tight_layout(w_pad=2.0)
fig.savefig(FIG / "auc_mix.png", dpi=220)
save(fig, FIG / "auc_mix.svg")
print("ok")
