"""Figures for Note No. 20, "What GPU Rents Actually Did".

Inputs are aggregates written by _work/describe.py from ~/Documents/gpu-econ-life/data/interim
(read-only): coverage.csv (provider x chip x month presence), paths.csv (monthly snapshot
prices for eight named series) and summary.json (repricing counts). No raw rows are used here.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F401

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).parent
FIG = HERE / "fig"
FIG.mkdir(exist_ok=True)
S = json.loads((HERE / "_work/summary.json").read_text())
assert S["rows"] == 35733

PROV = {"aws": "AWS", "azure": "Azure", "google_cloud": "Google Cloud", "lambda": "Lambda",
        "coreweave": "CoreWeave", "paperspace": "Paperspace"}
CHIP = {"v100": "V100", "a100_40gb": "A100 40GB", "a100_80gb": "A100 80GB", "h100_pcie": "H100 PCIe",
        "h100_sxm": "H100 SXM", "h200": "H200", "b200": "B200", "l40s": "L40S"}
CHIP_ORDER = list(CHIP)

# ── Figure 1: coverage, one row per provider x chip, one cell per month ──────────────────
cov = pd.read_csv(HERE / "_work/coverage.csv")
months = pd.period_range("2017-10", "2026-10", freq="M").astype(str).tolist()
mi = {m: i for i, m in enumerate(months)}
rows = []
for p in PROV:
    for c in CHIP_ORDER:
        if ((cov.provider == p) & (cov.chip == c)).any():
            rows.append((p, c))
fig, ax = plt.subplots(figsize=(COL_W, 4.35))
ax.grid(False)
ypos = {}
y = 0
prev = None
for p, c in rows:
    if prev is not None and p != prev:
        y += 0.6
    ypos[(p, c)] = y
    prev = p
    y += 1
for (p, c), yy in ypos.items():
    ms = cov[(cov.provider == p) & (cov.chip == c)].month
    xs = [mi[m] for m in ms if m in mi]
    ax.bar(xs, 0.78, bottom=yy - 0.39, width=0.92, color=BLUE, lw=0, align="edge")
ax.set_yticks([ypos[r] for r in rows], [CHIP[c] for _, c in rows])
ax.tick_params(axis="y", length=0, labelsize=6.3, labelcolor=INK)
for p in PROV:
    ys = [ypos[r] for r in rows if r[0] == p]
    ax.annotate(PROV[p], (-0.135, (min(ys) + max(ys)) / 2), xycoords=("axes fraction", "data"),
                ha="right", va="center", fontsize=7, weight="bold", color=INK)
ticks = [i for i, m in enumerate(months) if m.endswith("-01")]
ax.set_xticks(ticks, [months[i][:4] for i in ticks])
ax.set_xlim(0, len(months))
ax.set_ylim(y - 0.4, -0.6)
for s in ("left", "bottom"):
    ax.spines[s].set_visible(False)
ax.tick_params(axis="x", length=0)
for t in ticks:
    ax.axvline(t, color=GRID, lw=0.5, zorder=0)
fig.savefig(FIG / "coverage.png", dpi=220)
save(fig, FIG / "coverage.svg")

# ── Figure 2: list prices step, spot prices float ────────────────────────────────────────
paths = pd.read_csv(HERE / "_work/paths.csv")
paths["t"] = pd.PeriodIndex(paths["month"], freq="M").to_timestamp()
panels = [
    ("AWS H100 SXM (p5.48xlarge)", "AWS H100 on-demand", "AWS H100 spot", [0, 4, 8, 12], 0),
    ("AWS A100 40GB (p4d.24xlarge)", "AWS A100 on-demand", "AWS A100 spot", [0, 1, 2, 3, 4], 0),
    ("AWS V100 (p3.2xlarge)", "AWS V100 on-demand", "AWS V100 spot", [0, 1, 2, 3], 0),
    ("Lambda A100 (1× SXM4)", "Lambda A100 on-demand", None, [0, 0.5, 1, 1.5, 2], 2),
]
fig, axes = plt.subplots(2, 2, figsize=(COL_W, 3.0))
for ax, (title, od, sp, yt, dec) in zip(axes.flat, panels):
    for name, col, lab in ((od, BLUE, "On-demand"), (sp, ORANGE, "Spot")):
        if name is None:
            continue
        d = paths[paths.series == name].sort_values("t")
        ax.step(d.t, d.price, where="post", color=col, lw=1.4)
        ax.plot(d.t, d.price, ls="none", marker="o", ms=1.6, color=col)
        ax.annotate(f"{lab} ${d.price.iloc[-1]:.2f}", (d.t.iloc[-1], d.price.iloc[-1]),
                    xytext=(4, 0), textcoords="offset points", va="center", fontsize=6.6,
                    color=INK)
    ax.set_title(title, fontsize=7.5, pad=4)
    ax.set_yticks(yt)
    ax.set_ylim(0, yt[-1] * 1.12)
    ax.yaxis.set_major_formatter(num(dec, prefix="$"))
    ax.set_xlim(pd.Timestamp("2017-07-01"), pd.Timestamp("2028-06-01"))
    ax.set_xticks([pd.Timestamp(f"{yr}-01-01") for yr in (2018, 2020, 2022, 2024, 2026)],
                  ["2018", "2020", "2022", "2024", "2026"])
axes[0, 0].set_ylabel("$ per GPU-hour")
axes[1, 0].set_ylabel("$ per GPU-hour")
fig.tight_layout(h_pad=1.2, w_pad=1.5)
fig.savefig(FIG / "paths.png", dpi=220)
save(fig, FIG / "paths.svg")

# ── Figure 3: how often posted prices change, month to month ─────────────────────────────
rp = pd.DataFrame(S["reprice_by_provider_contract"])
aws_res = rp[(rp.provider == "aws") & rp.contract_type.isin(["reserved_1y", "reserved_3y"])]
bars = [
    ("AWS spot", "aws", "spot"), ("Azure spot", "azure", "spot"),
    ("Google Cloud spot", "google_cloud", "spot"), ("Lambda on-demand", "lambda", "on_demand"),
    ("Google Cloud on-demand*", "google_cloud", "on_demand"),
    ("Paperspace on-demand", "paperspace", "on_demand"), ("AWS reserved, 1 and 3 yr", None, None),
    ("AWS on-demand", "aws", "on_demand"), ("Azure on-demand", "azure", "on_demand"),
    ("CoreWeave on-demand", "coreweave", "on_demand"),
]
vals = []
for lab, p, c in bars:
    if p is None:
        ch, tr = int(aws_res.changes.sum()), int(aws_res.transitions.sum())
    else:
        r = rp[(rp.provider == p) & (rp.contract_type == c)].iloc[0]
        ch, tr = int(r.changes), int(r.transitions)
    vals.append((lab, ch, tr, ch / tr))
fig, ax = plt.subplots(figsize=(COL_W, 2.15))
ax.grid(axis="y", visible=False)
ax.grid(axis="x", visible=True)
yy = np.arange(len(vals))[::-1]
for y_, (lab, ch, tr, sh) in zip(yy, vals):
    col = ORANGE if "spot" in lab else BLUE
    ax.barh(y_, sh, height=0.6, color=col, zorder=2)
    ax.annotate(f"{100 * sh:.1f}%  ({ch:,} of {tr:,})", (sh, y_), xytext=(4, 0),
                textcoords="offset points", va="center", fontsize=6.6, color=INK)
ax.set_yticks(yy, [v[0] for v in vals])
ax.tick_params(axis="y", length=0, labelcolor=INK)
ax.xaxis.set_major_formatter(pct())
ax.set_xlim(0, 1.12)
ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_xlabel("Share of consecutive monthly observations at a different price")
ax.spines["left"].set_visible(False)
fig.savefig(FIG / "repricing.png", dpi=220)
save(fig, FIG / "repricing.svg")
for v in vals:
    print(v)
print("ok")
