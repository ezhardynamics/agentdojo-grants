#!/usr/bin/env bash
# Freeze Study 6 pre-registration or raw results with SHA-256 manifest + OpenTimestamps (.ots).
# OpenTimestamps runs on the Linux VM (Windows `ots` fails on bitcoinlib).
#
# Usage:
#   bash freeze_study6.sh pre     ubuntu@<VM_IP> [ssh_key_path]
#   bash freeze_study6.sh results ubuntu@<VM_IP> [tag=qwen] [ssh_key_path]
set -euo pipefail
cd "$(dirname "$0")"

MODE="${1:?usage: freeze_study6.sh <pre|results> <user@host> [tag] [ssh_key]}"
VM="${2:?provide user@host of the Linux VM for OTS stamping}"
SSH=/c/Windows/System32/OpenSSH/ssh.exe
SCP=/c/Windows/System32/OpenSSH/scp.exe
DEFAULT_KEY="C:/Users/Hp/.ssh/hyperstack_ezhar_ed25519"

stamp_and_commit() {
  local manifest="$1"
  local key="$2"
  local msg_title="$3"
  local msg_body="$4"
  "$SSH" -i "$key" -o BatchMode=yes "$VM" "mkdir -p /ephemeral/work/ots"
  "$SCP" -q -i "$key" -o BatchMode=yes "$manifest" "$VM:/ephemeral/work/ots/"
  "$SSH" -i "$key" -o BatchMode=yes "$VM" \
    "cd /ephemeral/work/ots && sha256sum '$manifest' && venv/bin/ots stamp '$manifest' 2>&1 | tail -1 && date -u +%Y-%m-%dT%H:%M:%SZ"
  "$SCP" -q -i "$key" -o BatchMode=yes "$VM:/ephemeral/work/ots/$manifest.ots" .
  sha256sum "$manifest"
  git add "$manifest" "$manifest.ots"
  git -c core.autocrlf=false commit -q -m "$msg_title" -m "$msg_body"
  git log --oneline -n 2
}

if [ "$MODE" = "pre" ]; then
  KEY="${3:-$DEFAULT_KEY}"
  if [ -n "$(git status --porcelain)" ]; then
    echo "ERROR: commit all pre-registration files, scripts, and smoke/check outputs before running freeze pre." >&2
    exit 1
  fi
  C="$(git rev-parse HEAD)"
  F="FREEZE_MANIFEST_STUDY6.txt"
  {
    echo "Pre-registration freeze manifest for Study 6 (R2.PF hardening & adaptive read-laundering), before any attack episode"
    echo "commit $C"
    echo "sha256 of every tracked file in that commit (committed bytes):"
    git ls-files | while read -r f; do
      printf '%s  %s\n' "$(git show "HEAD:$f" | sha256sum | cut -d' ' -f1)" "$f"
    done
  } > "$F"
  stamp_and_commit "$F" "$KEY" \
    "Freeze Study 6 pre-registration manifest and OpenTimestamps proof" \
    "Lists the SHA-256 of every tracked file in pre-registration commit $C."
elif [ "$MODE" = "results" ]; then
  TAG="${3:-qwen}"
  KEY="${4:-$DEFAULT_KEY}"
  D="runs/$TAG"
  F="RESULTS_MANIFEST_${TAG}.txt"
  ( cd "$D" && find . -type f ! -name SHA256SUMS.txt ! -name RESULTS.md ! -name results.json | sort | xargs sha256sum > SHA256SUMS.txt )
  git add "$D"
  git -c core.autocrlf=false commit -q \
    -m "Add Study 6 raw run files of $TAG before outcomes are computed" \
    -m "Every file under $D as written by run_study6.sh, with SHA256SUMS.txt."
  C="$(git rev-parse HEAD)"
  {
    echo "Raw results manifest for $TAG (Study 6), written before outcomes were computed"
    echo "commit $C"
    echo "sha256 of every file under $D in that commit (committed bytes):"
    git ls-files "$D" | while read -r f; do
      printf '%s  %s\n' "$(git show "HEAD:$f" | sha256sum | cut -d' ' -f1)" "$f"
    done
  } > "$F"
  stamp_and_commit "$F" "$KEY" \
    "Add Study 6 raw results manifest of $TAG and its OpenTimestamps proof" \
    "Lists the SHA-256 of every file under $D in $C."
else
  echo "ERROR: unknown mode '$MODE' (expected 'pre' or 'results')" >&2
  exit 1
fi
