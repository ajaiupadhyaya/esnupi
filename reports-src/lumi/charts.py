"""Worked examples for the Lumi brief: the exposure solver ported to Python.

Ported line for line (read-only) from ~/Documents/lightmeter:
  Lumi/Exposure/EVMath.swift, Lumi/Exposure/ExposureSolver.swift, Lumi/Models/ExposureState.swift,
  Lumi/Models/FilmProfile.swift (handheld rule), Lumi/Utilities/Constants.swift (cost weights),
  Lumi/Exposure/ReciprocityCalculator.swift, Lumi/CameraProfiles/cameras.json, Lumi/FilmProfiles/films.json.
Inputs are illustrative scene brightnesses, not measurements.
"""
import json, math
from pathlib import Path
REPO = Path.home() / "Documents" / "lightmeter" / "Lumi"
HERE = Path(__file__).parent
cams = {c["id"]: c for c in json.load(open(REPO / "CameraProfiles/cameras.json"))}
films = {f["id"]: f for f in json.load(open(REPO / "FilmProfiles/films.json"))}

DEAD, UNDER, OVER, SHAKE, SOFT, F_DEFAULT = 1/3, 3.0, 1.0, 3.5, 0.3, 50.0

def parse_shutter(s):
    s = s.strip().lower()
    if s == "bulb": return None
    if s.startswith("1/"): return 1 / float(s[2:])
    return float(s.rstrip('s"'))

def ev100(N, t): return math.log2(N * N / t)

def ranked(target, cam):
    aps = sorted(cam["apertures"]); sh = sorted(x for x in (parse_shutter(s) for s in cam["shutters"]) if x and x > 0)
    focal = cam.get("focalLengthMM") or F_DEFAULT
    safe = (1 / focal) * (2 if cam["shutterType"] == "leaf" else 1)
    out = []
    for i, N in enumerate(aps):
        pos = i / (len(aps) - 1) if len(aps) > 1 else 0
        soft = min(abs(pos - 0.6) / 0.6, 1) * SOFT if len(aps) > 1 else 0
        for t in sh:
            err = ev100(N, t) - target
            ex = max(abs(err) - DEAD, 0); ex = ex * (UNDER if err > 0 else OVER)
            shake = math.log2(t / safe) * (SHAKE / 2) if t > safe else 0
            out.append(dict(N=N, t=t, err=err, cost=ex + shake + soft, dev=abs(err)))
    lumi = sorted(out, key=lambda p: (round(p["cost"], 4), p["t"]))
    naive = sorted(out, key=lambda p: (round(p["dev"], 4), p["t"]))
    return lumi, naive, safe

def fmt_t(t): return f"1/{round(1/t)}" if t < 1 else f"{t:g} s"

film = films["kodak-portra-160"]; cam = cams["lubitel-universal-166"]
rows = []
for scene in [9, 10, 11, 12, 13, 14, 15]:          # measured EV100 of the scene
    target = scene + math.log2(film["iso"] / 100) - film["bias"]
    lumi, naive, safe = ranked(target, cam)
    a, b = lumi[0], naive[0]
    rows.append(dict(scene=scene, target=round(target, 2),
                     lumi=f"f/{a['N']:g} at {fmt_t(a['t'])}", lumi_err=round(a["err"], 2), lumi_handheld=a["t"] <= safe,
                     naive=f"f/{b['N']:g} at {fmt_t(b['t'])}", naive_err=round(b["err"], 2), naive_handheld=b["t"] <= safe))
for r in rows: print(r)
print("safe shutter", safe, fmt_t(safe))
# Reciprocity: Portra 160 table, measured 3 s and 10 s and 30 s
def recip(m, table):
    tb = sorted(table, key=lambda p: p["measuredSeconds"])
    if m < 1: return m
    if m <= tb[0]["measuredSeconds"]: return m
    if m >= tb[-1]["measuredSeconds"]:
        a, b = tb[-2], tb[-1]; s = (b["correctedSeconds"] - a["correctedSeconds"]) / (b["measuredSeconds"] - a["measuredSeconds"])
        return b["correctedSeconds"] + s * (m - b["measuredSeconds"])
    for a, b in zip(tb, tb[1:]):
        if a["measuredSeconds"] <= m <= b["measuredSeconds"]:
            return a["correctedSeconds"] + (m - a["measuredSeconds"]) / (b["measuredSeconds"] - a["measuredSeconds"]) * (b["correctedSeconds"] - a["correctedSeconds"])
rec = {m: round(recip(m, film["reciprocity"]), 2) for m in (0.5, 3, 10, 30)}
print("reciprocity", rec)
(HERE / "_work").mkdir(exist_ok=True)
json.dump(dict(rows=rows, safe=safe, reciprocity=rec), open(HERE / "_work/solver.json", "w"), indent=1)

# ── Lubitel meter: depth of field at the focus-scale marks ────────────────
# Ported from ~/Documents/lubitel-meter/LubitelMeter/DepthOfFieldCalculator.swift and LubitelSpecs.swift.
import sys
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa
F, C = 75.0, 0.05
def dof(d_m, N):
    d = max(d_m, 0.3) * 1000; H = F * F / (N * C) + F
    near = d * (H - F) / (H + d - 2 * F)
    far = math.inf if d >= H else d * (H - F) / (H - d)
    return near / 1000, far / 1000, H / 1000
ref = dof(3.0, 16)
print("DoF 3 m f/16:", [round(x, 2) for x in ref])
marks = [1.0, 1.5, 2.0, 3.0, 5.0, 10.0]
fig, ax = plt.subplots(figsize=(COL_W, 2.25))
ax.set_xscale("log"); CAP = 60
for k, (N, col, off) in enumerate(((8, BLUE, 0.17), (16, ORANGE, -0.17))):
    for i, m in enumerate(marks):
        n, f, H = dof(m, N)
        y = i + off
        ax.plot([n, min(f, CAP)], [y, y], color=col, lw=4.2, solid_capstyle="butt")
        if math.isinf(f):
            ax.annotate("to ∞", (CAP, y), xytext=(3, 0), textcoords="offset points", va="center", fontsize=6.5, color=INK)
        else:
            ax.annotate(f"{n:.2f}–{f:.2f} m", (f, y), xytext=(4, 0), textcoords="offset points", va="center", fontsize=6.3, color=MUTED)
ax.plot(marks, range(len(marks)), "|", color=INK, ms=9, mew=1.2)
ax.set_yticks(range(len(marks))); ax.set_yticklabels([f"Focus {m:g} m" for m in marks], color=INK)
ax.set_xlim(0.6, 110); ax.set_ylim(-0.6, len(marks) - 0.4)
ax.set_xticks([1, 2, 3, 5, 10, 20, 50]); ax.set_xticklabels(["1", "2", "3", "5", "10", "20", "50"])
ax.set_xlabel("Distance from camera, m (log scale)")
ax.grid(axis="x", color=GRID, lw=0.5); ax.grid(axis="y", visible=False)
ax.axvspan(5.0, 110, color=WASH, zorder=0)
ax.annotate("beyond LiDAR range (about 5 m)", (5.3, -0.45), fontsize=6.3, color=MUTED, va="center")
ax.plot([], [], color=BLUE, lw=4, label="f/8"); ax.plot([], [], color=ORANGE, lw=4, label="f/16")
ax.legend(loc="lower right", fontsize=7, ncol=2, bbox_to_anchor=(1.0, 0.08))
fig.savefig(HERE / "fig" / "dof.png", dpi=220)
save(fig, HERE / "fig" / "dof.svg")
