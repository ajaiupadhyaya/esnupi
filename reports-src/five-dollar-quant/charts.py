"""Figures + derived numbers for the Five Dollar Quant report.

Saved results (read-only): ~/Documents/capitallimits/experiments/EXP-00{1,2,3}/results/summary.json.
Re-runs (this report): _work/replication.json and _work/sweep.json, produced by _work/scripts/*.py,
which run the repo's own engine, friction config 1.0.0 and seed 42 on its cached bars. Every
re-run that overlaps a saved figure is asserted equal to it below. Only aggregates are written.
"""
import json, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator  # noqa: E402
plt.rcParams["text.parse_math"] = False  # dollar signs are literal

REPO = Path.home() / "Documents" / "capitallimits"
S = {e: json.loads((REPO / "experiments" / e / "results" / "summary.json").read_text()) for e in ("EXP-001", "EXP-002", "EXP-003")}
R = json.loads((HERE / "_work" / "replication.json").read_text())
SW = json.loads((HERE / "_work" / "sweep.json").read_text())
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
out = {}
TIERS = ["5", "50", "500", "5000", "50000"]


def saved_tier(label, tier):
    for e in S.values():
        for s in e["strategies"]:
            if s["name"] == label:
                return s["tiers"][tier]
    raise KeyError(label)


# ── checks: every re-run that overlaps a saved number reproduces it ──────────
for lab, x in R["walkforward"].items():
    assert x["pbo_matches_saved"], lab
    for t, row in x["tiers"].items():
        assert row["matches_saved"], (lab, t)
        assert abs(row["dsr_recomputed"] - row["saved_dsr"]) < 1e-9, (lab, t)
for lab, x in R["exp001"].items():
    if lab != "drift_6040":
        assert all(r["matches_saved"] for r in x["full"].values()), lab
for lab, x in SW["wf"].items():
    for t in TIERS:
        k = str(float(t)) if str(float(t)) in x else str(int(float(t))) if str(int(float(t))) in x else t
        k = next(kk for kk in x if float(kk) == float(t))
        assert abs(x[k]["cagr"] - saved_tier(lab, t)["cagr"]) < 1e-9, (lab, t)
for t in TIERS:
    k = next(kk for kk in SW["6040"] if float(kk) == float(t))
    assert abs(SW["6040"][k]["cagr"] - saved_tier("balanced_6040_combo", t)["cagr"]) < 1e-9
    assert SW["6040"][k]["rejections"] == saved_tier("balanced_6040_combo", t)["n_rejections"]
out["checks"] = "all overlapping re-run figures equal the saved summaries"

YEARS = R["walkforward"]["zscore_reversion_SPY"]["tiers"]["5"]["n_obs"] / 252
out["oos_sessions"] = R["walkforward"]["zscore_reversion_SPY"]["tiers"]["5"]["n_obs"]
out["oos_years"] = YEARS
out["folds"] = R["walkforward"]["zscore_reversion_SPY"]["folds"]
out["power"] = R["power"]

NAMES = {"zscore_reversion_SPY": "Z-score SPY", "rsi_reversion_SPY": "RSI SPY", "bollinger_SPY": "Bollinger SPY",
         "zscore_reversion_IWM": "Z-score IWM", "ma_crossover_SPY": "MA cross SPY", "donchian_SPY": "Donchian SPY",
         "ma_crossover_QQQ": "MA cross QQQ", "donchian_QQQ": "Donchian QQQ"}


def logx(ax, lo, hi, ticks):
    ax.set_xscale("log"); ax.set_xlim(lo, hi)
    ax.xaxis.set_major_locator(FixedLocator(ticks)); ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))


# ── Figure 1: capital sweep ─────────────────────────────────────────────────
def series(lab):
    x = SW["wf"][lab]; ks = sorted(x, key=float)
    return np.array([float(k) for k in ks]), np.array([x[k]["cagr"] for k in ks])

