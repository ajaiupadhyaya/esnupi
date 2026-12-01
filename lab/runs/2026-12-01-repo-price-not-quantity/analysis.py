import sys, os, io, json, datetime as dt
sys.path.insert(0, "/home/runner/work/esnupi/esnupi/lab/toolkit")
import numpy as np, pandas as pd, requests
import statsmodels.api as sm
from basischart import line_chart, interval_chart, hbar_chart
os.makedirs("data", exist_ok=True); os.makedirs("figures", exist_ok=True)
TODAY = dt.date.today().isoformat()
R = {"data_sources": [], "exploratory": []}
rng = np.random.default_rng(20261201)

# ---------------- data ----------------
def fred(s):
    p = f"data/{s}.csv"
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}"
    if not os.path.exists(p):
        r = requests.get(url, timeout=60); r.raise_for_status(); open(p, "w").write(r.text)
    df = pd.read_csv(p); df.columns = ["date", s]
    df["date"] = pd.to_datetime(df["date"]); df[s] = pd.to_numeric(df[s], errors="coerce")
    R["data_sources"].append({"url": url, "retrieved": TODAY, "rows": int(len(df)),
                              "first": str(df.date.iloc[0].date()), "last": str(df.date.iloc[-1].date())})
    return df.set_index("date")[s]
sofr, iorb, rrp = fred("SOFR"), fred("IORB"), fred("RRPONTSYD")
wres, wtga = fred("WRESBAL"), fred("WTREGEN")

p = "data/dts_tga.csv"
u = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
     "?fields=record_date,account_type,open_today_bal,close_today_bal&filter=record_date:gte:2021-06-01&page[size]=10000&format=json")
if not os.path.exists(p):
    j = requests.get(u, timeout=60).json()["data"]; pd.DataFrame(j).to_csv(p, index=False)
d = pd.read_csv(p)
d = d[d.account_type.isin(["Federal Reserve Account", "Treasury General Account (TGA)", "Treasury General Account (TGA) Closing Balance"])].copy()
d["record_date"] = pd.to_datetime(d.record_date); d["close_today_bal"] = pd.to_numeric(d.close_today_bal, errors="coerce")
# new-format "Closing Balance" rows carry the balance in open_today_bal (close_today_bal is null)
d["close_today_bal"] = d.close_today_bal.fillna(pd.to_numeric(d.open_today_bal, errors="coerce"))
d = d.sort_values("record_date").drop_duplicates("record_date", keep="last")
tga_d = d.set_index("record_date")["close_today_bal"] / 1e3   # $bn
R["data_sources"].append({"url": u, "retrieved": TODAY, "rows": int(len(d)),
                          "first": str(tga_d.index[0].date()), "last": str(tga_d.index[-1].date())})

START = pd.Timestamp("2021-07-29")  # first IORB print
daily = pd.DataFrame({"sofr": sofr, "iorb": iorb, "rrp": rrp}).loc[START:]
daily["tga"] = tga_d
daily = daily.dropna(subset=["sofr", "iorb"])
daily["rrp"] = daily["rrp"].fillna(0)
daily["spread"] = (daily.sofr - daily.iorb) * 100  # bp
# calendar flags (known ex ante)
idx = daily.index
s = pd.Series(idx, index=idx)
daily["me"] = (s.groupby([idx.year, idx.month]).transform("max") == s).astype(int)
daily["qe"] = (daily.me.eq(1) & idx.month.isin([3, 6, 9, 12])).astype(int)
daily["ye"] = (daily.me.eq(1) & (idx.month == 12)).astype(int)
daily["mid"] = 0   # first business day on/after the 15th (coupon settlement)
for (y, m), g in s.groupby([idx.year, idx.month]):
    gg = g[g >= pd.Timestamp(y, m, 15)]
    if len(gg): daily.loc[gg.iloc[0], "mid"] = 1
R["daily_n"] = int(len(daily)); R["sample_start"] = str(daily.index[0].date()); R["sample_end"] = str(daily.index[-1].date())

