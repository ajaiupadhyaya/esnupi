"""Figures for esnupi Publications No. 28, the OhCamel risk engine.

Every number is read from the OhCamel repository (read-only) or recomputed from
data committed there:
  docs/engine.md            the make run / make bench tables (parsed, not retyped)
  docs/perf/propagation.json what each kind of event recomputes, 2026-10-31
  docs/crisis/*.csv          committed adjusted closes; the VaR backtest is
                             re-run here and asserted against engine.md's counts
  research/experiments/EXP-A01/manifest.*.json, EXP-K01/results.json
"""
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F401,F403

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyBboxPatch, PathPatch, Rectangle  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from scipy.stats import norm  # noqa: E402

REPO = Path.home() / "Documents" / "OhCamel"
HERE = Path(__file__).parent
FIG = HERE / "fig"
FIG.mkdir(exist_ok=True)
MONO = "Courier New"
derived = {}


def out(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


# --------------------------------------------------------------------------
# 1. The dependency graph (drawn from lib/graph.ml's node list; the colouring
#    is propagation.json's record of what one price tick actually ran)
# --------------------------------------------------------------------------
def fig_graph():
    prop = json.loads((REPO / "docs/perf/propagation.json").read_text())
    tick = next(e for e in prop["events"] if e["id"] == "tick:SPY")
    roll = next(e for e in prop["events"] if e["id"] == "roll:SPY")
    n_named = len(prop["graph"]["nodes"])
    derived["graph"] = {"named_nodes_nine_etf_book": n_named, "tick_ran": len(tick["ran"]),
                        "roll_ran": len(roll["ran"])}
    for must in ["covariance", "covariance_ewma", "aligned_returns"]:
        assert must not in tick["ran"] and must in roll["ran"], must

    W, H = COL_W, 3.62
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])  # data units are inches
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")

    bw = {0: 0.86, 1: 0.92, 2: 1.00, 3: 1.10, 4: 0.92}
    cols = {0: 0.0, 1: 1.31, 2: 2.68, 3: 4.13, 4: 5.68}
    heads = ["INPUT CELLS", "PER NAME", "AGGREGATES", "ESTIMATORS", "LIMITS"]
    for c, h in enumerate(heads):
        ax.text(cols[c], 0.10, h, fontsize=6.0, color=MUTED, family=MONO, va="center")

    # name: (col, y, label, state[, height])
    N = {
        "price": (0, 0.42, "price[S]", "tick"),
        "qty": (0, 0.70, "qty[S]", "idle"),
        "cash": (0, 1.24, "cash", "idle"),
        "eqh": (0, 1.56, "equity_history", "idle"),
        "ret": (0, 1.94, "returns[S]", "idle"),
        "fac": (0, 2.46, "factor_returns", "idle"),
        "lt": (0, 2.94, "last_tick[S]", "tick"),
        "now": (0, 3.22, "now", "idle"),
        "exp": (1, 0.56, "exposure[S]", "tick"),
        "aln": (1, 1.94, "aligned_returns", "bar"),
        "feed": (1, 3.08, "feed[S]", "tick"),
        "sec": (2, 0.34, "sector[K]", "tick"),
        "gn": (2, 0.60, "gross · net", "tick"),
        "wts": (2, 0.86, "weights", "tick"),
        "pr": (2, 1.12, "portfolio_returns", "tick"),
        "eq": (2, 1.38, "equity", "tick"),
        "dd": (2, 1.64, "drawdown", "tick"),
        "cov": (2, 1.94, "covariance", "bar"),
        "cove": (2, 2.20, "covariance_ewma", "bar"),
        "fh": (2, 3.08, "feed_health", "tick"),
        "hv": (3, 0.86, "historical VaR · ES", "tick"),
        "pv": (3, 1.12, "parametric_var", "tick"),
        "pve": (3, 1.38, "parametric_var_ewma", "tick"),
        "att": (3, 1.94, "component_var", "tick"),
        "beta": (3, 2.46, "portfolio_beta", "tick"),
        "lim": (4, 1.12, "limit[name] × 9", "tick", 0.46),
        "br": (4, 1.70, "breaches", "tick"),
    }
    BH = 0.19
    style = {
        "tick": dict(fc=WASH, ec=BLUE, tc=BLUE, lw=0.8),
        "bar": dict(fc="white", ec=ORANGE, tc=INK, lw=0.9),
        "idle": dict(fc="white", ec=GREY, tc=MUTED, lw=0.6),
    }
    for k, (c, y, lab, st, *h) in N.items():
        s = style[st]
        hh = h[0] if h else BH
        ax.add_patch(FancyBboxPatch((cols[c], y - hh / 2), bw[c], hh,
                                    boxstyle="round,pad=0,rounding_size=0.02",
                                    fc=s["fc"], ec=s["ec"], lw=s["lw"], zorder=3))
        ax.text(cols[c] + 0.055, y, lab, fontsize=6.2, family=MONO, color=s["tc"], va="center", zorder=4)

    def curve(x0, y0, x1, y1, color, lw, z):
        d = max(0.16, (x1 - x0) * 0.45)
        path = MPath([(x0, y0), (x0 + d, y0), (x1 - d, y1), (x1, y1)],
                     [MPath.MOVETO, MPath.CURVE4, MPath.CURVE4, MPath.CURVE4])
        ax.add_patch(PathPatch(path, fc="none", ec=color, lw=lw, zorder=z, capstyle="round"))

    def edge(a, b, color=GREY, lw=0.6, z=1, dy1=0.0, lane=False):
        ca, ya, *_ = N[a]
        cb, yb, *_ = N[b]
        x0, y0 = cols[ca] + bw[ca], ya
        x1, y1 = cols[cb], yb + dy1
        if lane:  # run straight through the column in between, then turn
            xt = x1 - 0.34
            ax.plot([x0, xt], [y0, y0], color=color, lw=lw, zorder=z, solid_capstyle="round")
            curve(xt, y0, x1, y1, color, lw, z)
        else:
            curve(x0, y0, x1, y1, color, lw, z)

    def bracket(a, b, color):
        x = cols[N[a][0]]
        ya, yb = N[a][1], N[b][1]
        path = MPath([(x, ya), (x - 0.09, ya), (x - 0.09, yb), (x, yb)],
                     [MPath.MOVETO, MPath.LINETO, MPath.LINETO, MPath.LINETO])
        ax.add_patch(PathPatch(path, fc="none", ec=color, lw=0.9, zorder=2))

    T = dict(color=BLUE, lw=0.9, z=2)
    Bc = dict(color=ORANGE, lw=0.8, z=1.5)
    edge("price", "exp", **T)
    edge("qty", "exp")
    for b in ["sec", "gn", "wts", "eq"]:
        edge("exp", b, **T)
    edge("cash", "eq")
    edge("eqh", "dd")
    edge("ret", "aln")
    edge("aln", "cov", **Bc)
    edge("aln", "cove", **Bc)
    edge("aln", "pr")
    bracket("wts", "pr", BLUE)
    bracket("eq", "dd", BLUE)
    edge("wts", "pv", **T)
    edge("wts", "pve", **T)
    edge("wts", "att", **T)
    edge("cov", "pv", **Bc)
    edge("cov", "att", **Bc)
    edge("cove", "pve", **Bc)
    edge("pr", "hv", **T)
    edge("pr", "beta", **T)
    edge("fac", "beta")
    edge("sec", "lim", lane=True, dy1=-0.18, **T)
    edge("gn", "lim", lane=True, dy1=-0.12, **T)
    edge("hv", "lim", dy1=-0.05, **T)
    edge("att", "lim", dy1=0.12, **T)
    edge("dd", "lim", lane=True, dy1=0.18, **T)
    xm = cols[4] + bw[4] / 2
    ax.plot([xm, xm], [N["lim"][1] + 0.23, N["br"][1] - BH / 2], color=BLUE, lw=0.9, zorder=2)
    edge("lt", "feed", **T)
    edge("now", "feed")
    edge("feed", "fh", **T)

    # the disconnected feed branch
    ax.add_patch(Rectangle((cols[1] - 0.06, 2.90), cols[2] + bw[2] - cols[1] + 0.12, 0.36,
                           fc="none", ec=GREY, lw=0.6, ls=(0, (2, 2)), zorder=0))
    ax.text(cols[3], 3.08, "Deliberately disconnected: staleness depends on\nthe clock, so no risk node may read it.",
            fontsize=6.4, color=MUTED, va="center")
    ax.text(cols[4], 2.10, "Each limit reads\none node: per-name\nexposure, a sector,\ngross, drawdown,\n"
            "historical VaR or\na component share.", fontsize=6.0, color=MUTED, va="top", linespacing=1.3)

    # legend
    ly = 3.53
    items = [(0.0, WASH, BLUE, f"Recomputed by one price tick ({len(tick['ran'])} of {n_named} named nodes)"),
             (2.75, "white", ORANGE, "Recomputed only when a daily bar closes"),
             (5.25, "white", GREY, "Not reached")]
    for x, fc, ec, t in items:
        ax.add_patch(Rectangle((x, ly - 0.05), 0.14, 0.10, fc=fc, ec=ec, lw=0.8))
        ax.text(x + 0.20, ly, t, fontsize=6.5, color=INK, va="center")
    out(fig, "graph")