fig, ax = plt.subplots(figsize=(COL_W, 3.15))
BH = json.loads((HERE / "_work" / "bh_oos.json").read_text()); out["bh_oos"] = BH
bh = BH["SPY_5"]["cagr"]; assert abs(bh - BH["SPY_50000"]["cagr"]) < 1e-9
ax.axhline(bh, color=GREY, lw=1.0, ls=(0, (4, 3)))
ax.annotate(f"Buy-and-hold SPY over the same test folds, {bh*100:.2f}% at every tier", (2.1, bh), xytext=(0, 4), textcoords="offset points", fontsize=7, color=MUTED)
ax.axhline(0, color=INK, lw=0.6)
for lab, col, dy in (("donchian_SPY", AQUA, 4), ("ma_crossover_SPY", ORANGE, -5), ("zscore_reversion_SPY", BLUE, 0)):
    xs, ys = series(lab)
    ax.plot(xs, ys, color=col, lw=1.4)
    sx = [float(t) for t in TIERS]; sy = [saved_tier(lab, t)["cagr"] for t in TIERS]
    ax.plot(sx, sy, "o", ms=4.2, color=col, mec="white", mew=0.8, zorder=4)
    label_end(ax, xs[-1], ys[-1], NAMES[lab] + f"  {ys[-1]*100:.2f}%", dx=6, dy=dy)
z = SW["wf"]["zscore_reversion_SPY"]
z10, z15 = next(z[k] for k in z if float(k) == 10)["cagr"], next(z[k] for k in z if float(k) == 15)["cagr"]
out["z_spy_10"], out["z_spy_15"] = z10, z15
sgn = lambda v: f"{v*100:+.2f}%".replace("-", "−")
ax.annotate(f"Z-score SPY turns positive\nbetween $10 ({sgn(z10)}) and $15 ({sgn(z15)})", (12.2, 0.0), xytext=(22, -0.03),
            textcoords="data", fontsize=7, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.6))
ax.annotate(f"$5: {saved_tier('zscore_reversion_SPY','5')['cagr']*100:.2f}%".replace("-", "−"), (5, saved_tier("zscore_reversion_SPY", "5")["cagr"]),
            xytext=(5, -10), textcoords="offset points", fontsize=7, color=INK, ha="left")
logx(ax, 1.8, 50000, [2, 5, 10, 50, 100, 500, 1000, 5000, 50000])
ax.set_ylim(-0.045, 0.125); ax.yaxis.set_major_formatter(pct(0))
ax.set_ylabel("Net CAGR, out of sample"); ax.set_xlabel("Starting capital (log scale)")
fig.subplots_adjust(right=0.80)
fig.savefig(FIG / "sweep.png", dpi=220); save(fig, FIG / "sweep.svg")

# ── Figure 2: the fee floor (model) and its measured drag ───────────────────
cfgp = dict(spread_rt_bps=2.0, sec_rate=0.0000278, sec_min=0.01, taf_share=0.000166, taf_min=0.01, taf_cap=8.30, px=300.0)
def rt_bps(n):
    sec = np.maximum(cfgp["sec_min"], n * cfgp["sec_rate"])
    taf = np.minimum(cfgp["taf_cap"], np.maximum(cfgp["taf_min"], n / cfgp["px"] * cfgp["taf_share"]))
    return cfgp["spread_rt_bps"] + (sec + taf) / n * 1e4
out["rt_bps"] = {f"{n:g}": float(rt_bps(np.array(n))) for n in (4.5, 45, 450, 4500, 45000)}
out["sec_floor_binds_below"] = cfgp["sec_min"] / cfgp["sec_rate"]
out["taf_floor_binds_below_shares"] = cfgp["taf_min"] / cfgp["taf_share"]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.75), gridspec_kw={"wspace": 0.32})
ns = np.logspace(0, 5, 400)
a1.plot(ns, rt_bps(ns), color=BLUE, lw=1.5)
a1.axhline(2.0, color=GREY, lw=1.0, ls=(0, (4, 3)))
a1.annotate("Spread alone, 2 bp", (1.15, 2.0), xytext=(0, 3), textcoords="offset points", fontsize=7, color=MUTED)
for n, lbl in ((4.5, "$5 tier"), (45, "$50"), (450, "$500")):
    v = float(rt_bps(np.array(n)))
    a1.plot([n], [v], "o", ms=4, color=BLUE, mec="white", mew=0.8, zorder=4)
    a1.annotate(f"{lbl}: {v:.1f} bp", (n, v), xytext=(6, 4), textcoords="offset points", fontsize=7, color=INK)
a1.set_yscale("log"); a1.set_ylim(1.5, 300)
a1.yaxis.set_major_locator(FixedLocator([2, 5, 10, 20, 50, 100, 200])); a1.yaxis.set_minor_locator(NullLocator())
a1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
logx(a1, 1, 1e5, [1, 10, 100, 1000, 10000, 100000])
a1.set_xlabel("Position sold (log scale)"); a1.set_ylabel("Round-trip cost, basis points (log)")
a1.set_title("Round-trip friction on SPY, model v1.0.0")

