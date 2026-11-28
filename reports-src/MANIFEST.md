# Publications manifest

`serial` is the "No." printed on the cover and shown in the site list. `accession` is the wall-label code in the cover kicker. Both are fixed; use them exactly.

Source folders are in `~/Documents/` unless noted. All new pieces are dated **November 2026**.

## Existing (October 2026, built 29 Oct 2026; sources recovered here)

| serial | id | accession | type | source |
|---|---|---|---|---|
| 01 | private-credit-modeling | Esn-0001 | Report | privatecredit |
| 02 | gpu-depreciation-cycle | Esn-0002 | Report | gpus-substack |
| 03 | computer-vision-investment-research | Esn-0003 | Report | computervision |
| 04 | case-study-dashboard | Esn-0004 | Report | case-study |
| 05 | machine-learning-investment-research | Esn-0101 | Report | machine learning (mltrade) |
| 07 | autonomous-option-pricing-model | Esn-0103 | Report | quant-trading |

The figure SVGs for these six were not recovered (only `index.html` and `charts.py`); the published PDFs in `public/reports/` are the canonical copies.

## Research reports

| serial | id | accession | type | source | notes |
|---|---|---|---|---|---|
| 30 | delegating-to-the-machine | Esn-0005 | Report | ai-delegation | Finished paper, on SSRN (7667658) and Zenodo (DOI 10.5281/zenodo.23631272). Full paper is 396 pp: write a faithful house-style edition from `docs/paper/` (paper.qmd, sections/, _generated/, figures/), link SSRN and the DOI. |
| 29 | are-prediction-markets-sharp | Esn-0006 | Report | sharp-markets | Finished 10-pp registered report at `paper/main.pdf` (LaTeX sources in `paper/`). House-style edition, same findings. Confirmatory half lands after 2027-06-30: say so. |
| 28 | ohcamel-risk-engine | Esn-0007 | Report | OhCamel | Reactive risk engine in OCaml on Incremental + live site. Use `docs/engine.md` latency (492 µs vs 79 ms, 2026-10-30), not the README's older figure. Keep paper-desk P&L private. Link the live site if it is public. |
| 27 | federated-learning-privacy-audit | Esn-0008 | Report | glassbox | Membership inference vs federated learning + DP on PathMNIST, 8 saved figures, pre-registered. Single seed; fairness test used classes as group stand-ins: say both. |
| 26 | five-dollar-quant | Esn-0009 | Report | capitallimits | "Five Dollar Quant": institutional methods under a $5 capital constraint. Three experiments with saved results. Publish aggregates only. |
| 25 | chess-tilt | Esn-0010 | Report | chess-tilt | Exact replication (loss costs −6.9 Elo, −3.7 without look-ahead) and accuracy validation (600/600 vs Lichess). Causal phase not done: frame as replication + validation, with the planned next phase. Credit the replicated study. Do not publish `data/.salt`. |
| 24 | ohtani-effect | Esn-0011 | Report | shohei | Does Ohtani's play predict next-day returns? 1,111 games × 8 assets; saved verdict "weak and asset-specific". `final_report.md` is a placeholder: write from saved results, and add the robustness the inventory says is missing (multiple-testing, out-of-sample) from saved data where possible. |
| 23 | tidewater-nowcast | Esn-0012 | Report | GitHub `ajaiupadhyaya/tidewater` (private, not cloned locally) | Maersk volume nowcast from PortWatch + AIS. No scored forecast yet: write it as a pre-registration and data-audit report. Clone read-only into `reports-src/tidewater-nowcast/_work/` with `gh repo clone`. README has server/SSH details: never reproduce them. Bloomberg-derived data: aggregates only. |

## Notes

| serial | id | accession | type | source | notes |
|---|---|---|---|---|---|
| 22 | italy-chatgpt-ban | Esn-0104 | Note | italy-chatgpt-ban | Italy's 2023 ChatGPT ban vs Wikipedia reading; the study stopped itself after a sealed power check (MDE ~15–20%). The discipline is the story. |
| 21 | aapl-intraday-direction | Esn-0105 | Note | AAPLagent | XGBoost on 5-minute AAPL bars, 3 tuning rounds, AUC 0.49, no edge (`reports/model_proof_report.md`). Test window ~12 trading days: say so. |
| 20 | gpu-rental-prices | Esn-0106 | Note | gpu-econ-life | 35,733-row GPU rental price panel; on-demand prices moved at only 6 of 44 sampled intervals. A data note that extends report No. 02. Vendor terms restrict raw pages: aggregates only. |

## Software (technical briefs)

