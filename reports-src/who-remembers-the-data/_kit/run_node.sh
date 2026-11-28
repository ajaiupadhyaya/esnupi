#!/usr/bin/env bash
# Orchestrates the whole lease on one 8-GPU node. Start it with start.sh (detached).
#
#   setup    image pull + weight downloads (Qwen first, Inkling streams in behind)
#   phase A  Qwen2.5 7B/14B/32B/72B in parallel on separate GPU groups
#   phase B  Inkling on all 8 GPUs (TP8, then TP4xDP2 if TP8 will not start);
#            if it never comes up, a greedy 72B pass instead
#   always   results snapshot every 5 min; all work stops SAFETY_SECONDS before the
#            money or the lease runs out; out/DONE marks the final snapshot
#
# Safe to re-run: finished weights are kept, clients resume, the grant time is saved.
# MOCK=1 rehearses everything on a laptop against mock_server.py (no docker, no GPUs).
set -u
KIT=$(cd "$(dirname "$0")" && pwd)
. "$KIT/config.env"
MOCK=${MOCK:-0}
OUT=${OUT:-$KIT/out}
mkdir -p "$OUT/results" "$OUT/logs" "$OUT/data"
PROMPTS=$KIT/data/prompts.jsonl
META=$KIT/data/meta.json
# the exact prompt set travels with the results, so the analysis never depends on a re-fetch
cp -p "$KIT"/data/prompts.jsonl "$KIT"/data/meta.json "$OUT/data/" 2>/dev/null
RUNLOG=$OUT/logs/run.log

log() { echo "[$(date -u +%H:%M:%SZ)] $*" | tee -a "$RUNLOG"; }
now() { date +%s; }
mtime() { stat -c %Y "$1" 2>/dev/null || stat -f %m "$1"; }
hms() { local s=$1; [ "$s" -lt 0 ] && s=0; printf '%dh%02dm' $((s / 3600)) $((s % 3600 / 60)); }
min() { [ "$1" -lt "$2" ] && echo "$1" || echo "$2"; }
phase() { echo "$1" > "$OUT/.phase"; log "=== $1"; }

# ---------------------------------------------------------------- the clock ---
if [ -n "${GRANT_EPOCH:-}" ]; then T0=$GRANT_EPOCH; T0SRC="GRANT_EPOCH"
elif [ -f "$OUT/t0" ]; then T0=$(cat "$OUT/t0"); T0SRC="saved from the first start"
elif [ "$MOCK" != 1 ] && [ -f "$HOME/.ssh/authorized_keys" ] \
     && [ $(( $(now) - $(mtime "$HOME/.ssh/authorized_keys") )) -lt 21600 ]; then
  T0=$(mtime "$HOME/.ssh/authorized_keys"); T0SRC="authorized_keys mtime (key deposited at handover)"
else T0=$(now); T0SRC="now: grant time unknown, set GRANT_EPOCH if the node was granted earlier"
fi
echo "$T0" > "$OUT/t0"

BUDGET_S=$(( BUDGET_USD * 3600 / NODE_RATE_USD_HR ))
# margins (seconds): least work worth starting; how close to the stop a model may still
# start; how early Inkling weights must land; Inkling start cutoff; fallback minimum
MIN_WORK=900; M_MODEL=600; M_HEALTH=300; M_INK_WEIGHTS=1800; M_INK_START=900; MIN_FALLBACK=1200
if [ "$MOCK" = 1 ]; then              # compressed clock for the rehearsal
  BUDGET_S=${MOCK_BUDGET_S:-300}; LEASE_SECONDS=$BUDGET_S; NOTICE_SECONDS=0
  SAFETY_SECONDS=${MOCK_SAFETY_S:-40}; PHASE_A_CAP_SECONDS=${MOCK_CAP_S:-120}
  SNAPSHOT_EVERY=10; PHASE_A_START_TIMEOUT=60; INKLING_START_TIMEOUT=${MOCK_INKLING_TIMEOUT_S:-40}
  MIN_WORK=60; M_MODEL=20; M_HEALTH=10; M_INK_WEIGHTS=60; M_INK_START=30; MIN_FALLBACK=40
