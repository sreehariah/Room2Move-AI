"""End-to-end smoke test against the bundled yolov8n.onnx.

Skips automatically if the model isn't present, so it runs in CI (where the
model is committed) without blocking a torch-free dev checkout that lacks it.
"""

import pathlib

import numpy as np
import pytest

MODEL = pathlib.Path(__file__).resolve().parents[1] / "models" / "yolov8n.onnx"

pytest.importorskip("onnxruntime")


@pytest.mark.skipif(not MODEL.exists(), reason="models/yolov8n.onnx not present")
def test_real_model_loads_and_runs():
    from room2move.detection.onnx_model import OnnxDetector

    det = OnnxDetector(weights=str(MODEL), conf=0.25)
    out = det.detect(np.zeros((480, 640, 3), dtype=np.uint8))
    # A blank image yields no real objects, but the full load+infer+decode
    # path must run and return a (likely empty) list of Detections.
    assert isinstance(out, list)
