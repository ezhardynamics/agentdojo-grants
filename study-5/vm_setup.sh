#!/usr/bin/env bash
# Set up the rented GPU VM for the live run: a Python venv with vLLM, bitsandbytes and the
# Hugging Face CLI, all under /ephemeral/work. Writes SETUP_DONE or SETUP_FAILED when it ends.
set -euo pipefail
WORK=/ephemeral/work
trap 'echo "failed at line $LINENO" >> "$WORK/setup.log"; touch "$WORK/SETUP_FAILED"' ERR

sudo mkdir -p "$WORK"
sudo chown "$(id -u):$(id -g)" "$WORK"
cd "$WORK"
rm -f SETUP_DONE SETUP_FAILED
export PIP_CACHE_DIR="$WORK/pip-cache"

if ! python3 -m venv --help >/dev/null 2>&1 || ! python3 -c "import ensurepip" >/dev/null 2>&1; then
  sudo DEBIAN_FRONTEND=noninteractive apt-get update -y
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y python3.12-venv
fi
python3 -m venv "$WORK/venv"
# shellcheck disable=SC1091
source "$WORK/venv/bin/activate"
pip install --upgrade pip
pip install vllm bitsandbytes "huggingface_hub[cli]"
python - <<'PY'
import importlib.metadata as md
import torch
print("vllm", md.version("vllm"), "| torch", torch.__version__, "| cuda", torch.version.cuda,
      "| bitsandbytes", md.version("bitsandbytes"), "| huggingface_hub", md.version("huggingface_hub"),
      "| gpu available", torch.cuda.is_available())
PY
touch "$WORK/SETUP_DONE"
