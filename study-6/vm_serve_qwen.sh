#!/usr/bin/env bash
# Serve official Qwen/Qwen3.6-27B weights (BF16, Study 5 pinned revision) with vLLM 0.32.0,
# tensor parallel 2 on 2x A100 80GB PCIe, bound to 127.0.0.1:8000 only.
# Exact serving parity with Study 5 (`00_Review_20261201/live_run/vm_serve_qwen.sh`).
set -euo pipefail
WORK=/ephemeral/work
export HF_HOME="$WORK/hf-home"
# shellcheck disable=SC1091
source "$WORK/venv129/bin/activate"
exec vllm serve /ephemeral/models/Qwen3.6-27B \
  --served-model-name Qwen/Qwen3.6-27B \
  --tensor-parallel-size 2 \
  --dtype bfloat16 \
  --max-model-len 32768 \
  --gpu-memory-utilization 0.92 \
  --seed 0 \
  --enable-auto-tool-choice \
  --tool-call-parser qwen3_coder \
  --reasoning-parser qwen3 \
  --default-chat-template-kwargs '{"enable_thinking": false}' \
  --override-generation-config '{"max_new_tokens": 4096}' \
  --host 127.0.0.1 --port 8000
