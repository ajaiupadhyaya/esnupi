## BASIS draft No. 012: SOFR moved with reserves in weeks when ON RRP was below 200 billion dollars

**Referee verdict:** `revise` — The analysis is honest and well hedged, with almost all numbers matching results.json, but one claim about the dTGA interval contradicts the results and the daily-n explanation looks wrong, so it needs a short revision.
**Run cost:** $1.42 (scout $0.10, research $0.41, write $0.55, referee $0.35) · **Lifetime:** $6.16 of $9.70
**Reproducibility:** analysis.py re-run exit `0`, figures ['low_regime.svg', 'slopes.svg', 'spread_rrp.svg']
**MDX check:** ok /home/runner/work/esnupi/esnupi/src/content/basis/012-repo-price-not-quantity.mdx

> Nothing here is published until you merge. Check the Vercel preview link on this PR, read the issue on the page, and make sure you can defend every number out loud.

### Before you merge
- [ ] Fix the dTGA interval sentence in Section 4 and the Summary bullet so they match −0.96 to 0.84, which excludes the headline slopes.
- [ ] Diff the daily index against the regression sample to find which day is dropped (probably 27 November, with no reserve mapping) and correct the stated reason for n = 1,329.
- [ ] Open both the FEDS Note and Quantocracy links and confirm the titles, dates and what each source says. Resolve the 19 versus 25 November ordering.
- [ ] Confirm the claim that thresholds, frequency, flags and lag length were fixed before running, since the repo cannot show it. Check that the 'pre-specified' wording matches your own record.
- [ ] Check how business days with missing RRPONTSYD (filled with 0) were handled, and how many there are.
- [ ] Re-run once from a clean cache to confirm every number in the draft and in the figure alt texts reproduces.
- [ ] Edit the voice where it doesn't sound like you
- [ ] Confirm the 'How this was made' paragraph is accurate

### Numbers the audit could not trace to results.json

`21` `630`

### Referee notes (after revision)

- ⚠️ **major** — results.json gives the low-RRP dTGA coefficient as −0.06 with interval −0.96 to 0.84. That interval excludes both the 2.40 reserves slope and the 1.78 TGA slope, so the sentence contradicts the draft's own numbers. The interval is wide relative to zero, but it does not reach the headline size. The level-versus-change mismatch noted in the next sentence is a separate and fair caveat.  
  > So the TGA change has no detectable incremental coefficient, but that interval is too wide to rule out an effect as large as the headline slope.  
  Fix: Say the interval (−0.96 to 0.84) is wide but excludes a weekly-change effect as large as the 1.78 bp TGA-level slope. Say the level-versus-change comparison is not like for like, so the test is weak evidence about incremental TGA effects. Make the summary bullet match.
- ⚠️ **major** — The code does not support this reason. The first daily date, 29 July 2021, maps to the week ending 4 August 2021, which is in the weekly frame. The weekly series ends on 25 November 2026, while the daily sample runs to 27 November, which maps to a week ending 2 December that has no reserve value. A missing daily TGA print would also drop a day through the `dropna`. The stated reason is therefore probably wrong.  
  > The daily regressions use 1,329, because the first day has no matched weekly reserve value.  
  Fix: Check which day is dropped by diffing `daily.index` against `dd.index`, and state the real cause.
