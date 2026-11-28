"""Figures + derived numbers for the federated-learning privacy audit (glassbox).

Sources (read-only): ~/Documents/glassbox/results/<run>/phaseN_metrics.json.
Nothing is re-trained. Every figure is redrawn from the saved metrics, and the
audited epsilon lower bounds are recomputed with the project's own formula
(audit/epsilon_lb.py) and asserted equal to the saved values before drawing.

Derived here (not stored in the repo, labelled as such in the report):
  - Clopper-Pearson intervals for the H2 heterogeneity sweep (from TPR x 3,500);
  - the TPR an (eps, delta) guarantee permits at a 1% false-positive rate;
  - the audit's floor (smallest TPR that would certify eps_emp > 0) and ceiling.
"""
import json, math, sys
from pathlib import Path

import numpy as np
from scipy import stats
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

REPO = Path.home() / "Documents" / "glassbox"
RES = REPO / "results"
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
WORK = HERE / "_work"; WORK.mkdir(exist_ok=True)

P2 = json.loads((RES / "84f5d14eeae6/phase2_metrics.json").read_text())
P3 = json.loads((RES / "f35a213c3fa3/phase3_metrics.json").read_text())
P4 = json.loads((RES / "42d5f5d62e38/phase4_metrics.json").read_text())
P5 = json.loads((RES / "355a7c012c46/phase5_metrics.json").read_text())

CLASSES = ["Adipose", "Background", "Debris", "Lymphocytes", "Mucus", "Smooth muscle",
           "Normal mucosa", "Cancer stroma", "Tumour epithelium"]
CODES = ["ADI", "BACK", "DEB", "LYM", "MUC", "MUS", "NORM", "STR", "TUM"]
EPS_KEYS = ["inf", "8", "3", "1"]
EPS_LBL = ["No DP", "ε = 8", "ε = 3", "ε = 1"]
out = {}


