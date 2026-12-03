---
title: Room2Move API
emoji: 📦
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 8000
pinned: false
---

# Room2Move-AI — API

FastAPI + YOLO backend for [Room2Move-AI](https://github.com/sreehariah/Room2Move-AI).

- `GET /health` — liveness check
- `POST /inventory` — upload a room image, get an inventory with volumes
- Interactive docs at `/docs`

This folder's `README.md` is the **Space** README (the YAML header above tells
Hugging Face to build the Docker image and route to port 8000). It is pushed
to the Space by `scripts/deploy-hf-space.sh`, which also copies the backend
(`Dockerfile`, `pyproject.toml`, `src/`, `configs/`).

After the Space is live, allow your frontend to call it by setting the Space
variable `ROOM2MOVE_CORS_ORIGINS` to your Vercel/Pages origin.
