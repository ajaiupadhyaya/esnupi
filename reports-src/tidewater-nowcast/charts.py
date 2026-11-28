"""Figures + derived numbers for the Tidewater pre-registration and data-audit report.

Inputs (all copied read-only into _work/):
  _work/tidewater/                      clone of the private repo (docs/*.json, config/*.yaml)
  _work/data/warehouse.duckdb           the project's DuckDB vintage warehouse (8 Oct 2026 capture)
  _work/data/portwatch_quarterly.json   output of `tidewater features` (1,824 per-port quarters)
Nothing here fits a model or relates a feature to a target: the report is descriptive by design.
"""
import json, math, sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import yaml
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

WORK = HERE / "_work"
REPO = WORK / "tidewater"
DATA = WORK / "data"
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
out = {}


def both(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


# ── Warehouse audit: counts, capture clocks, and the point-in-time macro ──────────────────
db = duckdb.connect(str(DATA / "warehouse.duckdb"), read_only=True)
db.execute("SET TimeZone = 'UTC'")
summary = db.execute("""
    SELECT dataset, field, count(*) n, count(DISTINCT portid) ports,
           min(observed_at)::DATE first_obs, max(observed_at)::DATE last_obs,
           count(DISTINCT snapshot_id) snapshots, min(available_at) cap_min, max(available_at) cap_max
    FROM portwatch_vintages GROUP BY 1, 2 ORDER BY 1, 2""").fetchdf()
print(summary.to_string())
out["vintage_rows"] = int(db.execute("SELECT count(*) FROM portwatch_vintages").fetchone()[0])
out["capture_clocks"] = sorted({str(t) for t in summary.cap_min} | {str(t) for t in summary.cap_max})

# The project's own PIT macro (copied verbatim from src/tidewater/warehouse.py) as a TEMP macro,
# so the read-only copy is never modified.
db.execute("""CREATE OR REPLACE TEMP MACRO portwatch_pit(as_of) AS TABLE (
    SELECT * FROM portwatch_vintages
    WHERE available_at <= CAST(as_of AS TIMESTAMPTZ)
      AND observed_at <= CAST(as_of AS TIMESTAMPTZ)
    QUALIFY ROW_NUMBER() OVER (
      PARTITION BY dataset, portid, observed_at, field
      ORDER BY available_at DESC, ingested_at DESC, snapshot_id DESC
    ) = 1)""")
cal = json.loads((REPO / "docs/decision_calendar_summary.json").read_text())
decisions = cal["decisions"]
pit = {d["quarter"]: int(db.execute("SELECT count(*) FROM portwatch_pit(?)", [d["decision_at"]]).fetchone()[0])
       for d in decisions}
out["pit_rows_at_historical_decisions"] = {"max": max(pit.values()), "decisions": len(pit),
                                           "latest_decision": decisions[-1]["decision_at"]}
out["pit_rows_at_q3_cutoff"] = int(db.execute(
    "SELECT count(*) FROM portwatch_pit('2026-11-04 16:00:00+00')").fetchone()[0])
print("PIT rows visible at historical decisions:", out["pit_rows_at_historical_decisions"],
      "| at 2026Q3 feature cutoff:", out["pit_rows_at_q3_cutoff"])

# ── Figure 1: chokepoint transits ─────────────────────────────────────────────────────────
chk = yaml.safe_load((REPO / "config/chokepoints.yaml").read_text())["chokepoints"]
names = {c["portid"]: c["portname"] for c in chk}
tr = db.execute("""SELECT portid, observed_at::DATE d, value FROM portwatch_vintages
                   WHERE dataset='transits' AND field='n_container'""").fetchdf()
tr["d"] = pd.to_datetime(tr["d"])
daily = tr.pivot(index="d", columns="portid", values="value").sort_index().rename(columns=names)
assert daily.notna().all().all() and len(daily) == 2834
roll = daily.rolling(28).mean()
qmean = daily.resample("QE").mean()
qmean = qmean[qmean.index <= "2026-09-30"]          # drop the 4-day 2026Q4 stub
out["chokepoint_quarterly_mean"] = {c: {str(k.date()): round(v, 2) for k, v in qmean[c].items()} for c in qmean}


def period_mean(col, a, b):
    s = daily.loc[a:b, col]
    return round(float(s.mean()), 1)


per = {}
for col in daily.columns:
    per[col] = dict(pre_2019_2023=period_mean(col, "2019-01-01", "2023-11-30"),
                    y2023_q1q3=period_mean(col, "2023-01-01", "2023-09-30"),
                    post_2024_2026q3=period_mean(col, "2024-01-01", "2026-09-30"),
                    q4_2025=period_mean(col, "2025-10-01", "2025-12-31"),
                    q2_2026=period_mean(col, "2026-04-01", "2026-06-30"),
                    q3_2026=period_mean(col, "2026-07-01", "2026-09-30"))
out["chokepoint_periods"] = per
print(json.dumps(per, indent=1))

order = ["Bab el-Mandeb Strait", "Suez Canal", "Cape of Good Hope",
         "Strait of Hormuz", "Malacca Strait", "Taiwan Strait"]
fig, axes = plt.subplots(2, 3, figsize=(COL_W, 2.8), sharex=True)
for ax, col in zip(axes.flat, order):
    ax.plot(roll.index, roll[col], color=BLUE, lw=1.0)
    ax.set_title(col, fontsize=7.5, pad=5)
    top = float(np.nanmax(roll[col])) * 1.15
    ax.set_ylim(0, top)
    ax.axvspan(pd.Timestamp("2023-12-01"), pd.Timestamp("2026-10-04"), color=WASH, lw=0, zorder=0)
    ax.tick_params(axis="x", labelsize=6.5)
    ax.yaxis.set_major_locator(plt.MaxNLocator(4))
for ax in axes[:, 0]:
    ax.set_ylabel("Container transits / day", fontsize=6.8)
for ax in axes[1]:
    ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in (2019, 2021, 2023, 2025)])
    ax.set_xticklabels(["2019", "2021", "2023", "2025"])