fi
MONEY_END=$(( T0 + BUDGET_S ))
LEASE_END=$(( T0 + LEASE_SECONDS + NOTICE_SECONDS ))
HARD_END=$(min $MONEY_END $LEASE_END)
WORK_END=$(( HARD_END - SAFETY_SECONDS ))
PHASE_A_END=$(min $(( T0 + PHASE_A_CAP_SECONDS )) $WORK_END)
RUN_PHASE_B=${RUN_PHASE_B:-1}   # 0: skip Inkling, go straight to the FALLBACK line after phase A
echo "$WORK_END" > "$OUT/work_end"

log "grant time   $(date -u -r "$T0" +%FT%TZ 2>/dev/null || date -u -d "@$T0" +%FT%TZ)  [$T0SRC]"
log "money ends   +$(hms $BUDGET_S)   (\$$BUDGET_USD at \$$NODE_RATE_USD_HR/node-hr)"
log "lease ends   +$(hms $(( LEASE_SECONDS + NOTICE_SECONDS ))) if someone is queued"
log "work stops   +$(hms $(( WORK_END - T0 ))), $(hms $(( WORK_END - $(now) ))) from now; copy out/ after that"
if [ $(( WORK_END - $(now) )) -lt "$MIN_WORK" ]; then log "under $(hms $MIN_WORK) of work left; stopping"; exit 1; fi

# ------------------------------------------------------------- the machine ---
if [ "$MOCK" = 1 ]; then
  DOCKER=":"; DATA=$OUT/mockdata; PY=python3
else
  DOCKER=docker; docker info >/dev/null 2>&1 || DOCKER="sudo -n docker"
  $DOCKER info >/dev/null 2>&1 || { log "docker unreachable as $(whoami) and via sudo -n"; exit 1; }
  [ -e /dev/kfd ] || log "WARNING: no /dev/kfd: this does not look like an AMD GPU node"
  log "GPUs: $(ls /dev/dri/renderD* 2>/dev/null | wc -l | tr -d ' ') render nodes; $(rocm-smi --showproductname 2>/dev/null | grep -m1 -i 'card series' | sed 's/.*: //')"
  # the biggest writable local filesystem holds weights and compile caches
  best=""; bestfree=0
  for d in $(df -Pk | awk 'NR>1{print $6}') "$HOME"; do
    case "$d" in /proc*|/sys*|/dev*|/run*|/boot*|/snap*) continue;; esac
    f=$(df -Pk "$d" | awk 'NR==2{print $4}')
    if [ "${f:-0}" -gt "$bestfree" ] && { [ -w "$d" ] || sudo -n true 2>/dev/null; }; then best=$d; bestfree=$f; fi
  done
  DATA=$best/lookahead-data
  [ -w "$best" ] || { sudo -n mkdir -p "$DATA" && sudo -n chown "$(id -u):$(id -g)" "$DATA"; }
  log "weights + caches on $best ($(( bestfree / 1048576 )) GiB free)"
  if command -v python3 >/dev/null 2>&1; then PY=python3
  else PY="$DOCKER run --rm --network host -v $KIT:$KIT -v $OUT:$OUT -w $KIT $HF_IMAGE python3"; fi
fi
mkdir -p "$DATA/models" "$DATA/cache"
FREE_GB=$(( $(df -Pk "$DATA" | awk 'NR==2{print $4}') / 1048576 ))

# ------------------------------------------------------------------ helpers ---
running() {   # is the server for tag still alive?
  if [ "$MOCK" = 1 ]; then kill -0 "$(cat "$OUT/.mock_$1" 2>/dev/null)" 2>/dev/null
  else [ "$($DOCKER inspect -f '{{.State.Running}}' "lk-$1" 2>/dev/null)" = true ]; fi
}
healthy() { curl -sf -m 5 "http://127.0.0.1:$1/health" >/dev/null 2>&1; }

