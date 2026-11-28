# Lookahead-bias sweep: runbook

**What this run does:** one MI355X node (8 GPUs), all $100 of Promo credits (expiring
Nov 27), about 4h10m of node time. It asks LLMs to forecast and recall 11 FRED series
from 2000 to 2026, named and anonymised. The goal is to measure how much of each model's
"forecasting" is really remembering. The design is in `ANALYSIS_PLAN.md`.

| | |
|---|---|
| Rate | $3/GPU-hr × 8 GPUs = **$24/node-hr**, so $100 buys **4h10m** |
| Lease | 4h, plus a 10-min notice if someone is queued (14 people were), so about 4h10m either way |
| Work stops | grant + **3h45m** (25 min left to copy results off) |
| Estimated queue | about 11h (MI355X, checked Nov 25 midday) |

## 0. Before you request (10 min, laptop)

1. **Read `ANALYSIS_PLAN.md` and confirm the hypothesis and kill criterion are yours.**
   Edit them now if not. After the run is too late.
2. `./selftest.sh` should end with `SELFTEST PASSED` (takes about 2 min).
3. `./make_bundle.sh` creates `lookahead-kit.tgz`, about 2 MB.

## 1. Request the node, with route A (Marshall does everything) as the default

Upload `lookahead-kit.tgz` into a Marshall session, then paste:

> I uploaded lookahead-kit.tgz. First, a question: if I give you instructions to run
> when a node is granted, will you carry them out automatically even if I'm away
> from the chat? Answer that, then request one **MI355X** Public Research node.
>
> When the node becomes active:
> 1. Copy lookahead-kit.tgz to the node and extract it into `~/lookahead`.
> 2. Run `GRANT_EPOCH=<the lease's granted_at, as Unix seconds> bash ~/lookahead/start.sh`.
> 3. Show me the last 20 lines of `~/lookahead/out/logs/run.log`.
>
> Don't start anything else on the node. The run stops itself 25 minutes before my
> credits run out. When you warn me that the lease is ending (30 min and 10 min before),
> copy `~/lookahead/out/` from the node into `/data/lookahead-results/` in my workspace
> each time and tell me how many rows each results file has. After the copy at the
> 10-minute warning, you may release the node.

**If Marshall says it won't act while you're away**, the meter starts at grant. Be
reachable around the estimated wait (Marshall shows your place in line and the
estimate), and run steps 1–3 yourself from the workspace shell pane when the node
arrives. An hour lost to an overnight grant is $24.

**Data note:** your org is fixed at tier 2. Anything copied into the workspace
(`/data/...`) that matches `*.jsonl`, `*.log` and so on is collected by National Compute.
Here that's model answers about public FRED data. If you'd rather it weren't collected,
use route B, which takes results straight to your laptop.

## 1b. Route B: your laptop drives (optional, keeps results off the workspace)

Once the node is active, ask Marshall: *"Append this public key to `~/.ssh/authorized_keys`
on the node: `<paste the output of cat ~/.ssh/id_ed25519.pub>`, then tell me the node's
ssh user, IP and the lease's granted_at as Unix seconds."* A public key isn't a secret.
If you don't have one, run `ssh-keygen -t ed25519`. Then:

```bash
./deploy.sh <ssh_user>@<ip> <granted_at_unix_seconds>
```

```bash
./pull_results.sh <ssh_user>@<ip>
```

Pass the grant time to `deploy.sh`. Adding your key changes the file the runner
otherwise uses to guess it.

## 2. The first 15 minutes: what healthy looks like

Run `tail -F ~/lookahead/out/logs/run.log` on the node, or ask Marshall to show it.

| Expect | If not |
|---|---|
| `weights + caches on … (N GiB free)` with N ≥ 900 | Under 900, the runner downloads Inkling only after phase A, which is slower but automatic |
| `image pulled in …s` | `IMAGE PULL FAILED`: see `logs/pull.log` |
| `qwen7b healthy after …s` ×4 within about 20 min | Server exited: `logs/server-qwenXb.log` (most likely the GPU split; set `PHASE_A` GPUs/TP in `config.env` and rerun `start.sh`; it resumes) |
| `[qwen72b] … req/s` progress lines | `logs/client-*.log` |
| `inkling healthy` before about +1h30 | It retries as TP4×DP2. If it still won't start, the leftover time goes to a greedy 72B pass. Nothing to do |

`cat ~/lookahead/out/status.json` gives the phase, rows so far and time left.
`start.sh` is safe to rerun at any point. It resumes and keeps the original grant time.

## 3. Expected timeline (from grant)

| Time | Event |
|---|---|
| 0:00 | Image pull and Qwen downloads (about 255 GB) start. Inkling (527 GiB) streams in behind them |
| about 0:15 | Four Qwen servers up on GPUs 7 / 6 / 4-5 / 0-3, all sweeping in parallel |
| about 0:45 | Phase A done (10,527 prompts × 5 samples × 4 models); Inkling starts on all 8 GPUs |
| about 1:00–1:30 | Inkling ready (cold kernel compiles); probe; sweep runs until 3:45 |
| 3:45 | All work stops; final `out/snapshot.tgz` and `out/DONE` |
| 3:50 | Marshall's 10-min warning: copy `out/` |
| about 4:10 | Credits hit $0 and the node is taken back automatically |

## 4. After: analysis (laptop)

Unpack the results Marshall copied, or use `results-live/` from route B:

```bash
uv run analyze.py --results results-live/results --data results-live/data --report report
```

This writes `report/summary.md` (the verdict table), `recall.png`,
`forecast_skill.png` and `memorisation_gap.png`.

## What is NOT validated until the real run

The rehearsal covers orchestration, deadlines, resume, fallback, parsing and the
statistics, against mock servers. These can only be tested on the node itself:

- vLLM `v0.31.0` ROCm on MI355X serving the Qwen2.5 models, and four containers
  sharing the node through `HIP_VISIBLE_DEVICES`.
- The Inkling AMD recipe, which National Compute itself marks *UNVALIDATED on a
  live node*.
- The node's environment: docker access, `curl`/`python3` (there's a container
  fallback), where the big disk is mounted, and Hugging Face download speed.
- Whether Inkling honours "no long reasoning". The probe checks parsing and switches
  to n=1 / 4096 tokens if needed.
- That Marshall will act on the grant while you're away.
