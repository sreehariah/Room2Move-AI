"""ONNX Runtime detector — a torch-free YOLOv8 inference backend.

Loads a `yolov8n.onnx` (exported from Ultralytics) and runs it with
onnxruntime's CPU provider. This keeps the serving image small (~400 MB vs
multi-GB with torch) and low on RAM, so the API fits free 512 MB hosts.

Implements the same ``detect(image) -> list[Detection]`` contract as the torch
``Detector``, so the pipeline/API don't care which backend is used.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Sequence

import cv2
import numpy as np

from room2move.detection.coco import COCO_CLASSES
from room2move.types import Detection

def _default_onnx_path() -> Path:
    """Locate yolov8n.onnx for dev (editable) and installed/container layouts."""
    candidates = [
        Path(__file__).resolve().parents[3] / "models" / "yolov8n.onnx",
        Path.cwd() / "models" / "yolov8n.onnx",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


_DEFAULT_ONNX = _default_onnx_path()


class OnnxDetector:
    def __init__(
        self,
        weights: Optional[str] = None,
        conf: float = 0.25,
        iou: float = 0.45,
        imgsz: int = 640,
        class_names: Optional[Sequence[str]] = None,
    ):
        self.weights = str(weights or os.getenv("ROOM2MOVE_WEIGHTS") or _DEFAULT_ONNX)
        self.conf = conf
        self.iou = iou
        self.imgsz = imgsz
        self.class_names = list(class_names) if class_names else COCO_CLASSES
        self._session = None
        self._input_name: Optional[str] = None

    def _ensure_session(self):
        if self._session is None:
            try:
                import onnxruntime as ort  # noqa: PLC0415
            except ImportError as exc:  # pragma: no cover - env dependent
                raise ImportError(
                    "ONNX inference needs the 'onnx' extra: "
                    "pip install 'room2move[onnx]'"
                ) from exc
            if not Path(self.weights).exists():
                raise FileNotFoundError(f"ONNX weights not found: {self.weights}")
            self._session = ort.InferenceSession(
                self.weights, providers=["CPUExecutionProvider"]
            )
            self._input_name = self._session.get_inputs()[0].name
        return self._session

    def _preprocess(self, image: np.ndarray):
        """Letterbox to a square and return (tensor, scale, left, top)."""
        h, w = image.shape[:2]
        scale = min(self.imgsz / h, self.imgsz / w)
        nh, nw = int(round(h * scale)), int(round(w * scale))
        resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)
        canvas = np.full((self.imgsz, self.imgsz, 3), 114, dtype=np.uint8)
        top, left = (self.imgsz - nh) // 2, (self.imgsz - nw) // 2
        canvas[top : top + nh, left : left + nw] = resized
        rgb = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        tensor = rgb.transpose(2, 0, 1)[None]  # (1, 3, H, W)
        return tensor, scale, left, top

    def detect(self, image: np.ndarray) -> List[Detection]:
        session = self._ensure_session()
        tensor, scale, left, top = self._preprocess(image)
        outputs = session.run(None, {self._input_name: tensor})
        return self._decode(outputs[0], scale, left, top)

    def _decode(
        self, raw: np.ndarray, scale: float, left: int, top: int
    ) -> List[Detection]:
        """Decode YOLOv8 output [1, 84, 8400] -> Detections in original coords."""
        preds = np.squeeze(raw, 0).T  # (8400, 84): cx, cy, w, h, 80 class scores
        boxes = preds[:, :4]
        scores_all = preds[:, 4:]
        class_ids = np.argmax(scores_all, axis=1)
        confidences = scores_all[np.arange(scores_all.shape[0]), class_ids]

        keep = confidences >= self.conf
        boxes, class_ids, confidences = boxes[keep], class_ids[keep], confidences[keep]
        if boxes.shape[0] == 0:
            return []

        cx, cy, bw, bh = boxes[:, 0], boxes[:, 1], boxes[:, 2], boxes[:, 3]
        x1, y1 = cx - bw / 2, cy - bh / 2
        x2, y2 = cx + bw / 2, cy + bh / 2
        xyxy = np.stack([x1, y1, x2, y2], axis=1)

        detections: List[Detection] = []
        for i in self._nms(xyxy, confidences, class_ids, self.iou):
            # Undo letterbox -> original image coordinates.
            ox1, oy1 = (x1[i] - left) / scale, (y1[i] - top) / scale
            ox2, oy2 = (x2[i] - left) / scale, (y2[i] - top) / scale
            cid = int(class_ids[i])
            label = self.class_names[cid] if cid < len(self.class_names) else str(cid)
            detections.append(
                Detection(
                    label=label,
                    confidence=float(confidences[i]),
                    box=(float(ox1), float(oy1), float(ox2), float(oy2)),
                )
            )
        return detections

    @staticmethod
    def _nms(
        boxes: np.ndarray, scores: np.ndarray, class_ids: np.ndarray, iou_thr: float
    ) -> List[int]:
        """Class-aware NMS (boxes offset per class so classes don't suppress
        each other). Returns kept indices, highest score first."""
        if boxes.shape[0] == 0:
            return []
        offset = class_ids.astype(np.float32) * (float(boxes.max()) + 1.0)
        b = boxes + offset[:, None]
        x1, y1, x2, y2 = b[:, 0], b[:, 1], b[:, 2], b[:, 3]
        areas = (x2 - x1).clip(min=0) * (y2 - y1).clip(min=0)
        order = scores.argsort()[::-1]

        keep: List[int] = []
        while order.size > 0:
            i = int(order[0])
            keep.append(i)
            if order.size == 1:
                break
            rest = order[1:]
            xx1 = np.maximum(x1[i], x1[rest])
            yy1 = np.maximum(y1[i], y1[rest])
            xx2 = np.minimum(x2[i], x2[rest])
            yy2 = np.minimum(y2[i], y2[rest])
            inter = (xx2 - xx1).clip(min=0) * (yy2 - yy1).clip(min=0)
            iou = inter / (areas[i] + areas[rest] - inter + 1e-9)
            order = rest[iou <= iou_thr]
        return keep
