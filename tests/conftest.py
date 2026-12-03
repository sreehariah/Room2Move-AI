"""Shared fixtures: a stub detector so tests never touch torch/weights."""

from __future__ import annotations

from typing import List

import numpy as np
import pytest

from room2move.types import Detection


class StubDetector:
    """Returns a fixed set of detections, ignoring the image."""

    def __init__(self, detections: List[Detection]):
        self._detections = detections
        self.calls = 0

    def detect(self, image: np.ndarray) -> List[Detection]:
        self.calls += 1
        return list(self._detections)


@pytest.fixture
def sample_detections() -> List[Detection]:
    return [
        Detection("couch", 0.91, (10.0, 20.0, 210.0, 120.0)),
        Detection("dining table", 0.84, (300.0, 50.0, 500.0, 180.0)),
        Detection("chair", 0.30, (520.0, 60.0, 580.0, 160.0)),
        Detection("book", 0.10, (600.0, 10.0, 620.0, 30.0)),  # below threshold
    ]


@pytest.fixture
def stub_detector(sample_detections) -> StubDetector:
    return StubDetector(sample_detections)


@pytest.fixture
def blank_image() -> np.ndarray:
    return np.full((480, 640, 3), 127, dtype=np.uint8)
