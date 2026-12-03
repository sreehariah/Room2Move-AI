#!/usr/bin/env bash
#
# Push the Room2Move API to a Hugging Face Docker Space.
#
# Prerequisites (one time):
#   pip install -U huggingface_hub
#   hf auth login                  # paste a Write token; or export HF_TOKEN=hf_xxx
#   # (older huggingface_hub used `huggingface-cli login`)
#   # Create the Space at https://huggingface.co/new-space (SDK: Docker)
#
# Usage:
#   scripts/deploy-hf-space.sh <hf-username>/<space-name>
#
set -euo pipefail

SPACE="${1:?usage: deploy-hf-space.sh <hf-username>/<space-name>}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Cloning Space $SPACE ..."
git clone "https://huggingface.co/spaces/$SPACE" "$TMP"

echo "Staging backend files ..."
cp "$ROOT/Dockerfile" "$TMP/"
cp "$ROOT/pyproject.toml" "$TMP/"
cp -r "$ROOT/src" "$TMP/src"
cp -r "$ROOT/configs" "$TMP/configs"
cp "$ROOT/deploy/huggingface/README.md" "$TMP/README.md"
[ -f "$ROOT/.dockerignore" ] && cp "$ROOT/.dockerignore" "$TMP/.dockerignore" || true

cd "$TMP"
git add -A
if git diff --cached --quiet; then
  echo "Nothing changed — Space already up to date."
  exit 0
fi
git commit -m "Deploy Room2Move API"
git push
echo "Done. Build logs: https://huggingface.co/spaces/$SPACE"
