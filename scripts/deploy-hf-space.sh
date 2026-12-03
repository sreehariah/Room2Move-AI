#!/usr/bin/env bash
#
# Deploy the Room2Move API to a Hugging Face Docker Space.
#
# Prerequisites (one time):
#   pip install -U huggingface_hub
#   hf auth login                  # paste a Write token; or export HF_TOKEN=hf_xxx
#   # Create the Space at https://huggingface.co/new-space (SDK: Docker),
#   # or let this script create it.
#
# Usage:
#   scripts/deploy-hf-space.sh <hf-username>/<space-name>
#
# Thin wrapper around deploy_hf_space.py, which uploads via the huggingface_hub
# API using your stored token (no git credential needed).
set -euo pipefail
exec python "$(dirname "$0")/deploy_hf_space.py" "$@"
