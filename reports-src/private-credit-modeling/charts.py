"""Figures + derived numbers for the Private Credit report.

Sources (read-only): ~/Documents/privatecredit/dist/research.json and the
bundled SQLite price snapshot data/db/privatecredit.db. The basket is
recomputed with the repo's own method and checked against research.json
before anything is drawn.
"""
import json, sqlite3, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

REPO = Path.home() / "Documents/privatecredit"
sys.path.insert(0, str(REPO))
from src.models.liquidity_stress import liquidity_stress_simulation  # noqa: E402

FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
R = json.loads((REPO / "dist/research.json").read_text())
TICKERS = ["ARCC", "FSK", "MAIN", "OBDC", "PSEC"]
out = {}

# ── Market: recompute the basket exactly as scripts/build_portfolio.py does ──
with sqlite3.connect(f"file:{REPO/'data/db/privatecredit.db'}?mode=ro", uri=True) as c:
    px = pd.read_sql("SELECT Date, ARCC, FSK, MAIN, OBDC, PSEC FROM bdc_prices ORDER BY Date", c,
                     parse_dates=["Date"]).set_index("Date")
px = px[TICKERS].dropna().sort_index()
ret = px.pct_change(fill_method=None).iloc[1:].mean(axis=1)
idx = pd.concat([pd.Series([100.0], index=px.index[:1]), 100 * (1 + ret).cumprod()])
dd = idx / idx.cummax() - 1
assert len(idx) == R["market"]["observations"]
assert abs(dd.min() - R["market"]["max_drawdown"]) < 1e-12
assert abs(idx.iloc[-1] - R["market"]["final_index"]) < 1e-9
trough = dd.idxmin(); peak = idx[:trough].idxmax()
recovered = idx[trough:][idx[trough:] >= idx[peak]].index
out["market"] = dict(start=str(idx.index[0].date()), end=str(idx.index[-1].date()), n=len(idx),
                     max_dd=dd.min(), trough=str(trough.date()), peak=str(peak.date()),
                     recovered=str(recovered[0].date()) if len(recovered) else None,
                     final=idx.iloc[-1], ath=idx.max(), ath_date=str(idx.idxmax().date()),
                     dd_end=dd.iloc[-1],
                     ann_vol=ret.std() * np.sqrt(252))
yrs = (idx.index[-1] - idx.index[0]).days / 365.25
out["market"]["cagr"] = (idx.iloc[-1] / 100) ** (1 / yrs) - 1
tick = []
for t in TICKERS:
    s = px[t]; tdd = s / s.cummax() - 1
    tick.append(dict(ticker=t, start=s.iloc[0], end=s.iloc[-1], chg=s.iloc[-1] / s.iloc[0] - 1,
                     max_dd=tdd.min(), trough=str(tdd.idxmin().date()),
                     vol=s.pct_change().std() * np.sqrt(252)))
out["tickers"] = tick

fig, (a1, a2) = plt.subplots(2, 1, figsize=(COL_W, 3.6), sharex=True,
                             gridspec_kw=dict(height_ratios=[2.1, 1], hspace=0.14))
a1.plot(idx.index, idx.values, color=BLUE, lw=1.1)
a1.axhline(100, color=GREY, lw=0.6, ls=(0, (3, 2)))
a1.set_ylabel("Index (18 Jul 2019 = 100)")
a1.yaxis.set_major_formatter(num())
a1.set_ylim(38, 215)
a1.annotate(f"Trough {trough:%d %b %Y}, {dd.min()*100:.1f}% from peak".replace("-", "−"),
            (trough, idx[trough]), xytext=(trough + pd.Timedelta(days=60), 44), fontsize=7, va="center",
            arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.5, shrinkA=2, shrinkB=2))
label_end(a1, idx.index[-1], idx.iloc[-1], f"{idx.iloc[-1]:.1f}")
a2.fill_between(dd.index, dd.values, 0, color=BLUE, alpha=0.18, lw=0)
a2.plot(dd.index, dd.values, color=BLUE, lw=0.7)
a2.set_ylabel("Drawdown")
a2.yaxis.set_major_formatter(pct())
a2.set_ylim(-0.6, 0.02)
for a in (a1, a2):
    a.margins(x=0.005)
a1.set_xlim(idx.index[0], idx.index[-1] + pd.Timedelta(days=95))
save(fig, FIG / "basket.svg")

# ── Credit: ROC + calibration, both models ──
C = R["credit"]; M = {m["name"]: m for m in C["models"]}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.9), gridspec_kw=dict(wspace=0.32))
for (name, m), col in zip(M.items(), [BLUE, ORANGE]):
    roc = m["roc"]
    xs = [p[0] for p in roc] if isinstance(roc[0], list) else [p["x"] for p in roc]
    ys = [p[1] for p in roc] if isinstance(roc[0], list) else [p["y"] for p in roc]
    a1.plot(xs, ys, color=col, lw=1.4, label=f"{name}  AUC {m['auc']:.3f}")
    cal = m["calibration"]
    pr = [p["predicted"] for p in cal]; ac = [p["actual"] for p in cal]
    a2.plot(pr, ac, color=col, lw=1.2, marker="o", ms=3.6, mec="white", mew=0.8, label=name)