# --------------------------------------------------------------------------
# 2. What each kind of event recomputes (propagation.json)
# --------------------------------------------------------------------------
def fig_events():
    prop = json.loads((REPO / "docs/perf/propagation.json").read_text())
    n_named = len(prop["graph"]["nodes"])
    groups = {}
    for e in prop["events"]:
        groups.setdefault(e["kind"], []).append(e)
    order = [("tick", "Price tick, 0.5% move"), ("fill", "Fill of 10 shares"),
             ("roll", "New daily return (bar close)"), ("factor", "New factor return"),
             ("cash", "Cash change of $1,000"), ("repeat", "Same price, new time")]
    rows = []
    for k, lab in order:
        es = groups[k]
        ran = [len(e["ran"]) for e in es]
        ns = [e["stabilize_ns"] for e in es]
        rows.append((lab, min(ran), max(ran), float(np.median(ns)) / 1000.0))
    derived["events"] = {"named_nodes": n_named, "samples": prop["samples"], "sha": prop["sha"],
                         "generated_at": prop["generated_at"],
                         "rows": [{"event": r[0], "ran_min": r[1], "ran_max": r[2], "median_us": r[3]}
                                  for r in rows]}

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 1.85), sharey=True,
                                 gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.08})
    y = np.arange(len(rows))[::-1]
    for i, (lab, lo, hi, us) in enumerate(rows):
        col = ORANGE if "bar close" in lab else BLUE
        a1.barh(y[i], hi, height=0.55, color=col)
        txt = f"{lo}" if lo == hi else f"{lo}–{hi}"
        a1.text(hi + 1.2, y[i], txt, va="center", fontsize=7, color=INK)
        a2.barh(y[i], max(us, 0.0), height=0.55, color=col)
        a2.text(max(us, 0) + 3, y[i], ("< 1 µs" if us < 1 else f"{us:.0f} µs"), va="center", fontsize=7,
                color=INK)
    a1.set_yticks(y, [r[0] for r in rows])
    a1.set_xlim(0, n_named)
    a1.axvline(n_named, color=GREY, lw=0.8, ls=(0, (2, 2)))
    a1.text(n_named - 1.5, y[0] + 0.62, f"all {n_named} named nodes", ha="right", fontsize=6.6, color=MUTED)
    a1.set_title("Named nodes recomputed", fontsize=7.5)
    a1.grid(axis="x"), a1.grid(axis="y", visible=False)
    a1.tick_params(axis="y", length=0)
    a2.set_xlim(0, 200)
    a2.set_title("Median time to stabilize, µs", fontsize=7.5)
    a2.grid(axis="x"), a2.grid(axis="y", visible=False)
    a2.tick_params(axis="y", length=0)
    out(fig, "events")


