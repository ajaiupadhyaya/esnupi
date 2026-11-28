"""Figures + derived numbers for the ML strategies report.

Source (read-only): ~/Documents/machine learning/web/public/data/dashboard.json,
the only saved real-data backtest in the mltrade repo. Nothing is re-run; every
derived number is computed here from that file and checked against it.
"""
import json, math, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

REPO = Path.home() / "Documents/machine learning"
D = json.loads((REPO / "web/public/data/dashboard.json").read_text())
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
P, B, H, O, A = D["performance"], D["benchmark"], D["headline"], D["overfitting"], D["attribution"]
out = {}
N = D["meta"]["n_sessions"]; INIT = D["meta"]["reference_equity"]

# ── Growth: strategy CAGR reproduces the stored figure, so the same formula gives SPY's ──
eq = pd.DataFrame(P["equity_curve"]); eq["date"] = pd.to_datetime(eq["date"])
cagr = lambda final: (final / INIT) ** (252 / N) - 1
assert abs(cagr(eq.strategy.iloc[-1]) - P["annualized_return"]) < 2e-6, cagr(eq.strategy.iloc[-1])
out["strategy_cagr"] = cagr(eq.strategy.iloc[-1])
out["spy_cagr"] = cagr(eq.benchmark.iloc[-1])
out["strategy_multiple"] = eq.strategy.iloc[-1] / INIT
out["spy_multiple"] = eq.benchmark.iloc[-1] / INIT
out["years"] = N / 252

# ── Sharpe conventions: headline = arithmetic mean/sd·√252; cost table = geometric CAGR / vol ──
vol = P["annualized_volatility"]
out["sharpe_geometric_5bps"] = P["annualized_return"] / vol
cs5 = next(c for c in P["cost_sensitivity"] if c["bps"] == 5)
assert abs(out["sharpe_geometric_5bps"] - cs5["sharpe"]) < 1e-6
assert abs(cs5["annualized_return"] - P["annualized_return"]) < 1e-9
# arithmetic annual mean implied by the headline Sharpe, and the log-return identity that links the two
out["arith_annual_mean"] = P["sharpe"] * vol
out["log_identity_mean"] = math.log(1 + P["annualized_return"]) + vol ** 2 / 2
assert abs(out["arith_annual_mean"] - out["log_identity_mean"]) < 5e-4

# ── Drawdowns on the stored 315-point curves ──
dd = pd.DataFrame(P["drawdown"]); dd["date"] = pd.to_datetime(dd["date"])
spy_dd = eq.benchmark / eq.benchmark.cummax() - 1
out["strategy_dd_sampled_min"] = dd.dd.min()
out["spy_dd_sampled_min"] = spy_dd.min()
out["spy_dd_sampled_min_date"] = str(eq.date[spy_dd.idxmin()].date())
out["strategy_dd_sampled_min_date"] = str(dd.date[dd.dd.idxmin()].date())

# ── Warm-up: leading flat months in the OOS span ──
mon = P["monthly"]; flat = 0
for m in mon:
    if m["ret"] == 0.0: flat += 1
    else: break
out["leading_flat_months"] = flat
out["first_traded_month"] = f"{mon[flat]['year']}-{mon[flat]['month']:02d}"

# ── Calendar years ──
yr = P["yearly"]
out["years_beat_spy"] = [y["year"] for y in yr if y["strategy"] > y["benchmark"]]
out["years_negative"] = [y["year"] for y in yr if y["strategy"] < 0]
out["best_year"] = max(yr, key=lambda y: y["strategy"]); out["worst_year"] = min(yr, key=lambda y: y["strategy"])

# ── Windows ──
W = P["evaluation_windows"]
out["windows_positive"] = sum(w["sharpe"] > 0 for w in W); out["windows_n"] = len(W)
out["window_sharpe_median"] = float(np.median([w["sharpe"] for w in W]))
out["window_min"] = min(W, key=lambda w: w["sharpe"]); out["window_max"] = max(W, key=lambda w: w["sharpe"])

# ── Costs: return lost per bp, and the turnover it implies ──
c2, c10 = (next(c for c in P["cost_sensitivity"] if c["bps"] == b) for b in (2, 10))
out["ret_drag_per_bp"] = (c2["annualized_return"] - c10["annualized_return"]) / 8
out["turnover_annual"] = P["turnover"] * 252
out["implied_traded_notional"] = P["total_costs"] / 5e-4

# ── PBO: share of CSCV combinations with logit ≤ 0 equals the stored PBO ──
lh = O["logit_histogram"]
neg = sum(c for x, c in zip(lh["centres"], lh["counts"]) if x <= 0)
out["pbo_from_hist"] = neg / sum(lh["counts"]); out["pbo_combos"] = sum(lh["counts"])
assert abs(out["pbo_from_hist"] - O["pbo"]) < 1e-9

# ── Universe table: buy-and-hold return per ETF (dashboard key per_symbol_contribution) + latest weight ──
wts = {w["symbol"]: w for w in D["portfolio"]["weights"]}
fc = {f["symbol"]: f["predicted_forward_return"] for f in D["forecast"]["forecasts"]}
out["universe"] = [dict(symbol=s["symbol"], bh=s["return"], asset_class=wts[s["symbol"]]["asset_class"],
                        weight=wts[s["symbol"]]["weight"], forecast=fc[s["symbol"]]) for s in P["per_symbol_contribution"]]

