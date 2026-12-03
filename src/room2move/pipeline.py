"""End-to-end pipeline: image/video bytes -> Inventory.

Wires preprocessing, a detector (anything implementing ``detect``) and the
volume model. Deduplicates items seen across video frames so a walk-through
does not count the same couch five times.
"""

from __future__ import annotations

from typing import List, Optional

import cv2
import numpy as np

from room2move.detection.model import DetectorProtocol
from room2move.preprocessing import enhance, sample_video_frames
from room2move.types import Detection, Inventory
from room2move.volume.estimate import VolumeModel


class InventoryPipeline:
    def __init__(
        self,
        detector: DetectorProtocol,
        volume_model: Optional[VolumeModel] = None,
        preprocess: bool = True,
    ):
        self.detector = detector
        self.volume_model = volume_model or VolumeModel()
        self.preprocess = preprocess

    def _detect_image(self, image: np.ndarray) -> List[Detection]:
        if self.preprocess:
            image = enhance(image)
        return self.detector.detect(image)

    def from_image_array(
        self, image: np.ndarray, reference_label: Optional[str] = None
    ) -> Inventory:
        detections = self._detect_image(image)
        return self.volume_model.estimate(detections, reference_label=reference_label)

    def from_image_bytes(
        self, data: bytes, reference_label: Optional[str] = None
    ) -> Inventory:
        image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("could not decode image bytes")
        return self.from_image_array(image, reference_label=reference_label)

    def from_video_path(
        self,
        path: str,
        every_n: int = 15,
        reference_label: Optional[str] = None,
    ) -> Inventory:
        """Aggregate detections across sampled frames, keeping the best box
        per (label) seen the most times -- a simple count-based dedupe that
        avoids double-counting across overlapping frames."""
        best: dict[str, Detection] = {}
        counts: dict[str, int] = {}
        for frame in sample_video_frames(path, every_n=every_n):
            for det in self._detect_image(frame):
                counts[det.label] = counts.get(det.label, 0) + 1
                if det.label not in best or det.confidence > best[det.label].confidence:
                    best[det.label] = det
        detections = list(best.values())
        return self.volume_model.estimate(detections, reference_label=reference_label)