| serial | id | accession | type | source | notes |
|---|---|---|---|---|---|
| 19 | photoeditor | Esn-0201 | Technical brief | totallynotanopensourcelightroom | "PhotoEditor": macOS editor where film-negative conversion comes first. Swift + Metal, releases v1.1.0–v2.0.0, ~531 test markers. README photos are synthetic stand-ins: say so in captions or use UI-only shots. README version/test counts are stale: count yourself. |
| 18 | slidecheck | Esn-0202 | Technical brief | slidecheck | PowerPoint WCAG 2.1 AA / Section 508 scanner + auto-fixer, FastAPI, 279 tests, deployed on Fly.io but password-gated (do not link it). Built for a university instructor: no family detail. |
| 17 | floodlit | Esn-0203 | Technical brief | worldcup | "Floodlit" World Cup tactical dashboard (Next.js + Claude + CV) plus a Dixon–Coles simulation model: out-of-sample Brier 0.532 / log-loss 0.902 on 954 matches. Include the model evaluation as a section with a calibration figure. Knockout results never ingested: say so. |
| 16 | prism-rush | Esn-0204 | Technical brief | prism-rush | iPhone rhythm arcade game, Swift + Metal at 120 Hz + Core Haptics, measured 118–120 fps on iPhone 15 Pro Max, 149 tests, screenshots in `docs/riso/`. |
| 15 | lumi | Esn-0205 | Technical brief | lightmeter (+ lubitel-meter as a related section) | "Lumi" iPhone light meter for film photographers with a physical EV engine. Site lumi-meter.vercel.app is live. Not on the App Store; the ±0.3 EV accuracy test has no recorded results: do not claim accuracy. |
| 14 | intmacro | Esn-0206 | Technical brief | intmacro | Interactive intermediate-macroeconomics textbook (Quarto), 28 simulators, live at ajaiupadhyaya.github.io/intmacro (verify). Course origin (Econ 3020): describe as a study companion he built, without reproducing course materials. |
| 13 | cadence | Esn-0207 | Technical brief | cadence | On-device SwiftUI habit / calorie tracker with a strict design system ("Control Surface"), ~10.4k lines, 72 tests, screenshots in `artifacts/`. Never shipped. |
| 12 | faders | Esn-0208 | Technical brief | faders | macOS menu-bar per-app volume control: Core Audio process taps, C DSP core, CI. README has measured idle footprint and self-test numbers. |
| 11 | linkedout | Esn-0209 | Technical brief | lunkedin | Social app for posting career setbacks ("Ls"): native SwiftUI iOS (118 unit tests) + Next.js web on Supabase, live at linkedout-silk.vercel.app, App Store builds uploaded but not released. Review screenshots in `ios-native/screenshots/app-store/candidates/` for personal info before use. Keep the tone light and professional. |
| 10 | news-dashboard | Esn-0210 | Technical brief | news-dashboard | Personal news / markets / economics dashboard, 259 commits, ~293 backend tests, deployed behind a password (do not link). Screenshots may exist at `~/terminal-*.jpeg` and `~/verify-*.jpeg`: check which belong to this project and contain no personal info. Its Quant Lab became quant-trading (report No. 07): mention the lineage briefly. |
| 09 | bernabeu | Esn-0211 | Technical brief | bernabeu-bet | Scroll-driven data story on the Bernabéu stadium financing: borrowed €1.17bn against €1.347bn spent; five figures from the brief corrected. Build in `dist/index.html`. |
| 08 | vitrine | Esn-0212 | Technical brief | vitrine | Calmer Canvas LMS dashboard as an MV3 browser extension (WXT, Preact, IndexedDB). Never open `.live-profile` (logged-in session). Not published to a store. |
| 06 | sheettalk | Esn-0213 | Technical brief | sheettalk | Edit spreadsheets in plain English with validated .xlsx output: FastAPI + Claude tool use + openpyxl, Next.js + HyperFormula. Single commit. |

## Inventory notes

Per-project inventories (what exists, where, which numbers are verified) from the 4 Nov 2026 sweep:
`/private/tmp/claude-501/-Users-ajaiupadhyaya-Documents-esnupi/4ad79408-a480-4ffe-a8c2-45897bc9dab8/scratchpad/inventory/`
- `A1-quant-research.md`: OhCamel, capitallimits, gpu-econ-life, sharp-markets
- `A2-trading-tools.md`: AAPLagent, news-dashboard
- `B-academic-ml.md`: ai-delegation, glassbox, chess-tilt, italy-chatgpt-ban, intmacro, worldcup, bernabeu-bet
- `C-software.md`: slidecheck, faders, prism-rush, vitrine, sheettalk, lunkedin (linkedout), shohei
- `D-creative-misc.md`: totallynotanopensourcelightroom, lightmeter, lubitel-meter, cadence, tidewater