# --------------------------------------------------------------------------
# 3. Scaling: node counts (make run) and wall-clock (make bench, 2026-10-30)
# --------------------------------------------------------------------------
def parse_engine_md():
    md = (REPO / "docs/engine.md").read_text()
    nodes = [tuple(map(float, m.groups())) for m in
             re.finditer(r"^\s+(\d+)\s+(\d+)\s+([\d.]+)\s+(\d+)\s*$", md, re.M)]
    bench = {}
    for m in re.finditer(r"^\s+(incremental|polled)/(\d+)\s+([\d_.]+)us\s+([\d_.]+)kw", md, re.M):
        bench[(m.group(1), int(m.group(2)))] = (float(m.group(3).replace("_", "")),
                                               float(m.group(4).replace("_", "")))
    assert "Run on 2026-10-30 at commit `b5daef3`" in md
    return nodes[:3], bench


def fig_scaling():
    nodes, bench = parse_engine_md()
    sizes = [10, 100, 400]
    assert [int(n[0]) for n in nodes] == sizes
    inc = [bench[("incremental", s)][0] for s in sizes]
    pol = [bench[("polled", s)][0] for s in sizes]
    words = [bench[("polled", s)][1] / bench[("incremental", s)][1] for s in sizes]
    ratio = [p / i for p, i in zip(pol, inc)]
    derived["bench"] = {"sizes": sizes, "incremental_us": inc, "polled_us": pol,
                        "time_ratio": ratio, "word_ratio": words,
                        "graph_nodes": [n[1] for n in nodes], "nodes_per_tick": [n[2] for n in nodes]}

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.15), gridspec_kw={"wspace": 0.42})
    x = np.array(sizes, float)
    a1.plot(x, [n[1] for n in nodes], color=GREY, marker="o", ms=3.5, lw=1.2)
    a1.plot(x, [n[2] for n in nodes], color=BLUE, marker="o", ms=3.5)
    a1.set_xscale("log"), a1.set_yscale("log")
    a1.set_xticks(sizes, ["10", "100", "400"]), a1.minorticks_off()
    a1.set_yticks([10, 30, 100, 300, 1000], ["10", "30", "100", "300", "1,000"])
    a1.set_ylim(10, 3000), a1.set_xlim(7, 900)
    for xi, n in zip(x, nodes):
        a1.annotate(f"{int(n[1]):,}", (xi, n[1]), xytext=(0, 6), textcoords="offset points", ha="center",
                    fontsize=6.6, color=MUTED)
        a1.annotate(f"{n[2]:.1f}", (xi, n[2]), xytext=(0, 6), textcoords="offset points", ha="center",
                    fontsize=6.6, color=BLUE)
    a1.text(9, 2100, "nodes in the graph:\nwhat a poller recomputes", fontsize=6.6, color=MUTED, va="top")
    a1.text(9, 13.5, "nodes one tick recomputes", fontsize=6.6, color=BLUE)
    a1.set_xlabel("Instruments in the book")
    a1.set_title("Work per event, in nodes", fontsize=7.5)

    a2.plot(x, pol, color=GREY, marker="o", ms=3.5, lw=1.2)
    a2.plot(x, inc, color=BLUE, marker="o", ms=3.5)
    a2.set_xscale("log"), a2.set_yscale("log")
    a2.set_xticks(sizes, ["10", "100", "400"]), a2.minorticks_off()
    a2.set_yticks([10, 100, 1000, 10000, 100000], ["10 µs", "100 µs", "1 ms", "10 ms", "100 ms"])
    a2.set_ylim(8, 250000), a2.set_xlim(7, 900)
    for xi, p, i, r in zip(x, pol, inc, ratio):
        a2.vlines(xi, i * 1.25, p / 1.25, color=GRID, lw=3, zorder=0)
        left = r < 10
        a2.annotate(f"{r:.0f}×" if r >= 10 else f"{r:.1f}×", (xi, math.sqrt(p * i)),
                    xytext=(-5 if left else 5, 0), ha="right" if left else "left",
                    textcoords="offset points", va="center", fontsize=7, color=INK, fontweight="bold")
    a2.annotate("79.4 ms", (400, pol[-1]), xytext=(6, 2), textcoords="offset points", ha="left",
                fontsize=6.6, color=MUTED)
    a2.annotate("492 µs", (400, inc[-1]), xytext=(6, -2), textcoords="offset points", ha="left",
                fontsize=6.6, color=BLUE)
    a2.text(9, 1700, "full recompute\n(polled baseline)", fontsize=6.6, color=MUTED)
    a2.text(140, 45, "incremental", fontsize=6.6, color=BLUE)
    a2.set_xlabel("Instruments in the book")
    a2.set_title("Time per event", fontsize=7.5)
    out(fig, "scaling")


