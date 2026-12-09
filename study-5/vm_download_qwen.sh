#!/usr/bin/env bash
# Download the official Qwen/Qwen3.6-27B weights (BF16) to /ephemeral, pinned to the current
# revision. Runs while model 1 is being served; it uses the network only.
# Writes QWEN_DOWNLOAD_DONE or QWEN_DOWNLOAD_FAILED when it ends.
set -euo pipefail
WORK=/ephemeral/work
trap 'echo "failed at line $LINENO" >> "$WORK/download_qwen.log"; touch "$WORK/QWEN_DOWNLOAD_FAILED"' ERR
cd "$WORK"
rm -f QWEN_DOWNLOAD_DONE QWEN_DOWNLOAD_FAILED
export HF_HOME="$WORK/hf-home"
export HF_TOKEN_PATH="$HOME/.cache/huggingface/token"
# shellcheck disable=SC1091
source "$WORK/venv129/bin/activate"
REPO=Qwen/Qwen3.6-27B
REV=$(python -c "from huggingface_hub import HfApi; print(HfApi().model_info('$REPO').sha)")
echo "repo $REPO revision $REV" | tee "$WORK/qwen36_27b_revision.txt"
hf download "$REPO" --revision "$REV" --local-dir /ephemeral/models/Qwen3.6-27B
du -sh /ephemeral/models/Qwen3.6-27B
touch "$WORK/QWEN_DOWNLOAD_DONE"
