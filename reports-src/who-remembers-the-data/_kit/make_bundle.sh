#!/usr/bin/env bash
# Packs what the node needs into lookahead-kit.tgz (upload this to Marshall).
set -eu
cd "$(dirname "$0")"
[ -s data/prompts.jsonl ] || python3 build_dataset.py --out data
COPYFILE_DISABLE=1 tar -czf lookahead-kit.tgz --no-xattrs --exclude='._*' \
  run_node.sh start.sh client.py common.py config.env build_dataset.py mock_server.py \
  ANALYSIS_PLAN.md data/prompts.jsonl data/meta.json data/fred_snapshot.json
echo "lookahead-kit.tgz: $(du -h lookahead-kit.tgz | cut -f1), $(wc -l < data/prompts.jsonl | tr -d ' ') prompts"
