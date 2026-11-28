"""House-style SVG figures (760 wide, white, Helvetica claim title, mono subtitle, #e2e2e2 grid, black axis)
for BASIS No. 011 and the report. Reads _data/results.json and _data/recall_monthly.json only.
Usage: python make_figs.py <out_dir>
"""
import json, math, sys
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "fig"
OUT.mkdir(parents=True, exist_ok=True)
SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, Menlo, Monaco, 'Liberation Mono', monospace"
BLUE, GRID, MUTED, AXIS = "#160bff", "#e2e2e2", "#6b6b6b", "#7a7a7a"
W = 760
M = json.load(open(HERE / "_data/results.json"))["models"]
RC = json.load(open(HERE / "_data/recall_monthly.json"))


def t(x, y, s, size=11, fam=MONO, fill=MUTED, anchor="start", weight=None, halo=False):
    w = f' font-weight="{weight}"' if weight else ""
    h = ' paint-order="stroke" stroke="#fff" stroke-width="5" stroke-linejoin="round"' if halo else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}"{w}{h}>{escape(s)}</text>')


def mark(kind, x, y, col, hollow=False):
    fill = "#fff" if hollow else col
    sw = f' stroke="{col}" stroke-width="1.6"' if hollow else ""
    if kind == "circle":
        return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{fill}"{sw}/>'
    if kind == "diamond":
        return (f'<path d="M{x:.1f} {y - 5.5:.1f} L{x + 5.5:.1f} {y:.1f} L{x:.1f} {y + 5.5:.1f} L{x - 5.5:.1f} {y:.1f} Z" '
                f'fill="{fill}"{sw}/>')
    return f'<rect x="{x - 4.2:.1f}" y="{y - 4.2:.1f}" width="8.4" height="8.4" fill="{fill}"{sw}/>'


def fmt(v, dec): return f"{v:+.{dec}f}".replace("-", "−") if dec < 0 else f"{v:.{dec}f}".replace("-", "−")


def mi(ym): y, m = map(int, ym.split("-")); return y * 12 + m - 1


def head(H, title, subtitle, aria):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(aria)}">',
            f'<rect width="{W}" height="{H}" fill="#fff"/>',
            t(0, 22, title, 17, SANS, "#000", weight=700), t(0, 44, subtitle, 12)]


def save(name, o, H):
    o.append("</svg>")
    (OUT / name).write_text("".join(o)); print("wrote", OUT / name, f"{W}x{H}")


