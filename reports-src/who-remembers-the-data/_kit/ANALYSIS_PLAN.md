# Analysis plan (pre-registered before any model output exists)

Written 2026-11-25, before the node run. `analyze.py` implements exactly this. Any
change after seeing results gets recorded below under "Deviations", with a reason. If
it isn't recorded there, it didn't happen.

## Question (yours to confirm or change before the run)

When an LLM forecasts a macro/market series from a dated, named history, how much of
its accuracy comes from **remembering what actually happened** rather than forecasting?

**Working hypothesis (H1, owned by you):** for dates the model has read about, naming the
series and dates helps more than it does for dates after its knowledge horizon. The
difference is memorisation, or lookahead bias.

**Kill / null outcome:** if the pre-vs-post difference (D below) has a bootstrap 90% CI
that includes 0 for the Qwen2.5-72B model, H1 is not supported at this sample size.
That's a complete result, and it gets reported as plainly as a positive one.

## Data

- 11 FRED series, chosen to be unrevised or nearly so (NSA CPI YoY, policy and market
  rates, oil, VIX, FX, Michigan sentiment, unemployment). Snapshot hashes are in
  `data/fred_snapshot.json`.
- Forecast origins run from 2000-01 to the last complete month. 24 months of history
  are shown, and the target is the next month.
- Item kinds:
  - **fn**: named series, real dates.
  - **fm**: same numbers, identity and dates withheld, values put through a random
    positive affine map that's inverted before scoring.
  - **rc**: recall of a single month's value.
- Baselines use only data dated at or before the origin:
  - **rw**: random walk (last value).
  - **ar1**: AR(1) on first differences, OLS on an expanding window.
- Point prediction is the median of the parsed samples (n=5 for the Qwen models,
  n=3 for Inkling, 1 for greedy). An item with no parseable sample counts as a parse
  failure. Failures are reported per model and kind, never silently dropped.
- Error is |prediction - truth| / sd(monthly change of the series since 1990). That's
  a fixed per-series constant, used only to make series comparable.
- Each error is capped at 10, the same cap for models and baselines, so one stray
  parsed number (a year, say) can't dominate a mean.

## Step 1: knowledge horizon, from recall items only

For each model:

1. Take the monthly median of recall error across series.
2. Fit a single change point on log(error + 0.05) over months from 2010-01 onward:
   two segment means, at least 6 months each, minimum SSE. The change point is the
   horizon *h*.
3. Accept *h* only if the later segment's mean shows recall error at least doubling
   (a log step of at least log 2). Otherwise report "no horizon detected" and skip
   step 2's test for that model. This rule was set during the mock rehearsal, where
   a step-up-only rule accepted a horizon in pure noise, and before any real data.
4. Get a 90% CI for *h* by resampling series with replacement (1000 resamples).

The horizon is estimated from recall items only, never from the forecast items it
is later used to split, so the forecast test isn't circular.

## Step 2: memorisation gap

Windows, defined on the forecast target month:

- **pre**: target month at or before *h* − 6 months.
- **post**: origin after *h*.
- Items in between are excluded.

In each window:

- G = log(mean err_fm / mean err_fn), the gain from knowing names and dates.
- R_fn = mean err_fn / mean err_rw, the named skill against the random walk.

**Primary statistic:** D = G_pre − G_post.

Some of G is legitimate: knowing the series identity and recent regime is real
information available at time t. The post-horizon window measures that legitimate
part. D is the excess before the horizon, attributed to memorisation.

**Inference:**

- Block bootstrap: resample calendar years within each window, 2000 resamples.
- Report the 90% CI.
- H1 is supported for a model if the lower 5% bound of D is above 0.

**Multiple models:** one primary test per model, with every model reported. Read
strictly, the family-wise threshold is a lower bound above 0 at the
Bonferroni-adjusted level (α/number of models). The report shows both.

**Minimum data:** if the post window has fewer than 12 distinct origin months, D is
shown as descriptive only, with no test. This is likely for Inkling, whose horizon may
fall in 2026.

## Secondary (descriptive, no tests)

- R_fn pre vs post, and the same for fm.
- D for each series.
- D against model size across the Qwen2.5 family (same data and cutoff, different sizes).
- Greedy vs sampled 72B, if the fallback ran.

## Known threats

- **Recognisable shapes:** masking may not fully hide a series. Distinctive paths like
  the 2008 or 2020 shocks can be recognised even after rescaling. This biases D toward 0,
  so it's conservative.
- **Different regimes:** the post-horizon months (2024–26) are a different regime, and
  a single window is a small sample. Baseline-normalised errors and the bootstrap
  partly address this, but not fully.
- **Revisions:** FRED serves the latest vintage. UNRATE and UMCSENT carry small
  revisions. The other series are effectively unrevised.
- **Prompt wording:** one phrasing per kind, so wording sensitivity isn't measured.
- **Reasoning models:** Inkling may reason before answering, so a parse failure there
  isn't the same failure as for Qwen.

## Amendment 1: extra models (2026-11-26, about 04:15 UTC)

Written after the first run finished, **before any of its answers were read or
analysed**. The first run's results were only counted (rows per file), not opened.

The first run finished early, so the remaining node time runs the same 10,527 prompts
(same wording, n=5, temperature 0.7, max_tokens 48) on more open models:

