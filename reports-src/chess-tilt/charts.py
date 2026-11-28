"""Figures for the chess-tilt report (esnupi Publications No. 25).

Reads saved outputs from ~/Documents/chess-tilt (read-only):
  results/conventional_2017-04.csv        Phase 1 regressions
  results/validation_api.csv              Phase 2 accuracy check (600 player-games)
  data/scramble_evals_2017-04_s15.parts/  Phase 3 engine evals at the 15 s scramble point
                                          (game_id, cp, mate only; no player identifiers)
Writes fig/<name>.svg and fig/<name>.png.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from chartstyle import *  # noqa: E402,F403

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

SRC = Path.home() / "Documents" / "chess-tilt"
FIG = Path(__file__).parent / "fig"
FIG.mkdir(exist_ok=True)
ELO = 400 / (np.log(10) * 0.25)  # rating points per score point at an even match (~695)


def out(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=220)
    save(fig, FIG / f"{name}.svg")


def minus(s):
    return s.replace("-", "−")


# ── Figure 1: the rating control decides the answer ──────────────────────────
def fig_lookahead():
    c = pd.read_csv(SRC / "results" / "conventional_2017-04.csv")
    main = c[(c.model == "main") & (c.term == "prev_loss")].set_index("rating_control")
    plc = c[c.model == "placebo"].set_index("term")

    rows_a = [
        ("No rating control", main.loc["none"], AQUA),
        ("Rating vs own monthly average\n(includes later games)", main.loc["own monthly average"], ORANGE),
        ("Rating vs previous 20 games\n(no look-ahead)", main.loc["previous 20 games (no look-ahead)"], BLUE),
    ]
    rows_b = [
        ("Loss in the previous game", plc.loc["prev_loss"], BLUE),
        ("Loss two games back", plc.loc["prev2_loss"], BLUE),
    ]

    fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 2.25), gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.95})
    for ax, rows, title in [(a, rows_a, "Effect of a loss, by rating control"),
                            (b, rows_b, "Placebo: which loss predicts?")]:
        ys = np.arange(len(rows))[::-1]
        for y, (lab, r, col) in zip(ys, rows):
            v, lo, hi = r.coef * ELO, r.ci_low * ELO, r.ci_high * ELO
            ax.barh(y, v, height=0.52, color=col)
            ax.plot([lo, hi], [y, y], color=INK, lw=0.8)
            txt = minus(f"{v:+.1f}")
            if v < 0:
                ax.annotate(txt, (lo, y), xytext=(-4, 0), textcoords="offset points", ha="right", va="center",
                            fontsize=7.5, color=INK, fontweight="bold")
            else:
                ax.annotate(txt, (hi, y), xytext=(4, 0), textcoords="offset points", ha="left", va="center",
                            fontsize=7.5, color=INK, fontweight="bold")
        ax.set_yticks(ys, [r[0] for r in rows])
        ax.axvline(0, color=INK, lw=0.7)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", visible=True)
        ax.set_title(title)
        ax.xaxis.set_major_formatter(num(0))
        ax.set_ylim(-0.6, len(rows) - 0.4)
        ax.tick_params(axis="y", length=0, labelsize=7, labelcolor=INK)
    a.set_xlim(-11, 7.5)
    a.set_xlabel("Next-game score vs forecast, in rating points")
    b.set_xlim(-7.8, 0.8)
    b.set_xlabel("Rating points (sessions of 3+ games)")
    out(fig, "lookahead")


# ── Figure 2: our accuracy vs the accuracy Lichess displays ──────────────────
def fig_validation():
    d = pd.read_csv(SRC / "results" / "validation_api.csv")
    assert len(d) == 600 and d.match_api.all() and d.match_dump.all()
    x, y = d.lichess_reported, d.ours_from_dump_evals
    diff = y - x

    fig, (a, b) = plt.subplots(1, 2, figsize=(COL_W, 2.1), gridspec_kw={"wspace": 0.32})
    a.plot([25, 100], [25, 100], color=GREY, lw=0.8, ls=(0, (3, 2)), zorder=1)
    a.scatter(x, y, s=7, color=BLUE, alpha=0.55, lw=0, zorder=2)
    a.set_xlim(25, 101)
    a.set_ylim(25, 101)
    a.set_xlabel("Accuracy shown by Lichess (rounded)")
    a.set_ylabel("Our accuracy, same moves")
    a.set_title("600 player-games, 300 games")
    a.grid(axis="x", visible=True)
    a.annotate("r = 0.9998", (30, 92), fontsize=7, color=INK)

    b.axhspan(-0.5, 0.5, color=WASH, zorder=0)
    for h in (-0.5, 0.5):
        b.axhline(h, color=BLUE, lw=0.6, ls=(0, (3, 2)), zorder=1)
    b.axhline(0, color=GREY, lw=0.6, zorder=1)
    b.scatter(x, diff, s=7, color=BLUE, alpha=0.55, lw=0, zorder=2)
    b.set_xlim(25, 101)
    b.set_ylim(-1.0, 1.0)
    b.yaxis.set_major_formatter(num(1))
    b.set_xlabel("Accuracy shown by Lichess (rounded)")
    b.set_ylabel("Ours minus Lichess")
    b.set_title("Every gap is inside the rounding band")
    b.annotate("±0.5: rounds to the same integer", (27, 0.62), fontsize=7, color=INK)
    b.annotate(f"Largest gap: {diff.abs().max():.5f}", (27, -0.80), fontsize=7, color=MUTED)
    out(fig, "validation")


# ── Figure 3: how decided the board is when the clocks run low ───────────────
def fig_scramble():
    p = SRC / "data" / "scramble_evals_2017-04_s15.parts" / "*.parquet"
    df = duckdb.sql(f"SELECT cp, mate FROM read_parquet('{p}') WHERE error IS NULL").df()
    cp = df.cp.where(df.cp.notna(), np.sign(df.mate) * 1000).clip(-1000, 1000)
    wp = 50 + 50 * (2 / (1 + np.exp(-0.00368208 * cp)) - 1)   # Lichess win%, White's view
    ahead = 50 + (wp - 50).abs()                                 # side that is ahead
    n = len(ahead)
    close = ((wp >= 35) & (wp <= 65)).mean()
    over90 = (ahead > 90).mean()
    ceiling = ((df.cp.abs() >= 1000) | df.mate.notna()).mean()
    mate = df.mate.notna().mean()
    print(f"scramble evals: n={n:,} close35-65={close:.4f} >90={over90:.4f} ceiling={ceiling:.4f} mate={mate:.4f}")

    bins = np.arange(50, 100.01, 2.5)
    h, _ = np.histogram(ahead.clip(50, 99.99), bins=bins)
    share = h / n
    fig, ax = plt.subplots(figsize=(COL_W, 2.3))
    ax.axvspan(50, 65, color=WASH, zorder=0)
    cols = [ORANGE if lo >= 90 else BLUE for lo in bins[:-1]]
    ax.bar(bins[:-1], share, width=2.3, align="edge", color=cols, zorder=2)
    ax.set_xlim(50, 100)
    ax.set_ylim(0, share.max() * 1.18)
    ax.yaxis.set_major_formatter(pct(0))
    ax.xaxis.set_major_formatter(num(0, suffix="%"))
    ax.set_xticks(np.arange(50, 101, 5))
    ax.set_xlabel("Engine's winning chance for the side that is ahead (Lichess win%, Stockfish 19 at 50,000 nodes)")
    ax.set_ylabel("Share of positions")
    ax.annotate(f"Close on the board\n(35–65%): {close:.1%}", (51, share.max() * 0.62), fontsize=7, color=INK)
    ax.annotate(f"Beyond 90%:\n{over90:.1%}", (90.3, share.max() * 0.50), fontsize=7, color=INK, ha="left", va="bottom")
    ax.annotate(f"Forced mate or ≥10 pawns\n(the win% ceiling): {ceiling:.1%}", (97.4, share.max() * 1.02),
                xytext=(-6, 0), textcoords="offset points", fontsize=7, color=INK, ha="right", va="center")
    out(fig, "scramble_eval")


if __name__ == "__main__":
    fig_lookahead()
    fig_validation()
    fig_scramble()