# ---------------------------------------------------------------- 1. memorisation gap D by model
def fig_gap():
    groups = [
        ("Qwen", ["qwen15-32b", "qwen2-7b", "qwen2-72b", "qwen7b", "qwen14b", "qwen32b", "qwen72b", "qwen72b-greedy", "q3-30b", "q3-235b"]),
        ("Other labs", ["deepseek-v25", "deepseek-v3", "kimi-k2", "phi4", "olmo2-32b"]),
    ]
    L, R, top, row_h, gap_h = 200.0, 540.0, 98.0, 24.0, 26.0
    xmin, xmax = -0.2, 0.6
    ticks = [-0.2, -0.1, 0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    n = sum(len(g) for _, g in groups)
    plot_h = n * row_h + len(groups) * gap_h
    H = int(top + plot_h + 92)
    X = lambda v: L + (min(max(v, xmin), xmax) - xmin) / (xmax - xmin) * (R - L)
    o = head(H, "Naming the series helps more before the horizon for four models, and not for Qwen2.5-72B",
             "D = gain from names before the knowledge horizon minus after it, 90% block-bootstrap interval",
             "Dot plot of the memorisation gap D with 90% intervals for 15 models. Qwen2.5-72B, the primary test, is 0.005 "
             "with an interval from minus 0.028 to 0.035. Kimi-K2 0.393, phi-4 0.107, DeepSeek-V3 0.095 and Qwen3-235B 0.080 "
             "have intervals above zero and survive a Bonferroni correction over 16 tests.")
    leg = [("survives Bonferroni (16 tests)", BLUE, "square", False), ("90% interval above 0 only", BLUE, "square", True),
           ("interval includes 0, or reversed", "#000", "circle", False)]
    lx = 0.0
    for lab, col, kind, hol in leg:
        o.append(mark(kind, lx + 5, 70, col, hol)); o.append(t(lx + 15, 74, lab, 12, SANS, "#000")); lx += 228
    y_end = top + plot_h
    for v in ticks:
        o.append(f'<line x1="{X(v):.1f}" y1="{top:.1f}" x2="{X(v):.1f}" y2="{y_end:.1f}" stroke="{GRID}" stroke-width="1"/>')
    o.append(f'<line x1="{X(0):.1f}" y1="{top:.1f}" x2="{X(0):.1f}" y2="{y_end:.1f}" stroke="{AXIS}" stroke-width="1"/>')
    o.append(t(X(0), top - 6, "no gap", 11, anchor="middle"))
    o.append(t(R + 12, top - 6, "D [90% CI]", 11))
    y = top
    for g, tags in groups:
        y += gap_h
        o.append(t(0, y - 8, g, 12, SANS, "#000", weight=700, halo=True))
        for tag in tags:
            r = M[tag]; yc = y + row_h / 2
            lab = r["label"] + (" (primary)" if r.get("primary") else "")
            o.append(t(L - 14, yc + 4, lab, 12, SANS, "#000", anchor="end", weight=700 if r.get("primary") else None))
            lo, hi = r["D_ci"]
            if r["bonf"] > 0: col, kind, hol = BLUE, "square", False
            elif lo > 0: col, kind, hol = BLUE, "square", True
            else: col, kind, hol = "#000", "circle", False
            o.append(f'<line x1="{X(lo):.1f}" y1="{yc:.1f}" x2="{X(hi):.1f}" y2="{yc:.1f}" stroke="{col}" stroke-width="2"/>')
            o.append(mark(kind, X(r["D"]), yc, col, hol))
            o.append(t(R + 12, yc + 4, f"{fmt(r['D'], 3)} [{fmt(lo, 3)}, {fmt(hi, 3)}]", 11))
            y += row_h
    o.append(f'<line x1="{L:.1f}" y1="{y_end:.1f}" x2="{R:.1f}" y2="{y_end:.1f}" stroke="#000" stroke-width="1"/>')
    for v in ticks: o.append(t(X(v), y_end + 18, fmt(v, 1), 11, anchor="middle"))
    o.append(t((L + R) / 2, y_end + 38, "D = G_pre − G_post, where G = log(masked error / named error)", 11, anchor="middle"))
    o.append(t(0, y_end + 64, "Not shown: Inkling, D = 2.10, descriptive only (7 months after its horizon).", 11))
    o.append(t(0, y_end + 80, "Phi-3-medium and Qwen1.5-72B are invalid: they answered in prose.", 11))
    save("memorisation-gap.svg", o, H)


# ---------------------------------------------------------------- 2. recall error steps up at the horizon
def fig_recall():
    series = [("qwen72b", "Qwen2.5-72B", "#000", None), ("deepseek-v3", "DeepSeek-V3", "#000", "5 3"),
              ("kimi-k2", "Kimi-K2", BLUE, None), ("inkling", "Inkling", BLUE, "5 3")]
    x0, x1 = mi("2018-01"), mi("2026-10")
    L, R, top, bot = 64.0, 590.0, 84.0, 404.0
    ymin, ymax = math.log10(0.01), math.log10(10.0)
    H = 470
    X = lambda m: L + (m - x0) / (x1 - x0) * (R - L)
    Y = lambda v: bot - (math.log10(max(v, 0.01)) - ymin) / (ymax - ymin) * (bot - top)
    o = head(H, "Each model recalls the past almost exactly, then loses it at its own horizon",
             "Median recall error across 11 series, standard deviations of the monthly change, 3-month mean, log scale",
             "Line chart, 2018 to 2026, log scale. Recall error for Qwen2.5-72B rises from about 0.1 to above 1 after late 2023; "
             "DeepSeek-V3 after mid-2024; Kimi-K2 after late 2024; Inkling stays near 0.02 until late 2025 and rises in 2026. "
             "Dashed ticks mark each estimated horizon.")
    for v in [0.01, 0.1, 1, 10]:
        o.append(f'<line x1="{L:.1f}" y1="{Y(v):.1f}" x2="{R:.1f}" y2="{Y(v):.1f}" stroke="{GRID}" stroke-width="1"/>')
        o.append(t(L - 8, Y(v) + 4, f"{v:g}", 11, anchor="end"))
    for yr in range(2018, 2027):
        xv = X(mi(f"{yr}-01"))
        o.append(f'<line x1="{xv:.1f}" y1="{bot:.1f}" x2="{xv:.1f}" y2="{bot + 5:.1f}" stroke="#000" stroke-width="1"/>')
        o.append(t(xv, bot + 20, str(yr), 11, anchor="middle"))
    ends = []
    for tag, lab, col, dash in series:
        m0, vals = RC[tag]
        pts = []
        for i in range(len(vals)):
            m = m0 + i
            if m < x0: continue
            win = vals[max(0, i - 1): i + 2]
            pts.append((X(m), Y(sum(win) / len(win))))
        d = " ".join(f"{'M' if k == 0 else 'L'}{x:.1f} {y:.1f}" for k, (x, y) in enumerate(pts))
        da = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.8"{da}/>')
        h = M[tag]["horizon"]
        hx = X(mi(h))
        o.append(f'<line x1="{hx:.1f}" y1="{top:.1f}" x2="{hx:.1f}" y2="{bot:.1f}" stroke="{col}" stroke-width="1" stroke-dasharray="2 3" opacity="0.6"/>')
        ends.append([pts[-1][1], lab, col, h])
    ends.sort()
    for k in range(1, len(ends)):
        if ends[k][0] - ends[k - 1][0] < 14: ends[k][0] = ends[k - 1][0] + 14
    for yv, lab, col, h in ends:
        o.append(t(R + 8, yv + 4, f"{lab} · {h}", 11, SANS, col))
    o.append(f'<line x1="{L:.1f}" y1="{bot:.1f}" x2="{R:.1f}" y2="{bot:.1f}" stroke="#000" stroke-width="1"/>')
    o.append(t(L, H - 18, "Month recalled. Dotted verticals: estimated horizon, labelled at the line end.", 11))
    save("recall-step.svg", o, H)


# ---------------------------------------------------------------- 3. named vs masked, before vs after
def fig_named_masked():
    tags = ["inkling", "kimi-k2", "deepseek-v3", "qwen72b"]
    L, R, top, row_h, gap_h = 212.0, 630.0, 98.0, 26.0, 26.0
    xmin, xmax = 0.0, 1.6
    ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6]
    plot_h = len(tags) * (2 * row_h + gap_h)
    H = int(top + plot_h + 70)
    X = lambda v: L + (v - xmin) / (xmax - xmin) * (R - L)
    o = head(H, "Before its horizon Inkling's named forecasts are recall; mask the series and the edge is gone",
             "Error relative to a random walk (below 1 beats it), before and after each model's horizon",
             "Dot plot. Inkling named forecasts: 0.17 of random-walk error before its horizon and 1.25 after; masked 1.08 and 0.98. "
             "Kimi-K2 named 0.70 before and 1.05 after. DeepSeek-V3 named 0.89 and 1.02. Qwen2.5-72B named 0.93 and 1.00, "
             "while its masked error also worsens, from 1.04 to 1.13.")
    leg = [("before the horizon", "#000", "circle"), ("after the horizon", BLUE, "square")]
    lx = 0.0
    for lab, col, kind in leg:
        o.append(mark(kind, lx + 5, 70, col)); o.append(t(lx + 15, 74, lab, 12, SANS, "#000")); lx += 170
    y_end = top + plot_h
    for v in ticks:
        o.append(f'<line x1="{X(v):.1f}" y1="{top:.1f}" x2="{X(v):.1f}" y2="{y_end:.1f}" stroke="{GRID}" stroke-width="1"/>')
    o.append(f'<line x1="{X(1):.1f}" y1="{top:.1f}" x2="{X(1):.1f}" y2="{y_end:.1f}" stroke="{AXIS}" stroke-width="1"/>')
    o.append(t(X(1), top - 6, "random walk", 11, anchor="middle"))
    o.append(t(R + 12, top - 6, "before · after", 11))
    y = top
    for tag in tags:
        r = M[tag]; y += gap_h
        o.append(t(0, y - 8, f"{r['label']} · horizon {r['horizon']}", 12, SANS, "#000", weight=700, halo=True))
        for key, lab in (("fn", "names and dates"), ("fm", "masked and rescaled")):
            yc = y + row_h / 2
            a, b = r[f"R_{key}_pre"], r[f"R_{key}_post"]
            o.append(t(L - 14, yc + 4, lab, 12, SANS, "#000", anchor="end"))
            o.append(f'<line x1="{X(a):.1f}" y1="{yc:.1f}" x2="{X(b):.1f}" y2="{yc:.1f}" stroke="{GRID}" stroke-width="3"/>')
            o.append(mark("circle", X(a), yc, "#000")); o.append(mark("square", X(b), yc, BLUE))
            o.append(t(R + 12, yc + 4, f"{a:.2f} · {b:.2f}", 11))
            y += row_h
    o.append(f'<line x1="{L:.1f}" y1="{y_end:.1f}" x2="{R:.1f}" y2="{y_end:.1f}" stroke="#000" stroke-width="1"/>')
    for v in ticks: o.append(t(X(v), y_end + 18, f"{v:.1f}", 11, anchor="middle"))
    o.append(t((L + R) / 2, y_end + 38, "mean capped error ÷ mean random-walk error", 11, anchor="middle"))
    save("named-and-masked.svg", o, H)


