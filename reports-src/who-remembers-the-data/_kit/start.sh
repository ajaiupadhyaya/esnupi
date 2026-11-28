#!/usr/bin/env bash
# Start the run detached from the ssh session (it survives a dropped connection).
#   bash ~/lookahead/start.sh                      # grant time read from authorized_keys
#   GRANT_EPOCH=1764100000 bash ~/lookahead/start.sh   # or give it explicitly
# Watch:  tail -F ~/lookahead/out/logs/run.log      Status:  cat ~/lookahead/out/status.json
KIT=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$KIT/out/logs"
if pgrep -f "$KIT/run_node.sh" >/dev/null 2>&1; then echo "already running"; exit 0; fi
if command -v setsid >/dev/null 2>&1; then
  setsid nohup bash "$KIT/run_node.sh" >>"$KIT/out/logs/stdout.log" 2>&1 < /dev/null &
else
  nohup bash "$KIT/run_node.sh" >>"$KIT/out/logs/stdout.log" 2>&1 < /dev/null &
fi
sleep 3
tail -n 20 "$KIT/out/logs/run.log" 2>/dev/null
echo "started; tail -F $KIT/out/logs/run.log"
