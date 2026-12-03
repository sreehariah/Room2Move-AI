# Serve the inventory API. CPU image; for GPU use an nvidia/cuda base and
# install the matching torch wheel.
FROM python:3.11-slim

# OpenCV headless still needs libGL/glib at runtime for some codecs.
RUN apt-get update && apt-get install -y --no-install-recommends \
        libglib2.0-0 libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Write YOLO weights/config to a world-writable dir so the image also runs on
# hosts that use a non-root user (e.g. Hugging Face Spaces).
ENV HOME=/tmp \
    YOLO_CONFIG_DIR=/tmp/Ultralytics \
    ROOM2MOVE_CATALOG=/app/configs/furniture_catalog.yaml

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY configs ./configs

RUN pip install --no-cache-dir ".[detection,api]"

EXPOSE 8000
# Honour a platform-injected $PORT (Render, Railway, Hugging Face, …),
# defaulting to 8000 for local/compose use. Pre-downloading weights is left
# to the deployer, since a fine-tuned checkpoint is usually mounted instead
# (ROOM2MOVE_WEIGHTS).
CMD ["sh", "-c", "uvicorn room2move.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