a1.plot([0, 1], [0, 1], color=GREY, lw=0.6, ls=(0, (3, 2)))
a1.set(xlim=(0, 1), ylim=(0, 1.01), xlabel="False-positive rate", ylabel="True-positive rate")
a1.set_title("ROC, holdout (n = 10,103)")
a1.legend(loc="lower right", handlelength=1.4)
a1.grid(axis="x", color=GRID, lw=0.5)
a2.plot([0, 0.62], [0, 0.62], color=GREY, lw=0.6, ls=(0, (3, 2)))
a2.set(xlim=(0, 0.62), ylim=(0, 0.62), xlabel="Mean predicted default probability", ylabel="Observed default rate")
a2.xaxis.set_major_formatter(pct()); a2.yaxis.set_major_formatter(pct())
a2.set_title("Calibration, 8 quantile bins")
a2.legend(loc="upper left", handlelength=1.4)
a2.grid(axis="x", color=GRID, lw=0.5)
save(fig, FIG / "roc_calibration.svg")
out["calibration"] = {n: [(p["predicted"], p["actual"]) for p in m["calibration"]] for n, m in M.items()}

# ── Stress: expected loss by scenario ──
S = C["stress"]
fig, ax = plt.subplots(figsize=(COL_W, 1.55))
names = [s["scenario"] for s in S][::-1]; rates = [s["loss_rate"] for s in S][::-1]
ax.barh(names, rates, color=BLUE, height=0.56)
for y, s in enumerate(S[::-1]):
    ax.text(s["loss_rate"] + 0.0006, y, f"{s['loss_rate']*100:.2f}%   ${s['expected_loss']/1e9:.2f}bn",
            va="center", fontsize=7, color=INK)
ax.xaxis.set_major_formatter(pct(1)); ax.set_xlim(0, 0.052)
ax.grid(axis="x", color=GRID, lw=0.5); ax.grid(axis="y", visible=False)
ax.set_xlabel("Expected loss / exposure at default")
ax.tick_params(axis="y", colors=INK, labelsize=7.5)
save(fig, FIG / "stress.svg")

# ── Liquidity: repo model, default case + sensitivity grid ──
base = liquidity_stress_simulation(100, .3, .1, .85)
assert np.allclose(base["remaining_assets"].values, [r["remaining_assets"] for r in R["liquidity"]])
out["liq_base"] = base.to_dict("records")
requests = [0.10, 0.20, 0.30, 0.40, 0.50]
gates = [0.05, 0.10, 0.20]
grid_q, grid_loss = [], []
for g in gates:
    rq, rl = [], []
    for q in requests:
        d = liquidity_stress_simulation(100, q, g, .85)
        rq.append(len(d)); rl.append(d["haircut_loss"].sum())
    grid_q.append(rq); grid_loss.append(rl)
out["liq_grid"] = dict(requests=requests, gates=gates, quarters=grid_q, loss=grid_loss)
real = [1.0, 0.95, 0.90, 0.85, 0.80, 0.70]
out["liq_real"] = [(r, liquidity_stress_simulation(100, .3, .1, r)["haircut_loss"].sum()) for r in real]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.45), gridspec_kw=dict(wspace=0.34, width_ratios=[1, 1]))
q = list(range(0, len(base) + 1)) + [len(base) + 0.6]
assets = [100] + list(base["remaining_assets"]) + [base["remaining_assets"].iloc[-1]]
pending = [30] + list(base["withdrawals_left"]) + [0.0]
a1.step(q, assets, where="post", color=BLUE, lw=1.4)
a1.step(q, pending, where="post", color=ORANGE, lw=1.4)
label_end(a1, q[-1], assets[-1], f"Assets {assets[-1]:.1f}", dx=0, dy=8, ha="right")
label_end(a1, q[-1], pending[-1], "Unpaid requests 0", dx=0, dy=7, ha="right")
a1.set(xticks=range(0, len(base) + 1), xlim=(-0.1, q[-1]), xlabel="Quarter", ylim=(0, 108),
       ylabel="Units (initial NAV = 100)")
a1.set_title("Base case: 30% request, 10% gate, 15% haircut")
for i, g in enumerate(gates):
    xs = [r * 100 for r in requests]
    a2.plot(xs, grid_q[i], color=SERIES[i], lw=1.3, marker="o", ms=3.4, mec="white", mew=0.7)
    label_end(a2, xs[-1], grid_q[i][-1], f"{g*100:.0f}% gate")
a2.set(xlabel="Redemption request (% of NAV)", ylabel="Quarters to pay in full", xlim=(8, 60),
       ylim=(0, 11), yticks=range(0, 11, 2))
a2.set_title("Time to clear the queue")
a2.xaxis.set_major_formatter(num(suffix="%"))
save(fig, FIG / "liquidity.svg")
# Haircut loss = request × (1/realization − 1) whenever assets suffice: the gate sets the pace, not the cost.
for i in range(len(gates)):
    for j, r in enumerate(requests):
        assert abs(grid_loss[i][j] - 100 * r * (1 / .85 - 1)) < 1e-9

json.dump(out, open(HERE / "derived.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float)[:4000])
