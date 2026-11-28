"""Robustness pass for "The Ohtani Effect" (esnupi Publications No. 24).

Everything here is recomputed from the shohei project's SAVED pipeline outputs,
copied read-only into _work/ (no network, no re-fetch):
  feature_store.parquet   765 signal dates x 8 assets (5,995 rows), built 2026-06-01
  ohtani_games.parquet    1,111 Statcast game rows
  market_data.parquet     15,416 yfinance daily bars
  backtest_metrics.json   the saved per-asset results this script must reproduce

The baseline rule is the repository's own (scripts/run_backtest.py): long the asset
for the session after a signal date when ohtani_index_simple exceeds its full-sample
80th percentile; 2 bps cost + 5 bps slippage on every position change; target
ret_next_close_to_close; Sharpe = mean/std(ddof=0) * sqrt(252) over signal-date rows.

Writes results.json next to this file.
"""
from __future__ import annotations

import json
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
W = HERE / "_work"
SEED = 20261104
N_PERM = 10_000
COST = 7 / 1e4  # 2 bps transaction + 5 bps slippage per position change
ASSETS = ["DIS", "DKNG", "EWJ", "FLUT", "NKE", "QQQ", "SONY", "SPY"]
TARGET = "ret_next_close_to_close"


def Phi(x):
    return 0.5 * (1 + erf(x / sqrt(2)))


