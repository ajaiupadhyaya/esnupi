"""Figures + derived numbers for the GPU Depreciation Cycle report.

Sources (read-only): ~/Documents/gpus-substack/gpu_econ_viz.py (imported, which
seeds NumPy with 42 and draws the four rental-price samples exactly as the repo
does) and d3_gpu_depreciation.json. Every input is an assumption hard-coded in
that script; nothing here is market data. The scenario JSON is checked against
its closed form before anything is drawn.
"""
import json, math, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
REPO = Path.home() / "Documents/gpus-substack"
sys.path.insert(0, str(REPO))
import gpu_econ_viz as g  # noqa: E402  (seed 42 + the four uniform price draws, at import)
import matplotlib  # noqa: E402

matplotlib.rcdefaults()  # undo the repo's seaborn theme before the house style loads
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
out = {}

# ── Rental-price inputs (uniform draws, gpu_econ_viz.py:29-32) ──
seg = {"H100 hyperscaler": (g.H100_HYPERSCALER, 3, 7), "H100 neocloud": (g.H100_NEOCLOUD, 1.3, 2.5),
       "A100 hyperscaler": (g.A100_HYPERSCALER, 2.5, 4), "A100 neocloud": (g.A100_NEOCLOUD, 0.8, 1.8)}
out["prices"] = {k: dict(lo=lo, hi=hi, mean=float(a.mean()), n=len(a)) for k, (a, lo, hi) in seg.items()}
h_hyp, h_neo = g.H100_HYPERSCALER.mean(), g.H100_NEOCLOUD.mean()
assert round(h_hyp, 2) == 4.96 and round(h_neo, 2) == 1.91  # the values printed on the repo's graph8.png
out["arbitrage"] = dict(AWS=h_hyp, GCP=h_hyp * 1.2, Azure=h_hyp * 1.4, Vast=h_neo, RunPod=h_neo * 1.1)
out["term_structure"] = {
    "AWS": list(h_hyp * np.array([1.00, 0.97, 0.94, 0.90, 0.84])),
    "Neocloud": list(h_neo * np.array([1.00, 0.95, 0.90, 0.84, 0.76]))}
out["cost_per_million_tokens"] = dict(hyperscaler=(1e6 / 2000) * h_hyp / 3600, neocloud=(1e6 / 2000) * h_neo / 3600)

# ── Scenario curves (export_d3_depreciation_dataset, gpu_econ_viz.py:743-754) ──
K = {("H100", "Base"): 0.030, ("H100", "Bull"): 0.022, ("H100", "Stress"): 0.041,
     ("A100", "Base"): 0.040, ("A100", "Bull"): 0.031, ("A100", "Stress"): 0.053}
J = json.loads((REPO / "d3_gpu_depreciation.json").read_text())
assert len(J) == 222
V = {}
for r in J:
    k = K[(r["gpu"], r["scenario"])]
    assert abs(r["value"] - round(100 * math.exp(-k * r["month"]), 3)) < 1e-9
    V.setdefault((r["gpu"], r["scenario"]), {})[r["month"]] = r["value"]

def loss(k, months=12):
    return 1 - math.exp(-k * months)

scen = []
for (gpu, s), k in K.items():
    scen.append(dict(gpu=gpu, scenario=s, k=k, m12=V[(gpu, s)][12], m24=V[(gpu, s)][24], m36=V[(gpu, s)][36],
                     half_life=math.log(2) / k, loss12=loss(k), annual_k=12 * k,
                     year_losses=[100 * (math.exp(-12 * k * (y - 1)) - math.exp(-12 * k * y)) for y in (1, 2, 3)]))
out["scenarios"] = scen

months = np.arange(0, 37)
fig, axes = plt.subplots(1, 2, figsize=(COL_W, 2.7), sharey=True, gridspec_kw=dict(wspace=0.08))
for ax, gpu in zip(axes, ["H100", "A100"]):
    for s, col in zip(["Bull", "Base", "Stress"], [AQUA, BLUE, ORANGE]):
        y = [V[(gpu, s)][m] for m in months]
        ax.plot(months, y, color=col, lw=1.5 if s == "Base" else 1.2)
        label_end(ax, 36, y[-1], f"{s} {y[-1]:.0f}")
    ax.set_title(f"{gpu}  ·  k = {K[(gpu,'Bull')]:.3f} / {K[(gpu,'Base')]:.3f} / {K[(gpu,'Stress')]:.3f} per month",
                 fontsize=7.5)
    ax.set(xlim=(0, 36), xticks=range(0, 37, 6), ylim=(0, 104), xlabel="Months since deployment")
    ax.axhline(50, color=GREY, lw=0.6, ls=(0, (3, 2)))
