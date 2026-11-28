"""Figures for the Faders technical brief.

The DSP maths is re-implemented here line for line from the repository's
C and Swift sources (nothing in ~/Documents/faders is compiled or run):
  - VolumeCurve.gain(forLevel:)  FadersKit/Sources/FadersKit/Model/AppSetting.swift
  - fd_gain_process ramp         FadersKit/Sources/FadersDSP/gain.c (ramp_frames = sample_rate * 0.010)
  - fd_soft_limit                FadersKit/Sources/FadersDSP/gain.c (knee 0.9, tanh above)
Run:
  cd reports-src/faders && PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg \
    uv run --quiet --python 3.12 --with matplotlib --with numpy python charts.py
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from chartstyle import *  # noqa: E402,F403

FIG = HERE / "fig"; FIG.mkdir(exist_ok=True)
WORK = HERE / "_work"; WORK.mkdir(exist_ok=True)
f32 = np.float32
out = {}


def gain_for_level(level):          # VolumeCurve.gain(forLevel:)
    l = min(max(level, 0.0), 2.0)
    return l ** 3 if l <= 1 else l


def soft_limit(x):                  # fd_soft_limit, in float32
    x = f32(x); a = abs(x); knee = f32(0.9)
    if a <= knee:
        return x
    head = f32(1.0) - knee
    y = knee + head * f32(np.tanh((a - knee) / head))
    return f32(np.copysign(min(y, f32(1.0)), x))


# The self-test boosts a 0.7-amplitude tone to 200%: input to the limiter is 1.4.
peak = float(soft_limit(f32(0.7) * f32(2.0)))
out["limiter_peak_for_1p4"] = peak
out["logged_source_peak"] = 0.99999094   # .superpowers/sdd/.../progress.md, run on b03d268

# 10 ms ramp at 48 kHz, gain 1.0 -> 0.25, as fd_gain_process steps it per frame.
SR = 48_000; ramp_frames = int(SR * 0.010)
out["ramp_frames_48k"] = ramp_frames
pre, n = 120, 1300
t = np.arange(-pre, n - pre)
g = np.empty(len(t), dtype=f32)
cur, inc = f32(1.0), f32((0.25 - 1.0) / ramp_frames); left = ramp_frames
for i, k in enumerate(t):
    if k < 0:
        g[i] = 1.0; continue
    if left:
        cur = f32(cur + inc); left -= 1
        if left == 0:
            cur = f32(0.25)
    g[i] = cur
x = 0.7 * np.sin(2 * np.pi * 440 * t / SR)
y = x * g

fig, axs = plt.subplots(1, 3, figsize=(COL_W, 2.05), gridspec_kw=dict(width_ratios=[1, 1.35, 1]))
# (a) slider level -> gain
ax = axs[0]
lv = np.linspace(0, 2, 401)
ax.plot(lv * 100, [gain_for_level(v) for v in lv], color=BLUE)
ax.plot([0, 200], [0, 2], color=GREY, lw=0.8, ls="--")
ax.axvspan(100, 200, color=WASH, zorder=0)
ax.set_xlim(0, 200); ax.set_ylim(0, 2.05)
ax.set_xticks([0, 50, 100, 150, 200]); ax.set_xticklabels(["0", "50", "100", "150", "200%"])
ax.set_title("(a) Slider to gain")
ax.set_ylabel("Linear gain")
ax.text(20, 0.22, "level³", fontsize=6.6, color=INK)
ax.text(104, 1.78, "boost,\nlinear", fontsize=6.6, color=INK, va="top")
# (b) ramp
ax = axs[1]
ms = t / SR * 1000
ax.plot(ms, y, color=BLUE, lw=0.7)
ax.plot(ms, 0.7 * g, color=ORANGE, lw=1.1)
ax.plot(ms, -0.7 * g, color=ORANGE, lw=1.1)
ax.axvspan(0, 10, color=WASH, zorder=0)
ax.set_xlim(ms[0], ms[-1]); ax.set_ylim(-0.8, 0.95)
ax.set_title("(b) Gain change, 1.0 to 0.25")
ax.set_xlabel("Milliseconds after the change")
ax.text(5, 0.82, "10 ms = 480 frames", ha="center", fontsize=6.3, color=MUTED)
ax.grid(False)
# (c) limiter
ax = axs[2]
xi = np.linspace(0, 2, 401)
ax.plot(xi, xi, color=GREY, lw=0.8, ls="--")
ax.plot(xi, [float(soft_limit(v)) for v in xi], color=BLUE)
ax.axvline(0.9, color=MUTED, lw=0.5, ls=":")
ax.scatter([1.4], [peak], s=14, color=ORANGE, zorder=5)
ax.annotate("self-test input 1.4\nout 0.99999", (1.4, peak), xytext=(-16, -34), textcoords="offset points",
            fontsize=6.3, color=INK, ha="left")
ax.text(0.86, 1.62, "knee 0.9", fontsize=6.3, color=MUTED, ha="right")
ax.set_xlim(0, 2); ax.set_ylim(0, 2.05)
ax.set_title("(c) Soft limiter")
ax.set_xlabel("|input| after gain")
fig.tight_layout(w_pad=1.6)
fig.savefig(FIG / "dsp.png", dpi=220)
save(fig, FIG / "dsp.svg")

(WORK / "derived.json").write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=1))
