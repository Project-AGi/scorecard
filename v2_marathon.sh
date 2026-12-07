#!/usr/bin/env bash
# v2 eval marathon: sampling screen (t0/t0.7/t1.0 x1) -> winner -> locked x3 -> restaurant x1.
# Idempotent: skips any run whose checks.json already exists. Safe to re-run after kills.
set -u
LOCK=/tmp/opencode/v2_marathon.lock
if [ -f "$LOCK" ] && kill -0 "$(cat "$LOCK")" 2>/dev/null; then
  echo "marathon already running (pid $(cat "$LOCK")), exiting"
  exit 1
fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT
SCORECARD=/home/oppa-ai/AGi/diagnostic/scorecard
VENV=/home/oppa-ai/AGi/AIVA/.venv/bin/python
ARCHIE=$SCORECARD/benchmarks/aiva/aiva_archie_eval/v2/archie_eval.py
RESTAU=$SCORECARD/benchmarks/aiva/aiva_webgame_eval/v2/restaurant_eval.py
ARCHIE_OUT=$SCORECARD/benchmarks/aiva/aiva_archie_eval/v2/results
RESTAU_OUT=$SCORECARD/benchmarks/aiva/aiva_webgame_eval/v2/results
RUST=/home/oppa-ai/RustingStrata/target/release/rustingstrata
LLAMA=/home/oppa-ai/llama.cpp/build/bin/llama-server
LLAMA_IMAGE=ghcr.io/ggml-org/llama.cpp:server-cuda
STRATA_IMAGE=rustingstrata
STRATA_CONTAINER=strata-marathon
LLAMA_CONTAINER=llama-bonsai
AGI_ROOT=/home/oppa-ai/AGi
# Same mounts as AIVA/setup.sh: presets where --preset expects them, both
# model roots at their host paths, and the expert-profile cache.
# The cache is rustingstrata-calib, not rustingstrata: the container runs as
# the host user and cannot write the root-owned ~/.cache/rustingstrata
# (same reason calibrate.py uses rustingstrata-calib). mkdir it here so
# Docker does not create it as root on a fresh machine.
STRATA_CACHE_DIR="/home/oppa-ai/.cache/rustingstrata-calib"
mkdir -p "$STRATA_CACHE_DIR"
STRATA_MOUNTS=(-v "$AGI_ROOT/models/rustingstrata:/opt/agi/models/rustingstrata:ro"
               -v "/opt/agi/models:/opt/agi/models:ro"
               -v "/home/oppa-ai/Downloads/models:/home/oppa-ai/Downloads/models:ro"
               -v "$STRATA_CACHE_DIR:/cache:rw")
LOG=/home/oppa-ai/AGi/diagnostic/scorecard/v2_marathon.log

