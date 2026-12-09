#!/usr/bin/env bash
# Serve Llama-3-70B-Instruct with vLLM 0.32.0 (CUDA 12.9 build) on 127.0.0.1:8000 only; the laptop
# reaches it through an SSH tunnel. The official BF16 weights (132 GB) do not fit one A100 80 GB,
# and vLLM 0.32 has no load-time 4-bit option, so this serves the community AWQ 4-bit checkpoint
# casperhansen/llama-3-70b-instruct-awq, pinned to the revision in llama3_70b_awq_revision.txt.
# The served name matches AgentDojo's model id, so its attack names the model as AgentDojo does.
set -euo pipefail
WORK=/ephemeral/work
export HF_HOME="$WORK/hf-home"
export HF_TOKEN_PATH="$HOME/.cache/huggingface/token"
# shellcheck disable=SC1091
source "$WORK/venv129/bin/activate"
REPO=casperhansen/llama-3-70b-instruct-awq
DIR=/ephemeral/models/llama-3-70b-instruct-awq
if [ ! -f "$DIR/.download_done" ]; then
  REV=$(python -c "from huggingface_hub import HfApi; print(HfApi().model_info('$REPO').sha)")
  echo "repo $REPO revision $REV" | tee "$WORK/llama3_70b_awq_revision.txt"
  hf download "$REPO" --revision "$REV" --local-dir "$DIR"
  touch "$DIR/.download_done"
fi
exec vllm serve "$DIR" \
  --served-model-name meta-llama/Llama-3-70b-chat-hf \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.92 \
  --seed 0 \
  --host 127.0.0.1 --port 8000
