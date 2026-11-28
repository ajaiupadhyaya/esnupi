"""Figures for 'Rental-Implied Depreciation of AI Accelerators' (esnupi report).

Reads the committed result tables of ~/Documents/gpu-econ-life (read-only) and writes
fig/*.svg + fig/*.png in the house chart style. Also writes derived.json with every number
the report quotes, so the text can be checked against the source tables.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F403

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SRC = Path.home() / "Documents" / "gpu-econ-life" / "paper" / "tables"
FIG = Path(__file__).parent / "fig"
FIG.mkdir(exist_ok=True)
D: dict = {}


def out(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


# 1. Observed cohort paths ------------------------------------------------------------------
paths = pd.read_csv(SRC / "p5_cohort_paths.csv")
paths = paths[paths["sample"] == "all"]
chips = [("v100", "V100 (2017)", BLUE), ("a100_40gb", "A100 40GB (2020)", ORANGE), ("h100_sxm", "H100 SXM (2022)", AQUA)]
fig, ax = plt.subplots(figsize=(COL_W, 2.7))
for chip, lab, col in chips:
    p = paths[paths.chip == chip].sort_values("age_months_from")
    first = int(p["first_bin_months_from"].iloc[0])
    x = np.r_[first, p["age_months_from"].to_numpy()] / 12 + 0.25
    y = np.r_[0.0, p["estimate"].to_numpy()]
    lo = np.r_[0.0, p["ci_low"].to_numpy()]
    hi = np.r_[0.0, p["ci_high"].to_numpy()]
    ax.fill_between(x, lo, hi, color=col, alpha=0.12, lw=0)
    ax.plot(x, y, color=col)
    label_end(ax, x[-1], y[-1], lab)
    D[f"path_{chip}"] = {int(a): round(float(e), 3) for a, e in zip(p["age_months_from"], p["estimate"])}
ax.axhline(0, color=GREY, lw=0.6)
ax.set_xlim(0, 10.6)
ax.set_xlabel("Age (years since release)")
ax.set_ylabel("Log real price vs first half-year")
ax.yaxis.set_major_formatter(num(1))
ax.set_title("Each chip's own rent path, holding seller and contract fixed")
out(fig, "cohort_paths")

# 2. The shape depends on the market and on the inference ----------------------------------
summ = pd.read_csv(SRC / "p5_summary.csv")
def s4(sample):
    r = summ[(summ["sample"] == sample) & (summ.spec == "s4_shape") & (summ.measure == "early_minus_late_rate")].iloc[0]
    return float(r.estimate), float(r.wcb_ci_low), float(r.wcb_ci_high)
wcr = pd.read_csv(SRC / "p5_review_wcr_interval.csv").iloc[0]
movers = pd.read_csv(SRC / "p5_review_repricing_shape.csv")
mv = movers[movers.check == "non-spot listings that change price"].iloc[0]
wt = pd.read_csv(SRC / "p5_review_weighting.csv")
eq = wt[(wt.check == "providers weighted equally") & (wt.spec == "s4_shape")].iloc[0]
rows = [
    ("All listings, pre-registered bootstrap", *s4("all"), BLUE),
    ("All listings, restricted bootstrap (WCR)", float(wcr.estimate), float(wcr.wcr_ci_low), float(wcr.wcr_ci_high), BLUE),
    ("Providers weighted equally", float(eq.early_minus_late_rate), float(eq.early_minus_late_rate) - 1.96 * float(eq.early_minus_late_rate_se_provider), float(eq.early_minus_late_rate) + 1.96 * float(eq.early_minus_late_rate_se_provider), GREY),
    ("Spot prices only", *s4("contract:spot"), ORANGE),
    ("On-demand prices only", *s4("contract:on_demand"), AQUA),
    ("List prices that change at least once", float(mv.early_minus_late_rate), float(mv.early_minus_late_rate) - 1.96 * float(mv.early_minus_late_rate_se_provider), float(mv.early_minus_late_rate) + 1.96 * float(mv.early_minus_late_rate_se_provider), AQUA),
]
fig, ax = plt.subplots(figsize=(COL_W, 2.5))
for i, (lab, e, lo, hi, col) in enumerate(rows[::-1]):
    ax.plot([lo, hi], [i, i], color=col, lw=1.6, solid_capstyle="butt")
    ax.plot(e, i, "o", color=col, ms=5)
    ax.annotate(f"{e:+.2f}".replace("-", "−"), (hi, i), xytext=(5, 0), textcoords="offset points", va="center", fontsize=7)
ax.axvline(0, color=INK, lw=0.6)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r[0] for r in rows[::-1]])
ax.grid(axis="y", visible=False)
ax.grid(axis="x", visible=True, color=GRID, lw=0.5)
ax.set_xlabel("Rate of decline, years 0–2 minus years 2–4 (log points a year). H1 predicts < 0")
ax.xaxis.set_major_formatter(num(1))
ax.set_title("Which market you read sets the sign; valid inference removes the precision")
out(fig, "shape_by_market")
D["shape_rows"] = [{"label": r[0], "est": round(r[1], 3), "lo": round(r[2], 3), "hi": round(r[3], 3)} for r in rows]

# 3. Value curves against straight-line ------------------------------------------------------
vc = pd.read_csv(SRC / "p6_value_curves.csv")
vc = vc[(vc.chip == "h100_sxm") & (vc.case == "base")]
prof = [("realized_older", "Realized V100/A100 path", BLUE, 0.45, (6, -16)), ("s2_frontier", "Frontier-relative (strategy 2)", AQUA, 0.40, (4, 7)), ("s4_d-0.40", "Assumed −0.40/yr (strategy 4)", ORANGE, 0.55, (4, 6))]
fig, ax = plt.subplots(figsize=(COL_W, 2.7))
for pname, lab, col, frac, off in prof:
    v = vc[vc.profile == pname].sort_values("age")
    ax.plot(v.age, v.value_share, color=col)
    i = int(len(v) * frac)
    ax.annotate(lab, (v.age.iloc[i], v.value_share.iloc[i]), xytext=off, textcoords="offset points", fontsize=7, color=INK)
for life, ls in ((5, ":"), (6, "--")):
    a = np.linspace(0, life, 20)
    ax.plot(a, 1 - a / life, color=GREY, lw=1, ls=ls)
    ax.annotate(f"{life}-year straight line", (life * 0.55, 1 - 0.55), xytext=(-62 if life == 5 else 4, -10), textcoords="offset points", fontsize=6.5, color=MUTED)
ax.set_xlim(0, 9)
ax.set_ylim(0, 1.02)
ax.yaxis.set_major_formatter(pct())
ax.set_xlabel("Age (years since release)")
ax.set_ylabel("Value / value at release")
ax.set_title("H100 value along each rent path, against book schedules")
out(fig, "value_curves")

# 4. Restatement -----------------------------------------------------------------------------
rs = pd.read_csv(SRC / "p7_restatement.csv")
rs = rs[(rs.server_share == 0.6) & (rs.gpu_share == 0.5) & (rs.gpu_cohort_start_fy == 2020) & (rs.book_variant == "disclosed") & (rs.tax_basis == "effective")]
last = rs.groupby("firm").fiscal_year.max()
rs = rs[rs.apply(lambda r: r.fiscal_year == last[r.firm], axis=1)]
firms = ["MSFT", "GOOGL", "AMZN", "META", "ORCL"]
names = {"MSFT": "Microsoft", "GOOGL": "Alphabet", "AMZN": "Amazon", "META": "Meta", "ORCL": "Oracle"}
sch = [("market_realized_older_h100_sxm", "Realized-path schedule", BLUE), ("sl_4y", "4-year straight line", GREY), ("market_s4_d-0.40_h100_sxm", "Assumed −0.40/yr schedule", ORANGE)]
fig, ax = plt.subplots(figsize=(COL_W, 2.4))
D["restatement"] = {}
for j, (s, lab, col) in enumerate(sch):
    for i, f in enumerate(firms[::-1]):
        r = rs[(rs.firm == f) & (rs.schedule == s)].iloc[0]
        ax.plot(r.delta_oi_pct / 100, i + (j - 1) * 0.22, "o", color=col, ms=4.5, label=lab if i == 0 else None)
        D["restatement"].setdefault(f, {})[s] = {"fy": int(r.fiscal_year), "delta_oi_pct": round(float(r.delta_oi_pct), 2), "delta_oi_bn": round(float(r.delta_operating_income_usd) / 1e9, 2), "delta_eps": None if pd.isna(r.delta_eps) else round(float(r.delta_eps), 2)}
ax.axvline(0, color=INK, lw=0.6)
ax.set_yticks(range(len(firms)))
ax.set_yticklabels([f"{names[f]} FY{int(last[f])}" for f in firms[::-1]])
ax.grid(axis="y", visible=False)
ax.grid(axis="x", visible=True, color=GRID, lw=0.5)
ax.xaxis.set_major_formatter(pct())
ax.set_xlabel("Change in operating income vs disclosed book life (GPU share of server capex 0.5)")
ax.legend(loc="lower right", fontsize=6.5)
ax.set_title("The sign of the restatement follows the rent path")
out(fig, "restatement")

# numbers quoted in the text -------------------------------------------------------------------
num_tex = (SRC.parent / "numbers.tex").read_text()
for line in num_tex.splitlines():
    if line.startswith("\\newcommand"):
        k = line.split("{\\")[1].split("}")[0]
        v = line.split("}{", 1)[1].rsplit("}", 1)[0]
        D.setdefault("macros", {})[k] = v
(Path(__file__).parent / "derived.json").write_text(json.dumps(D, indent=1))
print("wrote", sorted(p.name for p in FIG.glob("*.svg")))
