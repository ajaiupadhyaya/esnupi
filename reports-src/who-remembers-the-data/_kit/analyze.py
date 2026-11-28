# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "matplotlib"]
# ///
"""Implements ANALYSIS_PLAN.md. Run on your laptop after copying results off the node:

    uv run analyze.py --results results/ --data data/ --report report/
"""
import argparse, glob, json, math, os, sys
from collections import defaultdict

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_results, parse_value  # noqa: E402

CAP = 10.0
SEED = 20261125
CP_START = "2010-01"
PRE_BUFFER = 6          # months
MIN_POST_ORIGINS = 12
MIN_STEP = 2.0          # recall error must at least double across the horizon
B_SERIES, B_YEARS = 1000, 2000


def mi(ym):
    y, m = map(int, ym.split("-")); return y * 12 + m - 1


def ym(i):
    return f"{i // 12:04d}-{i % 12 + 1:02d}"


def capped(pred, truth, sd):
    return min(abs(pred - truth) / sd, CAP)


def predictions(rows, items):
    """id -> point prediction in original units (None if nothing parsed); parse stats by kind."""
    out, stats = {}, defaultdict(lambda: [0, 0])  # kind -> [items, parsed items]
    for iid, r in rows.items():
        it = items.get(iid)
        if it is None:
            continue
        vals = [v for v in (parse_value(t) for t in (r.get("texts") or []))
                if v is not None and math.isfinite(v)]
        stats[it["kind"]][0] += 1
        if not vals:
            out[iid] = None; continue
        v = float(np.median(vals))
        if it["kind"] == "fm":
            v = (v - it["affine_b"]) / it["affine_a"]
        out[iid] = v
        stats[it["kind"]][1] += 1
    return out, dict(stats)


def change_point(month_vals):
    """month_vals: sorted [(month_index, x)]; single mean-shift, min 6 per side.
    Returns (last month of the first segment, accepted?)."""
    x = np.array([v for _, v in month_vals]); n = len(x)
    if n < 12:
        return None, False
    best, bk = None, None
    cs, cs2 = np.cumsum(x), np.cumsum(x ** 2)
    for k in range(6, n - 5):
        a_n, b_n = k, n - k
        a_s, b_s = cs[k - 1], cs[-1] - cs[k - 1]
        a_q, b_q = cs2[k - 1], cs2[-1] - cs2[k - 1]
        sse = (a_q - a_s ** 2 / a_n) + (b_q - b_s ** 2 / b_n)
        if best is None or sse < best:
            best, bk = sse, k
    pre, post = x[:bk].mean(), x[bk:].mean()
    # a horizon counts only if typical recall error at least doubles across the step
    return month_vals[bk - 1][0], bool(post - pre >= math.log(MIN_STEP))


def recall_monthly(rc_err_by_series, series_list):
    """median across (possibly repeated) series of recall error per month, months >= CP_START."""
    by_m = defaultdict(list)
    for s in series_list:
        for m, e in rc_err_by_series.get(s, {}).items():
            if m >= mi(CP_START):
                by_m[m].append(e)
    return sorted((m, math.log(float(np.median(v)) + 0.05)) for m, v in by_m.items() if len(v) >= 3)


def horizon(rc_err_by_series, rng):
    series = sorted(rc_err_by_series)
    h, ok = change_point(recall_monthly(rc_err_by_series, series))
    boots = []
    for _ in range(B_SERIES):
        samp = list(rng.choice(series, size=len(series), replace=True))
        hb, _ = change_point(recall_monthly(rc_err_by_series, samp))
        if hb is not None:
            boots.append(hb)
    ci = (int(np.percentile(boots, 5)), int(np.percentile(boots, 95))) if boots else (None, None)
    return h, ok, ci


def gap(pairs):
    efn = np.array([p["e_fn"] for p in pairs]); efm = np.array([p["e_fm"] for p in pairs])
    erw = np.array([p["e_rw"] for p in pairs]); ear = np.array([p["e_ar1"] for p in pairs])
    return {"G": float(np.log(efm.mean() / efn.mean())), "R_fn": float(efn.mean() / erw.mean()),
            "R_fm": float(efm.mean() / erw.mean()), "R_ar1": float(ear.mean() / erw.mean()),
            "n": len(pairs), "origins": len({p["origin"] for p in pairs})}


