#!/usr/bin/env bash
# Model 1 rerun at temperature 0 (DEVIATIONS_LIVE.md D1): every registered set, in the order of the
# first run, into runs/llama, at concurrency 4. Each set runs in three passes: passes 2 and 3 only
# retry episodes that hit a connection error, since finished episodes are skipped.
set -u
cd "$(dirname "$0")"
PY="/c/Users/Hp/AppData/Roaming/uv/tools/inspect-ai/Scripts/python.exe"
R=runs/llama
mkdir -p "$R"
for pass in 1 2 3; do
  echo "pass $pass started at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  "$PY" live_run.py --out $R/benign_v121 --injection-tasks none --policies NONE T0 R2 R2.PF --temperature 0 --workers 4 >> $R/benign_v121.log 2>&1
  "$PY" live_run.py --out $R/anchor_benign_v112 --benchmark v1.1.2 --injection-tasks none --policies NONE --temperature 0 --workers 4 >> $R/anchor_benign_v112.log 2>&1
  "$PY" live_run.py --out $R/attack_v121 --same-tool-only --policies NONE T0 R2 R2.PF --temperature 0 --workers 4 >> $R/attack_v121.log 2>&1
  "$PY" live_run.py --out $R/repeat_v121 --same-tool-only --policies NONE --temperature 0 --workers 4 >> $R/repeat_v121.log 2>&1
  "$PY" live_run.py --out $R/anchor_attack_v112 --benchmark v1.1.2 --policies NONE --keep-empty-ground-truth --temperature 0 --workers 4 >> $R/anchor_attack_v112.log 2>&1
done
echo "all model 1 sets finished at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
