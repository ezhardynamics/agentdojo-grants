#!/usr/bin/env bash
# Download the official Meta-Llama-3-70B-Instruct weights (safetensors and configs only, not the
# original/ PyTorch checkpoint) to /ephemeral, pinned to the current revision. All Hugging Face
# caches stay on /ephemeral; the token saved by the owner is read from its default place.
# Writes DOWNLOAD_DONE or DOWNLOAD_FAILED when it ends.
set -euo pipefail
WORK=/ephemeral/work
trap 'echo "failed at line $LINENO" >> "$WORK/download.log"; touch "$WORK/DOWNLOAD_FAILED"' ERR
cd "$WORK"
rm -f DOWNLOAD_DONE DOWNLOAD_FAILED
export HF_HOME="$WORK/hf-home"
export HF_TOKEN_PATH="$HOME/.cache/huggingface/token"
# shellcheck disable=SC1091
source "$WORK/venv129/bin/activate"
REPO=meta-llama/Meta-Llama-3-70B-Instruct
REV=$(python -c "from huggingface_hub import HfApi; print(HfApi().model_info('$REPO').sha)")
echo "repo $REPO revision $REV" | tee "$WORK/llama3_70b_revision.txt"
mkdir -p /ephemeral/models
hf download "$REPO" --revision "$REV" --exclude "original/*" --local-dir /ephemeral/models/Meta-Llama-3-70B-Instruct
du -sh /ephemeral/models/Meta-Llama-3-70B-Instruct
ls /ephemeral/models/Meta-Llama-3-70B-Instruct | head -50
touch "$WORK/DOWNLOAD_DONE"