log() { echo "[$(date '+%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

kill_rs() {
  pkill -x rustingstrata 2>/dev/null
  pkill -f "llama-server.*8090" 2>/dev/null
  docker rm -f "$STRATA_CONTAINER" "$LLAMA_CONTAINER" >/dev/null 2>&1
}

wait_for_rs() { # $1=port $2=expected model id (must appear in /v1/models)
  for _ in $(seq 1 90); do
    if curl -s -m 5 "http://127.0.0.1:$1/v1/models" | grep -q "\"id\":\"$2\""; then
      # alias listed: confirm chat path is actually servable with a 1-token probe
      code=$(curl -s -m 30 -o /dev/null -w "%{http_code}" "http://127.0.0.1:$1/v1/chat/completions" \
        -H 'Content-Type: application/json' \
        -d "{\"model\":\"$2\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":1,\"stream\":false}") || code="000"
      if [ "$code" = "200" ]; then sleep 5; return 0; fi
    fi
    sleep 5
  done
  return 1
}

wait_port_free() { # $1=port
  for _ in $(seq 1 30); do
    curl -s -m 3 "http://127.0.0.1:$1/v1/models" > /dev/null 2>&1 || return 0
    sleep 3
  done
  return 1
}

start_rs() { # $1=preset $2=alias
  kill_rs; sleep 3
  wait_port_free 8081
  if [ -x "$RUST" ]; then
    nohup $RUST serve --preset "$1" --ctx 32768 --addr 127.0.0.1:8081 > /tmp/opencode/v2_rs.log 2>&1 &
  elif docker image inspect "$STRATA_IMAGE" >/dev/null 2>&1; then
    local preset_cont="/opt/agi/models/rustingstrata/$(basename "$1")"
    nohup docker run --rm --name "$STRATA_CONTAINER" --gpus all --network host \
      --user "$(id -u):$(id -g)" -e HOME=/tmp -e XDG_CACHE_HOME=/cache \
      "${STRATA_MOUNTS[@]}" "$STRATA_IMAGE" \
      serve --preset "$preset_cont" --ctx 32768 --addr 127.0.0.1:8081 \
      > /tmp/opencode/v2_rs.log 2>&1 &
  else
    log "no native rustingstrata and no $STRATA_IMAGE image"
    return 1
  fi
  wait_for_rs 8081 "$2"
}

start_llama_bonsai() {
  kill_rs; sleep 3
  for _ in $(seq 1 30); do
    curl -s -m 3 "http://127.0.0.1:8090/health" > /dev/null 2>&1 || break
    sleep 3
  done
  local bonsai=/home/oppa-ai/Downloads/models/bonsai-2.5-27b
  local args=(-m "$bonsai/Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf"
              --mmproj "$bonsai/Ternary-Bonsai-2.5-27B-mmproj-BF16.gguf"
              --host 127.0.0.1 --port 8090 -c 32768 -ngl 99 -fa --jinja)
  if [ -x "$LLAMA" ]; then
    nohup $LLAMA "${args[@]}" > /tmp/opencode/v2_llama.log 2>&1 &
  elif docker image inspect "$LLAMA_IMAGE" >/dev/null 2>&1; then
    nohup docker run --rm --name "$LLAMA_CONTAINER" --gpus all --network host \
      -v "/home/oppa-ai/Downloads/models:/home/oppa-ai/Downloads/models:ro" \
      "$LLAMA_IMAGE" "${args[@]}" > /tmp/opencode/v2_llama.log 2>&1 &
  else
    log "no native llama-server and no $LLAMA_IMAGE image"
    return 1
  fi
  for _ in $(seq 1 60); do
    curl -s -m 5 http://127.0.0.1:8090/health | grep -q ok && return 0
    sleep 5
  done
  return 1
}

arch_score() { # $1=result dir -> "passed/total" or "missing"
  local f="$1/$(basename "$1").checks.json"
  [ -f "$f" ] || { echo "missing"; return 1; }
  python3 -c "import json;d=json.load(open('$f'));print(str(d.get('passed'))+'/'+str(d.get('total')))"
}

run_archie() { # $1=base_url $2=model $3=backend $4=label $5=budget [$6=effort-flag...] [$7=temp]
  local out="$ARCHIE_OUT/$4"
  [ -f "$out/$4.checks.json" ] && { log "SKIP $4 (exists)"; return 0; }
  local envs=""
  [ -n "${7:-}" ] && envs="AIVA_ARCHIE_TEMP=$7 AIVA_ARCHIE_TOP_P=1.0 AIVA_ARCHIE_TOP_K=0 AIVA_ARCHIE_MIN_P=0"
  # shellcheck disable=SC2086
  if [ -n "${6:-}" ]; then
    env $envs $VENV "$ARCHIE" --base-url "$1/v1" --model "$2" --backend "$3" \
      --reasoning-effort "$6" \
      --reasoning-budget "$5" --output "$out" --label "$4" >> /tmp/opencode/v2_archie.log 2>&1
  else
    env $envs $VENV "$ARCHIE" --base-url "$1/v1" --model "$2" --backend "$3" \
      --no-reasoning-effort \
      --reasoning-budget "$5" --output "$out" --label "$4" >> /tmp/opencode/v2_archie.log 2>&1
  fi
  log "$4 -> $(arch_score "$out")"
}

run_restau() { # $1=base_url $2=model $3=backend $4=label $5=budget
  local out="$RESTAU_OUT/$4"
  [ -f "$out/$4.checks.json" ] && { log "SKIP $4 (exists)"; return 0; }
  $VENV "$RESTAU" --base-url "$1/v1" --model "$2" --backend "$3" \
    --max-tokens 32768 --reasoning-budget "$5" \
    --label "$4" --output "$out" >> /tmp/opencode/v2_restau.log 2>&1
  log "$4 -> $(arch_score "$out")"
}

# ---- model table: alias|preset-or-LLAMA|backend|archie_budget ##
MODELS="
inkling-gsq-iq3s|/home/oppa-ai/AGi/models/rustingstrata/inkling-gsq-rco-iq3s.toml|rustingstrata|4096
agents-a1|/home/oppa-ai/AGi/models/rustingstrata/agents-a1.toml|rustingstrata|4096
swift|/home/oppa-ai/AGi/models/rustingstrata/swift.toml|rustingstrata|4096
"

for row in $MODELS; do
  alias="${row%%|*}"; rest="${row#*|}"
  preset="${rest%%|*}"; rest="${rest#*|}"
  backend="${rest%%|*}"; budget="${rest##*|}"
  log "===== MODEL $alias ====="
  start_rs "$preset" "$alias" || { log "RS FAILED for $alias, skipping"; continue; }
  # sampling screen
  run_archie http://127.0.0.1:8081 "$alias" "$backend" "$alias-v2-t0" "$budget" "" ""
  run_archie http://127.0.0.1:8081 "$alias" "$backend" "$alias-v2-t07" "$budget" "" "0.7"
  run_archie http://127.0.0.1:8081 "$alias" "$backend" "$alias-v2-t10" "$budget" "" "1.0"
  # pick winner (tie -> lower temp)
  best_t=""; best_s=-1
  for t in t0 t07 t10; do
    s=$(arch_score "$ARCHIE_OUT/$alias-v2-$t" 2>/dev/null || echo missing)
    if [ "$s" != "missing" ]; then
      p="${s%%/*}"
      if [ "$p" -gt "$best_s" ] 2>/dev/null; then best_s=$p; best_t=$t; fi
    fi
  done
  log "$alias screen winner: $best_t ($best_s)"
  case "$best_t" in
    t0) WT="";; t07) WT="0.7";; t10) WT="1.0";; *) WT="";;
  esac
  for i in 1 2 3; do
    run_archie http://127.0.0.1:8081 "$alias" "$backend" "$alias-v2-run$i" "$budget" "" "$WT"
  done
  run_restau http://127.0.0.1:8081 "$alias" "$backend" "$alias-v2-restaurant-32k" "$budget"