pts = []
for lab, x in R["walkforward"].items():
    r = x["tiers"]["5"]
    exits = r["full"]["sells"] / YEARS
    drag = r["spread"]["cagr"] - r["spread_fees"]["cagr"]
    pts.append((lab, exits, drag))
out["fee_drag_5"] = {lab: {"exits_per_year": e, "drag_pp": d * 100} for lab, e, d in pts}
xx = np.linspace(0, 4.6, 10)
a2.plot(xx, xx * 0.02 / 4.5, color=GREY, lw=1.0, ls=(0, (4, 3)))
a2.annotate("Dashed: $0.02 per exit on a\n$4.50 position, 0.44 points each", (4.75, 0.0012), fontsize=6.8, color=MUTED, ha="right", va="bottom")
offs = {"zscore_reversion_SPY": ("Z-score SPY", -6, 0, "right"), "zscore_reversion_IWM": ("Z-score IWM", 6, -2, "left"),
        "bollinger_SPY": ("Bollinger SPY", 6, 2, "left"), "rsi_reversion_SPY": ("RSI SPY,\nDonchian SPY", -6, 3, "right"),
        "ma_crossover_SPY": ("MA cross SPY,\nMA cross QQQ", 6, -5, "left"), "donchian_QQQ": ("Donchian QQQ", 6, -2, "left")}
for lab, e, d in pts:
    a2.plot([e], [d], "o", ms=4.2, color=BLUE, mec="white", mew=0.8, zorder=4)
    if lab in offs:
        t, dx, dy, ha = offs[lab]
        a2.annotate(t, (e, d), xytext=(dx, dy), textcoords="offset points", fontsize=6.6, color=INK, ha=ha, va="center")
a2.set_xlim(0, 4.8); a2.set_ylim(0, 0.021); a2.yaxis.set_major_locator(FixedLocator([0, 0.005, 0.01, 0.015, 0.02]))
a2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v*100:.1f}"))
a2.set_xlabel("Exits a year at $5 (sales executed)"); a2.set_ylabel("CAGR lost to the fee floor, points")
a2.set_title("Measured drag at $5, eight strategies")
fig.savefig(FIG / "friction.png", dpi=220); save(fig, FIG / "friction.svg")

# ── Figure 3: z-score SPY, cost channel vs selection channel ────────────────
zs = R["walkforward"]["zscore_reversion_SPY"]
grid = {"$50,000": [zs["tiers"]["50000"]["gross"]["cagr"], zs["tiers"]["50000"]["full"]["cagr"], zs["params50k_at_5"]["cagr"]],
        "$5": [zs["tiers"]["5"]["gross"]["cagr"], zs["params5_at_50k"]["cagr"], zs["tiers"]["5"]["full"]["cagr"]]}
out["z_decomp"] = grid
cats = ["No friction", "Traded at $50,000", "Traded at $5"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.7), gridspec_kw={"wspace": 0.34, "width_ratios": [1.05, 1]})
y = np.arange(3)[::-1]; h = 0.36
for i, (k, col) in enumerate((("$50,000", BLUE), ("$5", ORANGE))):
    vals = grid[k]
    a1.barh(y + (h / 2 if i == 0 else -h / 2), vals, height=h, color=col)
    for yy, v in zip(y + (h / 2 if i == 0 else -h / 2), vals):
        a1.annotate(f"{v*100:+.2f}%".replace("-", "−"), (v, yy), xytext=(3 if v >= 0 else -3, 0), textcoords="offset points",
                    va="center", ha="left" if v >= 0 else "right", fontsize=6.8, color=INK)
a1.axvline(0, color=INK, lw=0.6)
a1.set_yticks(y, cats); a1.tick_params(axis="y", length=0)
a1.set_xlim(-0.042, 0.05); a1.xaxis.set_major_formatter(pct(0)); a1.grid(axis="x", color=GRID, lw=0.5); a1.grid(axis="y", visible=False)
a1.set_xlabel("Net CAGR, out of sample")
a1.set_title("Parameters chosen at $50,000 (blue) or $5 (orange)")
cfg_names = [f"{w}/{z:g}" for w in (5, 10, 20) for z in (1.0, 1.5, 2.0)]
s5, s50 = np.array(zs["is_sharpes_5"]), np.array(zs["is_sharpes_50000"])
order = np.argsort(s50)
yy = np.arange(len(order))
for j, k in enumerate(order):
    a2.plot([s5[k], s50[k]], [j, j], color=GRID, lw=2.2, solid_capstyle="butt", zorder=1)
