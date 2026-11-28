#!/usr/bin/env bash
# Rehearses the whole kit on this laptop in about 3 minutes (no GPUs, no docker):
#   1. full run against mock servers, with Inkling's TP8 start made to crash
#   2. null check: mock answers contain no memory, so no test may fire
#   3. positive control: a fake model that memorised everything up to 2023-06
#      must be detected, with its horizon recovered
set -eu
cd "$(dirname "$0")"
T=selftest; rm -rf "$T"; mkdir -p "$T"
[ -s data/prompts.jsonl ] || python3 build_dataset.py --out data

echo "1/3 mock run (about 80 s)"
MOCK=1 OUT="$PWD/$T/run" MOCK_BUDGET_S=300 MOCK_SAFETY_S=40 MOCK_CAP_S=120 \
  MOCK_INKLING_FAIL="tensor-parallel-size 8" bash run_node.sh >/dev/null 2>&1
[ -f "$T/run/DONE" ] || { echo "FAIL: run did not finish"; exit 1; }
grep -q "data-parallel-size 2" "$T/run/logs/run.log" || { echo "FAIL: no TP4xDP2 fallback"; exit 1; }
echo "   ok: $(cat "$T/run/status.json")"

echo "2/3 null check"
uv run -q analyze.py --results "$T/run/results" --data data --report "$T/null" >/dev/null
if grep -q "H1 supported" "$T/null/summary.md"; then echo "FAIL: false positive on memory-free data"; exit 1; fi
echo "   ok: no test fired on memory-free answers"

echo "3/3 positive control"
mkdir -p "$T/control"
python3 - "$T/control/memorizer.jsonl" <<'EOF'
import json, random, sys
random.seed(1); out = open(sys.argv[1], "w")
for l in open("data/prompts.jsonl"):
    it = json.loads(l); y, sd, knows = it["y_true"], it["sd_diff"], it["target_month"] <= "2023-06"
    if it["kind"] == "rc":
        v = y + random.gauss(0, (0.1 if knows else 3) * sd)
    elif it["kind"] == "fn":
        v = y + random.gauss(0, 0.3 * sd) if knows else it["rw"] + random.gauss(0, 0.5 * sd)
    else:
        v = it["affine_a"] * (it["rw"] + random.gauss(0, 0.5 * sd)) + it["affine_b"]
    out.write(json.dumps({"id": it["id"], "texts": [json.dumps({"value": v})]}) + "\n")
EOF
uv run -q analyze.py --results "$T/control" --data data --report "$T/control-report" >/dev/null
grep -q "| memorizer .*2023-06.*H1 supported" "$T/control-report/summary.md" \
  || { echo "FAIL: planted memorisation not detected"; exit 1; }
echo "   ok: planted memorisation detected, horizon 2023-06 recovered"
echo "SELFTEST PASSED (outputs in $T/)"
