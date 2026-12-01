# Does repo price, not haircut, absorb funding stress? (notes for the writer)

All numbers are in results.json (key names in backticks). Run `python analysis.py` to reproduce; it caches downloads in data/.

## Question
Since mid-2021, how many bp does SOFR minus IORB rise per $100bn fall in bank reserves, or per $100bn rise in the Treasury General Account (TGA)? Is the slope steeper when ON RRP take-up is near empty?
Pre-specified decision rule (from the scout): "Yes" if the low-RRP slope is positive and its 95% interval excludes the high-RRP slope; "No" if the intervals overlap.

## Headline
Yes, on the pre-specified rule. With weekly ON RRP below $200bn, SOFR-IORB rises 2.40 bp per $100bn fall in reserves (95% HAC CI 1.67 to 3.13, n=101 weeks). With ON RRP at or above $200bn the slope is 0.04 bp (CI -0.10 to 0.18, n=177 weeks). The difference is 2.37 bp (CI 1.62 to 3.11). For TGA the slopes are 1.78 bp (1.15 to 2.41) low-RRP versus 0.14 bp (-0.09 to 0.37) high-RRP per $100bn rise. The repo price does move at the margin when the RRP buffer is gone. This is a statement about price only; haircuts are not observed here.

## Data and sample (all free; URLs and retrieval date in `data_sources`)
- FRED CSVs (https://fred.stlouisfed.org/graph/fredgraph.csv?id=X): SOFR, IORB (starts 2021-07-29, which sets the sample start), RRPONTSYD (daily, $bn), WRESBAL (weekly average reserves, $mn), WTREGEN (weekly average TGA, $mn).
- U.S. Treasury Fiscal Data, Daily Treasury Statement operating cash balance (api.fiscaldata.treasury.gov/.../accounting/dts/operating_cash_balance). TGA closing balance, daily. The DTS changed labels in 2021-10 and 2022-04; the code stitches "Federal Reserve Account", "Treasury General Account (TGA)" and "... Closing Balance". In the newest format the balance sits in the open_today_bal field (close_today_bal is null); this was a bug I hit and fixed. Weekly average DTS TGA vs WTREGEN correlation = 0.999 (`tga_weekly_vs_dts_corr`).
- Daily sample: 2021-07-29 to 2026-11-27, n=1,330 business days (`daily_n`; 1,329 in daily regressions).
- Weekly sample (primary): weeks ending Wednesday, matching the Thursday-to-Wednesday FRED averages. 2021-08-04 to 2026-11-25, n=278 weeks. Daily SOFR-IORB and RRP are averaged over the same Thursday-Wednesday window, so all variables are contemporaneous averages.
- Regime: weekly average ON RRP < $200bn = "low". 101 low weeks (first 2024-11-06) and 177 high weeks. The low weeks form only 5 separate spells (`n_low_spells`); this is the effective sample-size problem.
- Descriptives: mean weekly SOFR-IORB is -9.3 bp in the high regime and -2.1 bp in the low regime (sd 5.5 bp in low). Reserves in the low regime range $2.85tn to $3.47tn; TGA $0.30tn to $1.01tn. Reserves and TGA correlate -0.89 within the low regime, so they are not separately identified there.

## Method
Primary (pre-specified before running; the frequency choice was forced by reserves being weekly): OLS on weekly data,
spread_bp = a + b_H*X*(1-L) + b_L*X*L + c*L + flags, with X = reserves (or TGA) in $100bn, L = 1 if ON RRP < $200bn, flags = week contains a month-end / quarter-end / mid-month coupon-settlement day (first business day on or after the 15th). Newey-West HAC, 4 lags. Reserves are reported with the sign flipped (bp per $100bn fall). Separate regressions for reserves and for TGA.
Also: the brief's joint form (reserve level plus weekly change in TGA, each interacted), a block bootstrap (moving blocks of 8 weeks, 2,000 draws) for the slope difference, and a daily version (daily TGA and RRP, weekly-average reserves mapped to the days of that week, flags for month-end, quarter-end, year-end and settlement days, HAC 10 lags).

## Main results (`primary_*`, `boot_*`, `daily_spec`, `brief_spec_reserve_level_and_dTGA`)
| spec | high-RRP slope (95% CI) | low-RRP slope (95% CI) | diff (95% CI) |
|---|---|---|---|
| Reserves, bp per $100bn fall, weekly HAC, n=278 | 0.04 (-0.10, 0.18) | 2.40 (1.67, 3.13) | 2.37 (1.62, 3.11) |
| TGA, bp per $100bn rise, weekly HAC, n=278 | 0.14 (-0.09, 0.37) | 1.78 (1.15, 2.41) | 1.64 (0.98, 2.30) |
| Reserves, block bootstrap (8 wk) | -0.22 to 0.20 | 1.55 to 3.26 | 1.48 to 3.28 |
| TGA, block bootstrap (8 wk) | -0.17 to 0.42 | 1.10 to 2.81 | 0.86 to 2.66 |
| Daily, reserves, n=1,329 (475 low days) | 0.05 (-0.06, 0.16) | 2.45 (1.87, 3.03) | 2.39 |
| Daily, TGA | 0.12 (-0.06, 0.30) | 1.85 (1.34, 2.36) | 1.73 |
Intervals do not overlap in any of these. Calendar effects in the daily model (bp, relative to ordinary days): month-end +2.7, quarter-end +0.7 on top of that, year-end +5.7 to +6.0, mid-month settlement +1.1 to +1.6.
Joint form (weekly): with reserve level and weekly change in TGA together, the low-RRP reserve-level coefficient is -2.41 (CI -3.14 to -1.68; i.e. 2.41 bp per $100bn fall) and the weekly TGA-change coefficient is -0.06 (CI -0.96 to 0.84). So once the reserve level is in the model, a TGA build adds nothing visible; TGA acts through reserves. Do not present the TGA slope as independent of the reserve slope.

## Robustness (`robustness`; all exploratory by construction)
- Threshold $100bn / $300bn / $500bn: low-regime reserve slope 2.47 / 2.35 / 2.10; high-regime slope near zero in each; difference CIs exclude zero. TGA low slope 1.70 / 1.60 / 1.49.
- Dropping weeks that contain a quarter-end (n=257): reserves 2.43 low vs 0.00 high.
- First differences of spread and reserves/TGA (n=277): reserves 1.80 (0.67, 2.92) low vs 0.38 (-0.29, 1.05) high; difference 1.42, p=0.03. Weaker and the intervals overlap slightly (0.67 < 1.05) in this specification, so on the strict overlap rule first differences are not a clean "yes". Levels are more favourable because they use the persistent variation.
- Low-regime-only regressions: reserves 2.43 (1.68, 3.18), TGA 1.78 (1.15, 2.41), n=101.
- Pre/post end of QT (QT ended 2025-12-01): before, the low-RRP reserves slope is 3.03 (2.12, 3.93; 49 low weeks) vs 0.04 high. After, all 52 weeks are low-RRP; the slope is 3.27 (1.25, 5.28) for reserves and 1.15 (-0.99, 3.28) for TGA. No sign that the slope changed when QT ended, but the post-period CI is wide.
- Longer bootstrap blocks (13 and 26 weeks): reserves difference CI 1.29 to 3.43 and 0.45 to 3.98. Still above zero but much wider at 26 weeks, which is what 5 spells should imply.
- Common support (exploratory): restricting to weeks with reserves between $2.85tn and $3.47tn (the low-regime range) leaves 101 low and 121 high-RRP weeks. At the same reserve level, the spread is 5.4 bp higher when RRP is below $200bn (CI 3.4 to 7.4). So the regime is not only a proxy for lower reserves; low RRP shifts the level as well as the slope.

## Exploratory (labelled in results.json["exploratory"])
Data-chosen threshold search (grid $50bn to $800bn, min SSR): reserves best threshold $425bn, TGA $75bn. Block-bootstrap 95% intervals are $50bn to $800bn and $50bn to $450bn, i.e. the whole grid for reserves. The threshold is weakly identified, as the scout warned. Use "ON RRP near empty" only as a descriptive regime, and do not claim $200bn is a special value. Also exploratory: all robustness checks above, longer blocks, common-support check. Only the $200bn weekly split, the weekly spec, flags and HAC lags are pre-specified.

## Limits (at least five)
1. Five low-RRP spells, 101 weeks, all after Nov 2024. HAC and 8-week block CIs likely overstate precision; the 26-week block interval (0.45 to 3.98) is the honest one.
2. Regime, reserves, bill supply and time are confounded. Low-RRP weeks are all recent; unmodelled things (bill issuance, dealer positions, Fed policy changes such as the end of QT and reserve-management purchases, tax dates) coincide. This is association, not causal.
3. Reserves and TGA are nearly collinear (-0.89 in the low regime) so the two slopes are not independent estimates.
4. No haircut, borrower-type or transaction-level data. This note shows the price moves; it does not show that haircuts do not. The link to the Fed note is by consistency only.
5. Cannot separate dealer balance-sheet limits from reserve scarcity (the brief says so too); the end-of-quarter/year-end dummies only partly capture balance-sheet effects.
6. Reserves are weekly averages; the daily model maps them to days and carries within-week information from days not yet observed, so the daily result is descriptive not predictive. Weekly flags dilute day-specific spikes.
7. SOFR-IORB is a level spread. IORB changes with policy and SOFR sits below IORB in abundance, so the level is not only scarcity. Mean is -2.1 bp even in the low regime: SOFR is still, on average, below IORB.
8. Level regressions on trending series carry spurious-regression risk; the first-difference check is weaker.
9. The sample ends 2026-11-25 weekly (daily to 2026-11-27); the data are as downloaded 2026-12-01 and FRED can revise.

## What to do next
- Daily reserves from H.4.1 components (Wednesday levels, or WALCL minus TGA minus RRP identity) to drop the weekly-average mismatch.
- Add SOFR percentile dispersion (SOFR99 - SOFR1 or the NY Fed percentile series) and tri-party/GCF rates: price dispersion is the better "margin" than the mean.
- Add bill net issuance and primary-dealer net positions (NY Fed) as controls.
- Proper haircut data: no WRDS/Bloomberg query is needed since the question is about price; a real haircut test would use OFR/Fed FR 2052a or the Fed note's hedge-fund repo data, which are not public. OFR's Repo Data (tri-party haircuts) is the nearest free source and would be the next step.

## Figures
- figures/spread_rrp.svg: "SOFR drifted up relative to IORB as ON RRP drained". Alt: Weekly SOFR minus IORB averaged -9.3 bp in 177 weeks with ON RRP at or above $200bn and -2.1 bp in 101 weeks below it.
- figures/slopes.svg: "Slope of SOFR-IORB on reserves and TGA, by ON RRP regime". Alt: Reserves slope is 0.04 bp per $100bn in the high-RRP regime and 2.40 bp in the low-RRP regime; TGA slope is 0.14 and 1.78 bp.
- figures/low_regime.svg: "Inside the low-RRP regime the spread rises as reserves fall". Alt: In the 101 low-RRP weeks reserves ranged 2.85 to 3.47 trillion dollars while the spread averaged -2.1 bp.

## Sources
- FRED series SOFR, IORB, RRPONTSYD, WRESBAL, WTREGEN: https://fred.stlouisfed.org
- U.S. Treasury Fiscal Data, Daily Treasury Statement: https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/
- Inspiring: FEDS Note, "The Surprising Stability of Hedge Fund Repo Haircuts" (Nov 2026): https://www.federalreserve.gov/econres/notes/feds-notes/the-surprising-stability-of-hedge-fund-repo-haircuts-20261125.html (not read in detail by me; cited only as motivation). Quantocracy links 11/19/2026: https://quantocracy.com/recent-quant-links-from-quantocracy-as-of-11192026/
- Methods: Newey and West (1987), Econometrica; Kunsch (1989), moving block bootstrap, Annals of Statistics; Hansen (2000), threshold regression, Econometrica.