axes[0].set_ylabel("Residual value index (new = 100)")
axes[0].text(1, 52, "half of new value", fontsize=6.5, color=MUTED)
save(fig, FIG / "scenarios.svg")

# ── Every decay assumption in the script, as implied 12-month value loss ──
amap = [
    ("D3 scenario · H100 bull", loss(0.022)), ("Vintage cohort · 2026 fleet", loss(0.028)),
    ("D3 scenario · H100 base · fan chart median", loss(0.030)), ("D3 scenario · A100 bull", loss(0.031)),
    ("Vintage cohort · 2025 fleet", loss(0.032)), ("Vintage cohort · 2024 fleet", loss(0.039)),
    ("D3 scenario · A100 base · fan chart median", loss(0.040)), ("D3 scenario · H100 stress", loss(0.041)),
    ("Vintage cohort · 2023 fleet", loss(0.047)), ("D3 scenario · A100 stress", loss(0.053)),
    ("Economic-depreciation curve (0.30 / yr)", 1 - math.exp(-0.3)),
    ("Monte Carlo expected path (0.32 / yr)", 1 - math.exp(-(0.3 + 0.5 * 0.2 ** 2))),
]
amap.sort(key=lambda t: t[1])
out["assumption_map"] = amap
out["assumption_map_range"] = (min(min(v for _, v in amap), 0.22), max(max(v for _, v in amap), 0.42))
fig, ax = plt.subplots(figsize=(COL_W, 3.0))
rows = [("12-month percentile bars · U(22%, 42%)", None)] + amap
for i, (lab, v) in enumerate(rows):
    if v is None:
        ax.plot([0.22, 0.42], [i, i], color=BLUE, lw=5, alpha=0.28, solid_capstyle="butt")
        ax.text(0.425, i, "uniform range", va="center", fontsize=6.5, color=MUTED)
    else:
        ax.plot([v], [i], "o", color=BLUE, ms=4.6, mec="white", mew=0.8)
        ax.text(v + 0.006, i, f"{v*100:.1f}%", va="center", fontsize=6.5, color=INK)
ax.set_yticks(range(len(rows)), [r[0] for r in rows])
ax.tick_params(axis="y", colors=INK, labelsize=7)
ax.set_xlim(0.18, 0.52); ax.xaxis.set_major_formatter(pct())
ax.grid(axis="x", color=GRID, lw=0.5); ax.grid(axis="y", visible=False)
ax.set_xlabel("Implied loss of value over the first 12 months")
ax.invert_yaxis()
save(fig, FIG / "assumption_map.svg")

# ── Fan chart, re-simulated with the repo's specs (gpu_econ_viz.py:267-339) ──
rs = np.random.RandomState(42)
fan = {}
fig, axes = plt.subplots(1, 2, figsize=(COL_W, 2.55), sharey=True, gridspec_kw=dict(wspace=0.08))
for ax, (gpu, k, vol, col) in zip(axes, [("H100", 0.030, 0.030, BLUE), ("A100", 0.040, 0.038, ORANGE)]):
    lr = -k + rs.normal(0, vol, (700, len(months))); lr[:, 0] = 0
    paths = 100 * np.exp(np.cumsum(lr, axis=1))
    q = {p: np.percentile(paths, p, axis=0) for p in (10, 25, 50, 75, 90)}
    ax.fill_between(months, q[10], q[90], color=col, alpha=0.12, lw=0)
    ax.fill_between(months, q[25], q[75], color=col, alpha=0.25, lw=0)
    ax.plot(months, q[50], color=col, lw=1.5)
    ax.plot(months, 100 * np.exp(-k * months), color=INK, lw=0.6, ls=(0, (3, 2)))
    z = 1.2815515655446004
    fan[gpu] = {m: dict(p10=q[10][m], p25=q[25][m], p50=q[50][m], p75=q[75][m], p90=q[90][m],
                        analytic_p10=100 * math.exp(-k * m - z * vol * math.sqrt(m)),
                        analytic_p50=100 * math.exp(-k * m),
                        analytic_p90=100 * math.exp(-k * m + z * vol * math.sqrt(m))) for m in (12, 24, 36)}
    label_end(ax, 36, q[90][-1], f"P90 {q[90][-1]:.0f}", dy=2)
    label_end(ax, 36, q[50][-1], f"P50 {q[50][-1]:.0f}")
    label_end(ax, 36, q[10][-1], f"P10 {q[10][-1]:.0f}", dy=-2)
    ax.set_title(f"{gpu}  ·  drift {k:.3f}, volatility {vol:.3f} per month, 700 paths", fontsize=7.5)
    ax.set(xlim=(0, 36), xticks=range(0, 37, 6), ylim=(0, 104), xlabel="Months since deployment")
