"""Figures + derived numbers for the option-pricing report.

Everything here runs the repository's OWN code (quant/options in
~/Documents/quant-trading), imported read-only, on synthetic illustrative
parameters. No market data, no network, no engine loop. Run with
PYTHONDONTWRITEBYTECODE=1 so nothing is written into the repo.
"""
import json, math, sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

REPO = Path.home() / "Documents/quant-trading"
sys.path.insert(0, str(REPO))
from quant.options import (  # noqa: E402
    HedgeConfig, OptionQuote, VolSurfaceConfig, bs_greeks, bs_price, build_structure,
    compare_hedge, apply_hedge, compute_vol_surface, implied_vol,
)

FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
out = {}

# ── 0. Pinned value + reference numbers ─────────────────────────────────────
S, K, T, VOL, R, Q = 100.0, 100.0, 1.0, 0.20, 0.03, 0.0
call = bs_price(S, K, T, VOL, R, Q, "call"); put = bs_price(S, K, T, VOL, R, Q, "put")
assert abs(call - 9.4134) < 1e-3, call                          # tests/options/test_pricing.py:9-14
parity = (call - put) - (S * math.exp(-Q * T) - K * math.exp(-R * T))
assert abs(parity) < 1e-9
g = bs_greeks(S, K, T, VOL, R, Q, "call"); gp = bs_greeks(S, K, T, VOL, R, Q, "put")
out["pinned"] = dict(call=call, put=put, parity_residual=parity,
                     call_r5=bs_price(100, 100, 1, 0.20, 0.05, 0.0, "call"),
                     greeks_call=g.__dict__, greeks_put=gp.__dict__)

# README worked example: `quant hedge price --spot 500 --strike 475 --days 30 --vol 0.18 --right put`
# (CLI defaults rate 0.03, div 0.015; t = days / 365), then `--mark 6.5`.
ex_t = 30 / 365
ex = dict(price=bs_price(500, 475, ex_t, 0.18, 0.03, 0.015, "put"),
          greeks=bs_greeks(500, 475, ex_t, 0.18, 0.03, 0.015, "put").__dict__,
          iv_at_mark_6_5=implied_vol(6.5, 500, 475, ex_t, 0.03, 0.015, "put"))
out["readme_example"] = ex

# ── 1. Price vs spot ────────────────────────────────────────────────────────
spots = np.linspace(50, 150, 401)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.55), gridspec_kw=dict(wspace=0.3))
for ax, right in ((a1, "call"), (a2, "put")):
    intrinsic = np.maximum(spots - K, 0) if right == "call" else np.maximum(K - spots, 0)
    ax.plot(spots, intrinsic, color=GREY, lw=0.8, ls=(0, (3, 2)))
    for T_, col, lab in ((1.0, BLUE, "1 year"), (0.25, ORANGE, "3 months")):
        v = [bs_price(s, K, T_, VOL, R, Q, right) for s in spots]
        ax.plot(spots, v, color=col, lw=1.4)
        i = 360 if right == "call" else 40
        label_end(ax, spots[i], v[i], lab, dx=0, dy=-9 if right == "call" else -9,
                  ha="left" if right == "call" else "right")
    ax.set(xlim=(50, 150), ylim=(0, 52), xlabel="Spot price (strike = 100)")
    ax.set_title(f"European {right}")
    ax.text(0.03 if right == "call" else 0.97, 0.93, "dashed: value at expiry", transform=ax.transAxes,
            fontsize=6.6, color=MUTED, ha="left" if right == "call" else "right")
a1.set_ylabel("Option value")
save(fig, FIG / "price.svg")