start_server() {  # tag dir gpus port [vllm args...] ; env via SERVER_ENV
  local tag=$1 dir=$2 gpus=$3 port=$4; shift 4
  if [ "$MOCK" = 1 ]; then
    python3 "$KIT/mock_server.py" --port "$port" --model "$tag" --startup "${MOCK_STARTUP_S:-3}" \
      --args "$*" --latency "${MOCK_LATENCY:-0.02}" ${MOCK_FAIL:+--fail-if "$MOCK_FAIL"} >"$OUT/logs/server-$tag.log" 2>&1 &
    echo $! > "$OUT/.mock_$tag"; return
  fi
  $DOCKER rm -f "lk-$tag" >/dev/null 2>&1
  # shellcheck disable=SC2086
  $DOCKER run -d --name "lk-$tag" --network host --ipc=host --shm-size 32g \
    --device=/dev/kfd --device=/dev/dri --group-add video \
    --cap-add=SYS_PTRACE --security-opt seccomp=unconfined \
    -e HIP_VISIBLE_DEVICES="$gpus" -e HF_HUB_OFFLINE=1 -e PYTHONHASHSEED=0 \
    -e VLLM_CACHE_ROOT=/cache/vllm -e TRITON_CACHE_DIR=/cache/triton \
    -e AITER_JIT_DIR=/cache/aiter-jit -e CCACHE_DIR=/cache/ccache ${SERVER_ENV:-} \
    -v "$DATA/models:/models:ro" -v "$DATA/cache:/cache" \
    --entrypoint vllm "$VLLM_IMAGE" serve "/models/$dir" --served-model-name "$tag" \
    --host 0.0.0.0 --port "$port" "$@" >/dev/null
}

stop_server() {
  if [ "$MOCK" = 1 ]; then kill "$(cat "$OUT/.mock_$1" 2>/dev/null)" 2>/dev/null; return; fi
  $DOCKER logs "lk-$1" >"$OUT/logs/server-$1.log" 2>&1
  $DOCKER rm -f "lk-$1" >/dev/null 2>&1
}

wait_healthy() {  # tag port until-epoch -> 0 healthy, 1 timed out, 2 server died
  local tag=$1 port=$2 until=$3 t=0
  while [ "$(now)" -lt "$until" ]; do
    healthy "$port" && { log "$tag healthy after ${t}s"; return 0; }
    if ! running "$tag"; then
      log "$tag server exited during startup; last lines:"
      if [ "$MOCK" != 1 ]; then $DOCKER logs --tail 25 "lk-$tag" 2>&1 | tee -a "$RUNLOG"; fi
      return 2
    fi
    sleep 10; t=$((t + 10))
    [ $((t % 120)) -eq 0 ] && log "$tag still starting (${t}s)"
  done
  log "$tag not healthy before its start deadline"; return 1
}

weights_ready() { [ -f "$DATA/models/$1.complete" ]; }
wait_for() {      # file until-epoch
  while [ ! -e "$1" ]; do [ "$(now)" -ge "$2" ] && return 1; sleep 10; done
}

client() {        # tag port n max_tokens temp concurrency deadline outfile [extra json] [limit]
  local extra=${9:-}; [ -z "$extra" ] && extra='{}'
  # shellcheck disable=SC2086
  $PY "$KIT/client.py" --base-url "http://127.0.0.1:$2" --model "$1" --tag "$1" \
    --prompts "$PROMPTS" --meta "$META" --out "$8" --n "$3" --max-tokens "$4" \
    --temperature "$5" --concurrency "$6" --deadline "$7" --extra "$extra" \
    ${10:+--limit ${10}} >>"$OUT/logs/client-$1.log" 2>&1
}