| tag | model | why |
|---|---|---|
| qwen2-72b | Qwen/Qwen2-72B-Instruct | Qwen generation before 2.5 |
| q3-30b | Qwen/Qwen3-30B-A3B-Instruct-2507 | Qwen generation after 2.5 |
| q3-235b | Qwen/Qwen3-235B-A22B-Instruct-2507 | Qwen generation after 2.5, large |
| phi4 | microsoft/phi-4 | developer-published data cutoff |
| olmo2-32b | allenai/OLMo-2-0325-32B-Instruct | open training data |
| deepseek-v3 | deepseek-ai/DeepSeek-V3-0324 | large open model from another lab, if time allows |

Each model gets the same Step 1 and Step 2 analysis and its own primary test. The
Bonferroni divisor is the total number of models analysed.

**Added validation checks (descriptive, no new tests):**

- **Generation order:** estimated horizons should be ordered Qwen2 < Qwen2.5 < Qwen3-2507.
  An inversion is evidence that the Step 1 horizon estimate is unreliable.
- **Known cutoffs:** for models whose developer publishes a training-data cutoff, report
  the estimated horizon against it. The published dates are to be copied from the model
  cards into this file before the analysis is run. A miss of more than 6 months is evidence
  that the Step 1 horizon estimate is unreliable.

**Round 2** (added about 04:40 UTC, before any answers from either run were read;
same prompts and settings):

| tag | model | why |
|---|---|---|
| qwen15-72b | Qwen/Qwen1.5-72B-Chat | Qwen generation before Qwen2 |
| qwen15-32b | Qwen/Qwen1.5-32B-Chat | Qwen1.5, mid size |
| qwen2-7b | Qwen/Qwen2-7B-Instruct | Qwen2, size-matched to qwen7b |
| phi3-medium | microsoft/Phi-3-medium-4k-instruct | phi generation before phi-4; developer-published cutoff |
| deepseek-v25 | deepseek-ai/DeepSeek-V2.5-1210 | DeepSeek generation before V3 |
| kimi-k2 | moonshotai/Kimi-K2-Instruct | large open model from another lab, if time allows |

The generation-order check extends to Qwen1.5 < Qwen2 < Qwen2.5 < Qwen3-2507,
phi-3 < phi-4 and DeepSeek-V2.5 < DeepSeek-V3.

These checks are proposals by the research engineer, accepted by the owner when choosing
to add models. The owner may edit or remove them before the analysis is run.

**Published cutoffs** (copied 2026-11-26, about 15:00 UTC, before any answers were read or
analysed). Sources are the developers' own Hugging Face model cards, with the tech reports
checked as well. No third-party sources were used.

| tag | published cutoff | quote and source |
|---|---|---|
| phi4 | 2024-06 | "cutoff dates of June 2024 and earlier for publicly available data" (huggingface.co/microsoft/phi-4) |
| phi3-medium | 2023-10 | "trained on an offline dataset with cutoff date October 2023" (huggingface.co/microsoft/Phi-3-medium-4k-instruct) |
| olmo2-32b | 2023-12 | "Date cutoff: Dec. 2023." (base-model card, huggingface.co/allenai/OLMo-2-0325-32B). The Instruct card gives no date, and the mid-training data includes a Stack Exchange dump from Sep 2024 (OLMo 2 paper, Table 4). |

None of the other models has a published cutoff: all Qwen1.5/2/2.5/3, DeepSeek-V2.5/V3,
Kimi-K2 and Inkling. Their cards, linked blogs and tech reports were all checked. For those
models only the generation-order check applies.

A cutoff of month *c* is matched if the estimated horizon *h* falls in [c − 6, c + 6]. Phi-4's
statement covers public data only and its mix includes synthetic data, so a horizon later
than its cutoff would not by itself contradict the card. It is still reported as a miss
under the rule.

## Deviations

1. **Where the analysis runs.** It runs in the National Compute workspace, not on the laptop,
   because the results are there. Python 3.11 in a venv with numpy and matplotlib is used
   instead of `uv run`. The `analyze.py` code is unchanged (md5 58e0592b…).
2. **Prompt file.** The prompt set that was actually sent was rebuilt from live FRED in the
   workspace on 2026-11-25 at 18:00 UTC (md5 80baa1fb…), and it differs from the laptop's
   earlier build. All three runs used this same file, and the analysis scores against it.
3. **Sweep count.** 18 sweeps covering 17 distinct models: qwen72b-greedy is a second
   condition of qwen72b, and both Inkling and the greedy pass ran. `analyze.py` treats every
   result file as a model, so the greedy pass counts towards the Bonferroni divisor. That makes
   the correction slightly stricter than "number of models", and it is left as implemented.
4. **Results combined.** The three runs' `results/*.jsonl` files are symlinked into one
   directory. Tags are unique across runs, so no file is overwritten.

## Post-analysis notes (2026-11-26, after the run; nothing above was changed)

- **Format failures, found after the run.** phi3-medium and Qwen1.5-72B answered in prose
  instead of JSON in 100% and 70% of samples. `parse_value` then read a year in the prose as
  the value for 33% and 27% of their parsed answers. Their results are reported as invalid
  and the analysis was **not** re-run with a stricter parser. Doing so would be a
  post-results change to the pipeline. phi3-medium's file still counts towards the Bonferroni
  divisor, which makes the correction stricter.
- **Results** are written up in `RESULTS.md`.