# weekly (weeks ending Wednesday, matching FRED weekly averages Thu-Wed)
wk = pd.DataFrame({"spread": daily.spread.resample("W-WED").mean(),
                   "rrp": daily.rrp.resample("W-WED").mean(),
                   "me": daily.me.resample("W-WED").max(), "qe": daily.qe.resample("W-WED").max(),
                   "mid": daily.mid.resample("W-WED").max(),
                   "tga_dts": daily.tga.resample("W-WED").mean()})
wk["res"] = wres.reindex(wk.index) / 1e6 * 10   # $100bn units (millions -> trillions x10)
wk["tga"] = wtga.reindex(wk.index) / 1e6 * 10
wk = wk.dropna(subset=["spread", "res", "tga", "rrp"]); wk = wk[wk.index >= "2021-08-04"]
wk["dtga"] = wk.tga.diff(); wk["dres"] = wk.res.diff(); wk["dspread"] = wk.spread.diff()
R["weekly_n"] = int(len(wk)); R["weekly_first"] = str(wk.index[0].date()); R["weekly_last"] = str(wk.index[-1].date())
R["tga_weekly_vs_dts_corr"] = float(wk[["tga", "tga_dts"]].dropna().assign(t=lambda x: x.tga_dts / 100).corr().iloc[0, 1])

THR = 200.0  # pre-specified ($bn ON RRP, weekly average)
def regime(df, thr): return (df.rrp < thr).astype(int)
wk["L"] = regime(wk, THR)
R["thr_pre_specified_bn"] = THR
R["n_low_weeks"] = int(wk.L.sum()); R["n_high_weeks"] = int((1 - wk.L).sum())
R["low_regime_first_week"] = str(wk.index[wk.L == 1][0].date())
lowdates = wk.index[wk.L == 1]
# number of distinct low-RRP spells (episodes)
R["n_low_spells"] = int(((wk.L.diff().fillna(wk.L)) == 1).sum())

FLAGS = ["me", "qe", "mid"]
def fit(df, xcol, thr=THR, flags=FLAGS, ycol="spread", lags=4, L=None):
    df = df.copy(); df["L"] = regime(df, thr) if L is None else L
    flags = [f for f in flags if df[f].std() > 0]
    df["xH"] = df[xcol] * (1 - df.L); df["xL"] = df[xcol] * df.L
    X = sm.add_constant(df[["xH", "xL", "L"] + flags]); m = sm.OLS(df[ycol], X).fit(cov_type="HAC", cov_kwds={"maxlags": lags, "use_correction": True})
    bH, bL = m.params["xH"], m.params["xL"]
    diff = m.t_test("xL - xH = 0")
    out = {"bH": bH, "bL": bL, "seH": m.bse["xH"], "seL": m.bse["xL"],
           "ciH": list(m.conf_int().loc["xH"]), "ciL": list(m.conf_int().loc["xL"]),
           "diff": float(diff.effect[0]), "diff_se": float(diff.sd[0, 0]), "diff_p": float(diff.pvalue),
           "diff_ci": [float(v) for v in diff.conf_int()[0]], "n": int(m.nobs), "nL": int(df.L.sum()), "nH": int((1 - df.L).sum()), "r2": float(m.rsquared)}
    return out, m
def flip(o):  # convert to "bp per $100bn FALL" (reserves): sign change
    return {"bH": -o["bH"], "bL": -o["bL"], "seH": o["seH"], "seL": o["seL"],
            "ciH": [-o["ciH"][1], -o["ciH"][0]], "ciL": [-o["ciL"][1], -o["ciL"][0]],
            "diff": -o["diff"], "diff_se": o["diff_se"], "diff_p": o["diff_p"],
            "diff_ci": [-o["diff_ci"][1], -o["diff_ci"][0]], "n": o["n"], "nL": o["nL"], "nH": o["nH"], "r2": o["r2"]}

