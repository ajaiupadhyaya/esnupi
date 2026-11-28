"""Figures for esnupi Publications No. 30, "Delegating to the Machine".

Every number is read from the ai-delegation replication package (read-only):
saved results under docs/results/ and derived data under data/derived/.
The historical slope distribution in Figure 5 is recomputed here from the saved
pre-seal alpha matrix (data/derived/rq3/historical_alphas.npz) and the frozen
Design B exposure vector; the script asserts that it reproduces the frozen
mean and spread (b-bar 1.650, s 2.271 pp) before drawing.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F403

import json  # noqa: E402

import matplotlib.dates as mdates  # noqa: E402
from matplotlib.ticker import MaxNLocator, MultipleLocator  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

R = Path.home() / "Documents" / "ai-delegation"
RES = R / "docs" / "results"
DER = R / "data" / "derived"
OUT = Path(__file__).parent / "fig"
OUT.mkdir(exist_ok=True)

LIGHT_BLUE = "#8a9dfc"
LIGHT_ORANGE = "#f4b597"


def finish(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=220)
    save(fig, OUT / f"{name}.svg")


def mstr(v, d=2):
    return f"{v:.{d}f}".replace("-", "−")


# ── Figure 1: confirmatory RQ1 coefficients ───────────────────────────────
def fig_rq1():
    t = pd.read_csv(RES / "rq1" / "confirmatory_table.csv")
    panels = [
        ("H1 · education and wage", "Not supported", [
            ("Years of education", "human_education_years_mean"),
            ("Log wage (per unit of log)", "log_wage")],
         "pp of automation share"),
        ("H2 · within-task trend, r2–r5", "Not supported (release-level test fails)", [
            ("Trend per year", "trend")], "pp of automation share per year"),
        ("H3 · checking where errors are costly", "Not supported", [
            ("High error-cost occupation", "error_cost")], "pp of validation share"),
        ("H4 · countries, beyond task mix", "Supported", [
            ("Log usage index (AUI)", "log_aui"),
            ("Log GDP per working-age person", "log_income")],
         "pp of automation share per unit of log"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(COL_W, 3.0))
    for ax, (title, verdict, rows, xlabel) in zip(axes.ravel(), panels):
        sub = t.set_index("coefficient")
        n = len(rows)
        ys = np.arange(n)[::-1]
        for y, (lab, key) in zip(ys, rows):
            r = sub.loc[key]
            col = BLUE if verdict == "Supported" else INK
            ax.plot([r.ci_low, r.ci_high], [y, y], color=col, lw=1.4, solid_capstyle="butt")
            ax.plot([r.estimate], [y], "o", color=col, ms=4.5, zorder=3)
            ax.annotate(f"{mstr(r.estimate)}  [{mstr(r.ci_low)}, {mstr(r.ci_high)}]",
                        (r.estimate, y), xytext=(0, 6), textcoords="offset points",
                        ha="center", fontsize=6.5, color=MUTED)
        ax.axvline(0, color=GREY, lw=0.7, ls=(0, (2, 2)), zorder=0)
        ax.set_yticks(ys, [lab for lab, _ in rows])
        ax.set_ylim(-0.7, n - 0.3)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
        ax.set_xlabel(xlabel)
        ax.set_title(title, loc="left", fontsize=7.5)
        ax.text(0, 1.0, verdict, transform=ax.transAxes, ha="left", va="bottom",
                fontsize=6.5, color=BLUE if verdict == "Supported" else MUTED)
        ax.title.set_position((0, 1.12))
        lo = min(sub.loc[k].ci_low for _, k in rows)
        hi = max(sub.loc[k].ci_high for _, k in rows)
        pad = (hi - lo) * 0.18
        ax.set_xlim(min(lo - pad, -pad), max(hi + pad, pad))
        ax.xaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]))
    fig.subplots_adjust(hspace=1.15, wspace=0.62, left=0.2, right=0.98, top=0.87, bottom=0.13)
    finish(fig, "rq1_coefficients")


# ── Figure 2: collaboration patterns by occupation major group ────────────
SHORT = {
    "Arts, Design, Entertainment, Sports, and Media": "Arts, design, media",
    "Building and Grounds Cleaning and Maintenance": "Building and grounds",
    "Installation, Maintenance, and Repair": "Installation and repair",
    "Life, Physical, and Social Science": "Life, physical, social sci.",
    "Healthcare Practitioners and Technical": "Healthcare practitioners",
    "Food Preparation and Serving Related": "Food preparation",
    "Transportation and Material Moving": "Transportation",
    "Educational Instruction and Library": "Education and library",
    "Office and Administrative Support": "Office and admin support",
    "Business and Financial Operations": "Business and financial",
    "Farming, Fishing, and Forestry": "Farming, fishing, forestry",
    "Architecture and Engineering": "Architecture and engineering",
    "Computer and Mathematical": "Computer and mathematical",
    "Community and Social Service": "Community and social service",
    "Construction and Extraction": "Construction and extraction",
}


def fig_composition():
    d = pd.read_csv(RES / "rq1" / "anatomy_major_group.csv")
    d = d.sort_values("automation_pct").reset_index(drop=True)
    cols = [("directive_pct", "Directive", BLUE), ("feedback_loop_pct", "Feedback loop", LIGHT_BLUE),
            ("task_iteration_pct", "Task iteration", ORANGE), ("validation_pct", "Validation", AQUA),
            ("learning_pct", "Learning", LIGHT_ORANGE)]
    fig, ax = plt.subplots(figsize=(COL_W, 3.15))
    y = np.arange(len(d))
    left = np.zeros(len(d))
    for c, lab, colr in cols:
        ax.barh(y, d[c], left=left, color=colr, height=0.74, label=lab, edgecolor="white", lw=0.3)
        left += d[c].values
    labs = [SHORT.get(n, n) for n in d.name]
    ax.set_yticks(y, [lab[0] + lab[1:].lower() for lab in labs])
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(num(0, suffix="%"))
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", visible=True)
    ax.set_xlabel("Share of classified conversations, r6 Claude.ai")
    for yi, (a, u) in enumerate(zip(d.automation_pct, d.usage_share)):
        ax.text(101.5, yi, f"{a:.0f}%", va="center", fontsize=6.5, color=INK)
        ax.text(110.5, yi, f"{u:.1f}%" if u >= 0.05 else "<0.1%", va="center", fontsize=6.5, color=MUTED)
    ax.text(101.5, len(d) - 0.2, "Autom.", fontsize=6.5, color=INK, va="bottom", weight="bold")
    ax.text(110.5, len(d) - 0.2, "Usage", fontsize=6.5, color=MUTED, va="bottom", weight="bold")
    ax.legend(ncol=5, loc="lower left", bbox_to_anchor=(-0.005, 1.0), handlelength=1.0,
              columnspacing=1.1, fontsize=6.8)
    ax.set_ylim(-0.6, len(d) - 0.4)
    ax.tick_params(axis="y", labelsize=6.5)
    finish(fig, "composition")


# ── Figure 3: H2 release effects and leave-one-release-out ────────────────
def fig_h2():
    j = json.loads((RES / "rq1" / "confirmatory_rq1.json").read_text())
    h2 = j["results"]["H2"]
    times = h2["sample"]["times"]
    eff = h2["diagnostics"]["release_effects"]
    pub = {"r2": "Mar 2025", "r3": "Sep 2025", "r4": "Jan 2026", "r5": "Mar 2026"}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.15), gridspec_kw={"width_ratios": [1.25, 1]})
    a1.axhline(0, color=GREY, lw=0.7, ls=(0, (2, 2)))
    a1.plot([times["r2"]], [0], "o", mfc="white", mec=INK, ms=4.5, zorder=3)
    xs, ys = [times["r2"]], [0.0]
    for r in ("r3", "r4", "r5"):
        e = eff[r]
        a1.plot([times[r]] * 2, [e["ci_low"], e["ci_high"]], color=BLUE, lw=1.4, solid_capstyle="butt")
        a1.plot([times[r]], [e["estimate"]], "o", color=BLUE, ms=4.5, zorder=3)
        a1.annotate(f"{e['estimate']:.2f}", (times[r], e["estimate"]), xytext=(5, 0),
                    textcoords="offset points", va="center", fontsize=6.5, color=MUTED)
        xs.append(times[r]); ys.append(e["estimate"])
    a1.plot(xs, ys, color=BLUE, lw=0.6, alpha=0.5, zorder=1)
    a1.set_xticks([times[r] for r in pub], [f"{r}\n{pub[r]}" for r in pub], fontsize=6.3)
    a1.set_xlim(-0.08, 1.06)
    a1.set_ylim(-1.5, 11.5)
    a1.set_ylabel("Within-task automation share vs r2 (pp)")
    a1.axvspan(0.03, 0.41, color=WASH, zorder=0)
    a1.text(0.22, 10.6, "classified-conversation\nbase changes", ha="center", va="top",
            fontsize=6.3, color=BLUE)
    a1.set_title("Release effects relative to r2, 95% CI", fontsize=7.5)

    d = pd.read_csv(RES / "diagnostics" / "h2_influence.csv")
    d = d[d.part.isin(["primary", "leave_out_release"])].copy()
    d["lab"] = np.where(d.part == "primary", "All four (primary)", "Without " + d.dropped)
    d["lo"] = d.beta - 1.96 * d.se
    d["hi"] = d.beta + 1.96 * d.se
    yy = np.arange(len(d))[::-1]
    for y, (_, r) in zip(yy, d.iterrows()):
        c = INK if r.part == "primary" else (ORANGE if r.beta < 0 else BLUE)
        a2.plot([r.lo, r.hi], [y, y], color=c, lw=1.4, solid_capstyle="butt")
        a2.plot([r.beta], [y], "o", color=c, ms=4.5, zorder=3)
        a2.annotate(f"{mstr(r.beta)}  (wild p {r.p_wild:.2f})", (r.hi, y), xytext=(4, 0),
                    textcoords="offset points", va="center", fontsize=6.3, color=MUTED)
    a2.axvline(0, color=GREY, lw=0.7, ls=(0, (2, 2)))
    a2.set_yticks(yy, d.lab)
    a2.grid(axis="y", visible=False)
    a2.grid(axis="x", visible=True)
    a2.set_xlim(-10.5, 17)
    a2.set_ylim(-0.6, len(d) - 0.4)
    a2.set_xlabel("Trend, pp per year (task-clustered 95% CI)")
    a2.set_title("Leave one release out", fontsize=7.5)
    fig.subplots_adjust(wspace=0.62, left=0.09, right=0.99, bottom=0.2, top=0.9)
    finish(fig, "h2")


# ── Figure 4: could versus does ───────────────────────────────────────────
OFFS = {  # label offsets in points, chosen by hand to avoid overlaps
    "Softw": (-4, -9, "right"), "Books": (-4, 4, "right"), "Hardw": (11, -1, "left"),
    "Aero": (4, -3, "left"), "Telcm": (4, 0, "left"),
    "Chips": (-4, 4, "right"), "Fin": (2, 6, "left"), "Banks": (-4, -7, "right"),
    "Insur": (4, -5, "left"), "RlEst": (4, -2, "left"), "Rtail": (4, -2, "left"),
    "Whlsl": (-4, 4, "right"), "Hlth": (4, 1, "left"), "Txtls": (4, 3, "left"),
    "Coal": (-2, -8, "left"),
}


def fig_could_does():
    ex = pd.read_parquet(DER / "exposure_ff49.parquet")
    B = ex[ex.design == "B"].set_index("ff49")
    bm = pd.read_parquet(DER / "benchmark_ff49.parquet").set_index("ff49")
    d = B.join(bm[["z_aioe", "z_eloundou"]])
    cvd = pd.read_csv(RES / "rq2" / "could_vs_does.csv")
    cvd = cvd[(cvd.design == "B") & (cvd.aei == "z_delegation")].set_index("benchmark")
    fig, axes = plt.subplots(1, 2, figsize=(COL_W, 2.6), sharey=True)
    for ax, (bcol, name) in zip(axes, [("z_eloundou", "Eloundou et al., human-rated β (headline)"),
                                       ("z_aioe", "Felten–Raj–Seamans AIOE")]):
        ax.scatter(d[bcol], d.z_delegation, s=13, color=BLUE, alpha=0.85, lw=0, zorder=3)
        for _, r in d.iterrows():
            if r.ff49_short in OFFS:
                dx, dy, ha = OFFS[r.ff49_short]
                lab = {"Aero": "Aero, Guns", "Coal": "Coal, Meals"}.get(r.ff49_short, r.ff49_short)
                ax.annotate(lab, (r[bcol], r.z_delegation), xytext=(dx, dy),
                            textcoords="offset points", fontsize=6.2, color=INK, ha=ha, va="center")
        c = cvd.loc[bcol]
        ax.text(0.03, 0.97, f"Spearman ρ = {c.spearman:.3f}\n95% CI [{c.ci_low:.3f}, {c.ci_high:.3f}]",
                transform=ax.transAxes, va="top", fontsize=6.8, color=INK)
        ax.set_xlabel(f"Could: {name} (z)")
        ax.grid(axis="x", visible=True)
        ax.xaxis.set_major_locator(MultipleLocator(1))
    axes[0].set_ylabel("Does: delegation exposure, Design B (z)")
    axes[0].yaxis.set_major_locator(MultipleLocator(1))
    axes[0].set_ylim(-1.4, 5.2)
    fig.subplots_adjust(wspace=0.08, left=0.09, right=0.99, bottom=0.16, top=0.97)
    finish(fig, "could_does")


# ── Figure 5: the market test against its own history ─────────────────────
def add_months(d, k):
    m = d.month - 1 + k
    return date(d.year + m // 12, m % 12 + 1, 1)


def fig_market():
    z = np.load(DER / "rq3" / "historical_alphas.npz", allow_pickle=False)
    A, names = z["alphas"], list(z["names"])
    ex = pd.read_parquet(DER / "exposure_ff49.parquet")
    zd = ex[ex.design == "B"].set_index("ff49_short").loc[names, "z_delegation"].to_numpy()
    X = np.column_stack([np.ones(len(zd)), zd])
    slopes = np.array([np.linalg.lstsq(X, a, rcond=None)[0][1] for a in A]) * 100
    bbar, s = slopes.mean(), slopes.std(ddof=1)
    assert len(slopes) == 378 and abs(bbar - 1.650) < 5e-4 and abs(s - 2.271) < 5e-4, (bbar, s)
    starts = [add_months(date(1990, 1, 1), k) for k in range(len(slopes))]
    # confirmatory record (docs/results/confirmatory_h5.md)
    b, lo, hi, mde = 1.958, -2.764, 6.681, 7.43

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.6), gridspec_kw={"width_ratios": [1.45, 1]})
    a1.axhspan(bbar - mde, bbar + mde, color=WASH, zorder=0)
    a1.axhline(bbar, color=GREY, lw=0.8, ls=(0, (3, 2)))
    a1.plot(starts, slopes, color=INK, lw=0.9)
    x2025 = date(2025, 4, 1)
    a1.plot([x2025] * 2, [lo, hi], color=BLUE, lw=1.6, solid_capstyle="butt")
    a1.plot([x2025], [b], "o", color=BLUE, ms=5, zorder=4)
    a1.annotate("2025–26 window\n1.96 [−2.76, 6.68]", (x2025, hi), xytext=(0, 4),
                textcoords="offset points", ha="center", va="bottom", fontsize=6.3, color=BLUE)
    a1.annotate(f"b̄ = {bbar:.2f}", (date(2002, 9, 1), bbar), xytext=(0, 3),
                textcoords="offset points", fontsize=6.3, color=MUTED, ha="left", va="bottom")
    a1.text(date(1991, 1, 1), bbar - mde + 0.35, "b̄ ± MDE (7.43): departures inside this band\nhad less than 80% power to be detected",
            fontsize=6.2, color=BLUE, va="bottom")
    a1.set_ylim(-7, 11)
    a1.set_xlim(date(1989, 1, 1), date(2027, 3, 1))
    a1.xaxis.set_major_locator(mdates.YearLocator(5))
    a1.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    a1.yaxis.set_major_locator(MultipleLocator(4))
    a1.set_ylabel("Slope, pp of annual alpha per SD")
    a1.set_xlabel("Start of 17-month window (378 pre-seal windows, then the test window)")
    a1.set_title("H5 slope across history and in the test window", fontsize=7.5)

    # right: primary, co-primary and selected robustness rows, H5 and H5b
    c05 = 2.0796
    rows = [("Primary", (1.958, -2.764, 6.681), (3.461, -1.863, 8.786)),
            ("R12 ranks", (-1.065, -1.065 - c05 * 2.211, -1.065 + c05 * 2.211),
             (-2.386, -2.386 - c05 * 2.982, -2.386 + c05 * 2.982)),
            ("R13 drop Softw", (1.655, 1.655 - c05 * 3.195, 1.655 + c05 * 3.195),
             (3.634, 3.634 - c05 * 3.713, 3.634 + c05 * 3.713))]
    for rid, lab in [("R32", "R32 strict real-time"), ("R01", "R1 later weights"),
                     ("R05", "R5 equal-weighted"), ("R07", "R7 drop 3 tech")]:
        f = pd.read_csv(RES / "robustness" / f"{rid}.csv").set_index("applies_to")
        rows.append((lab, tuple(f.loc["H5", ["estimate", "ci_lo", "ci_hi"]]),
                     tuple(f.loc["H5b", ["estimate", "ci_lo", "ci_hi"]])))
    yy = np.arange(len(rows))[::-1]
    for y, (lab, h5, h5b) in zip(yy, rows):
        for (est, l, h), off, col in [(h5, 0.17, BLUE), (h5b, -0.17, ORANGE)]:
            a2.plot([l, h], [y + off] * 2, color=col, lw=1.3, solid_capstyle="butt")
            a2.plot([est], [y + off], "o", color=col, ms=3.6, zorder=3)
    a2.axvline(0, color=GREY, lw=0.7, ls=(0, (2, 2)))
    a2.set_yticks(yy, [r[0] for r in rows])
    a2.grid(axis="y", visible=False)
    a2.grid(axis="x", visible=True)
    a2.set_ylim(-0.7, len(rows) - 0.3)
    a2.set_xlim(-10, 13)
    a2.xaxis.set_major_locator(MultipleLocator(5))
    a2.set_xlabel("Slope and 95% interval, pp per SD")
    a2.text(0.99, 0.995, "H5", color=BLUE, transform=a2.transAxes, ha="right", va="top", fontsize=6.8, weight="bold")
    a2.text(0.99, 0.93, "H5b", color=ORANGE, transform=a2.transAxes, ha="right", va="top", fontsize=6.8, weight="bold")
    a2.set_title("Specifications in the test window", fontsize=7.5)
    fig.subplots_adjust(wspace=0.5, left=0.08, right=0.99, bottom=0.17, top=0.9)
    finish(fig, "market")
    pct = (slopes < b).mean() * 100
    print(f"historical: bbar {bbar:.3f} s {s:.3f} min {slopes.min():.2f} max {slopes.max():.2f}; "
          f"share of windows below 1.958: {pct:.1f}%")


if __name__ == "__main__":
    fig_rq1()
    fig_composition()
    fig_h2()
    fig_could_does()
    fig_market()
    print("figures →", OUT)