a2.plot(s50[order], yy, "o", ms=4.2, color=BLUE, mec="white", mew=0.8, zorder=3)
a2.plot(s5[order], yy, "o", ms=4.2, color=ORANGE, mec="white", mew=0.8, zorder=3)
a2.set_yticks(yy, [cfg_names[k] + (" *" if cfg_names[k] == "5/2" else "") for k in order]); a2.tick_params(axis="y", length=0)
a2.axvline(0, color=INK, lw=0.6); a2.grid(axis="x", color=GRID, lw=0.5); a2.grid(axis="y", visible=False)
a2.set_xlim(-0.4, 0.75); a2.set_xlabel("In-sample Sharpe, 2016–22")
a2.set_title("Nine z-score settings (window / entry z)")
a2.annotate("$50,000", (s50[order][-1], yy[-1]), xytext=(5, 0), textcoords="offset points", va="center", fontsize=6.8, color=INK)
a2.annotate("$5", (s5[order][-1], yy[-1]), xytext=(-5, 0), textcoords="offset points", va="center", ha="right", fontsize=6.8, color=INK)
fig.savefig(FIG / "zscore.png", dpi=220); save(fig, FIG / "zscore.svg")
out["z_is_sharpes"] = {"names": cfg_names, "s5": list(s5), "s50k": list(s50)}

# ── Figure 4: 60/40 rejections and drift ───────────────────────────────────
b = SW["6040"]; ks = sorted(b, key=float)
xs = np.array([float(k) for k in ks]); tr = np.array([b[k]["trades"] for k in ks]); rj = np.array([b[k]["rejections"] for k in ks])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.6), gridspec_kw={"wspace": 0.3})
a1.plot(xs, tr, color=BLUE, lw=1.5); a1.plot(xs, rj, color=ORANGE, lw=1.5)
for t in TIERS:
    s = saved_tier("balanced_6040_combo", t)
    a1.plot([float(t)], [s["n_trades"]], "o", ms=3.8, color=BLUE, mec="white", mew=0.7, zorder=4)
    a1.plot([float(t)], [s["n_rejections"]], "o", ms=3.8, color=ORANGE, mec="white", mew=0.7, zorder=4)
a1.annotate("Orders rejected", (xs[-1], rj[-1]), xytext=(-2, 7), textcoords="offset points", ha="right", fontsize=7, color=INK)
a1.annotate("Trades executed", (xs[-1], tr[-1]), xytext=(-2, 7), textcoords="offset points", ha="right", fontsize=7, color=INK)
a1.annotate("$5: 4 trades,\n141 rejections", (2.25, 92), fontsize=6.8, color=INK)
logx(a1, 1.8, 50000, [2, 10, 100, 1000, 10000])
a1.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v/1000:,.0f}k" if v >= 1000 else f"${v:,.0f}"))
a1.set_ylim(0, 165); a1.set_xlabel("Starting capital (log scale)"); a1.set_ylabel("Count over 72 monthly rebalances")
a1.set_title("60/40 SPY/TLT: orders, 2016–22")
import datetime as dt
m5 = R["exp001"]["drift_6040"]["monthly_5"]; m50 = R["exp001"]["drift_6040"]["monthly_50k"]
d5 = [dt.date.fromisoformat(d) for d, _ in m5]; d50 = [dt.date.fromisoformat(d) for d, _ in m50]
a2.axhline(0.6, color=GREY, lw=1.0, ls=(0, (4, 3)))
a2.annotate("Target 60%", (d5[2], 0.6), xytext=(0, -10), textcoords="offset points", fontsize=7, color=MUTED)
a2.plot(d50, [v for _, v in m50], color=ORANGE, lw=1.2); a2.plot(d5, [v for _, v in m5], color=BLUE, lw=1.5)
dr = R["exp001"]["drift_6040"]
a2.annotate(f"$5 account, peak {dr['spy_share_5']['max']*100:.1f}%", (dt.date(2021, 2, 28), 0.731), xytext=(-6, 2), textcoords="offset points", ha="right", fontsize=7, color=INK)
a2.annotate("$50,000 account", (dt.date(2016, 9, 1), 0.53), fontsize=7, color=INK)
a2.set_ylim(0.45, 0.78); a2.yaxis.set_major_formatter(pct(0)); a2.set_ylabel("SPY share of invested assets")
a2.set_title("Portfolio drift, month-end")
import matplotlib.dates as mdates
a2.xaxis.set_major_locator(mdates.YearLocator()); a2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
fig.savefig(FIG / "balanced.png", dpi=220); save(fig, FIG / "balanced.svg")
out["balanced_sweep"] = {k: b[k] for k in ks}
out["balanced_drift"] = {k: v for k, v in dr.items() if not k.startswith("monthly")}