# ═════════════════════════════ Figures ═════════════════════════════
idx_s, idx_b = eq.strategy / INIT * 100, eq.benchmark / INIT * 100
fig, (a1, a2) = plt.subplots(2, 1, figsize=(COL_W, 3.7), sharex=True,
                             gridspec_kw=dict(height_ratios=[2.1, 1], hspace=0.14))
a1.plot(eq.date, idx_b, color=GREY, lw=1.1)
a1.plot(eq.date, idx_s, color=BLUE, lw=1.4)
a1.set_yscale("log")
a1.set_yticks([100, 200, 400, 800]); a1.yaxis.set_major_formatter(num()); a1.yaxis.set_minor_formatter(num())
a1.minorticks_off()
a1.set_ylabel("Growth of 100 (log scale)")
label_end(a1, eq.date.iloc[-1], idx_b.iloc[-1], f"SPY {idx_b.iloc[-1]:,.0f}")
label_end(a1, eq.date.iloc[-1], idx_s.iloc[-1], f"Strategy {idx_s.iloc[-1]:,.0f}")
a2.fill_between(dd.date, dd.dd, 0, color=BLUE, alpha=0.16, lw=0)
a2.plot(dd.date, dd.dd, color=BLUE, lw=0.9)
a2.plot(eq.date, spy_dd, color=GREY, lw=0.9)
a2.set_ylabel("Drawdown"); a2.yaxis.set_major_formatter(pct()); a2.set_ylim(-0.38, 0.02)
a1.set_xlim(eq.date.iloc[0], eq.date.iloc[-1] + pd.Timedelta(days=900))
save(fig, FIG / "growth.svg")

fig, ax = plt.subplots(figsize=(COL_W, 2.35))
years = [y["year"] for y in yr]; x = np.arange(len(years)); w = 0.38
ax.bar(x - w / 2 - 0.01, [y["strategy"] for y in yr], w, color=BLUE, label="Strategy")
ax.bar(x + w / 2 + 0.01, [y["benchmark"] for y in yr], w, color=GREY, label="SPY")
ax.axhline(0, color=INK, lw=0.6)
ax.set_xticks(x, [("’" + str(y)[2:]) + ("*" if y in (2009, 2026) else "") for y in years])
ax.yaxis.set_major_formatter(pct()); ax.set_ylabel("Calendar-year return")
ax.legend(loc="upper left", ncol=2, handlelength=1, handleheight=0.8)
ax.margins(x=0.01)
save(fig, FIG / "yearly.svg")

fig, ax = plt.subplots(figsize=(COL_W, 2.1))
labels = [pd.Timestamp(w["start"]).strftime("’%y") for w in W]
vals = [w["sharpe"] for w in W]
ax.bar(np.arange(len(W)), vals, 0.62, color=BLUE)
ax.axhline(0, color=INK, lw=0.6)
for i, v in enumerate(vals):
    if v < 0:
        ax.text(i, v - 0.12, f"{v:.2f}".replace("-", "−"), ha="center", va="top", fontsize=6.6, color=INK)
ax.set_xticks(np.arange(len(W)), labels); ax.set_ylim(-1.5, 4.0)
ax.set_ylabel("Sharpe (CAGR ÷ vol)"); ax.yaxis.set_major_formatter(num(1))
ax.set_xlabel("Window start (252-session windows)")
ax.margins(x=0.01)
save(fig, FIG / "windows.svg")

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.35), gridspec_kw=dict(wspace=0.42, width_ratios=[1, 1.05]))
ex = A["exposures"][::-1]
a1.barh([e["factor"] for e in ex], [e["beta"] for e in ex], color=BLUE, height=0.56)
for i, e in enumerate(ex):
    a1.text(e["beta"] + 0.008, i, f"{e['beta']:.3f}  (t {e['tstat']:.1f})", va="center", fontsize=6.8, color=INK)
a1.set_xlim(0, 0.56); a1.grid(axis="x", color=GRID, lw=0.5); a1.grid(axis="y", visible=False)
a1.tick_params(axis="y", colors=INK, labelsize=7.2); a1.set_xlabel("Regression beta, daily returns")
a1.set_title(f"Macro-factor exposure (R² {A['r_squared']:.2f})")
cen, cnt = lh["centres"], lh["counts"]; step = cen[1] - cen[0]
a2.bar(cen, cnt, step * 0.82, color=[ORANGE if c <= 0 else BLUE for c in cen])
a2.axvline(0, color=INK, lw=0.6)
a2.text(-0.12, max(cnt) * 0.97, f"logit ≤ 0: {neg} of {sum(cnt)}\nPBO = {O['pbo']:.3f}", ha="right", va="top", fontsize=6.8, color=INK)
a2.set_xlabel("Logit of selected trial's out-of-sample rank"); a2.set_ylabel("CSCV combinations")
a2.set_title("Probability of backtest overfitting")
save(fig, FIG / "factors_pbo.svg")

json.dump(out, open(HERE / "derived.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in out.items() if k != "universe"}, indent=1, default=float))
for u in out["universe"]: print(u)