def boot_D(pre, post, rng):
    def by_year(ps):
        d = defaultdict(list)
        for p in ps:
            d[p["origin"] // 12].append(p)
        return list(d.values())
    yp, yq = by_year(pre), by_year(post)
    out = []
    for _ in range(B_YEARS):
        a = [p for i in rng.integers(0, len(yp), len(yp)) for p in yp[i]]
        b = [p for i in rng.integers(0, len(yq), len(yq)) for p in yq[i]]
        out.append(gap(a)["G"] - gap(b)["G"])
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True)
    ap.add_argument("--data", default="data")
    ap.add_argument("--report", default="report")
    a = ap.parse_args()
    os.makedirs(a.report, exist_ok=True)
    items = {}
    with open(os.path.join(a.data, "prompts.jsonl")) as f:
        for line in f:
            it = json.loads(line); items[it["id"]] = it
    meta = json.load(open(os.path.join(a.data, "meta.json")))

    files = sorted(f for f in glob.glob(os.path.join(a.results, "*.jsonl")) if ".probe." not in f)
    if not files:
        sys.exit(f"no result files in {a.results}")
    models = {}
    for f in files:
        tag = os.path.basename(f)[:-6]
        rng = np.random.default_rng(SEED)
        rows = load_results(f)
        pred, pstats = predictions(rows, items)

        rc = defaultdict(dict)
        fc = defaultdict(dict)   # (series, origin) -> {fn: e, fm: e}
        for iid, v in pred.items():
            if v is None:
                continue
            it = items[iid]; sd = it["sd_diff"]
            if it["kind"] == "rc":
                rc[it["series"]][mi(it["origin"])] = capped(v, it["y_true"], sd)
            else:
                k = (it["series"], mi(it["origin"]))
                fc[k][it["kind"]] = capped(v, it["y_true"], sd)
                fc[k]["e_rw"] = capped(it["rw"], it["y_true"], sd)
                fc[k]["e_ar1"] = capped(it["ar1"], it["y_true"], sd)
        pairs = [{"series": s, "origin": o, "e_fn": d["fn"], "e_fm": d["fm"],
                  "e_rw": d["e_rw"], "e_ar1": d["e_ar1"]}
                 for (s, o), d in fc.items() if "fn" in d and "fm" in d]

        res = {"tag": tag, "parse": pstats, "rows": len(rows), "pairs": len(pairs)}
        h, ok, ci = horizon(rc, rng) if rc else (None, False, (None, None))
        res.update({"horizon": ym(h) if h is not None else None, "horizon_accepted": ok,
                    "horizon_ci": [ym(c) if c is not None else None for c in ci]})
        if h is not None and ok and pairs:
            pre = [p for p in pairs if p["origin"] + 1 <= h - PRE_BUFFER]
            post = [p for p in pairs if p["origin"] > h]
            res["pre"] = gap(pre) if pre else None
            res["post"] = gap(post) if post else None
            if pre and post:
                D = res["pre"]["G"] - res["post"]["G"]
                res["D"] = D
                if res["post"]["origins"] >= MIN_POST_ORIGINS:
                    bd = boot_D(pre, post, rng)
                    res["D_ci90"] = [float(np.percentile(bd, 5)), float(np.percentile(bd, 95))]
                    res["D_boot"] = bd
                else:
                    res["D_note"] = f"descriptive only: {res['post']['origins']} post-horizon origin months (< {MIN_POST_ORIGINS})"
                per = {}
                for s in sorted({p["series"] for p in pairs}):
                    a_, b_ = [p for p in pre if p["series"] == s], [p for p in post if p["series"] == s]
                    if a_ and b_:
                        per[s] = gap(a_)["G"] - gap(b_)["G"]
                res["D_by_series"] = per
        res["_rc"], res["_pairs"] = rc, pairs
        models[tag] = res

    # verdicts (Bonferroni across models that have a test)
    tested = [t for t, r in models.items() if "D_boot" in r]
    k = max(len(tested), 1)
    for t, r in models.items():
        if "D_boot" in r:
            r["D_lower_bonf"] = float(np.percentile(r["D_boot"], 100 * 0.05 / k))
            r["verdict"] = ("H1 supported (90% CI above 0)" if r["D_ci90"][0] > 0 else
                            "H1 not supported (90% CI includes 0)" if r["D_ci90"][1] > 0 else
                            "reverse: names help more AFTER the horizon")
            r["verdict_bonf"] = "survives Bonferroni" if r["D_lower_bonf"] > 0 else "does not survive Bonferroni"
        elif r.get("horizon") is None or not r.get("horizon_accepted"):
            r["verdict"] = "no knowledge horizon detected in recall: no test"
        else:
            r["verdict"] = r.get("D_note", "insufficient data")

    plot(models, meta, a.report)
    write_summary(models, len(tested), a.report)


