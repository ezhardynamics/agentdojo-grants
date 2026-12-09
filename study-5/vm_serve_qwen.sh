#!/usr/bin/env bash
# Model 2: serve the official Qwen/Qwen3.6-27B weights (BF16, revision in qwen36_27b_revision.txt)
# with vLLM 0.32.0 (CUDA 12.9 build), tensor parallel 2, on 127.0.0.1:8000 only. Native tool calls
# use the qwen3_coder parser recommended on the model card. Thinking is off by default through the
# chat template (enable_thinking false), and the qwen3 reasoning parser removes any empty think block.
# The harness sends temperature 0 on every request (DEVIATIONS_LIVE.md D1), which overrides the model's
# generation_config defaults. A response stops after 4,096 new tokens (the max_new_tokens override),
# so a greedy repetition loop cannot run on to the 32k window (PREREGISTRATION_LIVE_ADDENDUM_QWEN.md).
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
