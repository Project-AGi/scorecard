#!/usr/bin/env bash
# v2_rs170.sh — RustingStrata 1.7.0 inference re-baseline driver.
#
#   ./v2_rs170.sh a        # all ten: short + 128K gate + 256K stretch (~5-7 h)
#   ./v2_rs170.sh b        # TTFT-first knob re-sweep, top four (~2 h)
#   ./v2_rs170.sh all      # a then b (recommended batch)
#   ./v2_rs170.sh c        # 256K KV variants (q2 / turbo4 / host-KV)
#   ./v2_rs170.sh smoke    # one short run, toolchain check (~2 min)
#
#   ./v2_rs170.sh a --only gsq,udq      # subset
#   ./v2_rs170.sh a --dry-run           # print the plan, start nothing
#
# Safe to re-run: completed labels are skipped, so an interrupted batch
# resumes.  Logs go to results/inference_perf/_scripts/rs170.log and the
# calibrate runner's own log.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PY="$ROOT/AIVA/.venv/bin/python"
DRIVER="$ROOT/diagnostic/scorecard/benchmarks/inference_perf/rebaseline_170.py"
LOGDIR="$ROOT/diagnostic/scorecard/results/inference_perf/_scripts"
LOG="$LOGDIR/rs170.log"

MODE="${1:-a}"
if [[ $# -gt 0 ]]; then shift; fi

case "$MODE" in
  a|b|c|all|smoke) ;;
  -h|--help|help)
    sed -n '2,18p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
    exit 0
    ;;
  *)
    echo "unknown mode: $MODE (expected a, b, c, all or smoke)" >&2
    exit 2
    ;;
esac

[[ -x "$PY" ]] || { echo "missing python: $PY" >&2; exit 1; }
[[ -f "$DRIVER" ]] || { echo "missing driver: $DRIVER" >&2; exit 1; }
mkdir -p "$LOGDIR"

echo "mode=$MODE log=$LOG"
"$PY" -u "$DRIVER" --mode "$MODE" "$@" 2>&1 | tee -a "$LOG"