fig.tight_layout(h_pad=1.2, w_pad=1.0)
both(fig, "chokepoints")

# ── Figure 2: per-port quarterly container port calls, YoY ───────────────────────────────
ports = yaml.safe_load((REPO / "config/ports.yaml").read_text())["ports"]
feat = json.loads((DATA / "portwatch_quarterly.json").read_text())
recs = feat["features"]
out["quarterly_records"] = len(recs)
out["complete_comparable"] = sum(1 for r in recs if r["complete_quarter"] and r["yoy_pct"] is not None)
pc = pd.DataFrame([r for r in recs if r["metric"] == "portcalls_container" and r["complete_quarter"]
                   and r["yoy_pct"] is not None])
grid = pc.pivot(index="portid", columns="fiscal_q", values="yoy_pct")
quarters = sorted(grid.columns)
assert quarters[0] == "2020Q1" and quarters[-1] == "2026Q3", quarters[-3:]
group_names = {"hubs": "Asian hubs", "vietnam": "Vietnam", "china_secondary": "China, secondary",
               "southeast_feeders": "SE Asian feeders", "control": "Europe (control)"}
rows, labels, seps, group_pos = [], [], [], []
gorder = ["hubs", "vietnam", "china_secondary", "southeast_feeders", "control"]
for g in gorder:
    members = [p for p in ports if p["group"] == g]
    group_pos.append((g, len(rows), len(rows) + len(members)))
    for p in members:
        rows.append(p["portid"]); labels.append(p["portname"])
    seps.append(len(rows))
mat = grid.loc[rows, quarters].to_numpy(dtype=float)
out["heatmap_shape"] = list(mat.shape)
out["heatmap_range"] = [float(np.nanmin(mat)), float(np.nanmax(mat))]
q3 = grid["2026Q3"]
out["portcalls_2026Q3_yoy"] = {p["portname"]: round(float(q3[p["portid"]]), 1) for p in ports}
hubs = [p["portid"] for p in ports if p["group"] == "hubs"]
out["hubs_2026Q3_range"] = [round(float(q3[hubs].min()), 1), round(float(q3[hubs].max()), 1)]
# share of complete comparable port-call quarters with |YoY| > 20%
v = mat[~np.isnan(mat)]
out["portcall_cells"] = int(v.size)
out["portcall_abs_gt20"] = int((np.abs(v) > 20).sum())
out["portcall_median_abs"] = round(float(np.median(np.abs(v))), 1)

cmap = LinearSegmentedColormap.from_list("div", [ORANGE, "#f6c3ad", "#ffffff", "#aebdfd", BLUE])
lim = 40
fig, ax = plt.subplots(figsize=(COL_W, 3.15))
im = ax.imshow(np.clip(mat, -lim, lim), cmap=cmap, vmin=-lim, vmax=lim, aspect="auto",
               interpolation="nearest")