- · **minor** — The FEDS Note URL carries the date 20261125, which is after the 19 November Quantocracy roundup that is cited as motivation for the same note. The chronology is inconsistent, and the Quantocracy page cannot have pointed to that note. Neither source was retrieved or checked in the run.  
  > [Quantocracy links, 19 November 2026](https://quantocracy.com/recent-quant-links-from-quantocracy-as-of-11192026/)  
  Fix: Confirm both links resolve and that the dates are right. If Quantocracy did not link the FEDS Note, drop it or say what it was cited for.
- · **minor** — Both sub-period low-RRP slopes (3.03 and 3.27) are above the pooled 2.40. That implies a level shift between the sub-periods that the pooled model absorbs into the slope. It is a sign of time confounding, and the draft reports it without comment as 'no sign of a change'.  
  > Before that, the low-RRP reserves slope is 3.03 bp (2.12 to 3.93) on 49 low weeks, against 0.04 bp in the high regime. All 52 weeks after it are low-RRP. There the reserves slope is 3.27 bp (1.25 to 5  
  Fix: Add a sentence noting the pooled slope sits below both sub-period slopes and what that suggests about level shifts, or add a sub-period intercept.
- · **minor** — These calendar coefficients come from the daily model, which is not pre-specified. They are reported with no standard errors or intervals and not labelled exploratory. There are only about five year-ends in the sample. results.json holds no s.e. for them.  
  > Month-ends add about 2.7 bp over ordinary days. Quarter-ends add a further 0.7 bp. Year-ends add a further 5.7 to 6.0 bp.  
  Fix: Label these as exploratory descriptives and note the small number of year-end days. Report intervals, or remove the precision.
- · **minor** — This factual claim is uncited and not in Sources.  
  > OFR's tri-party repo data is the nearest free source of haircuts.  
  Fix: Add a link to the OFR data in Sources, or soften the claim.
- · **minor** — Causal verb for an association in a regime confounded with calendar time. The same applies to the heading 'Quarter-ends do not drive it'.  
  > Low RRP shifts the level as well as the slope.  
  Fix: Use 'is associated with a higher level' and 'Dropping quarter-end weeks leaves the slope unchanged'.
- · **minor** — Ambiguous wording. It reads as 'none are independent', which is not quite the intended claim.  
  > Each of the 101 low weeks is not an independent draw.  
  Fix: Write: 'The 101 low weeks are not independent draws.'
- · **minor** — The slopes figure is not explicitly referenced in the prose, which the style guide requires. The threshold-search bootstrap used 500 resamples, and that count is not stated.  
  > ![The reserves slope is 0.04 bp per 100 billion dollars in the high-RRP regime and 2.40 bp in the low-RRP regime, and the TGA slope is 0.14 and 1.78 bp](/basis/repo-price-not-quantity/slopes.svg)  
  Fix: Add a sentence such as 'Figure 2 plots the table's first two rows'. State the 500 resamples for the threshold search.
- · **minor** — The template is followed, but there is no statement of positions or conflicts, which the guide invites ('I hold no position in…').  
  > The code, analysis and drafts were produced with Claude, Anthropic's language model, through an automated research pipeline under my direction.  
  Fix: Add a one-line statement of positions, if true.

### Likely interview questions

1. All 101 low-RRP weeks sit in five spells after November 2024, and the 26-week bootstrap interval reaches 0.45 bp. What exactly does the 2.40 bp slope identify, other than a recent period when spread and reserves both trended?
2. The pre-specified rule gives yes in levels and no in first differences. Why should we believe the levels regression is the better description, and did you consider cointegration or an error-correction form?
3. Both sub-period slopes, 3.03 pre-QT and 3.27 post-QT, exceed the pooled 2.40. What does that say about level shifts, and what happens with a sub-period intercept?
4. Your threshold search returns 425 billion with a bootstrap interval covering the entire 50 to 800 grid. Why keep 200 billion as the headline, and what stops this being a smooth nonlinearity rather than a regime?
5. Reserves and the TGA correlate at −0.89, and the joint model uses a level against a weekly change. How would you actually separate scarcity from dealer balance-sheet limits, and what did the haircut motivation add to the analysis?

### The question

**Since mid-2021, how many basis points does SOFR minus IORB rise per $100bn fall in bank reserves or rise in the Treasury General Account (TGA)? Is that slope steeper when the Fed's overnight reverse repo (ON RRP) facility is near empty?**

Claim tested: Yes if the slope is positive and the 95% interval for the low-RRP regime excludes the high-RRP slope. No if the two intervals overlap. That would mean the repo rate is not the margin that moves, which fits the Fed note's finding that haircuts barely move.

Inspired by: [FEDS Note: The Surprising Stability of Hedge Fund Repo Haircuts](https://www.federalreserve.gov/econres/notes/feds-notes/the-surprising-stability-of-hedge-fund-repo-haircuts-20261125.html), [Recent Quant Links from Quantocracy as of 11/19/2026 (When the market has no choice)](https://quantocracy.com/recent-quant-links-from-quantocracy-as-of-11192026/)

### Other topics the scout proposed

Re-run the workflow with one of these as `topic` to pursue it.

- **Does rising sector correlation improve volatility forecasts out of sample?** — Does the 20-day change in average pairwise correlation among the nine original SPDR sector ETFs improve out-of-sample forecasts of 21-day-ahead SPY realized volatility, relative to
- **Do AI-news days move real yields the way theory says?** — Is the daily change in the 10-year TIPS yield positively related to the return on an AI-exposed equity basket relative to the market since 2023, and is that relation larger than be
- **Did the 2026 oil shock pass through to breakevens less than past shocks?** — Is the beta of 5-year breakeven inflation changes on WTI changes during the 2026 Middle East supply shock lower than in 2008, 2011, 2022 and calm periods?
- **Can we detect factor decay with the data we have?** — For the published Ken French factors, what share of the decline in mean return after publication is distinguishable from zero. How many more years of data are needed to detect a 50

### Files

- Issue: `src/content/basis/012-repo-price-not-quantity.mdx`
- Figures: `public/basis/repo-price-not-quantity/`
- Code, results, notes, logs: `lab/runs/2026-12-01-repo-price-not-quantity/`
