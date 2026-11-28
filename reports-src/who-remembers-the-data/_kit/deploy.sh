#!/usr/bin/env bash
# From your laptop, once your public key is on the node (see RUNBOOK, route B):
#   ./deploy.sh <ssh_user>@<public_ip> [grant_epoch]
set -eu
cd "$(dirname "$0")"
HOST=${1:?usage: ./deploy.sh user@ip [grant_epoch]}
GE=${2:-}
./make_bundle.sh
scp -o StrictHostKeyChecking=accept-new lookahead-kit.tgz "$HOST:/tmp/lookahead-kit.tgz"
ssh "$HOST" "mkdir -p ~/lookahead && tar -xzf /tmp/lookahead-kit.tgz -C ~/lookahead && ${GE:+GRANT_EPOCH=$GE }bash ~/lookahead/start.sh"
echo "now run: ./pull_results.sh $HOST"
