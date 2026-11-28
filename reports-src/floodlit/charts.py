"""Figures for the Floodlit technical brief. Reads saved model outputs from ~/Documents/worldcup (read-only)."""
import sys, json, glob
from pathlib import Path
from datetime import datetime
sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

SRC = Path.home() / "Documents" / "worldcup"
OUT = Path(__file__).parent / "fig"
OUT.mkdir(exist_ok=True)


def both(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=220)
    save(fig, OUT / f"{name}.svg")


# ── Figure: calibration (reliability) from data/predictions/calibration.json ──
cal = json.loads((SRC / "data/predictions/calibration.json").read_text())
rel = cal["reliability"]
pred = [b["predicted"] for b in rel]
obs = [b["observed"] for b in rel]
n = [b["n"] for b in rel]
assert sum(n) == 3 * 954, sum(n)
assert abs(cal["brier"] - 0.5316) < 1e-3 and abs(cal["logloss"] - 0.9017) < 1e-3

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.45), gridspec_kw={"width_ratios": [1.15, 1]})
a1.plot([0, 1], [0, 1], color=GREY, lw=0.8, ls=(0, (3, 2)), zorder=1)
a1.plot(pred, obs, color=BLUE, lw=0.9, zorder=2)
a1.scatter(pred, obs, s=[max(8, v / 5) for v in n], color=BLUE, edgecolor="white", linewidth=0.6, zorder=3)
a1.set_xlim(0, 1); a1.set_ylim(0, 1)
a1.xaxis.set_major_formatter(pct()); a1.yaxis.set_major_formatter(pct())
a1.set_xlabel("Predicted probability (bin mean)")
a1.set_ylabel("Observed frequency")
a1.set_title("Reliability, 954 out-of-sample matches")
a1.grid(axis="x", color=GRID, lw=0.5)
# label the biggest gap and an extreme bin
i = max(range(len(rel)), key=lambda k: abs(pred[k] - obs[k]))
a1.annotate(f"{pred[i]*100:.0f}% pred, {obs[i]*100:.0f}% obs", (pred[i], obs[i]), xytext=(8, -14), textcoords="offset points", fontsize=6.5, color=INK,
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5))
a1.annotate(f"{pred[-1]*100:.0f}% pred, {obs[-1]*100:.0f}% obs", (pred[-1], obs[-1]), xytext=(-46, 4), textcoords="offset points", fontsize=6.5, color=INK)
a1.annotate(f"{pred[2]*100:.0f}% pred, {obs[2]*100:.0f}% obs\n(n = {n[2]})", (pred[2], obs[2]), xytext=(-8, 22), textcoords="offset points", fontsize=6.5, color=INK, ha="center",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5))

mids = [b["binMid"] for b in rel]
a2.bar(mids, n, width=0.085, color=BLUE, alpha=0.85)
a2.set_xlim(0, 1)
a2.xaxis.set_major_formatter(pct())
a2.set_xlabel("Predicted probability bin")
a2.set_title("Forecasts per bin (3 outcomes × 954 matches)")
for x, v in zip(mids, n):
    a2.text(x, v + 12, f"{v}", ha="center", fontsize=6, color=MUTED)
a2.set_ylim(0, max(n) * 1.15)
fig.tight_layout(w_pad=2.2)
both(fig, "calibration")

# ── Figure: title odds across every saved snapshot ──
rows = []
for f in sorted(glob.glob(str(SRC / "data/predictions/history/*.json"))):
    d = json.loads(Path(f).read_text())
    t = datetime.strptime(d["generatedAt"], "%Y-%m-%dT%H:%M:%SZ")
    rows.append((t, {x["id"]: x["winCup"] for x in d["teams"]}, len(d.get("fixtures", []))))
rows = [r for r in rows if sum(r[1].values()) > 0.5]  # first file predates the 2026 draw wiring (all zeros)
print("snapshots plotted", len(rows), rows[0][0], rows[-1][0])
teams = [("argentina", "Argentina", BLUE), ("morocco", "Morocco", ORANGE), ("spain", "Spain", AQUA)]
fig, ax = plt.subplots(figsize=(COL_W, 2.2))
for tid, name, col in teams:
    xs = [r[0] for r in rows]; ys = [r[1].get(tid, 0) for r in rows]
    ax.plot(xs, ys, color=col, lw=1.1)
    label_end(ax, xs[-1], ys[-1], f"{name} {ys[-1]*100:.1f}%", dy={"morocco": 4, "spain": -4}.get(tid, 0))
others = sorted({k for r in rows for k in r[1]} - {t[0] for t in teams})
for tid in others:
    ys = [r[1].get(tid, 0) for r in rows]
    if max(ys) > 0.06:
        ax.plot([r[0] for r in rows], ys, color=GREY, lw=0.6, alpha=0.6, zorder=0)
gs_end = datetime(2026, 6, 28)
mc = datetime(2026, 6, 28, 0, 0)
ax.axvline(gs_end, color=INK, lw=0.6)
ax.annotate("28 Jun: group stage over; friendly\ndown-weight and fitted ρ shipped", (gs_end, 0.395), xytext=(5, 0), textcoords="offset points", fontsize=6.5, va="top", color=INK)
ax.axvspan(datetime(2026, 6, 28), rows[-1][0], color=WASH, zorder=-1)
ax.text(datetime(2026, 7, 21), 0.165, "No knockout result ever reaches the model: the bracket\nstays at the round of 32 and only run-to-run noise moves it",
        fontsize=6.5, color=MUTED, ha="center", va="center")
ax.yaxis.set_major_formatter(pct())
ax.set_ylim(0, 0.40)
ax.set_ylabel("P(win the Cup)")
ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%-d %b"))
ax.set_xlim(rows[0][0], rows[-1][0])
ax.set_title(f"Title odds in all {len(rows)} saved snapshots (grey: other teams above 6%)")
fig.tight_layout()
fig.subplots_adjust(right=0.86)
both(fig, "title_odds")