# ── 2. Greeks profiles (call) ───────────────────────────────────────────────
spots_g = np.linspace(60, 140, 321)
fig, axs = plt.subplots(1, 4, figsize=(COL_W, 1.95), gridspec_kw=dict(wspace=0.42))
names = [("delta", "Delta"), ("gamma", "Gamma"), ("vega", "Vega (per 1.00 vol)"), ("theta", "Theta (per year)")]
for ax, (k, title) in zip(axs, names):
    for T_, col in ((1.0, BLUE), (0.1, ORANGE)):
        ax.plot(spots_g, [getattr(bs_greeks(s, K, T_, VOL, R, Q, "call"), k) for s in spots_g], color=col, lw=1.2)
    ax.set_title(title, fontsize=7.5)
    ax.set_xticks([60, 100, 140]); ax.set_xlim(60, 140)
    ax.axvline(100, color=GRID, lw=0.6, zorder=0)
axs[0].plot([], [], color=BLUE, label="T = 1 year"); axs[0].plot([], [], color=ORANGE, label="T = 0.1 year")
axs[0].legend(loc="upper left", fontsize=6.4, handlelength=1.2)
axs[0].set_xlabel("Spot (strike = 100)")
save(fig, FIG / "greeks.svg")
out["greek_peaks"] = {
    f"T={T_}": dict(gamma_atm=bs_greeks(100, K, T_, VOL, R, Q, "call").gamma,
                    vega_atm=bs_greeks(100, K, T_, VOL, R, Q, "call").vega,
                    theta_atm=bs_greeks(100, K, T_, VOL, R, Q, "call").theta)
    for T_ in (1.0, 0.1)}

# ── 3. Verification: finite differences and implied-vol round trip ──────────
hs = np.logspace(-7, 0, 57)
def fd(kind, h):
    if kind == "delta":
        return (bs_price(S + h, K, T, VOL, R, Q, "call") - bs_price(S - h, K, T, VOL, R, Q, "call")) / (2 * h), g.delta
    if kind == "gamma":
        return (bs_price(S + h, K, T, VOL, R, Q, "call") - 2 * call + bs_price(S - h, K, T, VOL, R, Q, "call")) / h**2, g.gamma
    return (bs_price(S, K, T, VOL + h, R, Q, "call") - bs_price(S, K, T, VOL - h, R, Q, "call")) / (2 * h), g.vega
err = {k: [abs(fd(k, h)[0] - fd(k, h)[1]) for h in hs] for k in ("delta", "gamma", "vega")}
test_pts = dict(delta=(1e-4, 1e-5), gamma=(1e-2, 1e-4), vega=(1e-4, 1e-3))   # (h, tolerance) from test_pricing.py
out["fd_at_test_h"] = {k: abs(fd(k, h)[0] - fd(k, h)[1]) for k, (h, _) in test_pts.items()}
out["fd_test_tol"] = {k: tol for k, (_, tol) in test_pts.items()}

# IV round trip on out-of-the-money options (puts below the strike-equal-spot line, calls above)
mon = np.linspace(0.6, 1.4, 81)
rt = {}
for T_ in (30 / 365, 1.0):
    for v in (0.10, 0.25, 0.60):
        errs, nan = [], 0
        for m in mon:
            Kx = 100 * m; right = "put" if m < 1 else "call"
            p = bs_price(100, Kx, T_, v, R, Q, right)
            iv = implied_vol(p, 100, Kx, T_, R, Q, right)
            if math.isnan(iv): nan += 1; errs.append(np.nan)
            else: errs.append(abs(iv - v))
        rt[(round(T_, 4), v)] = (errs, nan)
out["iv_roundtrip"] = {f"T={k[0]} vol={k[1]}": dict(max_abs_err=float(np.nanmax(e)) if not all(np.isnan(e)) else None,
                                                    n_nan=n, n=len(mon)) for k, (e, n) in rt.items()}
out["iv_roundtrip_overall_max"] = float(np.nanmax([np.nanmax(e) for e, _ in rt.values()]))
out["iv_roundtrip_total_nan"] = int(sum(n for _, n in rt.values()))
# Where does it give up? price at which the solver returns nan
nan_cases = []
for (T_, v), (e, n) in rt.items():
    for m, x in zip(mon, e):
        if np.isnan(x):
            Kx = 100 * m; right = "put" if m < 1 else "call"
            nan_cases.append(dict(T=T_, vol=v, moneyness=round(float(m), 3), price=bs_price(100, Kx, T_, v, R, Q, right)))