ax.grid(False)
ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=6.6)
xt = [i for i, q in enumerate(quarters) if q.endswith("Q1")]
ax.set_xticks(xt); ax.set_xticklabels([quarters[i][:4] for i in xt], fontsize=6.8)
ax.tick_params(axis="y", length=0)
for s in seps[:-1]:
    ax.axhline(s - 0.5, color="white", lw=2.2)
for g, a, b in group_pos:
    ax.annotate(group_names[g], xy=(1.012, 1 - (a + b) / 2 / len(rows)), xycoords="axes fraction",
                fontsize=6.4, color=MUTED, va="center", ha="left")
for side in ("left", "bottom"):
    ax.spines[side].set_visible(False)
cax = fig.add_axes([0.80, 0.035, 0.17, 0.022])
cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[-40, -20, 0, 20, 40])
cb.ax.set_xticklabels(["≤−40%", "−20", "0", "+20", "≥+40%"], fontsize=6)
cb.outline.set_visible(False)
cax.set_title("Port calls, YoY", fontsize=6.4, color=MUTED, pad=3, loc="center", fontweight="normal")
fig.subplots_adjust(left=0.2, right=0.79, top=0.98, bottom=0.12)
both(fig, "port_heatmap")

# ── Figure 3: the targets (audit-only, same-release YoY candidates) ──────────────────────
rel = json.loads((REPO / "docs/release_target_summary.json").read_text())
T = pd.DataFrame(rel["targets"])
assert len(T) == 56 and rel["release_count"] == 28
allq = [f"{y}Q{q}" for y in range(2019, 2027) for q in range(1, 5)]
allq = allq[: allq.index("2026Q2") + 1]
vol = T[T.metric == "ocean_loaded_volume_kffe"].set_index("quarter")["target"]
rate = T[T.metric == "avg_loaded_freight_rate_usd_ffe"].set_index("quarter")["target"]
missing = [q for q in allq if q not in vol.index]
out["missing_releases"] = missing
out["volume_range"] = [round(float(vol.min()), 2), vol.idxmin(), round(float(vol.max()), 2), vol.idxmax()]
out["rate_range"] = [round(float(rate.min()), 2), rate.idxmin(), round(float(rate.max()), 2), rate.idxmax()]
out["targets_latest"] = {"vol_2026Q2": round(float(vol["2026Q2"]), 2), "rate_2026Q2": round(float(rate["2026Q2"]), 2)}

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 1.75), gridspec_kw=dict(wspace=0.22))
fig.subplots_adjust(left=0.085, right=0.995)
x = np.arange(len(allq))
for ax, s, color, title in ((a1, vol, BLUE, "Ocean loaded volume, YoY"),
                            (a2, rate, ORANGE, "Average loaded freight rate, YoY")):
    vals = [s.get(q, np.nan) for q in allq]
    ax.bar(x, vals, color=color, width=0.72)
    ax.axhline(0, color=INK, lw=0.6)
    ax.axvspan(-0.5, 3.5, color=GRID, alpha=0.55, lw=0, zorder=0)
    for q in missing:
        i = allq.index(q)
        ax.text(i, 0, "n/a", rotation=90, ha="center", va="bottom", fontsize=5.2, color=MUTED)
    ax.set_title(title, fontsize=7.5, pad=4)
    ax.yaxis.set_major_formatter(num(0, suffix=" pp"))
    ax.set_xticks([allq.index(f"{y}Q1") for y in range(2019, 2027, 2)])
    ax.set_xticklabels([str(y) for y in range(2019, 2027, 2)])
    ax.set_xlim(-0.6, len(allq) - 0.4)
a1.text(1.5, a1.get_ylim()[0] * 0.92, "no\nPortWatch\nYoY", ha="center", va="bottom",
        fontsize=5.4, color=MUTED, linespacing=1.05)
both(fig, "targets")

# ── Figure 4: what the registered walk-forward can score ─────────────────────────────────
# Rows exist where a same-release target exists AND a comparable PortWatch YoY exists (2020Q1+).
rows_q = [q for q in allq if q in vol.index and q >= "2020Q1"]
out["panel_rows"] = len(rows_q)
MIN_TRAIN, MIN_CAL, COV = 16, 8, 0.8
folds = []
for i, q in enumerate(rows_q):
    if i >= MIN_TRAIN:
        folds.append(dict(quarter=q, training=i, calib=len(folds)))
pro_train, pro_cal = len(rows_q), len(folds)
rank = math.ceil((pro_cal + 1) * COV)
out["folds"] = folds
out["prospective"] = dict(quarter="2026Q3", training=pro_train, calibration_errors=pro_cal,
                          interval_rank=rank, interval_available=rank <= pro_cal and pro_cal >= MIN_CAL)