axes[0].set_ylabel("Residual value index (new = 100)")
save(fig, FIG / "fan.svg")
out["fan"] = fan

# ── Book value under straight-line lives vs the modelled value path ──
lives = [3, 4, 5, 6]
def book(m, L):
    return np.maximum(0, 100 * (1 - m / (12 * L)))
mm = np.arange(0, 73)
gaps = {}
for s in scen:
    k = s["k"]; econ = 100 * np.exp(-k * mm)
    row = {}
    for L in lives:
        gap = book(mm, L) - econ
        pos = mm[mm <= 12 * L]
        row[L] = dict(m12=float(gap[12]), m24=float(gap[24]), m36=float(gap[36]),
                      max_gap=float(gap[pos].max()), max_month=int(pos[np.argmax(gap[pos])]),
                      yr1_expense=100 / L)
    row["matching_life_years"] = 1 / s["loss12"]
    gaps[f"{s['gpu']} {s['scenario']}"] = row
out["book_gap"] = gaps

fig, ax = plt.subplots(figsize=(COL_W, 2.75))
for L, shade in zip(lives, ["#c3c7cf", "#a6abb5", "#8a909b", "#6e7480"]):
    ax.plot(mm, book(mm, L), color=shade, lw=1.0, ls=(0, (4, 2)))
    yv = book(np.array([40]), L)[0]
    ax.annotate(f"{L}-yr straight line", (40, yv), xytext=(3, 3), textcoords="offset points", fontsize=6.5,
                color=MUTED, rotation=0)
for (gpu, s, col) in [("H100", "Base", BLUE), ("A100", "Base", ORANGE)]:
    k = K[(gpu, s)]
    ax.plot(mm, 100 * np.exp(-k * mm), color=col, lw=1.6)
    label_end(ax, 72, 100 * math.exp(-k * 72), f"{gpu} base {100*math.exp(-k*72):.0f}")
g6 = gaps["H100 Base"][6]
ax.annotate("", xy=(g6["max_month"], 100 * math.exp(-0.030 * g6["max_month"])),
            xytext=(g6["max_month"], book(np.array([g6["max_month"]]), 6)[0]),
            arrowprops=dict(arrowstyle="<->", color=INK, lw=0.6, shrinkA=0, shrinkB=0))
ax.text(g6["max_month"] + 1, 100 * math.exp(-0.030 * g6["max_month"]) + g6["max_gap"] / 2,
        f"{g6['max_gap']:.0f} pts at month {g6['max_month']}", fontsize=6.6, color=INK, va="center")
ax.set(xlim=(0, 72), xticks=range(0, 73, 12), ylim=(0, 104), xlabel="Months since deployment",
       ylabel="Value index (cost = 100)")
save(fig, FIG / "book_vs_economic.svg")

# ── Break-even revenue per GPU-hour (break_even_profit_contour, gpu_econ_viz.py:429-466) ──
power_kw, power_cost = 0.7, 0.12
u = np.linspace(0.2, 1.0, 81)
be = {"hyperscaler": (h_hyp + power_kw * power_cost) / u, "neocloud": (h_neo + power_kw * power_cost) / u}
out["breakeven"] = {name: {f"{x:.1f}": (cost + power_kw * power_cost) / x for x in (0.3, 0.5, 0.8, 1.0)}
                    for name, cost in [("hyperscaler", h_hyp), ("neocloud", h_neo)]}
fig, ax = plt.subplots(figsize=(COL_W, 2.45))
ax.plot(u * 100, be["hyperscaler"], color=BLUE, lw=1.5)
ax.plot(u * 100, be["neocloud"], color=ORANGE, lw=1.5)
label_end(ax, 100, be["hyperscaler"][-1], f"Renting at ${h_hyp:.2f}/hr (hyperscaler mean)", dx=-4, dy=9, ha="right")
label_end(ax, 100, be["neocloud"][-1], f"Renting at ${h_neo:.2f}/hr (neocloud mean)", dx=-4, dy=8, ha="right")
for x in (50,):
    for name, col in (("hyperscaler", BLUE), ("neocloud", ORANGE)):
        yv = (dict(hyperscaler=h_hyp, neocloud=h_neo)[name] + 0.084) / 0.5
        ax.plot([x], [yv], "o", color=col, ms=4, mec="white", mew=0.7)
        ax.annotate(f"${yv:.2f}", (x, yv), xytext=(5, 4), textcoords="offset points", fontsize=6.6, color=INK)