# --------------------------------------------------------------------------
# 4. The crisis VaR backtest, re-run from docs/crisis/*.csv
# --------------------------------------------------------------------------
BOOK = {"AAPL": 150 * 400, "MSFT": 300 * 200, "NVDA": 900 * 60, "JPM": 200 * 250,
        "XOM": 100 * -500, "CVX": 140 * -300}  # lib/synthetic_book.ml, price × qty
WIN, CONF = 60, 0.95
Z = norm.ppf(1 - CONF)
EXPECTED = {  # docs/engine.md, make backtest-crisis
    ("gfc", "historical"): (570, 25, 5), ("gfc", "parametric"): (570, 27, 5),
    ("gfc", "ewma"): (570, 34, 5), ("covid", "historical"): (339, 18, 8),
    ("covid", "parametric"): (339, 22, 10), ("covid", "ewma"): (339, 23, 5),
    ("rates-2022", "historical"): (340, 24, 4), ("rates-2022", "parametric"): (340, 22, 4),
    ("rates-2022", "ewma"): (340, 22, 4)}


def book_returns(name):
    df = pd.read_csv(REPO / "docs/crisis" / f"{name}.csv", comment="#", parse_dates=["date"])
    df = df.set_index("date")
    gross = sum(abs(v) for v in BOOK.values())
    w = pd.Series({k: v / gross for k, v in BOOK.items()})
    r = df.pct_change().iloc[1:]
    return (r[w.index] * w).sum(axis=1)