# ── Figure 5: what the sample can resolve ───────────────────────────────────
labs = ["donchian_QQQ", "donchian_SPY", "ma_crossover_QQQ", "ma_crossover_SPY", "rsi_reversion_SPY", "bollinger_SPY", "zscore_reversion_SPY", "zscore_reversion_IWM"]
fig, ax = plt.subplots(figsize=(COL_W, 2.65))
yy = np.arange(len(labs))[::-1]
for j, lab in zip(yy, labs):
    s5, s50 = saved_tier(lab, "5")["sharpe"], saved_tier(lab, "50000")["sharpe"]
    ax.plot([s5, s50], [j, j], color=GRID, lw=2.2, solid_capstyle="butt", zorder=1)
    ax.plot([s50], [j], "o", ms=4.2, color=BLUE, mec="white", mew=0.8, zorder=3)
    ax.plot([s5], [j], "o", ms=4.2, color=ORANGE, mec="white", mew=0.8, zorder=3)
mds = R["power"]
for v, txt in ((mds["oos_mds"], f"Resolvable in the\n4.8-year test: {mds['oos_mds']:.2f}"), (mds["24m"], f"24-month forward\nrun: {mds['24m']:.2f}"), (mds["12m"], f"12 months:\n{mds['12m']:.2f}")):
    ax.axvline(v, color=GREY, lw=1.0, ls=(0, (4, 3)))
    ax.annotate(txt, (v, 3.5), xytext=(4, 0), textcoords="offset points", fontsize=6.8, color=MUTED, va="center")
ax.axvline(0, color=INK, lw=0.6)
ax.set_yticks(yy, [NAMES[l] for l in labs]); ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=GRID, lw=0.5); ax.grid(axis="y", visible=False)
ax.set_xlim(-0.45, 3.05); ax.set_xlabel("Annualised Sharpe ratio")
ax.annotate("$50,000", (saved_tier("donchian_QQQ", "50000")["sharpe"], yy[0]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=6.8, color=INK)
ax.annotate("$5", (saved_tier("donchian_QQQ", "5")["sharpe"], yy[0]), xytext=(-6, 0), textcoords="offset points", va="center", ha="right", fontsize=6.8, color=INK)
fig.savefig(FIG / "power.png", dpi=220); save(fig, FIG / "power.svg")

# ── derived numbers quoted in the text ──────────────────────────────────────
e1 = R["exp001"]["balanced_6040_combo"]
out["balanced_5_nomin"] = e1["spread_fees"]["5"]
out["balanced_gross"] = e1["gross"]["5"]
out["balanced_reasons"] = {t: e1["full"][t]["reasons"] for t in TIERS}
out["stress"] = {lab: x["stress"] for lab, x in R["walkforward"].items()}
out["stress_bh_6040_5"] = {lab: R["exp001"][lab]["stress5"] for lab in R["exp001"] if lab != "drift_6040"}
out["pbo"] = {lab: {"5": x["pbo_5"], "50000": x["pbo_50000"]} for lab, x in R["walkforward"].items()}
out["is_sharpe_max"] = {lab: {"5": max(x["is_sharpes_5"]), "50000": max(x["is_sharpes_50000"])} for lab, x in R["walkforward"].items()}
out["gross_full"] = {lab: {t: {"gross": x["tiers"][t]["gross"]["cagr"], "spread": x["tiers"][t]["spread"]["cagr"], "fees": x["tiers"][t]["spread_fees"]["cagr"],
                               "full": x["tiers"][t]["full"]["cagr"], "trades": x["tiers"][t]["full"]["trades"], "sells": x["tiers"][t]["full"]["sells"],
                               "cost_cents": x["tiers"][t]["full"]["total_cents"]} for t in ("5", "50000")} for lab, x in R["walkforward"].items()}
out["sweep_6040_rows"] = len(ks)
(HERE / "derived.json").write_text(json.dumps(out, indent=1, default=str))
print("ok", {k: out[k] for k in ("oos_sessions", "rt_bps", "z_spy_10", "z_spy_15")})
