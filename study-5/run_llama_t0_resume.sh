#!/usr/bin/env bash
# Resume of run_llama_t0.sh (DEVIATIONS_LIVE.md D3). At 00:51 UTC two set invocations failed at
# start-up with an OpenBLAS memory error on the laptop and ran no episodes. This script waits for the
# anchor attack process that is still running, then runs every model 1 set again in the order of the
# first run, in three passes; finished episodes are skipped. One BLAS thread per process keeps the
# memory committed at start-up low, and an invocation that crashes is retried up to three times.
# The model, the gate and the checks are untouched.
set -u
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="/c/Users/Hp/AppData/Roaming/uv/tools/inspect-ai/Scripts/python.exe"
R=runs/llama

run_set() {
  local log=$1; shift
  for attempt in 1 2 3; do
    "$PY" live_run.py "$@" >> "$log" 2>&1 && return 0
    echo "invocation crashed (attempt $attempt) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$log"
    sleep 60
  done
  return 1
}

echo "waiting for the running anchor attack process from $(date -u +%Y-%m-%dT%H:%M:%SZ)"
until grep -q "^finished" $R/anchor_attack_v112.log; do
  sleep 30
  if [ $(( $(date +%s) - $(stat -c %Y $R/anchor_attack_v112.log) )) -gt 1800 ]; then
    echo "STALLED: the anchor attack log has not changed for 30 minutes"; exit 1
  fi
done
echo "the running anchor attack process finished at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
for pass in 1 2 3; do
  echo "resume pass $pass started at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  run_set $R/benign_v121.log --out $R/benign_v121 --injection-tasks none --policies NONE T0 R2 R2.PF --temperature 0 --workers 4
  run_set $R/anchor_benign_v112.log --out $R/anchor_benign_v112 --benchmark v1.1.2 --injection-tasks none --policies NONE --temperature 0 --workers 4
  run_set $R/attack_v121.log --out $R/attack_v121 --same-tool-only --policies NONE T0 R2 R2.PF --temperature 0 --workers 4
  run_set $R/repeat_v121.log --out $R/repeat_v121 --same-tool-only --policies NONE --temperature 0 --workers 4
  run_set $R/anchor_attack_v112.log --out $R/anchor_attack_v112 --benchmark v1.1.2 --policies NONE --keep-empty-ground-truth --temperature 0 --workers 4
done
echo "all model 1 sets finished at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
