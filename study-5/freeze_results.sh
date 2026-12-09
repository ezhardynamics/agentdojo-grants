#!/usr/bin/env bash
# Freeze one model's raw run files before its outcomes are computed: hash every file under
# runs/<model>, commit them, write RESULTS_MANIFEST_<model>.txt from the committed bytes, and give the
# manifest an OpenTimestamps proof on the rented machine (Windows `ots` fails on bitcoinlib).
#   bash freeze_results.sh llama
set -euo pipefail
cd "$(dirname "$0")"
M="$1"
D="runs/$M"
K="C:/Users/Hp/.ssh/hyperstack_ezhar_ed25519"
SSH=/c/Windows/System32/OpenSSH/ssh.exe
SCP=/c/Windows/System32/OpenSSH/scp.exe
VM=ubuntu@62.169.158.99
F="RESULTS_MANIFEST_$M.txt"

( cd "$D" && find . -type f ! -name SHA256SUMS.txt ! -name RESULTS.md ! -name results.json | sort | xargs sha256sum > SHA256SUMS.txt )
git add "$D"
git -c core.autocrlf=false commit -q -F - <<EOF
Add the raw run files of $M, before its outcomes are computed

Every file under $D as the runs wrote it, with SHA256SUMS.txt.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
C=$(git rev-parse HEAD)
{
  echo "Raw results manifest for $M (live run, study 5), written before its outcomes were computed"
  echo "commit $C"
  echo "sha256 of every file under $D in that commit (committed bytes):"
  git ls-files "$D" | while read -r f; do printf '%s  %s\n' "$(git show "HEAD:$f" | sha256sum | cut -d' ' -f1)" "$f"; done
} > "$F"
"$SCP" -q -i "$K" -o BatchMode=yes "$F" "$VM:/ephemeral/work/ots/"
"$SSH" -i "$K" -o BatchMode=yes "$VM" "cd /ephemeral/work/ots && sha256sum $F && venv/bin/ots stamp $F 2>&1 | tail -1 && date -u +%Y-%m-%dT%H:%M:%SZ"
"$SCP" -q -i "$K" -o BatchMode=yes "$VM:/ephemeral/work/ots/$F.ots" .
sha256sum "$F"
git add "$F" "$F.ots"
git -c core.autocrlf=false commit -q -F - <<EOF
Add the raw results manifest of $M and its OpenTimestamps proof

The manifest lists the SHA-256 of every file under $D in $C.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
git log --oneline | head -2