def hist_var(x):
    k = max(1, min(len(x), math.ceil((1 - CONF) * len(x) - 1e-9)))
    return -np.sort(x)[k - 1]


def param_var(x):
    return -(x.mean() + Z * x.std(ddof=0))


def ewma_var(x, lam=0.94):
    wts = lam ** np.arange(len(x))[::-1]
    wts /= wts.sum()
    mu = (wts * x).sum()
    return -(mu + Z * math.sqrt(max(0.0, (wts * (x - mu) ** 2).sum())))


EST = {"historical": hist_var, "parametric": param_var, "ewma": ewma_var}


def backtest(name, est):
    r = book_returns(name)
    x = r.values
    var = np.array([EST[est](x[t - WIN:t]) for t in range(WIN, len(x))])
    real = x[WIN:]
    exc = real < -var
    counts = [exc[i:i + 21].sum() for i in range(len(real) - 20)]
    b = int(np.argmax(counts))
    return r.index[WIN:], real, var, exc, int(counts[b]), b


def fig_covid():
    rows = {}
    for (name, est), (n, x, burst) in EXPECTED.items():
        d, real, var, exc, bmax, _ = backtest(name, est)
        assert (len(real), int(exc.sum()), bmax) == (n, x, burst), (name, est, len(real), exc.sum(), bmax)
        rows[f"{name}/{est}"] = {"n": n, "exceptions": x, "burst": burst}
    derived["crisis_reproduced"] = rows

    fig, axes = plt.subplots(2, 1, figsize=(COL_W, 2.9), sharex=True, gridspec_kw={"hspace": 0.32})
    for ax, est, col, lab in [(axes[0], "parametric", BLUE, "Equal-weighted parametric VaR"),
                              (axes[1], "ewma", ORANGE, "EWMA (λ = 0.94) parametric VaR")]:
        d, real, var, exc, bmax, b = backtest("covid", est)
        ax.axvspan(d[b], d[min(b + 20, len(d) - 1)], color=WASH, zorder=0)
        ax.vlines(d, 0, real, color=GREY, lw=0.7)
        ax.plot(d, -var, color=col, lw=1.2)
        ax.scatter(d[exc], real[exc], s=9, color=INK, zorder=4, lw=0)
        ax.yaxis.set_major_formatter(pct(0))
        ax.set_ylim(-0.085, 0.075)
        ax.set_title(f"{lab}: {int(exc.sum())} exceptions in {len(real)} days, "
                     f"{bmax} of them in the worst 21 sessions", fontsize=7.5)
        ax.text(d[b - 3], -0.066, f"worst 21 sessions: {bmax} exceptions", fontsize=6.6, color=MUTED,
                ha="right")
        derived.setdefault("covid_burst", {})[est] = [str(d[b].date()), str(d[min(b + 20, len(d) - 1)].date())]
    import matplotlib.dates as mdates
    axes[1].xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 4, 7, 10]))
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.align_ylabels()
    out(fig, "covid")


