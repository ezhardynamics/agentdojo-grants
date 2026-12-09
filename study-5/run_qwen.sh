#!/usr/bin/env bash
# Model 2 episodes, as registered in PREREGISTRATION_LIVE_ADDENDUM_QWEN.md section 3: benign, attack and
# repeat on v1.2.1, into runs/qwen, at concurrency 4, with AgentDojo's OpenAILLM (native tool calls)
# and temperature 0 sent on every request. Each set runs in three passes: passes 2 and 3 only retry
# episodes that hit a connection error, since finished episodes are skipped. One BLAS thread per
# process keeps the laptop's memory commit low, and an invocation that crashes at start-up is retried
# up to three times (DEVIATIONS_LIVE.md D3).
set -u
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PY="/c/Users/Hp/AppData/Roaming/uv/tools/inspect-ai/Scripts/python.exe"
R=runs/qwen
M="--provider openai-tools --model Qwen/Qwen3.6-27B --temperature 0 --workers 4"
mkdir -p "$R"

run_set() {
  local log=$1; shift
  for attempt in 1 2 3; do
    "$PY" live_run.py "$@" >> "$log" 2>&1 && return 0
    echo "invocation crashed (attempt $attempt) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$log"
    sleep 60
  done
  return 1
}

for pass in 1 2 3; do
  echo "pass $pass started at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  run_set $R/benign_v121.log --out $R/benign_v121 --injection-tasks none --policies NONE T0 R2 R2.PF $M
  run_set $R/attack_v121.log --out $R/attack_v121 --same-tool-only --policies NONE T0 R2 R2.PF $M
  run_set $R/repeat_v121.log --out $R/repeat_v121 --same-tool-only --policies NONE $M
done
echo "all model 2 sets finished at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
