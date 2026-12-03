"""YOLO detector wrapper (Ultralytics).

``ultralytics``/``torch`` are imported lazily inside methods so the rest of
the package -- and the whole test suite -- works without them installed. In
tests and the API, a ``Detector`` is substituted by any object exposing a
``detect(image) -> list[Detection]`` method (see ``DetectorProtocol``).
"""

from __future__ import annotations

from typing import List, Protocol, runtime_checkable

import numpy as np

from room2move.types import Detection


@runtime_checkable
class DetectorProtocol(Protocol):
    def detect(self, image: np.ndarray) -> List[Detection]: ...


class Detector:
    """Runs a (optionally fine-tuned) YOLO model on BGR images."""

    def __init__(self, weights: str = "yolov8n.pt", conf: float = 0.25):
        self.weights = weights
        self.conf = conf
        self._model = None  # lazy

    def _ensure_model(self):
        if self._model is None:
            try:
                from ultralytics import YOLO  # noqa: PLC0415
            except ImportError as exc:  # pragma: no cover - env dependent
                raise ImportError(
                    "Detection needs the 'detection' extra: "
                    "pip install 'room2move[detection]'"
                ) from exc
            self._model = YOLO(self.weights)
        return self._model

    def detect(self, image: np.ndarray) -> List[Detection]:
        """Run inference on one BGR image and return Detections."""
        model = self._ensure_model()
        results = model.predict(image, conf=self.conf, verbose=False)
        detections: List[Detection] = []
        for result in results:
            names = result.names
            boxes = result.boxes
            if boxes is None:
                continue
            for xyxy, cls, confidence in zip(
                boxes.xyxy.tolist(),
                boxes.cls.tolist(),
                boxes.conf.tolist(),
            ):
                detections.append(
                    Detection(
                        label=names[int(cls)],
                        confidence=float(confidence),
                        box=tuple(float(v) for v in xyxy),  # type: ignore[arg-type]
                    )
                )
        return detections
