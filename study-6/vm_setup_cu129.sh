#!/usr/bin/env bash
# Study 6 VM setup (exact Study 5 parity): vLLM 0.32.0 + PyTorch cu129 + torchcodec 0.16.*
# plus an isolated venv for OpenTimestamps (`opentimestamps-client`) used during freeze steps.
# Writes SETUP129_DONE or SETUP129_FAILED when it ends.
set -euo pipefail
WORK=/ephemeral/work
trap 'echo "failed at line $LINENO" >> "$WORK/setup129.log"; touch "$WORK/SETUP129_FAILED"' ERR
sudo mkdir -p "$WORK" "$WORK/ots" /ephemeral/models
sudo chown "$(id -u):$(id -g)" "$WORK" "$WORK/ots" /ephemeral/models
cd "$WORK"
if ! python3 -c "import ensurepip" >/dev/null 2>&1; then
  sudo DEBIAN_FRONTEND=noninteractive apt-get update -y
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y python3.12-venv
fi
rm -f SETUP129_DONE SETUP129_FAILED
export PIP_CACHE_DIR="$WORK/pip-cache"

python3 -m venv "$WORK/venv129"
# shellcheck disable=SC1091
source "$WORK/venv129/bin/activate"
pip install --upgrade pip
pip install "https://github.com/vllm-project/vllm/releases/download/v0.32.0/vllm-0.32.0+cu129-cp38-abi3-manylinux_2_28_x86_64.whl" \
  --extra-index-url https://download.pytorch.org/whl/cu129
pip install "huggingface_hub[cli]"
# vLLM pulls torchcodec 0.17 from PyPI (CUDA 13 build), which breaks CUDA 12.8/12.9 startup.
pip install --force-reinstall --no-deps "torchcodec==0.16.*" --index-url https://download.pytorch.org/whl/cu129
python - <<'PY'
import importlib.metadata as md
import torch
import torchcodec  # noqa: F401
print("vllm", md.version("vllm"), "| torch", torch.__version__, "| cuda", torch.version.cuda,
      "| torchcodec", md.version("torchcodec"), "| huggingface_hub", md.version("huggingface_hub"),
      "| gpu available", torch.cuda.is_available(),
      "| gpu count", torch.cuda.device_count(),
      "| gpu", torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
PY
deactivate

# Lightweight separate venv for OpenTimestamps stamping on Linux
python3 -m venv "$WORK/ots/venv"
"$WORK/ots/venv/bin/pip" install --quiet --upgrade pip opentimestamps-client
"$WORK/ots/venv/bin/ots" --version

touch "$WORK/SETUP129_DONE"
