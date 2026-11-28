#!/usr/bin/env bash
# From your laptop: mirror the node's out/ every 2 minutes until the run marks DONE.
#   ./pull_results.sh <ssh_user>@<public_ip>
set -u
cd "$(dirname "$0")" || exit 1
HOST=${1:?usage: ./pull_results.sh user@ip}
mkdir -p results-live
while :; do
  if rsync -az --partial "$HOST:lookahead/out/" results-live/ 2>/dev/null; then
    printf '[%s] %s\n' "$(date +%H:%M:%S)" "$(cat results-live/status.json 2>/dev/null)"
    if [ -f results-live/DONE ]; then
      echo "run finished; final results in results-live/results/"
      echo "analyse: uv run analyze.py --results results-live/results --data results-live/data --report report"
      exit 0
    fi
  else
    echo "[$(date +%H:%M:%S)] node unreachable; retrying"
  fi
  sleep 120
done
