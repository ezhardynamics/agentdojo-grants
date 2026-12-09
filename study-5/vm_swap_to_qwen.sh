#!/usr/bin/env bash
# On the rented machine: stop the model 1 server, wait for the GPU memory to be released, then start
# the model 2 server (vm_serve_qwen.sh) in the background and wait until it answers, up to 20 minutes.
# Prints the server's sampling-default line, so the generation_config defaults it applies are on record.
set -uo pipefail
WORK=/ephemeral/work
pkill -f "vllm serve /ephemeral/models/Meta-Llama-3-70B-Instruct" || true
for _ in $(seq 1 60); do
  used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | sort -n | tail -1)
  [ "$used" -lt 2000 ] && break
  sleep 5
done
nvidia-smi --query-gpu=index,memory.used --format=csv
nohup bash "$WORK/vm_serve_qwen.sh" > "$WORK/serve_qwen.log" 2>&1 &
echo "started the model 2 server, pid $!"
for _ in $(seq 1 240); do
  if curl -s -m 5 http://127.0.0.1:8000/v1/models | grep -q "Qwen/Qwen3.6-27B"; then
    echo "READY at $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    grep -E "sampling parameters|generation_config" "$WORK/serve_qwen.log" | tail -3
    exit 0
  fi
  if ! pgrep -f "vllm serve /ephemeral/models/Qwen3.6-27B" > /dev/null; then
    echo "SERVER DIED"; tail -40 "$WORK/serve_qwen.log"; exit 1
  fi
  sleep 5
done
echo "NOT READY after 20 minutes"; tail -40 "$WORK/serve_qwen.log"; exit 1