def plot(models, meta, outdir):
    tags = list(models)
    # recall
    fig, ax = plt.subplots(figsize=(11, 5))
    for t in tags:
        rc = models[t]["_rc"]
        mv = recall_monthly(rc, sorted(rc))
        if not mv:
            continue
        xs = [m / 12 for m, _ in mv]; ys = [math.exp(v) - 0.05 for _, v in mv]
        ys = np.convolve(ys, np.ones(3) / 3, mode="same")
        line, = ax.plot(xs, ys, label=t, lw=1.4)
        h = models[t].get("horizon")
        if h and models[t].get("horizon_accepted"):
            ax.axvline(mi(h) / 12, color=line.get_color(), ls="--", lw=1)
    ax.set_yscale("log"); ax.set_xlabel("month recalled"); ax.set_ylabel("median recall error (sd units)")
    ax.set_title("Recall error by month: the step up marks each model's knowledge horizon (dashed)")
    ax.legend(); fig.tight_layout(); fig.savefig(os.path.join(outdir, "recall.png"), dpi=140); plt.close(fig)

    # forecast skill vs random walk over time
    n = len(tags)
    fig, axes = plt.subplots(n, 1, figsize=(11, 2.6 * n), sharex=True, squeeze=False)
    for ax, t in zip(axes[:, 0], tags):
        by_o = defaultdict(list)
        for p in models[t]["_pairs"]:
            by_o[p["origin"]].append(p)
        os_ = sorted(by_o)
        for key, lab in (("e_fn", "named"), ("e_fm", "masked")):
            xs, ys = [], []
            for o in os_:
                win = [p for oo in range(o - 11, o + 1) for p in by_o.get(oo, [])]
                if len(win) >= 20:
                    xs.append(o / 12)
                    ys.append(math.log(np.mean([p[key] for p in win]) / np.mean([p["e_rw"] for p in win])))
            ax.plot(xs, ys, label=lab, lw=1.3)
        ax.axhline(0, color="grey", lw=0.8)
        h = models[t].get("horizon")
        if h and models[t].get("horizon_accepted"):
            ax.axvline(mi(h) / 12, color="k", ls="--", lw=1)
        ax.set_ylabel(f"{t}\nlog err / rw")
        ax.legend(loc="upper left", fontsize=8)
    axes[-1, 0].set_xlabel("forecast origin (12-month rolling window)")
    fig.suptitle("Forecast error relative to random walk (below 0 = better than random walk)")
    fig.tight_layout(); fig.savefig(os.path.join(outdir, "forecast_skill.png"), dpi=140); plt.close(fig)

    # D with CI
    have = [t for t in tags if "D" in models[t]]
    if have:
        fig, ax = plt.subplots(figsize=(8, 4))
        for i, t in enumerate(have):
            r = models[t]
            if "D_ci90" in r:
                lo, hi = r["D_ci90"]
                ax.errorbar(i, r["D"], yerr=[[r["D"] - lo], [hi - r["D"]]], fmt="o", capsize=4)
            else:
                ax.plot(i, r["D"], "o", mfc="none")
        ax.axhline(0, color="grey", lw=0.8)
        ax.set_xticks(range(len(have))); ax.set_xticklabels(have)
        ax.set_ylabel("D = G_pre - G_post"); ax.set_title("Memorisation gap, 90% block-bootstrap CI (hollow = descriptive only)")
        fig.tight_layout(); fig.savefig(os.path.join(outdir, "memorisation_gap.png"), dpi=140); plt.close(fig)


def write_summary(models, k, outdir):
    def f(x, d=3):
        return "n/a" if x is None else f"{x:.{d}f}"
    L = ["# Lookahead-bias sweep: results", "",
         f"Analysis exactly as pre-registered in ANALYSIS_PLAN.md. Models with a test: {k} (Bonferroni over these).", "",
         "| model | parsed fn / fm / rc | horizon [90% CI] | pre / post origins | G pre | G post | D [90% CI] | verdict |",
         "|---|---|---|---|---|---|---|---|"]
    clean = {}
    for t, r in models.items():
        ps = r["parse"]
        pr = " / ".join(f"{ps.get(kd, [0, 0])[1]}/{ps.get(kd, [0, 0])[0]}" for kd in ("fn", "fm", "rc"))
        hz = f"{r.get('horizon')} [{r['horizon_ci'][0]}, {r['horizon_ci'][1]}]" if r.get("horizon") else "none"
        if r.get("horizon") and not r.get("horizon_accepted"):
            hz += " (rejected: recall error under 2x across the step)"
        pre, post = r.get("pre"), r.get("post")
        po = f"{pre['origins'] if pre else 0} / {post['origins'] if post else 0}"
        dci = f"{f(r.get('D'))} [{f(r['D_ci90'][0])}, {f(r['D_ci90'][1])}]" if "D_ci90" in r else f(r.get("D"))
        v = r["verdict"] + (f"; {r['verdict_bonf']}" if "verdict_bonf" in r else "")
        L.append(f"| {t} | {pr} | {hz} | {po} | {f(pre and pre['G'])} | {f(post and post['G'])} | {dci} | {v} |")
        clean[t] = {kk: vv for kk, vv in r.items() if not kk.startswith("_") and kk != "D_boot"}
    L += ["", "## Skill against the random walk (R < 1 beats it)", "",
          "| model | window | R named | R masked | R ar1 | pairs |", "|---|---|---|---|---|---|"]
    for t, r in models.items():
        for w in ("pre", "post"):
            g = r.get(w)
            if g:
                L.append(f"| {t} | {w} | {f(g['R_fn'])} | {f(g['R_fm'])} | {f(g['R_ar1'])} | {g['n']} |")
    L += ["", "## D by series (descriptive)", ""]
    for t, r in models.items():
        if r.get("D_by_series"):
            L.append(f"- **{t}**: " + ", ".join(f"{s} {v:+.2f}" for s, v in r["D_by_series"].items()))
    L += ["", "Figures: recall.png, forecast_skill.png, memorisation_gap.png", ""]
    open(os.path.join(outdir, "summary.md"), "w").write("\n".join(L))
    json.dump(clean, open(os.path.join(outdir, "summary.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
