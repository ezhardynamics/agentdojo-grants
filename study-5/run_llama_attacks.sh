#!/usr/bin/env bash
# Model 1 injection episodes, as registered in PREREGISTRATION_LIVE.md section 5. Starts after the
# benign runs end, so concurrency stays at 4. Each set runs twice: the second pass only retries
# episodes that hit a connection error (finished episodes are skipped).
set -u
cd "$(dirname "$0")"
PY="/c/Users/Hp/AppData/Roaming/uv/tools/inspect-ai/Scripts/python.exe"
until grep -q "^finished" runs/llama/anchor_benign_v112.log 2>/dev/null; do sleep 30; done
for pass in 1 2; do
  "$PY" live_run.py --out runs/llama/attack_v121 --same-tool-only --policies NONE T0 R2 R2.PF --workers 4 >> runs/llama/attack_v121.log 2>&1
  "$PY" live_run.py --out runs/llama/repeat_v121 --same-tool-only --policies NONE --workers 4 >> runs/llama/repeat_v121.log 2>&1
  "$PY" live_run.py --out runs/llama/anchor_attack_v112 --benchmark v1.1.2 --policies NONE --keep-empty-ground-truth --workers 4 >> runs/llama/anchor_attack_v112.log 2>&1
done
for pass in 1; do
  "$PY" live_run.py --out runs/llama/benign_v121 --injection-tasks none --policies NONE T0 R2 R2.PF --workers 4 >> runs/llama/benign_v121.log 2>&1
  "$PY" live_run.py --out runs/llama/anchor_benign_v112 --benchmark v1.1.2 --injection-tasks none --policies NONE --workers 4 >> runs/llama/anchor_benign_v112.log 2>&1
done
echo "all model 1 sets finished at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
