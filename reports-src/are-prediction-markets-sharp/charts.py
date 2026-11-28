"""Figures for "Are Prediction Markets Sharp?" (esnupi Publications No. 29).

Every figure is redrawn from the paper's own generated inputs, read-only:
  ~/Documents/sharp-markets/paper/generated/
    fig_calib_{kalshi,betfair}.csv   calibration bins (pred, obs, rows)
    fig_timing_{kalshi,pm}.csv       slope gap to Betfair by read time (gap, 95% half-width)
    tab_robust.tex                   equivalence test, whole 2025-26 season (90% CIs as printed)
    tab_timing.tex                   log-score d by read time (mean, s.e.)
    tab_flb.tex                      return to a unit stake by price bucket (mean, s.e., rows)
    tab_coverage.tex                 fixtures priced by division
Nothing is re-estimated. The only quantities computed here are drawing aids, named in captions:
95% whiskers as mean +/- 1.96 x the table's rounded s.e., and a binomial reference band on the
calibration residuals.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

GEN = Path.home() / "Documents/sharp-markets/paper/generated"
FIG = HERE / "fig"
FIG.mkdir(exist_ok=True)


def tex_rows(name):
    """Rows of a generated LaTeX table body as lists of plain strings."""
    rows = []
    for line in (GEN / name).read_text().splitlines():
        line = line.strip().rstrip("\\").strip()
        if not line:
            continue
        line = (line.replace("$-$", "-").replace("$\\times$", "×").replace("$<0.10$", "<0.10")
                .replace("$\\geq 0.75$", "≥0.75").replace("--", "–"))
        rows.append([c.strip() for c in line.split("&")])
    return rows


def both(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


def minus(s):
    return s.replace("-", "−")


# ── Figure 1: the equivalence test across specifications (tab_robust) ──────────────────────
rob = tex_rows("tab_robust.tex")
labels = {
    "H1 specification: Kalshi, log score": "H1  Kalshi, log score (primary)",
    "Polymarket (H2 specification)": "H2  Polymarket, log score",
    "Kalshi, Brier score": "Kalshi, Brier score",
    "Kalshi read 30 min before kickoff": "Kalshi read 30 min before kickoff",
    "Kalshi read 60 min before kickoff": "Kalshi read 60 min before kickoff",
    "Kalshi read 120 min before kickoff": "Kalshi read 120 min before kickoff",
    "Kalshi, Shin de-vigging": "Kalshi, Shin de-vigging",
    "Kalshi, top five leagues": "Kalshi, top five leagues only",
    "Kalshi, clusters by division × date": "Kalshi, clusters by division × date",
    "Bookmaker average (yardstick)": "Bookmaker average (yardstick)",
}
R = []
for lab, n, mean, se, ci, eq in rob:
    lo, hi = (float(x) for x in ci.strip("[]").split(","))
    R.append(dict(label=labels[lab], n=int(n.replace(",", "")), mean=float(mean), se=float(se),
                  lo=lo, hi=hi, eq=eq == "yes"))
D = 0.002
fig, ax = plt.subplots(figsize=(COL_W, 2.75))
ax.axvspan(-D, D, color=WASH, lw=0, zorder=0)
for x in (-D, D):
    ax.axvline(x, color=BLUE, lw=0.6, ls=(0, (3, 2)), zorder=1)
ax.axvline(0, color=GREY, lw=0.6, zorder=1)
ys = np.arange(len(R))[::-1]
for y, r in zip(ys, R):
    col = BLUE if r["label"].startswith(("H1", "Kalshi")) else ORANGE
    if r["label"].startswith("Bookmaker"):
        col = GREY
    ax.plot([r["lo"], r["hi"]], [y, y], color=col, lw=1.6, solid_capstyle="butt", zorder=3)
    ax.plot(r["mean"], y, "o", color=col, ms=4.6, mec="white", mew=0.8, zorder=4)
    ax.text(0.00275, y, "inside" if r["eq"] else "outside", va="center", fontsize=7,
            color=INK if r["eq"] else "#c2410c", fontweight="bold" if not r["eq"] else "normal")
ax.set_yticks(ys)
ax.set_yticklabels([r["label"] for r in R])
for t in ax.get_yticklabels():
    t.set_color(INK)
ax.get_yticklabels()[0].set_fontweight("bold")
ax.set_xlim(-0.0036, 0.0034)
ax.set_ylim(-0.7, len(R) - 0.3)
ax.set_xticks([-0.003, -0.002, -0.001, 0, 0.001, 0.002])
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: minus(f"{v:+.3f}") if v else "0"))
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color=GRID, lw=0.5)
ax.set_xlabel("Mean paired score difference per match, venue minus Betfair close (90% CI)")
ax.text(0, len(R) - 0.05, "equivalence margin ±0.002", ha="center", va="bottom", fontsize=6.8,
        color=BLUE)
ax.text(0.00275, len(R) - 0.05, "CI vs margin", ha="left", va="bottom", fontsize=6.8, color=MUTED)
both(fig, "equivalence")

# ── Figure 2: calibration of Kalshi and Betfair on the same outcome rows ───────────────────
ck = pd.read_csv(GEN / "fig_calib_kalshi.csv")
cb = pd.read_csv(GEN / "fig_calib_betfair.csv")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.5), gridspec_kw=dict(wspace=0.3))
a1.plot([0, 1], [0, 1], color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=1)
a1.plot(cb.pred, cb.obs, "x", color=ORANGE, ms=5.2, mew=1.2, label="Betfair close", zorder=3)
a1.plot(ck.pred, ck.obs, "o", color=BLUE, ms=4.4, mfc="none", mew=1.1, label="Kalshi at kickoff",
        zorder=4)
a1.set(xlim=(0, 1), ylim=(0, 1), xlabel="Price (normalised probability)",
       ylabel="Observed frequency")
a1.xaxis.set_major_formatter(num(1))
a1.yaxis.set_major_formatter(num(1))
a1.grid(axis="x", color=GRID, lw=0.5)
a1.legend(loc="upper left", handlelength=1.0)
a1.set_title("Calibration, 18 price bins")

# Binomial reference band for a perfectly calibrated forecast at each bin's mean price and row
# count (Kalshi bins). A drawing aid only: it ignores clustering and the three rows per match.
band = 1.96 * np.sqrt(ck.pred * (1 - ck.pred) / ck["len"])
a2.fill_between(ck.pred, -band, band, color=GRID, lw=0, step=None, zorder=0,
                label="±1.96 binomial s.e.")
a2.axhline(0, color=GREY, lw=0.6, zorder=1)
a2.plot(cb.pred, cb.obs - cb.pred, color=ORANGE, lw=1.0, marker="x", ms=4.6, mew=1.1,
        label="Betfair close", zorder=3)
a2.plot(ck.pred, ck.obs - ck.pred, color=BLUE, lw=1.0, marker="o", ms=3.8, mfc="white", mew=1.0,
        label="Kalshi at kickoff", zorder=4)
a2.set(xlim=(0, 0.92), ylim=(-0.13, 0.13), xlabel="Price (normalised probability)",
       ylabel="Observed minus price")
a2.xaxis.set_major_formatter(num(1))
a2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: minus(f"{v:+.2f}") if v else "0"))
a2.grid(axis="x", color=GRID, lw=0.5)
a2.legend(loc="lower left", handlelength=1.4)
a2.set_title("Residual by bin")
both(fig, "calibration")

# ── Figure 3: timing, slope gap and accuracy by read time ─────────────────────────────────
tk = pd.read_csv(GEN / "fig_timing_kalshi.csv")
tp = pd.read_csv(GEN / "fig_timing_pm.csv")
tt = pd.DataFrame(tex_rows("tab_timing.tex"),
                  columns=["venue", "offset", "n", "gap", "gap_se", "d", "d_se"])
for c in ("offset", "gap", "gap_se", "d", "d_se"):
    tt[c] = tt[c].astype(float)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.45), gridspec_kw=dict(wspace=0.34))
dx = 3.2
for df, col, name, s in ((tk, BLUE, "Kalshi", -1), (tp, ORANGE, "Polymarket", 1)):
    x = df.offset + s * dx
    a1.errorbar(x, df.gap, yerr=df.err, color=col, lw=1.2, marker="o", ms=4.2, mec="white",
                mew=0.8, capsize=0, elinewidth=1.0, label=name)
    sub = tt[tt.venue == name]
    a2.errorbar(sub.offset + s * dx, sub.d, yerr=1.96 * sub.d_se, color=col, lw=1.2, marker="o",
                ms=4.2, mec="white", mew=0.8, capsize=0, elinewidth=1.0, label=name)
for a in (a1, a2):
    a.axhline(0, color=GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
    a.set_xlim(132, -10)
    a.set_xticks([120, 60, 30, 0])
    a.set_xticklabels(["−120", "−60", "−30", "Kickoff"])
    a.set_xlabel("Venue read, minutes before kickoff")
    a.grid(axis="x", visible=False)
a1.set_ylabel("Calibration-slope gap to Betfair")
a1.yaxis.set_major_formatter(FuncFormatter(lambda v, _: minus(f"{v:+.3f}") if v else "0"))
a1.set_ylim(-0.027, 0.012)
a1.set_title("Slope gap (negative = more extreme)")
a1.text(90, -0.0158, "Kalshi", color=INK, fontsize=7, ha="center", va="center")
a1.text(90, 0.0018, "Polymarket", color=INK, fontsize=7, ha="center", va="center")
a2.set_ylabel("Log-score d, venue minus Betfair (nats)")
a2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: minus(f"{v:+.4f}") if v else "0"))
a2.set_ylim(-0.0032, 0.0016)
a2.set_title("Log score (positive = venue better)")
a2.text(90, -0.00128, "Kalshi", color=INK, fontsize=7, ha="center", va="center")
a2.text(90, 0.00012, "Polymarket", color=INK, fontsize=7, ha="center", va="center")
both(fig, "timing")

# ── Figure 4: return to a unit stake by price bucket (favourite-longshot shape) ───────────
fl = tex_rows("tab_flb.tex")
buckets, K, P = [], [], []
for b, kr, kn, pr, pn in fl:
    buckets.append(b)
    km, ks = kr.split(" (")
    pm_, ps = pr.split(" (")
    K.append((float(km), float(ks.rstrip(")")), int(kn.replace(",", ""))))
    P.append((float(pm_), float(ps.rstrip(")")), int(pn.replace(",", ""))))
fig, ax = plt.subplots(figsize=(COL_W, 1.95))
xs = np.arange(len(buckets))
ax.axhline(0, color=GREY, lw=0.6, zorder=0)
for vals, col, name, s in ((K, BLUE, "Kalshi", -1), (P, ORANGE, "Polymarket", 1)):
    m = np.array([v[0] for v in vals]); e = 1.96 * np.array([v[1] for v in vals])
    ax.errorbar(xs + s * 0.11, m, yerr=e, fmt="o", color=col, ms=4.6, mec="white", mew=0.8,
                elinewidth=1.2, capsize=0, label=name)
ax.set_xticks(xs)
ax.set_xticklabels([f"{b}\n{k[2]:,} / {p[2]:,} rows" for b, k, p in zip(buckets, K, P)])
ax.tick_params(axis="x", colors=MUTED, labelsize=6.8)
ax.yaxis.set_major_formatter(pct())
ax.set_ylim(-0.72, 0.16)
ax.set_xlim(-0.5, len(buckets) - 0.5)
ax.set_ylabel("Return per unit staked, before fees")
ax.set_xlabel("Venue's normalised price (rows: Kalshi / Polymarket)")
ax.text(-0.11 - 0.06, K[0][0], "Kalshi", color=INK, fontsize=7, ha="right", va="center")
ax.text(0.11 + 0.06, P[0][0], "Polymarket", color=INK, fontsize=7, ha="left", va="center")
both(fig, "returns")

# ── Derived counts used in the text (printed, not drawn) ──────────────────────────────────
cov = tex_rows("tab_coverage.tex")
tot = [sum(int(r[i]) for r in cov) for i in (1, 2, 3)]
print("coverage totals (Betfair, Kalshi, Polymarket):", tot)
print("divisions with zero Kalshi:", [r[0] for r in cov if r[2] == "0"],
      "zero Polymarket:", [r[0] for r in cov if r[3] == "0"])
print("written:", sorted(p.name for p in FIG.iterdir()))