out["iv_nan_cases"] = nan_cases[:12]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.45), gridspec_kw=dict(wspace=0.32, width_ratios=[1, 1.15]))
for (k, col) in zip(("delta", "gamma", "vega"), SERIES):
    a1.loglog(hs, np.maximum(err[k], 1e-17), color=col, lw=1.2)
    h0, tol = test_pts[k]
    a1.plot([h0], [out["fd_at_test_h"][k]], marker="o", ms=4, color=col, mec="white", mew=0.7)
a1.set(xlabel="Finite-difference step h", ylabel="|analytic − finite difference|", ylim=(1e-13, 1))
a1.set_title("Analytic Greeks vs. finite differences")
for k, xy in (("delta", (2e-7, 3e-9)), ("gamma", (2e-6, 2e-3)), ("vega", (6e-2, 1e-3))):
    a1.annotate(k, xy, fontsize=6.8, color=INK)
a1.grid(axis="x", color=GRID, lw=0.5)
for (T_, v), (e, n) in rt.items():
    if T_ != round(30 / 365, 4):
        continue
    col = {0.10: BLUE, 0.25: ORANGE, 0.60: AQUA}[v]
    a2.semilogy(mon * 100, np.maximum(e, 1e-16), color=col, lw=1.2, label=f"σ = {v:.0%}")
a2.axhline(1e-4, color=GREY, lw=0.6, ls=(0, (3, 2)))
a2.text(61, 1.6e-4, "test tolerance 1e-4", fontsize=6.4, color=MUTED)
a2.set(xlabel="Strike (spot = 100); puts left of 100, calls right", ylabel="|recovered − true| vol",
       xlim=(60, 140), ylim=(1e-16, 1e-2))
a2.set_title("Implied-vol round trip, 30-day options")
a2.legend(loc="upper center", ncol=3, fontsize=6.4, handlelength=1.2)
save(fig, FIG / "verification.svg")

# ── 4. Hedge structures (HedgeConfig defaults; illustrative vol) ───────────
cfg = HedgeConfig()
S0, VOL_H, tenor = 100.0, 0.18, cfg.tenor_days / 365.0
struct = {}
for name in ("put", "collar", "put_spread"):
    st = build_structure(S0, HedgeConfig(structure=name))
    prem = st.value(S0, tenor, VOL_H, cfg.risk_free, cfg.div_yield)
    struct[name] = dict(legs=[(l.right, l.strike, l.quantity) for l in st.legs], premium=prem, obj=st)
out["structures"] = {k: dict(legs=v["legs"], premium=v["premium"], premium_pct=v["premium"] / S0)
                     for k, v in struct.items()}
ST = np.linspace(70, 125, 551)
fig, ax = plt.subplots(figsize=(COL_W, 2.6))
ax.plot(ST, ST - S0, color=GREY, lw=1.0, ls=(0, (3, 2)))
label_end(ax, ST[-1], ST[-1] - S0, "Unhedged", dx=-2, dy=-8, ha="right")
labels = {"put": "Protective put", "collar": "Collar", "put_spread": "Put spread"}
for (name, v), col in zip(struct.items(), SERIES):
    pay = np.array([v["obj"].value(s, 0.0, VOL_H, cfg.risk_free, cfg.div_yield) for s in ST])
    pnl = (ST - S0) + pay - v["premium"]
    ax.plot(ST, pnl, color=col, lw=1.4)
    out["structures"][name]["pnl_at_70"] = float(pnl[0]); out["structures"][name]["pnl_at_125"] = float(pnl[-1])
    out["structures"][name]["floor_min_over_80_95"] = float(pnl[(ST >= 80) & (ST <= 95)].min())