ax.set(xlim=(20, 100), ylim=(0, 26), xlabel="Utilisation (share of hours billed)",
       ylabel="Break-even revenue per GPU-hour ($)")
ax.xaxis.set_major_formatter(num(suffix="%")); ax.yaxis.set_major_formatter(num(prefix="$"))
save(fig, FIG / "breakeven.svg")

# ── Driver equation (depreciation_driver_correlation, gpu_econ_viz.py:380-422): P10→P90 swings ──
rs2 = np.random.RandomState(7)
N = 2_000_000
draws = {"Utilisation": rs2.beta(3, 2, N), "Energy cost": rs2.uniform(0.06, 0.24, N),
         "Chip supply index": rs2.normal(1.0, 0.15, N), "Demand index": rs2.normal(1.2, 0.2, N),
         "Competitive pressure": rs2.uniform(0.7, 1.4, N)}
coef = {"Utilisation": -0.12, "Energy cost": 0.08, "Chip supply index": 0.10, "Demand index": -0.07,
        "Competitive pressure": 0.09}
mean_rate = 0.06 + 0.12 + sum(coef[d] * draws[d].mean() for d in coef)
drv = []
for d, x in draws.items():
    p10, p90 = np.percentile(x, [10, 90])
    drv.append(dict(driver=d, p10=float(p10), p90=float(p90), at_p10=mean_rate + coef[d] * (p10 - x.mean()),
                    at_p90=mean_rate + coef[d] * (p90 - x.mean()), swing=abs(coef[d]) * (p90 - p10)))
drv.sort(key=lambda r: r["swing"])
out["drivers"] = dict(mean_rate=mean_rate, rows=drv)
fig, ax = plt.subplots(figsize=(COL_W, 2.05))
for i, r in enumerate(drv):
    lo, hi = sorted([r["at_p10"], r["at_p90"]])
    ax.barh(i, hi - lo, left=lo, color=BLUE, alpha=0.28, height=0.5, lw=0)
    ax.plot([r["at_p90"]], [i], "o", color=BLUE, ms=4.4, mec="white", mew=0.7)
    ax.text(hi + 0.002, i, f"±{r['swing']/2*100:.1f} pts", va="center", fontsize=6.6, color=INK)
ax.axvline(mean_rate, color=INK, lw=0.6)
ax.set_yticks(range(len(drv)), [r["driver"] for r in drv]); ax.tick_params(axis="y", colors=INK, labelsize=7)
ax.xaxis.set_major_formatter(pct()); ax.grid(axis="x", color=GRID, lw=0.5); ax.grid(axis="y", visible=False)
ax.set_xlim(0.18, 0.29); ax.set_xlabel("Modelled depreciation rate (others at their means)")
save(fig, FIG / "drivers.svg")

# ── Smaller closed-form facts quoted in the text ──
U_, P_ = np.meshgrid(np.linspace(0.1, 1.0, 30), np.linspace(0.05, 0.25, 30))
roi = U_ * 15 / (h_hyp + 2 * P_)
out["roi"] = dict(min=float(roi.min()), max=float(roi.max()),
                  power_effect=float((h_hyp + 2 * 0.25) / (h_hyp + 2 * 0.05) - 1))
out["vintage_m36"] = {y: 100 * math.exp(-k * 36) for y, k in [(2023, .047), (2024, .039), (2025, .032), (2026, .028)]}
out["econ_curve_y5"] = 100 * math.exp(-0.3 * 5)
out["mc_expected_y5"] = 100 * math.exp(-(0.3 + 0.5 * 0.2 ** 2) * 5)

json.dump(out, open(HERE / "derived.json", "w"), indent=1, default=float)
print("roi", out["roi"], "vintage", out["vintage_m36"], out["econ_curve_y5"], out["mc_expected_y5"])
print(json.dumps({k: out[k] for k in ("prices", "arbitrage", "cost_per_million_tokens", "breakeven")}, indent=1, default=float))
for s in scen: print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items()})
print("range", out["assumption_map_range"])
for gpu in fan: print(gpu, {m: {k: round(v, 2) for k, v in d.items()} for m, d in fan[gpu].items()})
for k, v in gaps.items(): print(k, {L: (v[L] if L == "matching_life_years" else {a: round(b, 1) for a, b in v[L].items()}) for L in v})
print("drivers", round(mean_rate, 4), [(r["driver"], round(r["p10"], 3), round(r["p90"], 3), round(r["swing"], 4)) for r in drv])