# --------------------------------------------------------------------------
# 5. EXP-A01: regimes and the cost sweep
# --------------------------------------------------------------------------
def fig_exp_a01():
    base = REPO / "research/experiments/EXP-A01"
    m = {s: json.loads((base / f"manifest.exp_a01_{s}.json").read_text()) for s in ["spy", "tlt"]}
    reg = {s: next(g for g in m[s]["gates"] if g["name"] == "regimes_positive")["detail"]["by_regime"]
           for s in m}
    cost = {s: next(g for g in m[s]["gates"] if "bps_levels" in g["detail"])["detail"] for s in m}
    derived["exp_a01"] = {s: {"verdict": m[s]["verdict_line"], "regimes": reg[s],
                              "dsr": m[s]["dsr"]["value"], "psr": m[s]["psr"], "pbo": m[s]["pbo"]}
                          for s in m}
    labels = {"2018_q4_selloff": "2018 Q4\nselloff", "2020_covid": "2020\nCOVID",
              "2022_rate_shock": "2022\nrate shock", "2023_recovery": "2023\n(calm)", "2024": "2024\n(calm)"}
    keys = list(labels)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.15),
                                 gridspec_kw={"width_ratios": [1.7, 1], "wspace": 0.35})
    x = np.arange(len(keys))
    for off, s, col in [(-0.19, "spy", BLUE), (0.19, "tlt", ORANGE)]:
        v = [reg[s][k] for k in keys]
        a1.bar(x + off, v, width=0.36, color=col)
        for xi, vi in zip(x + off, v):
            a1.text(xi, vi + (0.012 if vi >= 0 else -0.012), f"{vi * 100:+.0f}".replace("-", "−"),
                    ha="center", va="bottom" if vi >= 0 else "top", fontsize=6.4, color=INK)
    a1.axhline(0, color=INK, lw=0.6)
    a1.set_xticks(x, [labels[k] for k in keys])
    a1.tick_params(axis="x", length=0)
    a1.yaxis.set_major_formatter(pct(0))
    a1.set_ylim(-0.27, 0.34)
    a1.set_title("Compounded return inside each pre-named regime", fontsize=7.5)
    a1.text(-0.45, 0.30, "SPY", color=BLUE, fontsize=7, fontweight="bold")
    a1.text(0.10, 0.30, "TLT", color=ORANGE, fontsize=7, fontweight="bold")
    a1.text(0.85, 0.30, "gate: positive in at least 3 of 5 · both are 2 of 5", fontsize=6.6, color=MUTED)

    for s, col in [("spy", BLUE), ("tlt", ORANGE)]:
        lv = cost[s]["bps_levels"]
        sh = cost[s]["sharpe_by_bps"]
        vals = [sh[str(lvl)] if str(lvl) in sh else sh[f"{lvl:g}"] for lvl in lv] if isinstance(sh, dict) else sh
        a2.plot(lv, vals, color=col, marker="o", ms=3)
        label_end(a2, lv[-1], vals[-1], s.upper())
        derived["exp_a01"][s]["sharpe_by_bps"] = dict(zip([str(v) for v in lv], vals))
    a2.axhline(0, color=INK, lw=0.6)
    a2.set_xticks([0, 5, 15, 30])
    a2.set_xlabel("Spread, bps round trip")
    a2.set_xlim(-2, 38)
    a2.set_ylim(-0.6, 0.9)
    a2.set_title("Sharpe vs cost, gated series", fontsize=7.5)
    out(fig, "exp_a01")