run_model() {     # one config line; start, sweep until deadline, stop
  local deadline=$1 line=$2 tag repo gpus tp port conc n maxt temp sargs dir
  IFS='|' read -r tag repo gpus tp port conc n maxt temp sargs <<EOF
$line
EOF
  dir=${repo##*/}
  log "$tag: waiting for image and weights"
  wait_for "$OUT/.image_ready" $(( deadline - M_MODEL )) || { log "$tag: image never arrived"; return 1; }
  wait_for "$DATA/models/$dir.complete" $(( deadline - M_MODEL )) || { log "$tag: weights never arrived"; return 1; }
  log "$tag: starting on GPUs $gpus (TP$tp, port $port)"
  start_server "$tag" "$dir" "$gpus" "$port" --tensor-parallel-size "$tp" \
    --max-model-len 4096 --gpu-memory-utilization 0.90 --max-num-seqs 512 $sargs
  if ! wait_healthy "$tag" "$port" "$(min $(( $(now) + PHASE_A_START_TIMEOUT )) $(( deadline - M_HEALTH )))"; then
    stop_server "$tag"; return 1
  fi
  log "$tag: sweeping (n=$n, temperature=$temp)"
  client "$tag" "$port" "$n" "$maxt" "$temp" "$conc" "$deadline" "$OUT/results/$tag.jsonl"
  log "$tag: $(tail -1 "$OUT/logs/client-$tag.log")"
  stop_server "$tag"
}

snapshot() {
  local files="" f
  for f in "$OUT"/results/*.jsonl; do [ -e "$f" ] && files="$files $(basename "$f"):$(wc -l < "$f" | tr -d ' ')"; done
  printf '{"phase":"%s","t0":%s,"work_end":%s,"hard_end":%s,"seconds_left_to_work_end":%s,"rows":"%s","updated":%s}\n' \
    "$(cat "$OUT/.phase" 2>/dev/null)" "$T0" "$WORK_END" "$HARD_END" $(( WORK_END - $(now) )) "${files# }" "$(now)" \
    > "$OUT/status.json"
  tar -czf "$OUT/.snapshot.tgz" -C "$OUT" results logs data status.json t0 2>/dev/null \
    && mv -f "$OUT/.snapshot.tgz" "$OUT/snapshot.tgz"
}

finish() {
  [ -f "$OUT/.finishing" ] && return; touch "$OUT/.finishing"
  phase "finishing"
  [ -n "${SNAP_PID:-}" ] && kill "$SNAP_PID" 2>/dev/null
  pkill -f "$KIT/client.py" 2>/dev/null
  if [ "$MOCK" = 1 ]; then for p in "$OUT"/.mock_*; do [ -e "$p" ] && kill "$(cat "$p")" 2>/dev/null; done
  else for c in $($DOCKER ps -a --format '{{.Names}}' | grep '^lk-'); do stop_server "${c#lk-}"; done; fi
  phase "done"; snapshot; touch "$OUT/DONE"
  log "DONE. Final results in $OUT/snapshot.tgz ($(du -h "$OUT/snapshot.tgz" | cut -f1)). Copy them off now."
  log "Money/lease runs out in $(hms $(( HARD_END - $(now) )))."
}
trap 'finish; exit 0' TERM INT
rm -f "$OUT/DONE" "$OUT/.finishing"

( while :; do snapshot; sleep "$SNAPSHOT_EVERY"; done ) & SNAP_PID=$!

# -------------------------------------------------------------------- setup ---
phase "setup"
REPOS_A=""
while IFS= read -r line; do r=$(echo "$line" | cut -d'|' -f2); case " $REPOS_A " in *" $r "*) ;; *) REPOS_A="$REPOS_A $r";; esac; done <<EOF
$PHASE_A
EOF
INK_DIR=${INKLING_REPO##*/}
INK_LATE=0
if [ "$MOCK" != 1 ] && [ "$FREE_GB" -lt 900 ]; then
  INK_LATE=1; log "only ${FREE_GB} GiB free: Inkling downloads after phase A, once the Qwen weights are deleted"
fi

download() {      # repos... (sequential, one container, resumable)
  if [ "$MOCK" = 1 ]; then
    for r in "$@"; do sleep 2; touch "$DATA/models/${r##*/}.complete"; log "mock-downloaded $r"; done; return
  fi
  $DOCKER run --rm --network host -e HF_XET_HIGH_PERFORMANCE=1 -v "$DATA/models:/models" "$HF_IMAGE" \
    bash -c 'pip install -q --no-cache-dir "huggingface_hub[cli]" hf_xet >/dev/null 2>&1 || exit 1
             HF=$(command -v hf || echo huggingface-cli)
             for r in "$@"; do n=${r##*/}; [ -f "/models/$n.complete" ] && continue
               t=$(date +%s)
               for k in 1 2 3; do
                 "$HF" download "$r" --local-dir "/models/$n" && touch "/models/$n.complete" && break
                 sleep 15
               done
               echo "downloaded $r in $(( $(date +%s) - t ))s: $(du -sh /models/$n | cut -f1)"
             done' _ "$@" >>"$OUT/logs/download.log" 2>&1
}

if [ "$MOCK" = 1 ]; then touch "$OUT/.image_ready"
else
  ( t=$(now); $DOCKER pull "$VLLM_IMAGE" >"$OUT/logs/pull.log" 2>&1 && touch "$OUT/.image_ready" \
      && log "image pulled in $(( $(now) - t ))s" || log "IMAGE PULL FAILED: see logs/pull.log" ) &
fi
if [ "$RUN_PHASE_B" = 0 ]; then
  # shellcheck disable=SC2086
  ( download $REPOS_A "$(echo "$FALLBACK" | cut -d'|' -f2)" ) &
elif [ "$INK_LATE" = 1 ]; then
  # shellcheck disable=SC2086
  ( download $REPOS_A ) &
else
  # shellcheck disable=SC2086
  ( download $REPOS_A "$INKLING_REPO" ) &
fi
DL_PID=$!

# ------------------------------------------------------------------ phase A ---
phase "A: ${PHASE_A_LABEL:-Qwen2.5 family}"
PIDS=""
while IFS= read -r line; do
  [ -z "$line" ] && continue
  ( run_model "$PHASE_A_END" "$line" ) & PIDS="$PIDS $!"
done <<EOF
$PHASE_A
EOF
# shellcheck disable=SC2086
wait $PIDS
log "phase A over at +$(hms $(( $(now) - T0 )))"

if [ "$INK_LATE" = 1 ]; then
  for r in $REPOS_A; do rm -rf "${DATA:?}/models/${r##*/}" "${DATA:?}/models/${r##*/}.complete"; done
  ( download "$INKLING_REPO" ) & DL_PID=$!
fi

# ------------------------------------------------------------------ phase B ---
INK_OK=0
if [ "$RUN_PHASE_B" = 0 ]; then log "phase B skipped (RUN_PHASE_B=0)"
elif phase "B: Inkling" && wait_for "$DATA/models/$INK_DIR.complete" $(( WORK_END - M_INK_WEIGHTS )); then
  SERVER_ENV="-e VLLM_USE_V2_MODEL_RUNNER=1 -e VLLM_ROCM_USE_AITER=1 -e VLLM_ROCM_USE_AITER_MOE=1 -e INKLING_GFX950_GLUON=0"
  INK_ARGS="--tokenizer-mode inkling --reasoning-parser inkling --tool-call-parser inkling --enable-auto-tool-choice --moe-backend aiter --block-size 128 --gpu-memory-utilization 0.90 --trust-remote-code --max-model-len 16384"
  for shape in "--tensor-parallel-size 8" "--tensor-parallel-size 4 --data-parallel-size 2"; do
    log "inkling: starting ($shape)"
    # shellcheck disable=SC2086
    MOCK_FAIL=${MOCK_INKLING_FAIL:-} start_server inkling "$INK_DIR" "0,1,2,3,4,5,6,7" "$INKLING_PORT" $shape $INK_ARGS
    wait_healthy inkling "$INKLING_PORT" "$(min $(( $(now) + INKLING_START_TIMEOUT )) $(( WORK_END - M_INK_START )))"
    rc=$?
    [ $rc = 0 ] && { INK_OK=1; break; }
    stop_server inkling
    [ $rc = 1 ] && break   # timed out (not a crash): a second shape will not be faster
  done
else
  log "inkling: weights not on disk in time; see logs/download.log"
fi

if [ "$INK_OK" = 1 ]; then
  N=$INKLING_N; MT=$INKLING_MAX_TOKENS
  client inkling "$INKLING_PORT" "$N" "$MT" "$INKLING_TEMPERATURE" 64 "$WORK_END" \
    "$OUT/results/inkling.probe.jsonl" "$INKLING_EXTRA" "$INKLING_PROBE"
  PR=$($PY "$KIT/common.py" "$OUT/results/inkling.probe.jsonl")
  log "inkling probe: $PR"
  RATE=$(echo "$PR" | sed 's/.*"rate": \([0-9.]*\).*/\1/')
  if awk "BEGIN{exit !($RATE < 0.6)}"; then
    N=1; MT=4096; log "inkling: answers mostly unparsed at $INKLING_MAX_TOKENS tokens; retrying the sweep with n=1, max_tokens=4096"
  fi
  log "inkling: sweeping until work stops (n=$N, max_tokens=$MT)"
  client inkling "$INKLING_PORT" "$N" "$MT" "$INKLING_TEMPERATURE" "$INKLING_CONCURRENCY" "$WORK_END" \
    "$OUT/results/inkling.jsonl" "$INKLING_EXTRA"
  log "inkling: $(tail -1 "$OUT/logs/client-inkling.log")"
  stop_server inkling
fi

# whatever time is left (Inkling failed, or finished early) goes to the greedy 72B pass
if [ $(( WORK_END - $(now) )) -gt "$MIN_FALLBACK" ]; then
  phase "fallback: ${FALLBACK_LABEL:-greedy 72B}"
  [ "$INK_LATE" = 1 ] && download "${FALLBACK_REPO:-Qwen/Qwen2.5-72B-Instruct}"
  run_model "$WORK_END" "$FALLBACK"
fi

kill "$DL_PID" 2>/dev/null
finish
