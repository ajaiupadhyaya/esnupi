"""Figure for the PhotoEditor brief: the paper curve and the crossover problem.

The app is Swift and is not built or run here. Instead the formulas are ported
line for line from the repository (read-only):
  Sources/Film/PaperResponse.swift      softknee, paper, develop, kneeP/kneeQ, printOffsets
  Sources/Film/FilmNegativeConverter.swift   the legacy single-matrix inversion
  Sources/Film/AutoInvert.swift         Dmin/Dmax/D_low percentiles, gamma solve, EV bisection
  Tests/PrintEngineSupport.swift        FilmSim: c41Base mask and crossoverGammas test negative
Filtration (warmth/tint) is set to 0 so channel agreement is visible; the app's
house look adds a deliberate warm offset on top.
"""
import json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403
FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)

# ── PaperResponse.swift ─────────────────────────────────────────────────────
NEXTDOWN = np.nextafter(1.0, 0.0)
def softknee(x, k):
    x = np.asarray(x, float)
    out = np.where(x > 0, x / np.power(1.0 + np.power(np.maximum(x, 0), k), 1.0 / k), 0.0)
    return np.minimum(out, NEXTDOWN)
def paper(n, p, q):
    return np.minimum(1.0 - softknee(1.0 - softknee(n, p), q), NEXTDOWN)
kneeP = lambda shoulder: 64.0 * (2.0 / 64.0) ** (min(max(shoulder, 0), 100) / 100.0)
kneeQ = lambda toe: 512.0 * (24.0 / 512.0) ** (min(max(toe, 0), 100) / 100.0)
TARGET_BLACK, TARGET_MID, T_FLOOR = 0.004, 0.18, 1e-5
SHOULDER_START, HIGHLIGHT_DESAT = 0.75, 0.9
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def srgb_encode(c):
    c = np.asarray(c, float); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)
def srgb_decode(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))

def develop(t, dmin, dmax, gam, offset, p, q, sat=1.0):
    """PaperResponse.develop with zone trims, punch, fade, glow, toe chroma at 0 (Linear profile)."""
    s = [10.0 ** (gam[c] * (np.log10(max(dmin[c], 1e-4) / np.maximum(t[c], T_FLOOR)) - dmax[c]) + offset[c]) for c in range(3)]
    n = np.maximum(s[0], np.maximum(s[1], s[2]))
    ratio = [np.maximum(1 + (s[c] / n - 1) * sat, 0) for c in range(3)]
    pn = paper(n, p, q)
    w = np.minimum(smoothstep(SHOULDER_START, 1.0, pn) * HIGHLIGHT_DESAT, 1.0)
    return [pn * (ratio[c] + (1 - ratio[c]) * w) for c in range(3)]

# ── FilmSim (Tests/PrintEngineSupport.swift) ────────────────────────────────
C41_BASE = (0.55, 0.30, 0.13)
CROSS_G = (0.55, 0.62, 0.70)
def negative(L):
    L = np.clip(L, 1e-3, 1.0)
    return [C41_BASE[c] * 10.0 ** (-CROSS_G[c] * (np.log10(L) + 3.0)) for c in range(3)]

# Scene: a log-spaced grey ramp over the FilmSim scene's own range (0.002 → 0.95).
L = np.geomspace(0.002, 0.95, 4001)
L_MED = float(np.sqrt(0.002 * 0.95))              # median of the log-spaced ramp
stops = np.log2(L / L_MED)                         # stops from the frame median
T = negative(L)

# ── Legacy matrix model (FilmNegativeConverter.swift), gamma-encoded ────────
base_enc = srgb_encode(np.array(C41_BASE))         # the persisted base is display-encoded
x_enc = [srgb_encode(T[c]) for c in range(3)]
x_mid = [srgb_encode(negative(np.array([L_MED]))[c])[0] for c in range(3)]
target = float(srgb_encode(0.18))                    # median placed at middle grey, as Auto does
gain = [target / (1 - x_mid[c] / base_enc[c]) for c in range(3)]  # best single gain per channel
matrix_out = [np.clip(gain[c] - gain[c] / base_enc[c] * x_enc[c], 0, 1) for c in range(3)]

# ── Print engine with an Auto-style solve (AutoInvert.swift) ────────────────
pct = lambda a, q: np.sort(a)[int(round((len(a) - 1) * q))]
D = [np.log10(C41_BASE[c] / np.maximum(T[c], T_FLOOR)) for c in range(3)]   # sampled base = true Dmin
dmax = [pct(D[c], 0.995) for c in range(3)]
dlow = [pct(D[c], 0.005) for c in range(3)]
gam = [math.log10(TARGET_BLACK) / (dlow[c] - dmax[c]) for c in range(3)]
p, q = kneeP(40), kneeQ(30)                          # PrintSettings defaults: shoulder 40, toe 30
med_t = [C41_BASE[c] * 10 ** (-pct(D[c], 0.5)) for c in range(3)]
lo, hi = -8.0, 8.0
for _ in range(40):
    mid = (lo + hi) / 2
    off = [mid * math.log10(2)] * 3
    o = develop([np.array([v]) for v in med_t], C41_BASE, dmax, gam, off, p, q)
    if max(o[0][0], o[1][0], o[2][0]) < TARGET_MID: lo = mid
    else: hi = mid
ev = round((lo + hi) / 2 * 100) / 100
print_lin = develop(T, C41_BASE, dmax, gam, [ev * math.log10(2)] * 3, p, q)
print_out = [srgb_encode(print_lin[c]) for c in range(3)]

