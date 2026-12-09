#!/usr/bin/env bash
# Two A100 80 GB: download the official Meta-Llama-3-70B-Instruct weights (pinned revision, see
# vm_download_llama.sh), then serve them unquantised in BF16 with tensor parallelism 2, with vLLM
# 0.32.0 (CUDA 12.9 build), on 127.0.0.1:8000 only. The laptop reaches it through an SSH tunnel.
# The served name matches AgentDojo's model id, so its attack names the model as AgentDojo does.
set -euo pipefail
WORK=/ephemeral/work
cd "$WORK"
if [ ! -f DOWNLOAD_DONE ]; then
  bash vm_download_llama.sh > download.log 2>&1
fi
export HF_HOME="$WORK/hf-home"
export HF_TOKEN_PATH="$HOME/.cache/huggingface/token"
# shellcheck disable=SC1091
source "$WORK/venv129/bin/activate"
exec vllm serve /ephemeral/models/Meta-Llama-3-70B-Instruct \
  --served-model-name meta-llama/Llama-3-70b-chat-hf \
  --tensor-parallel-size 2 \
  --dtype bfloat16 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.95 \
  --seed 0 \
  --host 127.0.0.1 --port 8000