def both(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


def cp(k, n, a=0.05):
    lo = 0.0 if k == 0 else stats.beta.ppf(a / 2, k, n - k + 1)
    hi = 1.0 if k == n else stats.beta.ppf(1 - a / 2, k + 1, n - k)
    return float(lo), float(hi)


def eps_lb(tpr, fpr, delta):
    """audit/epsilon_lb.py::epsilon_lb_from_rates, reproduced verbatim."""
    sl = lambda x: -math.inf if x <= 0 else math.log(x)
    fnr = 1.0 - tpr
    a = sl((1.0 - delta - fpr) / fnr) if fnr > 0 else math.inf
    b = sl((1.0 - delta - fnr) / fpr) if fpr > 0 else math.inf
    s = sl(tpr / fpr) if fpr > 0 else math.inf
    e = max(a, b, s)
    return max(0.0, e) if math.isfinite(e) else e


def loglog(ax, lo=3e-4):
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlim(lo, 1); ax.set_ylim(lo, 1)
    ax.plot([lo, 1], [lo, 1], color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=1)
    ax.grid(True, which="major", axis="both", color=GRID, lw=0.5)
    ax.set_xlabel("False-positive rate (log)")
    ax.set_ylabel("True-positive rate (log)")
    fmt = FuncFormatter(lambda v, _: {1e-3: "0.1%", 1e-2: "1%", 1e-1: "10%", 1: "100%"}.get(v, ""))
    ax.xaxis.set_major_formatter(fmt); ax.yaxis.set_major_formatter(fmt)
    ax.tick_params(axis="y", which="major", length=0)
    ax.tick_params(which="minor", length=0)
    for v in (1e-3, 1e-2):
        ax.axvline(v, color=MUTED, lw=0.4, ls=(0, (1, 2)), zorder=1)


def roc_line(ax, roc, color, lw=1.2, **kw):
    f, t = np.asarray(roc["fpr"]), np.asarray(roc["tpr"])
    ax.step(f, t, where="post", color=color, lw=lw, **kw)


# ═══ 1. Partitions: realised Dirichlet splits across 5 simulated hospitals ══════
H = P3["partition_histograms_by_alpha"]
cmap = LinearSegmentedColormap.from_list("w2b", ["#ffffff", "#c9d3fe", BLUE])
vmax = max(max(max(r) for r in H[a]) for a in H)
fig, axes = plt.subplots(1, 3, figsize=(COL_W, 1.62), gridspec_kw=dict(wspace=0.30))
for ax, a, ttl in zip(axes, ["100.0", "1.0", "0.1"],
                      ["α = 100 (near-even)", "α = 1 (moderate skew, main runs)", "α = 0.1 (severe skew)"]):
    m = np.array(H[a])
    ax.imshow(m, cmap=cmap, vmin=0, vmax=vmax, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v = m[i, j]
            ax.text(j, i, f"{v}", ha="center", va="center", fontsize=5.0,
                    color="white" if v > 0.55 * vmax else (MUTED if v == 0 else INK))
    ax.set_xticks(range(9)); ax.set_xticklabels(CODES, rotation=90, fontsize=5.6)
    ax.set_yticks(range(5)); ax.set_yticklabels([f"H{i+1}  {m[i].sum():,}" for i in range(5)] if ax is axes[0]
                                                else [f"{m[i].sum():,}" for i in range(5)], fontsize=5.8)
    ax.tick_params(length=0); ax.grid(False)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title(ttl, fontsize=7.2, pad=5)
both(fig, "partitions")

# ═══ 2. Attack ladder on the centralised target ═══════════════════════════════════
R2 = P2["reports"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.55), gridspec_kw=dict(wspace=0.34, width_ratios=[1.05, 1]))
loglog(a1)
roc_line(a1, P2["roc"]["loss_threshold"], GREY, lw=1.0)
roc_line(a1, P2["roc"]["lira_offline"], AQUA)
roc_line(a1, P2["roc"]["rmia"], ORANGE)
roc_line(a1, P2["roc"]["lira_online"], BLUE, lw=1.4)
a1.text(1.6e-2, 0.32, "LiRA online", color=INK, fontsize=6.6, ha="right")
a1.text(4.6e-4, 0.0085, "LiRA offline", color=INK, fontsize=6.6, ha="left", va="top")
a1.text(2.4e-2, 0.088, "RMIA", color=INK, fontsize=6.6, ha="right", va="top")
a1.text(1.2e-1, 2.6e-2, "Loss threshold", color=MUTED, fontsize=6.6, ha="left")
a1.text(4e-4, 5.2e-4, "chance", color=MUTED, fontsize=6.2, rotation=37, rotation_mode="anchor")
a1.set_title("ROC, centralised target (2,528 members)")
# budget sweep
B = P2["budget_sweep_tpr@1%"]
ks = sorted(int(k) for k in B)
for name, col, lab, dy in [("lira_online", BLUE, "LiRA online", 0), ("rmia", ORANGE, "RMIA", -4),
                            ("lira_offline", AQUA, "LiRA offline", 4)]:
    ys = [B[str(k)][name] for k in ks]
    a2.plot(ks, ys, color=col, marker="o", ms=3.2, lw=1.3)
    label_end(a2, ks[-1], ys[-1], f"{lab} {ys[-1]*100:.1f}%", dy=dy)
a2.axhline(0.01, color=GREY, lw=0.7, ls=(0, (3, 2)))
a2.text(36, 0.0125, "chance (1%)", color=MUTED, fontsize=6.2, ha="left")
a2.set_xscale("log", base=2); a2.set_xticks(ks); a2.set_xticklabels([str(k) for k in ks])
a2.tick_params(which="minor", length=0)
a2.set_xlim(1.7, 32 * 4.2)
a2.set_ylim(0, 0.26)
a2.yaxis.set_major_formatter(pct())
a2.set_xlabel("Reference models available to the attacker")
a2.set_ylabel("TPR at 1% FPR")
a2.set_title("Attack strength vs reference budget")
both(fig, "ladder")

# ═══ 3. Federation: server (A1) vs black box (A3); heterogeneity sweep ═══════════
R3 = P3["reports"]; n3 = R3["A1_server_perclient"]["tpr_at_fpr"]["0.01"]["P"]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.55), gridspec_kw=dict(wspace=0.34, width_ratios=[1.05, 1]))
loglog(a1, lo=2.5e-4)
roc_line(a1, P3["roc"]["A3_black_box_final"], ORANGE)
roc_line(a1, P3["roc"]["A1_server_perclient"], BLUE, lw=1.4)
for key, col, txt, xy in [("A1_server_perclient", BLUE, "Server (A1)", (1.6e-3, 3.0e-2)),
                          ("A3_black_box_final", ORANGE, "Black box (A3)", (2.2e-2, 6.5e-3))]:
    a1.text(*xy, txt, color=INK, fontsize=6.6, ha="left" if key.startswith("A3") else "right")