# --------------------------------------------------------------------------
# 6. EXP-K01: Kronos against the incumbents
# --------------------------------------------------------------------------
def fig_exp_k01():
    r = json.loads((REPO / "research/experiments/EXP-K01/results.json").read_text())
    assert r["verdict"] == "DOES NOT BEAT THE INCUMBENTS"
    lg = pd.DataFrame(r["league"])
    rank = lg.groupby("model")["rank_qlike"].mean().sort_values()
    cal = pd.DataFrame(r["calibration"]).set_index("symbol")
    derived["exp_k01"] = {"verdict": r["detail"], "pooled": r["pooled"], "mean_rank": rank.round(3).to_dict(),
                          "kronos_ratio": cal["mean_forecast_over_mean_r2"].round(3).to_dict(),
                          "ewma_ratio": cal["ewma_mean_over_mean_r2"].round(3).to_dict(),
                          "in_mcs": lg[(lg.model == "kronos") & lg.in_mcs].symbol.tolist(),
                          "rows": len(pd.read_csv(REPO / "research/experiments/EXP-K01/forecasts.csv"))}

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.2),
                                 gridspec_kw={"width_ratios": [1, 1.25], "wspace": 0.45})
    names = {"gjr": "GJR-GARCH", "ewma": "EWMA", "garch": "GARCH", "egarch": "EGARCH*", "kronos": "Kronos-small"}
    y = np.arange(len(rank))[::-1]
    for yi, (mdl, v) in zip(y, rank.items()):
        a1.barh(yi, v, height=0.55, color=ORANGE if mdl == "kronos" else BLUE)
        a1.text(v + 0.08, yi, f"{v:.2f}", va="center", fontsize=7)
    a1.set_yticks(y, [names[k] for k in rank.index])
    a1.set_xlim(1, 5.4)
    a1.set_xticks([1, 2, 3, 4, 5])
    a1.grid(axis="x"), a1.grid(axis="y", visible=False)
    a1.tick_params(axis="y", length=0)
    a1.set_xlabel("Mean QLIKE rank across names (1 = best of 5)")
    a1.set_title("Forecast loss, ranked", fontsize=7.5)

    order = cal["mean_forecast_over_mean_r2"].sort_values().index
    yy = np.arange(len(order))
    for yi, s in zip(yy, order):
        k, e = cal.loc[s, "mean_forecast_over_mean_r2"], cal.loc[s, "ewma_mean_over_mean_r2"]
        a2.plot([e, k], [yi, yi], color=GRID, lw=2.2, zorder=1)
        a2.scatter([e], [yi], color=BLUE, s=14, zorder=3, lw=0)
        a2.scatter([k], [yi], color=ORANGE, s=14, zorder=3, lw=0)
        a2.text(k * 1.18, yi, f"{k:.1f}×", va="center", fontsize=6.6)
    a2.axvline(1, color=GREY, lw=0.8, ls=(0, (2, 2)), zorder=0)
    a2.set_xscale("log")
    a2.set_xticks([0.5, 1, 3, 10, 30], ["0.5", "1", "3", "10", "30"])
    a2.minorticks_off()
    a2.set_xlim(0.45, 80)
    a2.set_yticks(yy, list(order))
    a2.set_ylim(-0.7, len(order) + 0.3)
    a2.grid(axis="x"), a2.grid(axis="y", visible=False)
    a2.tick_params(axis="y", length=0)
    a2.text(0.5, len(order) - 0.35, "EWMA", color=BLUE, fontsize=6.8, fontweight="bold")
    a2.text(2.2, len(order) - 0.35, "Kronos", color=ORANGE, fontsize=6.8, fontweight="bold")
    a2.set_xlabel("Mean forecast variance ÷ mean realised r²  (1 = unbiased)")
    a2.set_title("Calibration by name", fontsize=7.5)
    out(fig, "exp_k01")


if __name__ == "__main__":
    fig_graph()
    fig_events()
    fig_scaling()
    fig_covid()
    fig_exp_a01()
    fig_exp_k01()
    (HERE / "derived.json").write_text(json.dumps(derived, indent=2, default=str))
    print(json.dumps(derived, indent=1, default=str)[:4000])