def spread(chs, s):
    i = int(np.argmin(np.abs(stops - s)))
    v = [chs[c][i] for c in range(3)]; return max(v) - min(v), v
nums = {"gains": gain, "gamma_print": gam, "dmax": dmax, "dlow": dlow, "print_ev": ev,
        "matrix_spread": {s: spread(matrix_out, s)[0] for s in (-4, -3, 0, 3, 4)},
        "matrix_vals": {s: spread(matrix_out, s)[1] for s in (-4, 0, 4)},
        "print_spread_max": float(max(np.max(np.abs(print_out[0] - print_out[1])), np.max(np.abs(print_out[2] - print_out[1])))),
        "paper_black_floor_toe30": float(paper(np.array([0.0]), p, q)[0]),
        "paper_at_1": {sh: float(paper(np.array([1.0]), kneeP(sh), q)[0]) for sh in (0, 40, 100)}}

# ── Figure ──────────────────────────────────────────────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(COL_W, 2.4), gridspec_kw=dict(wspace=0.45))
ax = axes[0]
n = np.linspace(0, 2.6, 600)
ax.plot(n, np.minimum(n, 1), color=GREY, lw=0.9, ls=(0, (3, 2)))
for sh, col in ((0, AQUA), (40, BLUE), (100, ORANGE)):
    ax.plot(n, paper(n, kneeP(sh), q), color=col, lw=1.3)
ax.set_xlim(0, 2.6); ax.set_ylim(0, 1.08)
ax.set_title("a · Paper shoulder"); ax.set_xlabel("Straight-line print value s"); ax.set_ylabel("Print output (linear)")
ax.annotate("hard clip", (1.9, 1.0), xytext=(0, 4), textcoords="offset points", fontsize=6.5, color=MUTED, ha="center")
ax.annotate("Shoulder 0", (0.06, 1.0), fontsize=6.5, ha="left", va="center", color=INK)
ax.annotate("40 (default)", (1.25, float(paper(np.array([1.25]), kneeP(40), q)[0])), xytext=(4, -9), textcoords="offset points", fontsize=6.5, color=INK)
ax.annotate("100", (1.7, float(paper(np.array([1.7]), kneeP(100), q)[0])), xytext=(2, -9), textcoords="offset points", fontsize=6.5, color=INK)

ax = axes[1]
ax.plot(stops, print_out[1], color=BLUE)
ax.plot(stops, matrix_out[1], color=ORANGE)
ax.set_xlim(-4.6, 4.6); ax.set_ylim(0, 1.08)
ax.axvline(0, color=GREY, lw=0.6, ls=(0, (2, 2)))
ax.set_title("b · Tone, green channel"); ax.set_xlabel("Scene stops from frame median")
ax.set_ylabel("Output (display-encoded)")
i = int(np.argmin(np.abs(stops - 1.0)))
ax.annotate("Print engine", (stops[i], print_out[1][i]), xytext=(-5, 3), textcoords="offset points", fontsize=6.5, ha="right", color=INK)
i = int(np.argmin(np.abs(stops - 2.6)))
ax.annotate("Single\nmatrix", (stops[i], matrix_out[1][i]), xytext=(0, -20), textcoords="offset points", fontsize=6.5, ha="center", color=INK)

ax = axes[2]
k = 100
ax.axhline(0, color=GREY, lw=0.6)
ax.plot(stops, k * (matrix_out[0] - matrix_out[1]), color=ORANGE)
ax.plot(stops, k * (matrix_out[2] - matrix_out[1]), color=BLUE)
ax.plot(stops, k * (print_out[0] - print_out[1]), color=AQUA, lw=1.1)
ax.set_xlim(-4.6, 4.6); ax.set_ylim(-3.3, 2.3)
ax.axvline(0, color=GREY, lw=0.6, ls=(0, (2, 2)))
ax.set_title("c · Colour cast by tone"); ax.set_xlabel("Scene stops from frame median")
ax.set_ylabel("Channel − green, % of display range")
ax.yaxis.set_major_formatter(num(0))
cb = k * (matrix_out[2] - matrix_out[1]); cr = k * (matrix_out[0] - matrix_out[1])
i = int(np.argmin(np.abs(stops + 3.0)))
ax.annotate("B − G", (stops[i], cb[i]), xytext=(0, 6), textcoords="offset points", fontsize=6.5, ha="center", color=INK)
ax.annotate("R − G", (stops[i], cr[i]), xytext=(0, -10), textcoords="offset points", fontsize=6.5, ha="center", color=INK)
ax.annotate("print engine: both 0", (-2.2, 0), xytext=(-4.4, -1.9), textcoords="data", fontsize=6.5, ha="left", va="center", color=INK,
            arrowprops=dict(arrowstyle="-", color=GREY, lw=0.6, shrinkA=2, shrinkB=1))
ax.annotate("cyan shadows", (-4.5, 2.2), fontsize=6.2, color=MUTED, va="top")
ax.annotate("warm highlights", (4.5, 2.2), fontsize=6.2, color=MUTED, va="top", ha="right")
fig.savefig(FIG / "conversion.png", dpi=220)
save(fig, FIG / "conversion.svg")
(HERE / "_work").mkdir(exist_ok=True)
json.dump(nums, open(HERE / "_work" / "numbers.json", "w"), indent=1, default=float)
print(json.dumps(nums, indent=1, default=float))