for key, col in [("A1_server_perclient", BLUE), ("A3_black_box_final", ORANGE)]:
    r = R3[key]["tpr_at_fpr"]["0.01"]
    a1.errorbar([r["achieved_fpr"]], [r["tpr"]], yerr=[[r["tpr"] - r["tpr_lo"]], [r["tpr_hi"] - r["tpr"]]],
                fmt="o", ms=3.2, color=col, ecolor=col, elinewidth=0.9, capsize=2, zorder=5)
a1.set_title(f"ROC, federated model ({n3:,} members)")
# H2
H2 = P3["H2_leakage_tpr@1%_by_alpha"]
alph = ["100.0", "1.0", "0.1"]; refs = {"100.0": 3, "1.0": 8, "0.1": 3}
h2 = {}
for i, a in enumerate(alph):
    t = H2[a]; k = int(round(t * n3)); lo, hi = cp(k, n3)
    h2[a] = dict(tpr=t, k=k, lo=lo, hi=hi, refs=refs[a])
    a2.bar(i, t, width=0.56, color=BLUE if a == "1.0" else WASH, edgecolor=BLUE, lw=0.8)
    a2.errorbar(i, t, yerr=[[t - lo], [hi - t]], color=INK, elinewidth=0.8, capsize=2.5)
    a2.text(i, hi + 0.0012, f"{t*100:.1f}%", ha="center", va="bottom", fontsize=6.8, color=INK)
a2.axhline(0.01, color=GREY, lw=0.7, ls=(0, (3, 2)))
a2.text(1.5, 0.0104, "chance", color=MUTED, fontsize=6.2, ha="center", va="bottom")
a2.set_xticks(range(3)); a2.set_xticklabels(["α = 100\nnear-even", "α = 1\nanchor", "α = 0.1\nsevere skew"])
a2.tick_params(axis="x", length=0)
a2.set_ylim(0, 0.048); a2.yaxis.set_major_formatter(pct())
a2.set_ylabel("Server (A1) TPR at 1% FPR")
a2.set_title("Leakage vs heterogeneity (H2)")
both(fig, "federation")
out["h2"] = h2

# ═══ 4. DP-SGD sweep: utility and leakage ════════════════════════════════════════
S = P4["sweep"]
acc = [S[k]["test_acc"] for k in EPS_KEYS]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.35), gridspec_kw=dict(wspace=0.34, width_ratios=[0.85, 1.15]))
x = np.arange(4)
a1.bar(x, acc, width=0.56, color=[GREY] + [BLUE] * 3)
for i, v in enumerate(acc):
    a1.text(i, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=6.8)
a1.axhline(1 / 9, color=GREY, lw=0.7, ls=(0, (3, 2)))
a1.text(3.36, 1 / 9 + 0.01, "chance", color=MUTED, fontsize=6.2, ha="left")
a1.set_xlim(-0.5, 4.05)
a1.set_xticks(x); a1.set_xticklabels(EPS_LBL); a1.tick_params(axis="x", length=0)
a1.set_ylim(0, 0.8); a1.set_ylabel("Held-out accuracy (2,472 images)")
a1.set_title("Utility")
dx = {"lira_online": -0.14, "lira_offline": 0.0, "rmia": 0.14}
for name, col, lab in [("lira_online", BLUE, "LiRA online"), ("lira_offline", AQUA, "LiRA offline"),
                       ("rmia", ORANGE, "RMIA")]:
    t = np.array([S[k]["attacks"][name]["tpr@0.01"] for k in EPS_KEYS])
    lo = np.array([S[k]["attacks"][name]["tpr_lo@0.01"] for k in EPS_KEYS])
    hi = np.array([S[k]["attacks"][name]["tpr_hi@0.01"] for k in EPS_KEYS])
    a2.errorbar(x + dx[name], t, yerr=[t - lo, hi - t], fmt="o-", ms=3.2, lw=1.1, color=col,
                elinewidth=0.8, capsize=1.8, label=lab)
