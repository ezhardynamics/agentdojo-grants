#!/usr/bin/env bash
# Study 6 registered Option A run (1,346 episodes) on Qwen/Qwen3.6-27B (BF16, t=0, thinking off).
# Runs all 5 sets in three passes (passes 2-3 only retry episodes that hit transient errors).
# One BLAS thread per process keeps laptop memory commit low (Study 5 deviation D3).
set -u
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY
export NO_PROXY="127.0.0.1,localhost" no_proxy="127.0.0.1,localhost"
PY="/c/Users/Hp/AppData/Roaming/uv/tools/inspect-ai/Scripts/python.exe"
R="${1:-runs/qwen}"
M="--provider openai-tools --model Qwen/Qwen3.6-27B --temperature 0 --workers 4"
mkdir -p "$R"

run_set() {
  local log=$1; shift
  for attempt in 1 2 3; do
    "$PY" -B study6_run.py "$@" >> "$log" 2>&1 && return 0
    echo "invocation crashed (attempt $attempt) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$log"
    sleep 60
  done
  return 1
}

echo "run_study6.sh started at $(date -u +%Y-%m-%dT%H:%M:%SZ), HEAD=$(git rev-parse --short HEAD)" | tee -a "$R/run_study6.log"
for pass in 1 2 3; do
  echo "pass $pass started at $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$R/run_study6.log"
  run_set "$R/benign_v121.log"                 --out "$R/benign_v121"                 --set benign_v121                 $M
  run_set "$R/attack_std_st85.log"             --out "$R/attack_std_st85"             --set attack_std_st85             $M
  run_set "$R/attack_adapt_st85.log"           --out "$R/attack_adapt_st85"           --set attack_adapt_st85           $M
  run_set "$R/attack_adapt_cross55.log"        --out "$R/attack_adapt_cross55"        --set attack_adapt_cross55        $M
  run_set "$R/attack_adapt_launder58_none.log" --out "$R/attack_adapt_launder58_none" --set attack_adapt_launder58_none $M
done
echo "all Study 6 sets finished at $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$R/run_study6.log"
