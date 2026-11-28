# Lookahead-bias sweep: results (2026-11-26)

`analyze.py` ran exactly as pre-registered in `ANALYSIS_PLAN.md`, including Amendment 1 and
the published cutoffs entered before the run. It covers 18 sweeps of 17 models, 10,527 prompts
each, and the run finished with exit code 0. Full outputs are in the National Compute workspace
at `/data/workspace/lookahead/report/`: `summary.md`, `summary.json`, `checks.md`, `recall.png`,
`forecast_skill.png` and `memorisation_gap.png`.

## Verdict

1. **The primary pre-registered test fails, so H1 is not supported for Qwen2.5-72B.** The
   statistic is D = 0.005, with a 90% CI of [−0.028, 0.035]. The greedy pass agrees: 0.006
   [−0.028, 0.039]. Before its estimated horizon (2023-10), naming the series helps
   Qwen2.5-72B no more than it does afterwards. Under the kill rule this is a complete null
   result.
2. **Four of the 16 tested models pass, and they survive Bonferroni:**
   - DeepSeek-V3 (D 0.095)
   - Kimi-K2 (D 0.393)
   - phi-4 (D 0.107)
   - Qwen3-235B (D 0.080)

   For each of these, naming the series and dates helps measurably more before the model's
   knowledge horizon than after it, which is the memorisation signature.
3. **Inkling shows by far the strongest memorisation, but it can't be tested.** Its
   horizon (2026-02) leaves only 7 post-horizon months. Before the horizon, its named
   "forecasts" have 17% of the random walk's error (R = 0.167), which is effectively recall.
   With the series masked, the error goes back to the random walk's level (1.08). After the
   horizon, its named error is worse than the random walk (1.245). D = 2.10, descriptive only.
4. **Two models are invalid because they ignored the answer format.**
   - **phi3-medium** answered in prose 100% of the time.
   - **Qwen1.5-72B** answered in prose 70% of the time.
   - In both, the parser picked up a year ("forecast for February 2013…") as the forecast for
     27–33% of parsed answers. That's why phi3-medium is 13–15× worse than the random walk.
   - Their horizons and D values carry no information. Every other model returned JSON for at
     least 97.6% of samples, with year-artefacts in at most 0.3% of parsed answers.

## Main table

| model | horizon [90% CI] | D [90% CI] | verdict |
|---|---|---|---|
| **qwen72b (primary)** | 2023-10 [2023-07, 2023-10] | 0.005 [−0.028, 0.035] | **not supported** |
| qwen72b-greedy | 2023-10 [2023-08, 2023-10] | 0.006 [−0.028, 0.039] | not supported |
| qwen32b | 2023-08 [2023-06, 2023-10] | 0.042 [−0.004, 0.078] | not supported |
| qwen14b | 2023-09 [2023-06, 2023-12] | 0.085 [0.010, 0.131] | 90% CI > 0; fails Bonferroni |
| qwen7b | 2023-04 [2022-01, 2023-09] | −0.095 [−0.135, −0.058] | reverse; fails Bonferroni |
| qwen2-72b | 2023-03 [2023-02, 2023-05] | 0.067 [0.011, 0.124] | 90% CI > 0; fails Bonferroni |
| qwen2-7b | 2023-05 [2021-12, 2023-10] | 0.356 [0.156, 0.567] | 90% CI > 0; fails Bonferroni |
| qwen15-32b | 2023-01 [2022-06, 2023-02] | 0.064 [−0.010, 0.149] | not supported |
| qwen15-72b ⚠ invalid | rejected (step < 2×) | n/a | no test |
| q3-30b | 2024-07 [2024-07, 2026-01] | 0.033 [0.006, 0.063] | 90% CI > 0; fails Bonferroni |
| **q3-235b** | 2024-07 [2024-04, 2024-08] | 0.080 [0.059, 0.101] | **supported; survives Bonferroni** |
| **deepseek-v3** | 2024-06 [2024-04, 2024-07] | 0.095 [0.075, 0.114] | **supported; survives Bonferroni** |
| deepseek-v25 | 2023-11 [2023-09, 2024-03] | 0.039 [0.002, 0.067] | 90% CI > 0; fails Bonferroni |
| **kimi-k2** | 2024-12 [2024-12, 2025-03] | 0.393 [0.345, 0.438] | **supported; survives Bonferroni** |
| **phi4** | 2024-07 [2022-02, 2024-10] | 0.107 [0.073, 0.138] | **supported; survives Bonferroni** |
| phi3-medium ⚠ invalid | 2021-07 | −0.003 [−0.021, 0.017] | not interpretable |
| olmo2-32b | 2022-04 [2022-01, 2022-09] | 0.000 [−0.057, 0.071] | not supported |
| inkling | 2026-02 [2025-09, 2026-02] | 2.104 (descriptive) | 7 post months < 12: no test |