fpr_ach = S["1"]["attacks"]["lira_online"]["achieved_fpr@0.01"]
a2.axhline(fpr_ach, color=GREY, lw=0.7, ls=(0, (3, 2)))
a2.text(-0.36, fpr_ach * 0.9, "chance (FPR 0.97%)", color=MUTED, fontsize=6.2, ha="left", va="top")
a2.set_yscale("log"); a2.set_ylim(4e-3, 0.4)
a2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: {0.01: "1%", 0.1: "10%"}.get(round(v, 6), "")))
a2.tick_params(which="minor", length=0)
a2.set_xticks(x); a2.set_xticklabels(EPS_LBL); a2.tick_params(axis="x", length=0)
a2.set_xlim(-0.4, 3.5)
a2.set_ylabel("TPR at 1% FPR (log)")
a2.legend(loc="upper right", handlelength=1.6, borderaxespad=0.2)
a2.set_title("Leakage, three calibrated attacks (95% CI)")
both(fig, "dp_sweep")

# ═══ 5. The audit: eps_emp vs eps_theory, and what each guarantee permits ═════════
A = P5["A_epsilon_emp_vs_theory"]; delta = P5["delta"]
for r in A:  # recompute with the project's formula and check against the saved value
    e = eps_lb(r["tpr_lo"], r["fpr_hi"], delta)
    assert abs(e - r["epsilon_emp_lb"]) < 1e-9, (e, r["epsilon_emp_lb"])
    ep = eps_lb(r["tpr_point"], max(r["achieved_fpr"], 1e-9), delta)
    assert abs(ep - r["epsilon_emp_point"]) < 1e-9
# permitted TPR at FPR = 1% under (eps, delta): min(e^eps f + delta, 1 - e^-eps (1 - delta - f))
f = 0.01
permit = []
for r in A:
    et = r["epsilon_theory_spent"]
    p = 1.0 if not math.isfinite(et) else min(math.exp(et) * f + delta, 1 - math.exp(-et) * (1 - delta - f), 1.0)
    permit.append(p)
out["permit_tpr_at_1pct"] = dict(zip(EPS_KEYS, permit))
# audit floor and ceiling at the 1%-FPR operating point
N4 = P4["challenge"]["non_members"]; P_4 = P4["challenge"]["members"]
fpr_hi = A[1]["fpr_hi"]
kmin = next(k for k in range(P_4 + 1) if cp(k, P_4)[0] > fpr_hi)
tpr_lo_all = cp(P_4, P_4)[0]
out["audit"] = dict(fpr_hi=fpr_hi, members=P_4, non_members=N4, k_min_for_positive=kmin,
                    tpr_point_min_for_positive=kmin / P_4,
                    ceiling_if_all_members_caught=eps_lb(tpr_lo_all, fpr_hi, delta),
                    tpr_lo_needed_for_eps1=math.e * fpr_hi)

fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.8), gridspec_kw=dict(wspace=0.42, width_ratios=[1.12, 1]))
rows = list(range(4))[::-1]  # top row = No DP
XMAX = 9.4
for yy, r, lbl in zip(rows, A, EPS_LBL):
    et, el, ept = r["epsilon_theory_spent"], r["epsilon_emp_lb"], r["epsilon_emp_point"]
    right = XMAX - 0.1 if not math.isfinite(et) else et
    a1.plot([el, right], [yy, yy], color="#c9d3fe", lw=5.5, solid_capstyle="butt", zorder=1)
    if math.isfinite(et):
        a1.plot(et, yy, marker="D", ms=5, color=ORANGE, zorder=4)
        a1.text(et, yy + 0.3, f"{et:.0f}" if abs(et - round(et)) < 0.01 else f"{et:.2f}",
                ha="center", va="bottom", fontsize=6.6, color=INK)
    else:
        a1.annotate("", xy=(XMAX, yy), xytext=(XMAX - 0.9, yy),
                    arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.2, mutation_scale=7))
        a1.text(XMAX - 0.45, yy + 0.3, "∞", ha="center", va="bottom", fontsize=7.4, color=INK)
    a1.plot(ept, yy, marker="o", ms=4.6, mfc="white", mec=BLUE, mew=1.0, zorder=5)
    a1.plot(el, yy, marker="o", ms=4.6, color=BLUE, zorder=6)
    a1.text(el, yy - 0.34, f"{el:.2f}", ha="center", va="top", fontsize=6.6, color=INK)