out["fold_interval_available"] = [f["calib"] >= MIN_CAL and math.ceil((f["calib"] + 1) * COV) <= f["calib"]
                                  for f in folds]
# Registered baseline (latest earlier disclosed quarter) on the scorable folds. Descriptive only:
# this is the bar a model would have to clear, computed here from audit-only candidates.
bar = {}
for name, s in (("volume", vol), ("rate", rate)):
    errs = []
    for f in folds:
        prev = rows_q[: rows_q.index(f["quarter"])][-1]
        errs.append(dict(quarter=f["quarter"], baseline_from=prev, actual=round(float(s[f["quarter"]]), 2),
                         baseline=round(float(s[prev]), 2), abs_err=round(abs(float(s[f["quarter"]] - s[prev])), 2)))
    bar[name] = dict(mae=round(float(np.mean([e["abs_err"] for e in errs])), 2), folds=errs)
out["baseline_bar"] = bar
print("folds:", [f["quarter"] for f in folds], "| prospective:", out["prospective"])
print("baseline MAE volume", bar["volume"]["mae"], "rate", bar["rate"]["mae"])

cols = allq + ["2026Q3"]
labels4 = [f"Fold {k+1} · {f['quarter']}" for k, f in enumerate(folds)] + ["Sealed · 2026Q3"]
fig, ax = plt.subplots(figsize=(COL_W, 2.25))
ax.grid(False)
H = len(labels4)
for r in range(H):
    y = H - 1 - r
    target_q = folds[r]["quarter"] if r < len(folds) else "2026Q3"
    for c, q in enumerate(cols):
        if q in missing:
            if q < target_q:
                ax.add_patch(Rectangle((c + 0.06, y + 0.12), 0.88, 0.76, fill=False, ec=GREY, lw=0.5,
                                       ls=(0, (2, 1.5))))
            continue
        if q < "2020Q1":
            fc = "#f1f2f4"
        elif q == target_q:
            fc = ORANGE if r == len(folds) else BLUE
        elif q < target_q and q in rows_q:
            fc = "#c9d2fe"
        else:
            continue
        ax.add_patch(Rectangle((c + 0.06, y + 0.12), 0.88, 0.76, fc=fc, ec="none"))
    n_train = folds[r]["training"] if r < len(folds) else pro_train
    n_cal = folds[r]["calib"] if r < len(folds) else pro_cal
    interval = "80% interval" if n_cal >= MIN_CAL else "no interval"
    note = f"{n_train} train · {n_cal} prior errors · {interval}"
    ax.text(len(cols) + 0.4, y + 0.5, note, va="center", fontsize=6.0,
            color=INK if n_cal >= MIN_CAL else MUTED)
ax.set_xlim(0, len(cols) + 10.5)
ax.set_ylim(-1.45, H + 0.05)
legend = [("#f1f2f4", None, "2019: no YoY feature history"), ("#c9d2fe", None, "training row"),
          (BLUE, None, "scored fold"), (ORANGE, None, "prospective, sealed"),
          ("none", GREY, "release unresolved (2024Q4, 2025Q3)")]
lx = 0.0
for fc, ec, text in legend:
    ax.add_patch(Rectangle((lx + 0.06, -1.2), 0.88, 0.62, fc=fc, ec=ec or "none", lw=0.5,
                           ls=(0, (2, 1.5)) if ec else "solid"))
    ax.text(lx + 1.25, -0.89, text, va="center", fontsize=6.0, color=MUTED)
    lx += 1.25 + len(text) * 0.36 + 1.0
ax.set_yticks([H - 1 - r + 0.5 for r in range(H)]); ax.set_yticklabels(labels4, fontsize=6.6)
for yr in range(2019, 2027):
    ax.text(cols.index(f"{yr}Q1") + 0.1, H + 0.02, str(yr), fontsize=6.4, color=MUTED, va="bottom")
ax.set_xticks([])
ax.tick_params(axis="both", length=0)
for side in ("left", "bottom"):
    ax.spines[side].set_visible(False)
both(fig, "folds")

# ── AIS receipt sample (reported in Table 4, not drawn) ────────────────────────────────
ais = json.loads((REPO / "docs/ais_receipt_coverage_sample.json").read_text())
for reg in ais["regions"]:
    f = reg["frames_per_minute"]
    out[f"ais_{reg['region']}"] = dict(frames=reg["frames"], minutes=reg["observed_minutes"],
                                       min=min(f), max=max(f))

(HERE / "derived.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
print("wrote derived.json")
