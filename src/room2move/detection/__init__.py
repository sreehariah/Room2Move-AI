"""Detection backends and a factory to pick one.

Two interchangeable backends implement ``detect(image) -> list[Detection]``:

* ``Detector``      — Ultralytics/torch (full-featured; train & export).
* ``OnnxDetector``  — onnxruntime (torch-free, small image, free-host friendly).

``build_detector`` selects one from the ROOM2MOVE_BACKEND env var so the API
image decides at deploy time without code changes.
"""

from __future__ import annotations

import os
from typing import Optional

from room2move.detection.model import Detector, DetectorProtocol


def build_detector(
    backend: Optional[str] = None,
    weights: Optional[str] = None,
    conf: float = 0.25,
) -> DetectorProtocol:
    backend = (backend or os.getenv("ROOM2MOVE_BACKEND", "torch")).lower()
    if backend == "onnx":
        from room2move.detection.onnx_model import OnnxDetector

        return OnnxDetector(weights=weights or os.getenv("ROOM2MOVE_WEIGHTS"), conf=conf)
    if backend == "torch":
        return Detector(
            weights=weights or os.getenv("ROOM2MOVE_WEIGHTS", "yolov8n.pt"), conf=conf
        )
    raise ValueError(f"unknown ROOM2MOVE_BACKEND: {backend!r} (use 'onnx' or 'torch')")


__all__ = ["Detector", "DetectorProtocol", "build_detector"]
