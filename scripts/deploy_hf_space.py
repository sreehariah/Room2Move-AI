#!/usr/bin/env python3
"""Deploy the Room2Move API to a Hugging Face Docker Space.

Uses the huggingface_hub API with your stored token (`hf auth login`), so it
needs no git credential. Creates the Space if missing, converts a Static Space
to Docker via the README metadata, uploads the backend, and removes the
default static placeholder.

Usage:
    python scripts/deploy_hf_space.py <hf-user>/<space-name>
"""

from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

from huggingface_hub import HfApi


def main() -> int:
    if len(sys.argv) != 2 or "/" not in sys.argv[1]:
        print("usage: deploy_hf_space.py <hf-user>/<space-name>", file=sys.stderr)
        return 2
    space = sys.argv[1]
    root = Path(__file__).resolve().parent.parent

    api = HfApi()
    who = api.whoami()
    print(f"Authenticated as: {who.get('name', '?')}")

    # Create if missing (ignored if it already exists).
    api.create_repo(
        repo_id=space,
        repo_type="space",
        space_sdk="docker",
        exist_ok=True,
    )

    # Stage only the backend files.
    stage = Path(tempfile.mkdtemp())
    shutil.copy(root / "Dockerfile", stage / "Dockerfile")
    shutil.copy(root / "pyproject.toml", stage / "pyproject.toml")
    shutil.copytree(root / "src", stage / "src")
    shutil.copytree(root / "configs", stage / "configs")
    shutil.copy(root / "deploy/huggingface/README.md", stage / "README.md")
    if (root / ".dockerignore").exists():
        shutil.copy(root / ".dockerignore", stage / ".dockerignore")

    print(f"Uploading backend to space '{space}' ...")
    api.upload_folder(
        folder_path=str(stage),
        repo_id=space,
        repo_type="space",
        commit_message="Deploy Room2Move API (Docker)",
        # Drop the Static-Space placeholder so the SDK flips to Docker cleanly.
        delete_patterns=["index.html", "style.css"],
    )
    shutil.rmtree(stage, ignore_errors=True)

    sub = space.replace("/", "-").replace("_", "-").lower()
    print("\nDone. The Space is now building (Docker).")
    print(f"  Space:  https://huggingface.co/spaces/{space}")
    print(f"  Logs:   https://huggingface.co/spaces/{space}  (Logs tab)")
    print(f"  API:    https://{sub}.hf.space")
    print(f"  Docs:   https://{sub}.hf.space/docs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
