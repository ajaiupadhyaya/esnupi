"""Write index.html for the report from the gpu-econ-life result tables (read-only) and
derived.json (written by charts.py). Every number in the report comes from those files."""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
SRC = Path.home() / "Documents" / "gpu-econ-life" / "paper" / "tables"
D = json.loads((HERE / "derived.json").read_text())


def m(k):
    v = D["macros"][k]
    return v.replace("\\%", "%").replace("$-$", "−").replace("{,}", ",").replace("$<$", "<")


def f(x, d=2, sign=False):
    s = f"{x:+.{d}f}" if sign else f"{x:.{d}f}"
    if s.lstrip("+-").strip("0.") == "":
        s = s.lstrip("+-")
    return s.replace("-", "−")


LABEL = {"v100": "V100", "a100_40gb": "A100 40GB", "a100_80gb": "A100 80GB", "h100_pcie": "H100 PCIe",
         "h100_sxm": "H100 SXM", "h200": "H200", "b200": "B200"}

# sample table
sample = pd.read_csv(SRC / "p5_sample.csv").set_index("chip")
facts = pd.read_csv(SRC / "p4_descriptive_facts.csv").set_index("chip")
rows = []
for c in ["v100", "a100_40gb", "a100_80gb", "h100_pcie", "h100_sxm", "h200", "b200"]:
    s, fa = sample.loc[c], facts.loc[c]
    rows.append(f"<tr><td>{LABEL[c]}</td><td class='num'>{int(s.listing_months):,}</td><td class='num'>{int(s.providers)}</td>"
                f"<td class='num'>{s.first_month[:7]}</td><td class='num'>{int(s.min_age_months)}–{int(s.max_age_months)}</td>"
                f"<td class='num'>{f(fa.median_hyperscaler_over_neocloud)}</td><td class='num'>{f(fa.median_max_over_min)}</td></tr>")
SAMPLE_ROWS = "\n".join(rows)

# strategies table with WCU interval and WCR p
summ = pd.read_csv(SRC / "p5_summary.csv")
summ = summ[summ["sample"] == "all"]
wcr = pd.read_csv(SRC / "p5_review_wcr.csv")
SPEC = [("s1a_tflops", "1a · quality index (TFLOP/s)", "Vintage is fully priced by compute"),
        ("s1b_three_specs", "1b · three specs", "… by compute, bandwidth and memory"),
        ("s2_frontier", "2 · frontier-relative", "Time effects work only through the best chip available"),
        ("s4_shape", "4 · shape only", "Nothing about the rate; it is swept")]
rows = []
for spec, lab, assume in SPEC:
    cells = []
    for meas in ["rate_0_2", "rate_2_4", "early_minus_late_rate"]:
        r = summ[(summ.spec == spec) & (summ.measure == meas)]
        if r.empty:
            cells.append("<td class='num'>—</td>")
            continue
        r = r.iloc[0]
        w = wcr[(wcr.spec == spec) & (wcr.measure == meas)].iloc[0]
        p = "&lt;0.001" if w.wcr_p < 0.001 else f"{w.wcr_p:.2f}"
        cells.append(f"<td class='num'>{f(r.estimate, sign=True)}<br><span class='ci'>[{f(r.wcb_ci_low)}, {f(r.wcb_ci_high)}]</span><br><span class='ci'>WCR p {p}</span></td>")
    rows.append(f"<tr><td><b>{lab}</b><br><span class='ci'>{assume}</span></td>{''.join(cells)}</tr>")
STRATEGY_ROWS = "\n".join(rows)

# coverage
mc = pd.read_csv(SRC / "p5_review_monte_carlo.csv")
cov = {(r.dgp, r.method): r.coverage for r in mc.itertuples()}
MLAB = {"wcu": "Unrestricted wild bootstrap (pre-registered)", "cr1_chip": "CR1, clustered by chip",
        "cr1_provider": "CR1, clustered by provider", "wcr": "Restricted wild bootstrap (WCR)"}
COV_ROWS = "\n".join(
    f"<tr{' class=\"hl\"' if k == 'wcr' else ''}><td>{v}</td><td class='num'>{cov[('iid_chip_month', k)]:.1%}</td><td class='num'>{cov[('random_walk_chip', k)]:.1%}</td></tr>"
    for k, v in MLAB.items())
MC_REPS = int(mc.reps.iloc[0])

# values
val = pd.read_csv(SRC / "p6_summary.csv")
vb = val[(val.case == "base") & (val.chip == "h100_sxm")].set_index("profile")
grid = val[(val.case == "grid") & (val.chip == "h100_sxm")]
VPROF = [("realized_older", "Realized V100/A100 path"), ("s2_frontier", "Strategy 2, frontier-relative"),
         ("s4_d-0.20", "Strategy 4, assumed −0.20/yr"), ("s4_d-0.40", "Strategy 4, assumed −0.40/yr")]
rows = []
for p, lab in VPROF:
    r = vb.loc[p]
    g = grid[grid.profile == p]
    rows.append(f"<tr><td>{lab}</td><td class='num'>${r.rent_age0:.2f}</td><td class='num'>{r.share_lost_y1:.0%}</td>"
                f"<td class='num'>{r.share_lost_y3:.0%}</td><td class='num'>{r.sl_equivalent_life:.1f}"
                f" <span class='ci'>({g.sl_equivalent_life.min():.1f}–{g.sl_equivalent_life.max():.1f})</span></td>"
                f"<td class='num'>{r.v0_over_capex:.1f}</td></tr>")
VALUE_ROWS = "\n".join(rows)

# triangulation
m8 = pd.read_csv(SRC / "m8_triangulation.csv")
TRI_ROWS = "\n".join(
    f"<tr><td>{r.generation} ({r.age_now_y:.1f})</td><td class='num'>{f(r.p1_D_median)} [{f(r.p1_D_low)}, {f(r.p1_D_high)}]</td>"
    f"<td class='num'>{r.p2_Lopex_low:.1f}–{r.p2_Lopex_high:.1f}</td><td class='num'>{r.p3_median:.1f} ({r.p3_p10:.1f}–{r.p3_p90:.1f})</td>"
    f"<td class='num'>{r.p3_abundant_median:.1f}</td></tr>" for r in m8.itertuples())

R = D["restatement"]
FIRM = {"MSFT": "Microsoft", "GOOGL": "Alphabet", "AMZN": "Amazon", "META": "Meta", "ORCL": "Oracle"}
REST_ROWS = "\n".join(
    f"<tr><td>{FIRM[k]} FY{R[k]['sl_4y']['fy']}</td>"
    + "".join(f"<td class='num'>{f(R[k][s]['delta_oi_pct'], 1, True)}% <span class='ci'>({f(R[k][s]['delta_oi_bn'], 1, True)} bn)</span></td>"
              for s in ["market_realized_older_h100_sxm", "sl_4y", "market_s4_d-0.40_h100_sxm"])
    + "</tr>" for k in FIRM)

P = {k: m(k) for k in D["macros"]}
P.update(SAMPLE_ROWS=SAMPLE_ROWS, STRATEGY_ROWS=STRATEGY_ROWS, COV_ROWS=COV_ROWS, MC_REPS=MC_REPS,
         VALUE_ROWS=VALUE_ROWS, TRI_ROWS=TRI_ROWS, REST_ROWS=REST_ROWS)
html = (HERE / "template.html").read_text()
for k, v in P.items():
    html = html.replace("{{" + k + "}}", str(v))
assert "{{" not in html, html[html.index("{{"):html.index("{{") + 60]
(HERE / "index.html").write_text(html)
print("wrote index.html")
