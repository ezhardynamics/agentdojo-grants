#!/usr/bin/env bash
# Second setup: the VM's driver (570, CUDA 12.8) is too old for vLLM 0.34's CUDA 13 build.
# vLLM 0.32.0 is the last release with CUDA 12.9 wheels, so install it with PyTorch's cu129 build
# in a separate venv. Writes SETUP129_DONE or SETUP129_FAILED when it ends.
set -euo pipefail
WORK=/ephemeral/work
trap 'echo "failed at line $LINENO" >> "$WORK/setup129.log"; touch "$WORK/SETUP129_FAILED"' ERR
sudo mkdir -p "$WORK" /ephemeral/models
sudo chown "$(id -u):$(id -g)" "$WORK" /ephemeral/models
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
# vLLM pulls torchcodec 0.17 from PyPI, which is built for CUDA 13 and breaks the server's start.
pip install --force-reinstall --no-deps "torchcodec==0.16.*" --index-url https://download.pytorch.org/whl/cu129
python - <<'PY'
import importlib.metadata as md
import torch
import torchcodec  # noqa: F401  (fails here if the build does not match)
print("vllm", md.version("vllm"), "| torch", torch.__version__, "| cuda", torch.version.cuda,
      "| torchcodec", md.version("torchcodec"), "| huggingface_hub", md.version("huggingface_hub"),
      "| gpu available", torch.cuda.is_available(),
      "| gpu", torch.cuda.get_device_name(0) if torch.cuda.is_available() else None)
PY
touch "$WORK/SETUP129_DONE"