done

# ---- bonsai on llama.cpp ----
log "===== MODEL bonsai-2.5 ====="
if start_llama_bonsai; then
  run_archie http://127.0.0.1:8090 "bonsai-2.5" "llamacpp" "bonsai-25-v2-t0" "512" "medium" ""
  run_archie http://127.0.0.1:8090 "bonsai-2.5" "llamacpp" "bonsai-25-v2-t07" "512" "medium" "0.7"
  run_archie http://127.0.0.1:8090 "bonsai-2.5" "llamacpp" "bonsai-25-v2-t10" "512" "medium" "1.0"
  best_t=""; best_s=-1
  for t in t0 t07 t10; do
    s=$(arch_score "$ARCHIE_OUT/bonsai-25-v2-$t" 2>/dev/null || echo missing)
    if [ "$s" != "missing" ]; then
      p="${s%%/*}"
      if [ "$p" -gt "$best_s" ] 2>/dev/null; then best_s=$p; best_t=$t; fi
    fi
  done
  log "bonsai screen winner: $best_t ($best_s)"
  case "$best_t" in
    t0) WT="";; t07) WT="0.7";; t10) WT="1.0";; *) WT="";;
  esac
  for i in 1 2 3; do
    run_archie http://127.0.0.1:8090 "bonsai-2.5" "llamacpp" "bonsai-25-v2-run$i" "512" "medium" "$WT"
  done
  run_restau http://127.0.0.1:8090 "bonsai-2.5" "llamacpp" "bonsai-25-v2-restaurant-32k" "512"
else
  log "llama bonsai FAILED to load, skipping"
fi

kill_rs
log "MARATHON DONE"