# ---------------- primary (pre-specified) ----------------
res_o, _ = fit(wk, "res"); res_o = flip(res_o)
tga_o, _ = fit(wk, "tga")
R["primary_reserves_bp_per_100bn_FALL"] = res_o
R["primary_tga_bp_per_100bn_RISE"] = tga_o
def overlap(o): return not (o["ciL"][0] > o["ciH"][1] or o["ciL"][1] < o["ciH"][0])
for k, o in [("reserves", res_o), ("tga", tga_o)]:
    R[f"verdict_{k}"] = {"slope_low_positive": bool(o["bL"] > 0), "ci_low_excludes_high_slope_point_ci": (not overlap(o)),
                         "intervals_overlap": bool(overlap(o)), "diff_ci_excludes_zero": bool(o["diff_ci"][0] > 0 or o["diff_ci"][1] < 0)}

# brief's spec: reserve level and weekly change in TGA, both interacted
def fit2(df, thr=THR):
    df = df.copy(); df["L"] = regime(df, thr)
    for c in ["res", "dtga"]: df[c + "H"] = df[c] * (1 - df.L); df[c + "L"] = df[c] * df.L
    d2 = df.dropna(subset=["dtga"])
    X = sm.add_constant(d2[["resH", "resL", "dtgaH", "dtgaL", "L"] + FLAGS]); m = sm.OLS(d2.spread, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    return {k: {"b": float(m.params[k]), "se": float(m.bse[k]), "ci": [float(v) for v in m.conf_int().loc[k]]} for k in ["resH", "resL", "dtgaH", "dtgaL"]} | {"n": int(m.nobs)}
R["brief_spec_reserve_level_and_dTGA"] = fit2(wk)

# ---------------- block bootstrap of slope difference (fixed threshold) ----------------
def mbb_idx(n, bl):
    nb = int(np.ceil(n / bl)); st = rng.integers(0, n - bl + 1, nb)
    return np.concatenate([np.arange(s0, s0 + bl) for s0 in st])[:n]
def ols_slopes(df, xcol, thr):
    L = (df.rrp.values < thr).astype(float); x = df[xcol].values
    X = np.column_stack([np.ones(len(df)), x * (1 - L), x * L, L, df[FLAGS].values])
    b = np.linalg.lstsq(X, df.spread.values, rcond=None)[0]; return b[1], b[2]
BL, NB = 8, 2000
for xcol, key, sgn in [("res", "boot_reserves", -1), ("tga", "boot_tga", 1)]:
    dsl = []; bLs = []; bHs = []
    for _ in range(NB):
        i = mbb_idx(len(wk), BL); bs = wk.iloc[i]
        if bs.rrp.lt(THR).sum() < 10 or bs.rrp.ge(THR).sum() < 10: continue
        bH, bL = ols_slopes(bs, xcol, THR); bLs.append(sgn * bL); bHs.append(sgn * bH); dsl.append(sgn * (bL - bH))
    q = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    R[key] = {"block_len_weeks": BL, "n_boot": len(dsl), "diff_ci": q(dsl), "low_ci": q(bLs), "high_ci": q(bHs),
              "p_diff_le_0": float(np.mean(np.array(dsl) <= 0))}

# ---------------- robustness ----------------
rob = {}
for thr in [100, 300, 500]:
    d_ = wk.copy(); n_low = int((d_.rrp < thr).sum())
    if n_low < 15: rob[f"thr{thr}"] = {"n_low": n_low, "skipped": True}; continue
    a, _ = fit(d_, "res", thr); b, _ = fit(d_, "tga", thr)
    rob[f"thr{thr}"] = {"reserves": flip(a), "tga": b}
# drop weeks with quarter-end / year-end
nq = wk[wk.qe == 0]
a, _ = fit(nq, "res"); b, _ = fit(nq, "tga"); rob["drop_quarter_end_weeks"] = {"reserves": flip(a), "tga": b}
# first differences
fd = wk.dropna(subset=["dtga"]).copy()
a, _ = fit(fd, "dres", flags=FLAGS, ycol="dspread"); b, _ = fit(fd, "dtga", ycol="dspread")
rob["first_differences"] = {"reserves": flip(a), "tga": b}
# pre/post end of QT (QT ended 2025-12-01)
QT = pd.Timestamp("2025-12-01")
pp = {}
for nm, sub in [("pre_QT_end", wk[wk.index < QT]), ("post_QT_end", wk[wk.index >= QT])]:
    sub = sub.copy(); nlow = int((sub.rrp < THR).sum())
    pp[nm] = {"n": int(len(sub)), "n_low": nlow}
    if nlow >= 15 and (len(sub) - nlow) >= 15:
        a, _ = fit(sub, "res"); b, _ = fit(sub, "tga"); pp[nm].update({"reserves": flip(a), "tga": b})
    else:
        # low-regime only slope (no high regime in sample)
        sl = sub[sub.rrp < THR]
        if len(sl) >= 15:
            for xc, key, sg in [("res", "reserves_low_only", -1), ("tga", "tga_low_only", 1)]:
                X = sm.add_constant(sl[[xc] + FLAGS]); m = sm.OLS(sl.spread, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
                ci = m.conf_int().loc[xc]
                pp[nm][key] = {"b": float(sg * m.params[xc]), "se": float(m.bse[xc]), "ci": sorted([float(sg * ci[0]), float(sg * ci[1])]), "n": int(m.nobs)}
rob["pre_post_QT_end"] = pp
# low-regime-only slope since QT ended and before: also pooled low-only
sl = wk[wk.L == 1]
lo = {}
for xc, key, sg in [("res", "reserves", -1), ("tga", "tga", 1)]:
    X = sm.add_constant(sl[[xc] + FLAGS]); m = sm.OLS(sl.spread, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    ci = m.conf_int().loc[xc]; lo[key] = {"b": float(sg * m.params[xc]), "se": float(m.bse[xc]), "ci": sorted([float(sg * ci[0]), float(sg * ci[1])]), "n": int(m.nobs)}
rob["low_regime_only"] = lo
R["robustness"] = rob

# daily specification: daily TGA ($100bn), daily RRP regime, weekly-average reserves mapped to days of that week
dd = daily.copy()
wmap = wk[["res"]].copy()
dd["wkend"] = dd.index.to_series().apply(lambda t: t + pd.offsets.Week(weekday=2) if t.weekday() != 2 else t)
dd["res"] = dd.wkend.map(wmap.res); dd["tga100"] = dd.tga / 100
dd = dd.dropna(subset=["res", "tga100", "spread"]).copy()
dd["L"] = (dd.rrp < THR).astype(int)
dd["ye_"] = dd.ye
out = {}
for xc, sg, key in [("tga100", 1, "tga_bp_per_100bn_rise"), ("res", -1, "reserves_bp_per_100bn_fall")]:
    dd["xH"] = dd[xc] * (1 - dd.L); dd["xL"] = dd[xc] * dd.L
    X = sm.add_constant(dd[["xH", "xL", "L", "me", "qe", "ye", "mid"]]); m = sm.OLS(dd.spread, X).fit(cov_type="HAC", cov_kwds={"maxlags": 10, "use_correction": True})
    df_ = m.t_test("xL - xH = 0"); ci = m.conf_int()
    out[key] = {"bH": float(sg * m.params.xH), "bL": float(sg * m.params.xL),
                "ciH": sorted([float(sg * ci.loc["xH", 0]), float(sg * ci.loc["xH", 1])]),
                "ciL": sorted([float(sg * ci.loc["xL", 0]), float(sg * ci.loc["xL", 1])]),
                "diff": float(sg * df_.effect[0]), "diff_p": float(df_.pvalue), "n": int(m.nobs), "nL": int(dd.L.sum()),
                "month_end_bp": float(m.params.me), "quarter_end_bp": float(m.params.qe), "year_end_bp": float(m.params.ye), "mid_month_settle_bp": float(m.params.mid)}
R["daily_spec"] = out

# ---------------- exploratory: data-chosen threshold ----------------
grid = np.arange(50, 801, 25)
def sse_for(df, xcol, thr):
    L = (df.rrp.values < thr).astype(float); x = df[xcol].values
    X = np.column_stack([np.ones(len(df)), x * (1 - L), x * L, L, df[FLAGS].values])
    if L.sum() < 20 or (1 - L).sum() < 20: return np.inf
    b = np.linalg.lstsq(X, df.spread.values, rcond=None)[0]; return float(((df.spread.values - X @ b) ** 2).sum())
def best_thr(df, xcol): 
    s_ = [sse_for(df, xcol, g) for g in grid]; return float(grid[int(np.argmin(s_))])
ex = {}
for xcol in ["res", "tga"]:
    t0 = best_thr(wk, xcol); bt = []
    for _ in range(500):
        bt.append(best_thr(wk.iloc[mbb_idx(len(wk), BL)], xcol))
    ex[xcol] = {"threshold_bn": t0, "boot_ci_2.5_97.5": [float(np.percentile(bt, 2.5)), float(np.percentile(bt, 97.5))], "boot_median": float(np.median(bt))}
    o, _ = fit(wk, xcol, t0)
    ex[xcol]["slopes_at_threshold"] = flip(o) if xcol == "res" else o
R["exploratory_threshold_search"] = ex
R["exploratory"] = ["exploratory_threshold_search", "robustness.thr100", "robustness.thr300", "robustness.thr500",
                    "robustness.drop_quarter_end_weeks", "robustness.first_differences", "robustness.pre_post_QT_end", "robustness.low_regime_only"]


# ---- exploratory add-ons: longer bootstrap blocks; common-support check on reserves level ----
bl_chk = {}
for BL2 in [13, 26]:
    dsl = []
    for _ in range(1000):
        bs = wk.iloc[mbb_idx(len(wk), BL2)]
        if bs.rrp.lt(THR).sum() < 10 or bs.rrp.ge(THR).sum() < 10: continue
        bH, bL = ols_slopes(bs, "res", THR); dsl.append(-(bL - bH))
    bl_chk[f"block{BL2}"] = {"n_boot": len(dsl), "diff_ci_reserves": [float(np.percentile(dsl, 2.5)), float(np.percentile(dsl, 97.5))]}
R["exploratory_longer_blocks"] = bl_chk
lo_rng = wk.res[wk.L == 1]; cs = wk[(wk.res >= lo_rng.min()) & (wk.res <= lo_rng.max())]
cs_out = {"reserves_support_100bn": [float(lo_rng.min()), float(lo_rng.max())], "n": int(len(cs)), "n_low": int(cs.L.sum()), "n_high": int((1 - cs.L).sum())}
if cs_out["n_high"] >= 10 and cs_out["n_low"] >= 10:
    o, _ = fit(cs, "res"); cs_out["fit"] = flip(o)
    # level shift: mean spread at same reserves in high vs low RRP
    X = sm.add_constant(cs[["res", "L"] + FLAGS]); m = sm.OLS(cs.spread, X).fit(cov_type="HAC", cov_kwds={"maxlags": 4, "use_correction": True})
    cs_out["low_minus_high_level_shift_bp_at_same_reserves"] = {"b": float(m.params["L"]), "ci": [float(v) for v in m.conf_int().loc["L"]]}
R["exploratory_common_support_reserves"] = cs_out
R["exploratory"] += ["exploratory_longer_blocks", "exploratory_common_support_reserves"]

# descriptives
R["desc"] = {"mean_spread_bp_high": float(wk.spread[wk.L == 0].mean()), "mean_spread_bp_low": float(wk.spread[wk.L == 1].mean()),
             "reserves_range_100bn": [float(wk.res.min()), float(wk.res.max())],
             "reserves_range_low_regime_100bn": [float(wk.res[wk.L == 1].min()), float(wk.res[wk.L == 1].max())],
             "tga_range_low_regime_100bn": [float(wk.tga[wk.L == 1].min()), float(wk.tga[wk.L == 1].max())],
             "corr_res_tga_low_regime": float(wk[wk.L == 1][["res", "tga"]].corr().iloc[0, 1]),
             "sd_spread_bp_low": float(wk.spread[wk.L == 1].std())}

# ---------------- figures ----------------
dates = [x.date() for x in wk.index]
line_chart("figures/spread_rrp.svg",
           title="SOFR drifted up relative to IORB as ON RRP drained",
           subtitle="Weekly average SOFR minus IORB (bp), and weekly average ON RRP take-up ($bn / 10), Aug 2021 to Nov 2026. Source: FRED (SOFR, IORB, RRPONTSYD).",
           x=dates, series={"SOFR - IORB (bp)": [float(v) for v in wk.spread], "ON RRP ($bn / 10)": [float(v) / 10 for v in wk.rrp]},
           y_fmt="{:.0f}",
           alt=f"Weekly SOFR minus IORB averaged {R['desc']['mean_spread_bp_high']:.1f} bp in {R['n_high_weeks']} weeks with ON RRP at or above $200bn and {R['desc']['mean_spread_bp_low']:.1f} bp in {R['n_low_weeks']} weeks below it.")
labs = ["Reserves, ON RRP >= $200bn", "Reserves, ON RRP < $200bn", "TGA, ON RRP >= $200bn", "TGA, ON RRP < $200bn"]
est = [res_o["bH"], res_o["bL"], tga_o["bH"], tga_o["bL"]]
lo_ = [res_o["ciH"][0], res_o["ciL"][0], tga_o["ciH"][0], tga_o["ciL"][0]]
hi_ = [res_o["ciH"][1], res_o["ciL"][1], tga_o["ciH"][1], tga_o["ciL"][1]]
v = "intervals overlap" if (overlap(res_o) and overlap(tga_o)) else "see notes"
interval_chart("figures/slopes.svg",
               title="Slope of SOFR-IORB on reserves and TGA, by ON RRP regime",
               subtitle=f"bp per $100bn fall in reserves / rise in TGA, weekly OLS with month/quarter-end/settlement flags, Newey-West 95% CI, n={res_o['n']} weeks, Aug 2021 to Nov 2026. Source: FRED.",
               labels=labs, est=[float(e) for e in est], lo=[float(e) for e in lo_], hi=[float(e) for e in hi_],
               alt=f"Reserves slope is {res_o['bH']:.2f} bp per $100bn in the high-RRP regime and {res_o['bL']:.2f} bp in the low-RRP regime; TGA slope is {tga_o['bH']:.2f} and {tga_o['bL']:.2f} bp.")
# scatter-like view: low regime spread vs reserves as a line over time
sl = wk[wk.L == 1]
line_chart("figures/low_regime.svg",
           title="Inside the low-RRP regime the spread rises as reserves fall",
           subtitle="Weekly average SOFR minus IORB (bp) and reserves ($ trillions), only weeks with ON RRP below $200bn. Source: FRED.",
           x=[x.date() for x in sl.index], series={"SOFR - IORB (bp)": [float(a) for a in sl.spread], "Reserves ($tn)": [float(a) / 10 for a in sl.res]},
           y_fmt="{:.1f}",
           alt=f"In the {len(sl)} low-RRP weeks reserves ranged {sl.res.min()/10:.2f} to {sl.res.max()/10:.2f} trillion dollars while the spread averaged {sl.spread.mean():.1f} bp.")

R["headline"] = (f"Since Aug 2021, SOFR-IORB rises {res_o['bL']:.2f} bp per $100bn fall in reserves when ON RRP < $200bn versus {res_o['bH']:.2f} bp when it is above "
                 f"(difference {res_o['diff']:.2f} bp, 95% CI {res_o['diff_ci'][0]:.2f} to {res_o['diff_ci'][1]:.2f}, n={res_o['n']} weeks).")
json.dump(R, open("results.json", "w"), indent=1, default=float)
print(R["headline"]); print("weeks", R["weekly_n"], "low", R["n_low_weeks"], "spells", R["n_low_spells"], "first low", R["low_regime_first_week"])
print("TGA:", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in tga_o.items() if k in ("bH", "bL", "diff", "diff_p")}, tga_o["ciH"], tga_o["ciL"])
print("RES:", res_o["ciH"], res_o["ciL"], res_o["diff_p"])
print("boot", R["boot_reserves"], R["boot_tga"])
print("explor", ex)