The Bonferroni divisor is 16. It counts the greedy pass and the invalid phi3-medium, which
makes the correction slightly stricter than necessary. For every valid model, at least one sample
parsed for 100% of fn, fm and rc items. The one exception is qwen15-32b, which parsed 3537 of
3539 rc items.

## Validation checks (pre-registered, descriptive)

- **Generation order:** 1 inversion in 20 checkable pairs. Qwen2-7B's horizon (2023-05) is one
  month later than Qwen2.5-7B's (2023-04), and the two CIs overlap heavily. Every family-level
  ordering holds:
  - Qwen1.5 (2023-01) < Qwen2 (2023-03/05) < Qwen2.5 (2023-04 to 2023-10) < Qwen3 (2024-07)
  - phi-3 < phi-4
  - DeepSeek-V2.5 (2023-11) < V3 (2024-06)
- **Published cutoffs:**

  | model | published cutoff | estimated horizon | difference | result |
  |---|---|---|---|---|
  | phi-4 | 2024-06 | 2024-07 | +1 month | match |
  | OLMo-2-32B | 2023-12 | 2022-04 | −20 months | **miss** |
  | phi3-medium | 2023-10 | 2021-07 | | miss, but the run is invalid (see above) |

  By the pre-registered rule, the OLMo miss is evidence that the horizon estimate is unreliable.

## How it could be wrong (red team)

- **The horizon estimate is the weak link.** It marks where recall error doubles, and that
  can fall well before the nominal cutoff when the last months are thinly covered in the
  training data, as with OLMo. If *h* is too early, months the model knows land in the "post"
  window and inflate G_post. That biases D **towards 0**, so the positive results are
  conservative in that respect. It also means the null for Qwen2.5-72B could partly come
  from a mislocated horizon. The Qwen2.5 horizons (2023-04 to 2023-10) fall about a year
  before the release (Sep 2024), which fits this pattern.
- **The post windows are short (21–53 origin months) and fall in one regime (2023–26).**
  Block-bootstrapping over calendar years covers sampling noise, not a regime that is simply
  different.
- **Per-series D is noisy.** For several models it's driven by CPI and UNRATE. The descriptive
  table is in `summary.md`.
- **Masking may be imperfect.** Shapes like 2008 or 2020 can still be recognised after
  rescaling. That would also bias D towards 0.
- **Qwen2.5-7B's reverse result** comes from a near-zero G_pre (−0.004): the 7B gains nothing
  from names before its horizon. It doesn't survive Bonferroni and has no obvious mechanism,
  so treat it as noise until it replicates.

## Run record

- **Node:** one MI355X node from National Compute, granted 2026-11-26 at 02:54 UTC and
  released at 05:06 UTC. Cost was $48.65, and $51.35 of promo credit is left (expires Nov 28).
- **Prompt set:** md5 80baa1fb…, built from live FRED in the workspace on 2026-11-25 at
  18:00 UTC. All three runs used the same file.
- **Analysis:** `analyze.py` md5 58e0592b… and `checks.py` md5 eda633f8…, run in a venv in
  the workspace (Python 3.11, numpy, matplotlib).
- **Correction to an earlier status message:** it said 20 sweeps across 19 models. The real
  count is 18 sweeps across 17 models.