ax.annotate(labels["put"], (124, struct and out["structures"]["put"]["pnl_at_125"]), xytext=(-2, 7),
            textcoords="offset points", ha="right", fontsize=7)
ax.annotate(labels["collar"], (124, out["structures"]["collar"]["pnl_at_125"]), xytext=(-2, 6),
            textcoords="offset points", ha="right", fontsize=7)
ax.annotate(labels["put_spread"], (71, out["structures"]["put_spread"]["pnl_at_70"]), xytext=(2, -8),
            textcoords="offset points", ha="left", fontsize=7)
ax.set(xlim=(70, 125), ylim=(-31, 26), xlabel="Underlying at expiry (started at 100)",
       ylabel="P&L per unit, net of premium")
ax.axhline(0, color=INK, lw=0.5)
ax.grid(axis="x", color=GRID, lw=0.5)
save(fig, FIG / "structures.svg")

# ── 5. Overlay mechanics: one decline, two speeds (stylised, synthetic) ────
# Same seeded noise everywhere; only the speed of a −23.8% decline differs.
N, EVENT = 756, 400
DROP = 0.762                                   # total decline factor of the event
def path(event_days, event_sd):
    from scipy.optimize import brentq
    rng = np.random.default_rng(20260528)
    z = rng.standard_normal(N)                 # one shared draw for both scenarios
    r = 0.10 / 252 + 0.008 * z                 # +10% a year drift, ~12.7% annualised vol
    ev = slice(EVENT, EVENT + event_days)
    noise = event_sd * z[ev]
    shift = brentq(lambda c: np.prod(1 + c + noise) - DROP, -0.2, 0.05)
    r[ev] = shift + noise                      # the event compounds to exactly DROP
    return r
scen = {"crash": path(15, 0.025), "grind": path(120, 0.010)}
idx = pd.bdate_range("2021-01-04", periods=N)
labels_s = {"crash": "Crash: −23.8% in 15 days", "grind": "Grind: −23.8% over 120 days"}
over = {}
for sname, rets in scen.items():
    book = pd.Series(rets, index=idx); spy = pd.Series(100 * np.cumprod(1 + rets), index=idx)
    for name in ("put", "collar", "put_spread"):
        c = HedgeConfig(structure=name, use_regime=False)
        cmp_ = compare_hedge(book, spy, c)
        hedged, ledger = apply_hedge(book, spy, c)
        prem_pct = [d.premium / d.contracts / d.structure.spot_at_open if d.contracts else np.nan for d in ledger.decisions]
        over[(sname, name)] = dict(baseline=cmp_.baseline, hedged=cmp_.hedged, total_premium=cmp_.total_premium,
                                   premium_drag_annual=cmp_.premium_drag_annual, n_rolls=cmp_.n_rolls,
                                   eq=np.cumprod(1 + hedged.to_numpy()), prem_pct=prem_pct,
                                   roll_t=[i * c.roll_days for i in range(len(ledger.decisions))])
out["overlay_design"] = dict(n=N, event_start=EVENT, drop=DROP - 1, seed=20260528, base_sd=0.008, drift_annual=0.10,
                             crash=dict(days=15, sd=0.025), grind=dict(days=120, sd=0.010),
                             event_return={s: float(np.prod(1 + r[EVENT:EVENT + d]) - 1)
                                           for (s, r), d in zip(scen.items(), (15, 120))})
out["overlay"] = {f"{s}/{n}": dict(base_maxdd=v["baseline"]["max_drawdown"], hedged_maxdd=v["hedged"]["max_drawdown"],
                                   base_total=v["baseline"]["total_return"], hedged_total=v["hedged"]["total_return"],
                                   base_cvar=v["baseline"]["cvar_5"], hedged_cvar=v["hedged"]["cvar_5"],
                                   base_sharpe=v["baseline"]["sharpe"], hedged_sharpe=v["hedged"]["sharpe"],
                                   premium_drag_annual=v["premium_drag_annual"], n_rolls=v["n_rolls"])
                  for (s, n), v in over.items()}