a1.set_yticks(rows); a1.set_yticklabels(EPS_LBL)
a1.set_ylim(-0.75, 3.85); a1.set_xlim(-0.75, XMAX + 0.1)
a1.grid(True, axis="x"); a1.grid(False, axis="y")
a1.tick_params(axis="y", length=0)
a1.set_xlabel("Privacy loss ε")
a1.set_title("Proven ceiling vs audited floor")
leg = [Line2D([], [], marker="D", ls="", color=ORANGE, ms=4.5, label="ε theory (proven upper bound)"),
       Line2D([], [], marker="o", ls="", color=BLUE, ms=4.5, label="ε emp (audited 95% lower bound)"),
       Line2D([], [], marker="o", ls="", mfc="white", mec=BLUE, ms=4.5, label="ε emp point estimate")]
a1.legend(handles=leg, loc="upper center", bbox_to_anchor=(0.5, -0.24), fontsize=6.1, handletextpad=0.3,
          borderaxespad=0.0, labelspacing=0.3)
# right: permitted vs achieved TPR at 1% FPR
yy = np.arange(4)[::-1]
for y0, r, p in zip(yy, A, permit):
    t, tl = r["tpr_point"], r["tpr_lo"]
    name = r["strongest_attack"]; src = S[EPS_KEYS[list(A).index(r)]]["attacks"][name]
    a2.barh(y0, p, height=0.5, color=WASH, edgecolor=ORANGE, lw=0.9, zorder=2)
    a2.errorbar(t, y0, xerr=[[t - src["tpr_lo@0.01"]], [src["tpr_hi@0.01"] - t]], fmt="o", ms=4.2,
                color=BLUE, elinewidth=0.9, capsize=2, zorder=5)
    if p < 0.5:
        a2.text(p * 1.12, y0 + 0.02, f"≤ {p*100:.1f}%", va="center", fontsize=6.6, color=INK)
    else:
        a2.text(0.9, y0 + 0.02, "no limit" if p >= 1 else f"≤ {p*100:.2f}%", va="center", ha="right",
                fontsize=6.6, color=INK)
    a2.text(t * 0.86 if t > 0.1 else t * 0.84, y0 - 0.31, f"{t*100:.1f}%", va="top",
            ha="right" if t > 0.1 else "center", fontsize=6.6, color=INK)
a2.axvline(0.01, color=GREY, lw=0.7, ls=(0, (3, 2)), zorder=1)
a2.text(0.0102, 3.62, "chance", color=MUTED, fontsize=6.2, ha="left", va="center")
a2.set_xscale("log"); a2.set_xlim(4e-3, 1.0)
a2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: {0.01: "1%", 0.1: "10%", 1: "100%"}.get(round(v, 6), "")))
a2.tick_params(which="minor", length=0)
a2.set_yticks(yy); a2.set_yticklabels([])
a2.tick_params(axis="y", length=0)
a2.grid(True, axis="x"); a2.grid(False, axis="y")
a2.set_ylim(-0.75, 3.85)
a2.set_xlabel("TPR at 1% FPR (log)")
a2.set_title("Allowed by the guarantee vs achieved")
leg2 = [plt.Rectangle((0, 0), 1, 1, fc=WASH, ec=ORANGE, lw=0.9, label="Most the (ε, δ) bound allows"),
        Line2D([], [], marker="o", ls="", color=BLUE, ms=4.2, label="Strongest attack (95% CI)")]
a2.legend(handles=leg2, loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=1, fontsize=6.1,
          handletextpad=0.4, borderaxespad=0.0, labelspacing=0.3)
both(fig, "audit")