# ---------------------------------------------------------------- 4. horizons vs generation and published cutoffs
def fig_horizons():
    groups = [
        ("Qwen, by generation", ["qwen15-32b", "qwen2-7b", "qwen2-72b", "qwen7b", "qwen14b", "qwen32b", "qwen72b", "q3-30b", "q3-235b"]),
        ("DeepSeek", ["deepseek-v25", "deepseek-v3"]),
        ("Published cutoff", ["phi4", "olmo2-32b"]),
        ("Others", ["kimi-k2", "inkling"]),
    ]
    L, R, top, row_h, gap_h = 200.0, 530.0, 98.0, 24.0, 26.0
    x0, x1 = mi("2021-01"), mi("2026-07")
    n = sum(len(g) for _, g in groups)
    plot_h = n * row_h + len(groups) * gap_h
    H = int(top + plot_h + 70)
    X = lambda m: L + (min(max(m, x0), x1) - x0) / (x1 - x0) * (R - L)
    o = head(H, "Horizons move forward with each generation, but OLMo 2's falls 20 months before its card",
             "Estimated knowledge horizon (change point in recall error), 90% interval from resampling series",
             "Dot plot of horizons from 2021 to 2026. Qwen1.5-32B 2023-01, Qwen2 2023-03 to 2023-05, Qwen2.5 2023-04 to 2023-10, "
             "Qwen3 2024-07, DeepSeek-V2.5 2023-11, DeepSeek-V3 2024-06, phi-4 2024-07 against a published June 2024, "
             "OLMo-2-32B 2022-04 against a published December 2023, Kimi-K2 2024-12, Inkling 2026-02.")
    leg = [("estimated horizon", "#000", "circle", False), ("developer-published cutoff", BLUE, "diamond", True)]
    lx = 0.0
    for lab, col, kind, hol in leg:
        o.append(mark(kind, lx + 5, 70, col, hol)); o.append(t(lx + 15, 74, lab, 12, SANS, "#000")); lx += 190
    y_end = top + plot_h
    for yr in range(2021, 2027):
        xv = X(mi(f"{yr}-01"))
        o.append(f'<line x1="{xv:.1f}" y1="{top:.1f}" x2="{xv:.1f}" y2="{y_end:.1f}" stroke="{GRID}" stroke-width="1"/>')
    y = top
    for g, tags in groups:
        y += gap_h
        o.append(t(0, y - 8, g, 12, SANS, "#000", weight=700, halo=True))
        for tag in tags:
            r = M[tag]; yc = y + row_h / 2
            o.append(t(L - 14, yc + 4, r["label"], 12, SANS, "#000", anchor="end"))
            lo, hi = (mi(v) for v in r["h_ci"])
            o.append(f'<line x1="{X(lo):.1f}" y1="{yc:.1f}" x2="{X(hi):.1f}" y2="{yc:.1f}" stroke="#000" stroke-width="2"/>')
            o.append(mark("circle", X(mi(r["horizon"])), yc, "#000"))
            lab = r["horizon"]
            if r.get("published_cutoff"):
                o.append(mark("diamond", X(mi(r["published_cutoff"])), yc, BLUE, True))
                d = mi(r["horizon"]) - mi(r["published_cutoff"])
                lab += f" · card {r['published_cutoff']} ({d:+d})".replace("-", "−")
            o.append(t(R + 10, yc + 4, lab, 11))
            y += row_h
    o.append(f'<line x1="{L:.1f}" y1="{y_end:.1f}" x2="{R:.1f}" y2="{y_end:.1f}" stroke="#000" stroke-width="1"/>')
    for yr in range(2021, 2027): o.append(t(X(mi(f"{yr}-01")), y_end + 18, str(yr), 11, anchor="middle"))
    o.append(t((L + R) / 2, y_end + 38, "month after which recall error at least doubles", 11, anchor="middle"))
    save("horizons.svg", o, H)


fig_gap(); fig_recall(); fig_named_masked(); fig_horizons()