pp = over[("crash", "put")]["prem_pct"]; rt_ = over[("crash", "put")]["roll_t"]
out["put_premium_pct_crash"] = dict(before=float(np.nanmean([p for p, t in zip(pp, rt_) if t < EVENT])),
                                    first_after=float([p for p, t in zip(pp, rt_) if t >= EVENT + 15][0]),
                                    max=float(np.nanmax(pp)))

fig, axs = plt.subplots(1, 2, figsize=(COL_W, 2.75), sharey=True, gridspec_kw=dict(wspace=0.12))
for ax, (sname, rets) in zip(axs, scen.items()):
    d = 15 if sname == "crash" else 120
    ax.axvspan(idx[EVENT], idx[EVENT + d - 1], color=WASH, lw=0)
    base_eq = np.cumprod(1 + rets)
    ax.plot(idx, base_eq, color=GREY, lw=1.0)
    for name, col in zip(("put", "collar", "put_spread"), SERIES):
        ax.plot(idx, over[(sname, name)]["eq"], color=col, lw=1.1)
    ax.set_title(labels_s[sname], fontsize=7.5)
    ax.yaxis.set_major_formatter(num(1))
    ax.set_xticks([idx[0], idx[252], idx[504], idx[-1]])
    ax.set_xticklabels(["0", "1", "2", "3"]); ax.set_xlabel("Years")
axs[0].set_ylabel("Equity (start = 1)")
for name, col in zip(("put", "collar", "put_spread"), SERIES):
    axs[0].plot([], [], color=col, lw=1.4, label=labels[name])
axs[0].plot([], [], color=GREY, lw=1.0, label="Unhedged")
axs[0].legend(loc="upper left", fontsize=6.4, handlelength=1.4)
save(fig, FIG / "overlay.svg")

# ── 6. Surface recovery on the test's synthetic quotes ─────────────────────
CFG = VolSurfaceConfig(); ASOF = date(2026, 6, 4); SPOT = 750.0
def mk(dte, strike, right, vol):
    return OptionQuote(expiry=ASOF + timedelta(days=dte), strike=strike, right=right,
                       mid=bs_price(SPOT, strike, dte / 365.0, vol, CFG.r, CFG.q, right))
cases = {
    "normal": [mk(28, 750.0, "call", 0.16), mk(28, 787.5, "call", 0.14), mk(28, 712.5, "put", 0.22), mk(88, 750.0, "call", 0.17)],
    "stressed": [mk(30, 750.0, "call", 0.32), mk(30, 787.5, "call", 0.26), mk(30, 712.5, "put", 0.40), mk(90, 750.0, "call", 0.28)],
}
out["surface"] = {}
for k, qs in cases.items():
    v = compute_vol_surface(qs, SPOT, ASOF, config=CFG)
    out["surface"][k] = {f: getattr(v, f) for f in ("near_dte", "far_dte", "atm_iv_30d", "atm_iv_90d", "term_slope",
                                                    "put_skew", "iv_regime", "term_label", "tail_label")}
out["surface_config"] = dict(r=CFG.r, q=CFG.q, iv_calm=CFG.iv_calm, iv_elevated=CFG.iv_elevated, iv_stressed=CFG.iv_stressed,
                             term_flat_band=CFG.term_flat_band, skew_elevated=CFG.skew_elevated, skew_extreme=CFG.skew_extreme,
                             moneyness_band=CFG.moneyness_band, max_dte=CFG.max_dte, min_dte=CFG.min_dte)

json.dump(out, open(HERE / "derived.json", "w"), indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o))
print(json.dumps({k: out[k] for k in ("pinned", "readme_example", "fd_at_test_h", "iv_roundtrip", "iv_roundtrip_overall_max",
                                       "iv_roundtrip_total_nan", "structures", "path", "overlay", "put_premium_pct", "surface")},
                 indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)))