# ═══ 6. Fairness demonstration: per-class accuracy and leakage, no DP vs eps = 3 ══
C = P5["C_fairness"]
u0 = [C["inf"]["per_class_utility"][str(i)]["accuracy"] for i in range(9)]
u3 = [C["3"]["per_class_utility"][str(i)]["accuracy"] for i in range(9)]
l0 = [C["inf"]["per_class_leakage"][str(i)]["tpr"] for i in range(9)]
l3 = [C["3"]["per_class_leakage"][str(i)]["tpr"] for i in range(9)]
nq = [C["inf"]["per_class_utility"][str(i)]["n"] for i in range(9)]
order = sorted(range(9), key=lambda i: u3[i] - u0[i])  # biggest accuracy loss first
fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.65), sharey=True,
                             gridspec_kw=dict(wspace=0.08, width_ratios=[1.25, 1]))
ys = np.arange(9)[::-1]
for y0, i in zip(ys, order):
    a1.plot([u3[i], u0[i]], [y0, y0], color="#c9d3fe", lw=2.2, zorder=1, solid_capstyle="butt")
    a1.plot(u0[i], y0, "o", color=BLUE, ms=4.2, zorder=3)
    a1.plot(u3[i], y0, "o", color=ORANGE, ms=4.2, zorder=3)
    a2.plot([l3[i], l0[i]], [y0, y0], color="#c9d3fe", lw=2.2, zorder=1, solid_capstyle="butt")
    a2.plot(l0[i], y0, "o", color=BLUE, ms=4.2, zorder=3)
    a2.plot(l3[i], y0, "o", color=ORANGE, ms=4.2, zorder=3)
a1.set_yticks(ys); a1.set_yticklabels([f"{CLASSES[i]}  ({nq[i]})" for i in order], fontsize=6.8)
a1.tick_params(axis="y", length=0)
a1.set_xlim(-0.02, 1.04); a1.xaxis.set_major_formatter(pct())
a1.grid(True, axis="x"); a1.grid(False, axis="y")
a1.set_xlabel("Accuracy on the class's challenge images")
a1.set_title("Utility by tissue class")
a2.axvline(0.01, color=GREY, lw=0.7, ls=(0, (3, 2)))
a2.set_xlim(-0.01, 0.47); a2.xaxis.set_major_formatter(pct())
a2.grid(True, axis="x"); a2.grid(False, axis="y")
a2.tick_params(axis="y", length=0)
a2.set_xlabel("Strongest attack's TPR at 1% FPR")
a2.set_title("Leakage by tissue class")
leg = [Line2D([], [], marker="o", ls="", color=BLUE, ms=4.2, label="No DP"),
       Line2D([], [], marker="o", ls="", color=ORANGE, ms=4.2, label="DP, ε = 3")]
a2.legend(handles=leg, loc="lower right", fontsize=6.4, handletextpad=0.3, borderaxespad=0.2)
a1.set_ylim(-0.6, 8.6)
both(fig, "fairness")
out["fairness_order"] = [CLASSES[i] for i in order]
out["fairness"] = {CLASSES[i]: dict(n=nq[i], acc_inf=u0[i], acc_eps3=u3[i], leak_inf=l0[i], leak_eps3=l3[i])
                   for i in range(9)}

# ═══ derived numbers used in the text ═══════════════════════════════════════════
r1 = R3["A1_server_perclient"]["tpr_at_fpr"]; r3 = R3["A3_black_box_final"]["tpr_at_fpr"]
out["h1"] = dict(a1_1=r1["0.01"]["tpr"], a3_1=r3["0.01"]["tpr"], a1_01=r1["0.001"]["tpr"], a3_01=r3["0.001"]["tpr"],
                 a1_tp_01=r1["0.001"]["tp_count"], a1_fp_01=r1["0.001"]["fp_count"],
                 a1_tp_1=r1["0.01"]["tp_count"], a3_tp_1=r3["0.01"]["tp_count"], fp_1=r1["0.01"]["fp_count"],
                 ratio_01=r1["0.001"]["tpr"] / r3["0.001"]["tpr"], ratio_1=r1["0.01"]["tpr"] / r3["0.01"]["tpr"])
out["acc_drop_pts"] = {k: (acc[0] - S[k]["test_acc"]) * 100 for k in EPS_KEYS[1:]}
out["sigma"] = {k: S[k]["noise_multiplier"] for k in EPS_KEYS}
out["spent"] = {k: S[k]["spent_epsilon"] for k in EPS_KEYS}
(WORK / "derived.json").write_text(json.dumps(out, indent=1, default=float))
print(json.dumps(out, indent=1, default=float))
