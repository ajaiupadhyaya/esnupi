"""Amendment-1 validation checks (descriptive, pre-registered in ANALYSIS_PLAN.md).
Reads report/summary.json written by analyze.py; writes report/checks.md."""
import json, sys, os

rep = sys.argv[1] if len(sys.argv) > 1 else "report"
S = json.load(open(os.path.join(rep, "summary.json")))


def mi(ym):
    y, m = map(int, ym.split("-")); return y * 12 + m - 1


def h(t):
    r = S.get(t)
    return r["horizon"] if r and r.get("horizon") and r.get("horizon_accepted") else None


GENS = [
    ("Qwen", [["qwen15-32b", "qwen15-72b"], ["qwen2-7b", "qwen2-72b"],
              ["qwen7b", "qwen14b", "qwen32b", "qwen72b"], ["q3-30b", "q3-235b"]]),
    ("phi", [["phi3-medium"], ["phi4"]]),
    ("DeepSeek", [["deepseek-v25"], ["deepseek-v3"]]),
]
CUTOFFS = {"phi4": "2024-06", "phi3-medium": "2023-10", "olmo2-32b": "2023-12"}

L = ["# Validation checks (Amendment 1)", "", "## Generation order", "",
     "A pair is an inversion when a model from an earlier generation has a strictly later accepted horizon "
     "than a model from the next generation. A model with no accepted horizon can't be checked.", ""]
tot_inv = tot_pairs = 0
for fam, gens in GENS:
    L.append(f"**{fam}**: " + " < ".join("{" + ", ".join(f"{t} {h(t) or '-'}" for t in g) + "}" for g in gens))
    for a, b in zip(gens, gens[1:]):
        for x in a:
            for y in b:
                if h(x) and h(y):
                    tot_pairs += 1
                    if mi(h(x)) > mi(h(y)):
                        tot_inv += 1
                        L.append(f"  - INVERSION: {x} {h(x)} > {y} {h(y)}")
L += ["", f"Inversions: {tot_inv} of {tot_pairs} checkable adjacent-generation pairs.", "",
      "## Published cutoffs (match if |horizon - cutoff| <= 6 months)", "",
      "| model | published | estimated horizon [90% CI] | miss (months) | result |", "|---|---|---|---|---|"]
for t, c in CUTOFFS.items():
    r = S.get(t, {})
    if not h(t):
        L.append(f"| {t} | {c} | {r.get('horizon') or 'none'} (not accepted) | n/a | can't check |")
        continue
    d = mi(h(t)) - mi(c)
    L.append(f"| {t} | {c} | {h(t)} [{r['horizon_ci'][0]}, {r['horizon_ci'][1]}] | {d:+d} | "
             f"{'match' if abs(d) <= 6 else 'MISS'} |")
L.append("")
open(os.path.join(rep, "checks.md"), "w").write("\n".join(L))
print("\n".join(L))
