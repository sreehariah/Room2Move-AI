"""FastAPI service exposing the inventory pipeline over REST.

Designed to be called by the TypeScript / Next.js app. The detector is
provided through a dependency (``get_pipeline``) so tests can inject a stub
via ``app.dependency_overrides`` without loading torch or model weights.

Configuration via environment variables:
  ROOM2MOVE_BACKEND   detector backend: onnx | torch (default: torch)
  ROOM2MOVE_WEIGHTS   path to weights (.onnx for onnx, .pt for torch)
  ROOM2MOVE_CONF      detector confidence threshold (default: 0.25)
  ROOM2MOVE_STRATEGY  volume strategy: catalog | scaled (default: catalog)
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from room2move.api.schemas import InventoryOut
from room2move.detection import build_detector
from room2move.pipeline import InventoryPipeline
from room2move.volume.estimate import VolumeModel

app = FastAPI(
    title="Room2Move-AI",
    version="0.1.0",
    summary="Room photos/videos -> moving inventory with volume (m3).",
)

# Allow the Next.js dev frontend (and a configurable list) to call the API.
_ALLOWED_ORIGINS = os.getenv(
    "ROOM2MOVE_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
).split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _ALLOWED_ORIGINS if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

_MAX_BYTES = 25 * 1024 * 1024  # 25 MB upload guard


@lru_cache(maxsize=1)
def get_pipeline() -> InventoryPipeline:
    """Build the real pipeline once. Overridden in tests."""
    detector = build_detector(conf=float(os.getenv("ROOM2MOVE_CONF", "0.25")))
    volume_model = VolumeModel(strategy=os.getenv("ROOM2MOVE_STRATEGY", "catalog"))
    return InventoryPipeline(detector=detector, volume_model=volume_model)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "version": app.version}


@app.post("/inventory", response_model=InventoryOut)
async def inventory(
    file: UploadFile = File(..., description="Room image (jpg/png)"),
    reference_label: Optional[str] = Form(
        None,
        description="Label of an in-frame object of known width, to scale volumes.",
    ),
    pipeline: InventoryPipeline = Depends(get_pipeline),
) -> InventoryOut:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="empty upload")
    if len(data) > _MAX_BYTES:
        raise HTTPException(status_code=413, detail="file too large")
    try:
        result = pipeline.from_image_bytes(data, reference_label=reference_label)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return InventoryOut.from_inventory(result)
