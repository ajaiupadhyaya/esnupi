"""Figures + derived numbers for the computer-vision report.

Sources (read-only): ~/Documents/computervision/nba_cv_2025_finals/*.csv and
game7/*.csv. No model is run and no video is read. The possession and shot
steps are re-run on the saved detections with the repo's own rules and checked
against the saved outputs before anything is drawn.
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

REPO = Path.home() / "Documents/computervision"
NBA = REPO / "nba_cv_2025_finals"
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
out = {}

# ── Detections ──
det = pd.read_csv(NBA / "game1_detections.csv")
assert (det["label"] == "person").all()
conf = det[det["conf"] > 0.6].copy()
per_frame_all = det.groupby("frame").size()
per_frame_conf = conf.groupby("frame").size()
f0, f1 = int(det["frame"].min()), int(det["frame"].max())
span = f1 - f0 + 1
out["detections"] = dict(
    rows=len(det), frames_with_detection=int(det["frame"].nunique()), first_frame=f0, last_frame=f1,
    frame_span=span, minutes_at_29_97=span / 29.97 / 60, mean_conf=det["conf"].mean(),
    median_conf=det["conf"].median(), conf_gt_06=len(conf), conf_gt_06_share=len(conf) / len(det),
    mean_per_frame=per_frame_all.mean(), median_per_frame=float(per_frame_all.median()),
    max_per_frame=int(per_frame_all.max()),
    frames_with_conf=int(conf["frame"].nunique()),
    frames_with_2plus_conf=int((per_frame_conf >= 2).sum()),
    mean_conf_per_frame_when_any=per_frame_conf.mean(),
    frames_10plus_all=int((per_frame_all >= 10).sum()),
    max_x2=det["x2"].max(), max_y2=det["y2"].max(),
)

# ── Re-run the possession heuristic (possession_tracker.py) and check it ──
conf["cx"] = (conf["x1"] + conf["x2"]) / 2
conf["cy"] = (conf["y1"] + conf["y2"]) / 2
rows = []
for frame, g in conf.groupby("frame"):
    c = g[["cx", "cy"]].values
    if len(c) < 2:
        continue
    rows.append((frame, np.mean(np.linalg.norm(c - c.mean(axis=0), axis=1))))
st = pd.DataFrame(rows, columns=["frame", "spread"])
st["gap"] = st["frame"].diff().fillna(1)
st["dsp"] = st["spread"].diff().fillna(0)
gap_trig = st["gap"] > 15
sp_trig = st["dsp"].abs() > 100
st["new"] = (gap_trig | sp_trig).astype(int)
st["pid"] = st["new"].cumsum()
summ = st.groupby("pid").agg(start=("frame", "min"), end=("frame", "max"), spread=("spread", "mean"))
summ["dur"] = summ["end"] - summ["start"]
saved = pd.read_csv(NBA / "possessions_summary.csv")
assert len(summ) == len(saved)
assert (summ["start"].values == saved["start_frame"].values).all()
assert (summ["dur"].values == saved["duration_frames"].values).all()
d = saved["duration_frames"]
out["possessions"] = dict(
    n=len(saved), zero_len=int((d == 0).sum()), mean_frames=d.mean(), median_frames=float(d.median()),
    lt_1s=int((d < 30).sum()), ge_1s=int((d >= 30).sum()), ge_3s=int((d >= 90).sum()),
    longest_frames=int(d.max()), longest_sec=float(saved["duration_sec"].max()),
    longest_id=int(saved.loc[d.idxmax(), "possession_id"]),
    mean_spread_px=saved["avg_spread"].mean(),
    frames_scored=len(st), breaks=int(st["new"].sum()),
    breaks_gap_only=int((gap_trig & ~sp_trig).sum()), breaks_spread_only=int((sp_trig & ~gap_trig).sum()),
    breaks_both=int((gap_trig & sp_trig).sum()),
    mean_spread_change_abs=st["dsp"].abs().iloc[1:].mean(),
    median_spread_change_abs=float(st["dsp"].abs().iloc[1:].median()),
)
# id 0 is the opening segment; every later segment starts at a break
assert out["possessions"]["breaks"] + 1 == len(saved)
out["possessions"]["spread_only_share"] = out["possessions"]["breaks_spread_only"] / out["possessions"]["breaks"]
out["possessions"]["zero_len_share"] = out["possessions"]["zero_len"] / len(saved)

# ── Shots / xFG (shot_difficulty_model.py) ──
shots = pd.read_csv(NBA / "shot_difficulty_output.csv")
rule = ((shots["shot_distance_ft"] < 20) & (shots["defender_distance_ft"] > 3)).astype(int)
assert (rule == shots["make"]).all()
cand = conf["frame"].unique()[::20]
n_cand = len(cand)
y, p = shots["make"].values, shots["xFG"].values
order = np.argsort(p); ranks = np.empty(len(p)); ranks[order] = np.arange(1, len(p) + 1)
npos, nneg = y.sum(), len(y) - y.sum()
auc = (ranks[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg)
out["shots"] = dict(
    n=len(shots), candidate_frames=n_cand, makes=int(y.sum()), make_rate=y.mean(), mean_xfg=p.mean(),
    auc_in_sample=auc, acc_at_05=((p > 0.5).astype(int) == y).mean(),
    mean_dist=shots["shot_distance_ft"].mean(), median_dist=shots["shot_distance_ft"].median(),
    max_dist=shots["shot_distance_ft"].max(), min_dist=shots["shot_distance_ft"].min(),
    mean_def=shots["defender_distance_ft"].mean(), share_dist_lt20=(shots["shot_distance_ft"] < 20).mean(),
    share_def_le3=(shots["defender_distance_ft"] <= 3).mean(), n_def_le3=int((shots["defender_distance_ft"] <= 3).sum()),
    mean_xfg_make=p[y == 1].mean(), mean_xfg_miss=p[y == 0].mean(),
    theoretical_max_dist=float(np.hypot(960, 1050) / 1920 * 50),
    dropped_lt2=n_cand - len(shots),
)

# ── Zones (heatmap_generator.py, k = 6, unseeded) ──
z = pd.read_csv(NBA / "movement_zone_summary.csv")
assert z["x_norm_count"].sum() == len(conf)
out["zones"] = z[["zone", "x_norm_mean", "y_norm_mean", "x_norm_count", "x_norm_std", "y_norm_std"]].to_dict("records")

# ── game7 (WIP pipeline) ──
g7p = pd.read_csv(REPO / "game7/possessions.csv")
g7f = pd.read_csv(REPO / "game7/features.csv")
g7d = pd.read_csv(REPO / "game7/player_detections.csv")
out["game7"] = dict(possessions=len(g7p), dur_min=int(g7p["duration"].min()), dur_max=int(g7p["duration"].max()),
                    neg_inf_accel=int(np.isinf(g7p["avg_acceleration"]).sum()),
                    feature_rows=len(g7f), fast_share=(g7f["speed"] > 4.0).mean(), detections=len(g7d),
                    det_frames=int(g7d["frame"].nunique()))

# ── Figure 1: confidence + detections over time ──
t_min = lambda fr: (fr - f0) / 29.97 / 60
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.55), gridspec_kw=dict(wspace=0.3, width_ratios=[1, 1.55]))
bins = np.linspace(0.25, 1.0, 31)
a1.hist(det["conf"], bins=bins, color=BLUE, rwidth=0.86)
a1.axvline(0.6, color=INK, lw=0.8, ls=(0, (3, 2)))
a1.text(0.615, a1.get_ylim()[1] * 0.92, "0.6 threshold", fontsize=6.8, color=INK, va="top")
a1.set(xlabel="Detection confidence", ylabel="Detections", xlim=(0.25, 1.0))
a1.yaxis.set_major_formatter(num())
a1.set_title("Confidence of 236,658 person boxes")
full = pd.Series(0, index=np.arange(f0, f1 + 1))
pf_all = full.add(per_frame_all, fill_value=0)
pf_conf = full.add(per_frame_conf, fill_value=0)
roll_all = pf_all.rolling(300, center=True, min_periods=1).mean()
roll_conf = pf_conf.rolling(300, center=True, min_periods=1).mean()
a2.plot(t_min(roll_all.index), roll_all.values, color=GREY, lw=1.1)
a2.plot(t_min(roll_conf.index), roll_conf.values, color=BLUE, lw=1.3)
label_end(a2, t_min(roll_all.index[-1]), roll_all.values[-1], "all boxes")
label_end(a2, t_min(roll_conf.index[-1]), roll_conf.values[-1], "conf > 0.6")
a2.set(xlabel="Minutes into the analysed clip", ylabel="Boxes per frame (10-s mean)", ylim=(0, None))
a2.set_xlim(0, t_min(f1) + 2.2)
a2.set_title("People detected per frame")
save(fig, FIG / "detections.svg")

# ── Figure 2: screen-space density of confident detections + k-means centroids ──
xn = conf["cx"] / 1920 * 50; yn = (1 - conf["cy"] / 1080) * 47
fig, ax = plt.subplots(figsize=(COL_W, 3.0))
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("blue_seq", ["#ffffff", "#cdd6fe", "#7d93fc", BLUE, "#0b2499"])
hb = ax.hexbin(xn, yn, gridsize=(46, 22), extent=(0, 50, 0, 47), cmap=cmap, mincnt=1, linewidths=0.2, edgecolors="white")
cb = fig.colorbar(hb, ax=ax, pad=0.015, fraction=0.04)
cb.set_label("Confident detections per cell", color=MUTED, fontsize=7)
cb.outline.set_visible(False); cb.ax.tick_params(labelsize=6.5, colors=MUTED, length=0)
for r in out["zones"]:
    ax.scatter(r["x_norm_mean"], r["y_norm_mean"], s=46, facecolor="white", edgecolor=INK, lw=1, zorder=3)
    ax.annotate(f"Z{int(r['zone']) + 1}  {int(r['x_norm_count']):,}", (r["x_norm_mean"], r["y_norm_mean"]),
                xytext=(6, 5), textcoords="offset points", fontsize=6.8, color=INK, zorder=4,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
hx, hy = 960 / 1920 * 50, (1 - 1050 / 1080) * 47
ax.scatter([hx], [hy], marker="x", s=36, color=ORANGE, lw=1.4, zorder=4)
ax.annotate("assumed hoop, pixel (960, 1050)", (hx, hy), xytext=(8, 5), textcoords="offset points", fontsize=6.8, color=INK)
ax.set(xlim=(0, 50), ylim=(0, 47), xlabel="Horizontal screen position, rescaled to 0–50", ylabel="Vertical screen position, rescaled to 0–47")
ax.set_aspect(1080 / 1920 * 50 / 47)
ax.grid(False)
save(fig, FIG / "screen_density.svg")

# ── Figure 3: possession lengths + what triggered each break ──
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.45), gridspec_kw=dict(wspace=0.38, width_ratios=[1.45, 1]))
edges = [0, 1, 5, 10, 30, 60, 90, 300]
labels = ["0", "1–4", "5–9", "10–29", "30–59", "60–89", "90+"]
counts = [int(((d >= lo) & (d < hi)).sum()) for lo, hi in zip(edges[:-1], edges[1:])]
assert sum(counts) == len(d)
out["possessions"]["length_bins"] = dict(zip(labels, counts))
a1.bar(labels, counts, color=[ORANGE] + [BLUE] * 6, width=0.72)
for i, c in enumerate(counts):
    a1.text(i, c + 25, f"{c:,}", ha="center", fontsize=6.8, color=INK)
a1.set(xlabel="Length in frames (30 frames ≈ 1 s)", ylabel="Segments")
a1.yaxis.set_major_formatter(num())
a1.set_title("3,352 segments by length")
a1.tick_params(axis="x", colors=INK)
pb = out["possessions"]
names = ["Spread jump only", "Time gap only", "Both"]
vals = [pb["breaks_spread_only"], pb["breaks_gap_only"], pb["breaks_both"]]
a2.barh(names[::-1], vals[::-1], color=BLUE, height=0.56)
for yy, v in enumerate(vals[::-1]):
    a2.text(v + 30, yy, f"{v:,}", va="center", fontsize=6.8, color=INK)
a2.set_xlim(0, max(vals) * 1.25)
a2.grid(axis="x", color=GRID, lw=0.5); a2.grid(axis="y", visible=False)
a2.tick_params(axis="y", colors=INK)
a2.xaxis.set_major_formatter(num())
a2.set_xlabel("Segment breaks")
a2.set_title("What started a new segment")
save(fig, FIG / "possessions.svg")

# ── Figure 4: the simulated label and the model that learns it ──
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.75), gridspec_kw=dict(wspace=0.32, width_ratios=[1.25, 1]))
m = shots["make"] == 1
a1.scatter(shots.loc[~m, "shot_distance_ft"], shots.loc[~m, "defender_distance_ft"], s=9, color=ORANGE,
           alpha=0.75, lw=0, label=f"label 0 ({(~m).sum():,})")
a1.scatter(shots.loc[m, "shot_distance_ft"], shots.loc[m, "defender_distance_ft"], s=9, color=BLUE,
           alpha=0.75, lw=0, label=f"label 1 ({m.sum():,})")
a1.axvline(20, color=INK, lw=0.7, ls=(0, (3, 2))); a1.axhline(3, color=INK, lw=0.7, ls=(0, (3, 2)))
a1.text(19.4, a1.get_ylim()[1] if False else 34.5, "distance < 20", ha="right", fontsize=6.6, color=INK)
a1.text(36.5, 3.6, "defender > 3", ha="right", fontsize=6.6, color=INK)
a1.set(xlabel="Shot distance proxy (“ft”)", ylabel="Nearest-person distance (“ft”)", xlim=(0, 37), ylim=(0, 36))
a1.legend(loc="upper left", handletextpad=0.2, markerscale=1.6, borderaxespad=0.2)
a1.set_title("The “make” label is a rule")
a1.grid(axis="x", color=GRID, lw=0.5)
bins = np.linspace(0, 1, 21)
a2.hist(p[y == 0], bins=bins, color=ORANGE, alpha=0.9, rwidth=0.86, label="label 0")
a2.hist(p[y == 1], bins=bins, color=BLUE, alpha=0.9, rwidth=0.86, label="label 1")
a2.set(xlabel="Model xFG", ylabel="Frames")
a2.legend(loc="upper center", handlelength=1.0)
a2.set_title(f"xFG separates its own labels (AUC {auc:.3f})")
save(fig, FIG / "xfg.svg")

json.dump(out, open(HERE / "derived.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in out.items() if k != "zones"}, indent=1, default=float))