def Phi_inv(p):
    # Acklam-free: bisection is plenty for a handful of calls
    lo, hi = -10.0, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if Phi(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


fs = pd.read_parquet(W / "feature_store.parquet").sort_values(["asset", "signal_date"])
games = pd.read_parquet(W / "ohtani_games.parquet")
market = pd.read_parquet(W / "market_data.parquet")
saved = pd.DataFrame(json.loads((W / "backtest_metrics.json").read_text())).set_index("asset")

# Master signal-date frame (Ohtani side is asset-independent)
master = (fs[fs.asset == "SPY"][["signal_date", "ohtani_index_simple", "games_aggregated", "weekday",
                                  "attention_shock", "home_runs", "hits", "rbi", "runs", "walks", "strikeouts"]]
          .reset_index(drop=True))
dates = master.signal_date.values
idx_all = master.ohtani_index_simple.values.astype(float)
ND = len(master)

# Return matrices aligned to master dates (NaN where an asset has no row, i.e. early DKNG)
def mat(col):
    p = fs.pivot(index="signal_date", columns="asset", values=col).reindex(dates)
    return p[ASSETS].values.astype(float)

R = mat(TARGET)                 # close(signal) -> close(signal+1)
R_oc = mat("ret_open_to_close")  # open(signal) -> close(signal): first tradeable session
R_cc0 = mat("ret_1d_close_to_close")  # close(prev) -> close(signal): includes the overnight reaction
avail = ~np.isnan(R)


def backtest(ret, pos, cost=COST):
    """ret, pos: 1-D arrays over an asset's own rows, in date order."""
    ret = np.nan_to_num(ret)
    turn = np.abs(np.diff(np.r_[0, pos]))
    s = ret * pos - turn * cost
    return s, turn


def sharpe(s):
    sd = s.std()
    return float(s.mean() / sd * np.sqrt(252)) if sd > 0 else 0.0


def run_rule(index_vec, ret_mat=R, cost=COST, thr_mode="full", thr_value=None, rows=None):
    """Return per-asset dict of net Sharpe etc. for a given Ohtani index vector over master dates."""
    out = {}
    for j, a in enumerate(ASSETS):
        m = avail[:, j] if rows is None else (avail[:, j] & rows)
        x = index_vec[m]
        if thr_mode == "full":
            thr = np.quantile(x, 0.8)  # pandas default linear interpolation == numpy default
            pos = (x > thr).astype(int)
        elif thr_mode == "fixed":
            pos = (x > thr_value).astype(int)
        elif thr_mode == "vector":
            pos = (x > thr_value[m]).astype(int)
        s, turn = backtest(ret_mat[m, j], pos, cost)
        out[a] = dict(s=s, pos=pos, turn=turn, sharpe=sharpe(s), n=int(m.sum()))
    return out


res: dict = {}

# ── 1. Reproduce the saved run ────────────────────────────────────────────────
base = run_rule(idx_all)
repro = {}
for a in ASSETS:
    b = base[a]
    s, pos = b["s"], b["pos"]
    j = ASSETS.index(a)
    m = avail[:, j]
    gross = np.nan_to_num(R[m, j]) * pos
    # calendar-day Sharpe: zeros on every NYSE session between first and last signal date
    mk = market[market.asset == a]
    first, last = pd.Timestamp(dates[m][0]), pd.Timestamp(dates[m][-1])
    n_sessions = int(((mk.date >= first) & (mk.date <= last)).sum())
    mu = s.sum() / n_sessions
    sd = np.sqrt((s ** 2).sum() / n_sessions - mu ** 2)
    years = (last - first).days / 365.25
    repro[a] = dict(
        n_rows=b["n"], sharpe=b["sharpe"], saved_sharpe=float(saved.loc[a, "sharpe"]),
        cum=float(np.prod(1 + s) - 1), saved_cum=float(saved.loc[a, "cumulative_return"]),
        gross_cum=float(np.prod(1 + gross) - 1), gross_sharpe=sharpe(gross),
        days_long=int(pos.sum()), position_changes=int(b["turn"].sum()),
        cost_drag_simple=float(b["turn"].sum() * COST),
        win_rate_all_rows=float((s > 0).mean()), win_rate_days_long=float((s[pos == 1] > 0).mean()),
        sharpe_calendar=float(mu / sd * np.sqrt(252)), n_sessions=n_sessions,
        rows_per_year=b["n"] / years,
        mean_ret_long_days=float(np.nan_to_num(R[m, j])[pos == 1].mean()),
        mean_ret_other_days=float(np.nan_to_num(R[m, j])[pos == 0].mean()),
    )
res["reproduction"] = repro
res["max_abs_sharpe_diff_vs_saved"] = max(abs(v["sharpe"] - v["saved_sharpe"]) for v in repro.values())
res["n_positive_saved"] = int(sum(v["sharpe"] > 0 for v in repro.values()))
res["n_positive_gross"] = int(sum(v["gross_sharpe"] > 0 for v in repro.values()))

# Actual buy-and-hold over the window (the stored "benchmark" compounds signal-date rows only)
bh = {}
for a in ASSETS:
    mk = market[market.asset == a].set_index("date").adj_close
    j = ASSETS.index(a)
    first, last = pd.Timestamp(dates[avail[:, j]][0]), pd.Timestamp(dates[avail[:, j]][-1])
    seg = mk[(mk.index >= first) & (mk.index <= last)]
    stored_bm = float(np.prod(1 + np.nan_to_num(R[avail[:, j], j])) - 1)
    bh[a] = dict(buy_hold=float(seg.iloc[-1] / seg.iloc[0] - 1), stored_benchmark=stored_bm)
res["buy_hold"] = bh

# ── 2. Anatomy of the signal ─────────────────────────────────────────────────
thr = float(np.quantile(idx_all, 0.8))
top = idx_all > thr
team = 0.8 * games.rbi + 0.8 * games.runs
own = 2 * games.home_runs + 1.2 * games.hits + 0.7 * games.walks - 0.5 * games.strikeouts
gidx = own + team
res["anatomy"] = dict(
    games=int(len(games)), signal_dates=int(ND), threshold=thr, days_long=int(top.sum()),
    signal_dates_by_games=master.games_aggregated.value_counts().sort_index().to_dict(),
    long_days_by_games=master.games_aggregated[top].value_counts().sort_index().to_dict(),
    long_days_monday=int((master.weekday[top] == 0).sum()),
    all_days_monday=int((master.weekday == 0).sum()),
    long_days_multi=int((master.games_aggregated[top] > 1).sum()),
    weekday_all=master.weekday.value_counts().sort_index().to_dict(),
    weekday_long=master.weekday[top].value_counts().sort_index().to_dict(),
    team_share_of_index_variance=float(np.cov(team, gidx)[0, 1] / gidx.var()),
    corr_index_team=float(np.corrcoef(gidx, team)[0, 1]),
    corr_index_own=float(np.corrcoef(gidx, own)[0, 1]),
    mean_index=float(gidx.mean()), mean_team_part=float(team.mean()), mean_own_part=float(own.mean()),
    mean_index_by_games=master.groupby("games_aggregated").ohtani_index_simple.mean().to_dict(),
    games_by_year=games.groupby(pd.to_datetime(games.game_date).dt.year).size().to_dict(),
    hr_by_year=games.groupby(pd.to_datetime(games.game_date).dt.year).home_runs.sum().to_dict(),
    spring_or_post_games=int(((pd.to_datetime(games.game_date).dt.month <= 3) |
                              (pd.to_datetime(games.game_date).dt.month >= 10)).sum()),
    pitching_start_rows=int(games.is_pitching_start.fillna(0).sum()),
    stolen_bases_total=int(games.stolen_bases.sum()),
)
# per-game "rbi"/"runs" as implemented are team scoring; Statcast "pitch_number count" is pitches seen
res["anatomy"]["mean_pitches_seen_field"] = float(games.plate_appearances.mean())
res["anatomy"]["mean_pa_field"] = float(games.at_bats.mean())

# ── 3. Information coefficients (rank correlation, next-day return vs index) ──
def spearman(x, y):
    rx = pd.Series(x).rank().values
    ry = pd.Series(y).rank().values
    r = np.corrcoef(rx, ry)[0, 1]
    n = len(x)
    t = r * np.sqrt((n - 2) / (1 - r ** 2))
    return float(r), float(t), n

ic = {}
single = master.games_aggregated.values == 1
for j, a in enumerate(ASSETS):
    m = avail[:, j]
    r_all = spearman(idx_all[m], R[m, j])
    r_one = spearman(idx_all[m & single], R[m & single, j])
    ic[a] = dict(ic_all=r_all[0], t_all=r_all[1], n_all=r_all[2], ic_single=r_one[0], t_single=r_one[1], n_single=r_one[2])
res["ic"] = ic

# ── 4. Multiple testing ──────────────────────────────────────────────────────
# 4a. PSR / DSR on per-row Sharpe (scale-free, so annualisation does not matter)
def moments(s):
    s = np.asarray(s)
    mu, sd = s.mean(), s.std()
    z = (s - mu) / sd
    return mu / sd, float((z ** 3).mean()), float((z ** 4).mean())

psr = {}
srs = []
for a in ASSETS:
    sr, sk, ku = moments(base[a]["s"])
    n = base[a]["n"]
    srs.append(sr)
    denom = np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
    psr[a] = dict(sr_row=float(sr), skew=sk, kurt=ku, n=n,
                  psr0=float(Phi(sr * np.sqrt(n - 1) / denom)),
                  t_naive=float(sr * np.sqrt(n)))
srs = np.array(srs)
N = len(ASSETS)
gamma = 0.5772156649
V = srs.var(ddof=1)
sr0 = np.sqrt(V) * ((1 - gamma) * Phi_inv(1 - 1 / N) + gamma * Phi_inv(1 - 1 / (N * np.e)))
best = ASSETS[int(np.argmax(srs))]
sr, sk, ku = moments(base[best]["s"])
n = base[best]["n"]
dsr = Phi((sr - sr0) * np.sqrt(n - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))
p_one = 1 - psr[best]["psr0"]
res["psr"] = psr
res["dsr"] = dict(best=best, N=N, var_sr_row=float(V), sr0_row=float(sr0), sr0_annual_equiv=float(sr0 * np.sqrt(252)),
                  dsr=float(dsr), p_one_sided_best=float(p_one), sidak=float(1 - (1 - p_one) ** N),
                  bonferroni=float(min(1, p_one * N)))

# 4b. Permutation nulls: shuffle the index across signal dates (jointly for all assets)
rng = np.random.default_rng(SEED)
def null_dist(kind, cost=COST):
    npos, mx, dk = np.zeros(N_PERM, int), np.zeros(N_PERM), np.zeros(N_PERM)
    groups = [np.where(master.games_aggregated.values == g)[0] for g in sorted(master.games_aggregated.unique())]
    for k in range(N_PERM):
        if kind == "free":
            perm = rng.permutation(idx_all)
        else:  # stratified: shuffle only within same number-of-games-aggregated
            perm = idx_all.copy()
            for gi in groups:
                perm[gi] = idx_all[rng.permutation(gi)]
        out = run_rule(perm, cost=cost)
        sh = np.array([out[a]["sharpe"] for a in ASSETS])
        npos[k] = (sh > 0).sum()
        mx[k] = sh.max()
        dk[k] = out["DKNG"]["sharpe"]
    return npos, mx, dk

obs_sh = np.array([base[a]["sharpe"] for a in ASSETS])
obs_mean = obs_sh.mean()
perm = {}
obs_gross = np.array([repro[a]["gross_sharpe"] for a in ASSETS])
for kind, cost in [("free", COST), ("stratified", COST), ("free_gross", 0.0)]:
    npos, mx, dk = null_dist(kind.replace("_gross", ""), cost)
    ob = obs_gross if cost == 0 else obs_sh
    perm[kind] = dict(
        observed_npos=int((ob > 0).sum()), observed_max=float(ob.max()),
        p_npos_ge_obs=float((npos >= (ob > 0).sum()).mean()),
        hist_npos={int(i): int((npos == i).sum()) for i in range(N + 1)},
        p_npos_ge_1=float((npos >= 1).mean()), p_npos_le_1=float((npos <= 1).mean()),
        mean_npos=float(npos.mean()), median_npos=float(np.median(npos)),
        p_max_ge_obs=float((mx >= ob.max()).mean()),
        max_quantiles={q: float(np.quantile(mx, q)) for q in (0.05, 0.5, 0.95)},
        p_dkng_ge_obs=float((dk >= ob[ASSETS.index("DKNG")]).mean()),
        max_sample=mx.round(4).tolist(),
    )
    np.save(W / f"perm_{kind}_npos.npy", npos)
    np.save(W / f"perm_{kind}_max.npy", mx)
res["permutation"] = perm

# Stationary block bootstrap of the best asset's Sharpe (Politis-Romano, mean block 5 rows)
def stationary_boot(x, B=2000, mean_block=5, rng=None):
    n = len(x)
    out = np.empty(B)
    p = 1 / mean_block
    for b in range(B):
        idx = np.empty(n, int)
        i = rng.integers(n)
        for t in range(n):
            if t > 0 and rng.random() < p:
                i = rng.integers(n)
            idx[t] = i
            i = (i + 1) % n
        out[b] = sharpe(x[idx])
    return out
bs = stationary_boot(base["DKNG"]["s"], rng=np.random.default_rng(SEED + 1))
res["bootstrap_dkng"] = dict(B=len(bs), mean_block=5, lo5=float(np.quantile(bs, 0.05)), lo2_5=float(np.quantile(bs, 0.025)),
                             hi97_5=float(np.quantile(bs, 0.975)), share_le_0=float((bs <= 0).mean()))
res["n_perm"] = N_PERM
res["seed"] = SEED

# ── 5. Out-of-sample: Angels years (2018–23) fit, Dodgers years (2024–25) test ─
yr = pd.DatetimeIndex(dates).year.values
train = yr <= 2023
test = yr >= 2024
thr_tr = float(np.quantile(idx_all[train], 0.8))
oos = {"threshold_train": thr_tr, "dates_train": int(train.sum()), "dates_test": int(test.sum())}
tr = run_rule(idx_all, thr_mode="fixed", thr_value=thr_tr, rows=train)
te = run_rule(idx_all, thr_mode="fixed", thr_value=thr_tr, rows=test)
oos["assets"] = {a: dict(train=tr[a]["sharpe"], test=te[a]["sharpe"], days_long_train=int(tr[a]["pos"].sum()),
                         days_long_test=int(te[a]["pos"].sum()), n_train=tr[a]["n"], n_test=te[a]["n"],
                         cum_test=float(np.prod(1 + te[a]["s"]) - 1)) for a in ASSETS}
oos["n_pos_train"] = int(sum(v["train"] > 0 for v in oos["assets"].values()))
oos["n_pos_test"] = int(sum(v["test"] > 0 for v in oos["assets"].values()))
best_tr = max(ASSETS, key=lambda a: tr[a]["sharpe"])
oos["best_in_train"] = best_tr
# rank correlation of asset Sharpes across the two periods
oos["rank_corr_train_test"] = float(np.corrcoef(pd.Series([tr[a]["sharpe"] for a in ASSETS]).rank(),
    pd.Series([te[a]["sharpe"] for a in ASSETS]).rank())[0, 1])
res["oos"] = oos

# Walk-forward threshold: 80th percentile of all PRIOR signal dates (min 100)
wf_thr = np.full(ND, np.inf)
for i in range(100, ND):
    wf_thr[i] = np.quantile(idx_all[:i], 0.8)
wf = run_rule(idx_all, thr_mode="vector", thr_value=wf_thr)
res["walk_forward"] = {a: dict(sharpe=wf[a]["sharpe"], days_long=int(wf[a]["pos"].sum())) for a in ASSETS}
res["walk_forward_n_pos"] = int(sum(wf[a]["sharpe"] > 0 for a in ASSETS))

# ── 6. Sensitivities ─────────────────────────────────────────────────────────
sens = {}
for c in [0, 7, 15, 30]:
    o = run_rule(idx_all, cost=c / 1e4)
    sens[f"cost_{c}"] = {a: o[a]["sharpe"] for a in ASSETS}
o = run_rule(idx_all, ret_mat=R_oc)
sens["first_session_open_to_close"] = {a: o[a]["sharpe"] for a in ASSETS}
o = run_rule(idx_all, ret_mat=R_cc0)
sens["first_session_close_to_close"] = {a: o[a]["sharpe"] for a in ASSETS}
o = run_rule(idx_all, rows=single)
sens["single_game_dates_only"] = {a: o[a]["sharpe"] for a in ASSETS}
# DKNG without its pre-merger SPAC rows (DraftKings began trading as DKNG on 24 Apr 2020)
post = pd.DatetimeIndex(dates) >= pd.Timestamp("2020-04-24")
o = run_rule(idx_all, rows=post)
sens["from_2020_04_24"] = {a: o[a]["sharpe"] for a in ASSETS}
res["sensitivity"] = sens
res["sensitivity_npos"] = {k: int(sum(v > 0 for v in d.values())) for k, d in sens.items()}

# DKNG and every asset by season (regime view)
season = {}
for a in ASSETS:
    j = ASSETS.index(a)
    m = avail[:, j]
    s = base[a]["s"]
    y = yr[m]
    season[a] = {int(Y): dict(sharpe=sharpe(s[y == Y]), cum=float(np.prod(1 + s[y == Y]) - 1), n=int((y == Y).sum()))
                 for Y in np.unique(y)}
res["season"] = season

# FLUT data quality before the NYSE listing (29 Jan 2024)
fl = market[market.asset == "FLUT"]
pre = fl[fl.date < "2024-01-29"]
res["flut_pre_listing"] = dict(mean_volume=float(pre.volume.mean()), zero_volume_share=float((pre.volume == 0).mean()),
                               zero_return_share=float((pre.adj_close.pct_change() == 0).mean()),
                               post_mean_volume=float(fl[fl.date >= "2024-01-29"].volume.mean()))
dk = market[market.asset == "DKNG"]
res["dkng_pre_merger"] = dict(rows=int((dk.date < "2020-04-24").sum()),
                              signal_rows=int(((pd.DatetimeIndex(dates) < pd.Timestamp("2020-04-24")) & avail[:, 1]).sum()),
                              mean_close=float(dk[dk.date < "2020-04-24"].close.mean()))

# Attention-shock event study per asset (difference in next-day mean, Welch t)
ev = {}
shock = master.attention_shock.values == 1
for j, a in enumerate(ASSETS):
    m = avail[:, j]
    x1, x0 = R[m & shock, j], R[m & ~shock, j]
    d = x1.mean() - x0.mean()
    se = np.sqrt(x1.var(ddof=1) / len(x1) + x0.var(ddof=1) / len(x0))
    ev[a] = dict(n_shock=int(len(x1)), mean_shock=float(x1.mean()), mean_other=float(x0.mean()), diff=float(d), se=float(se), t=float(d / se))
res["event_attention"] = ev
res["event_attention_pooled_n"] = int(sum(v["n_shock"] for v in ev.values()))

# Equity curves for the figure (net, per asset, by signal date)
curves = {}
for j, a in enumerate(ASSETS):
    m = avail[:, j]
    curves[a] = dict(dates=[str(pd.Timestamp(d).date()) for d in dates[m]], equity=np.cumprod(1 + base[a]["s"]).round(5).tolist())
(W / "curves.json").write_text(json.dumps(curves))

def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    return o

out = clean(res)
# keep the big permutation samples out of the committed summary
for k in out["permutation"]:
    out["permutation"][k].pop("max_sample")
(HERE / "results.json").write_text(json.dumps(out, indent=1))
print(json.dumps({k: out[k] for k in ["bootstrap_dkng", "max_abs_sharpe_diff_vs_saved", "n_positive_saved", "n_positive_gross", "dsr", "oos",
                                      "walk_forward_n_pos", "sensitivity_npos"]}, indent=1))
for k in out["permutation"]:
    p = out["permutation"][k]
    print(k, {x: p[x] for x in p if x != "max_sample"})
