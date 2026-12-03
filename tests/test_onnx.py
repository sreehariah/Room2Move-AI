"""Unit tests for the ONNX detector's decode + NMS, with no model/onnxruntime.

A fake session stands in for onnxruntime, so these run on CI without weights.
"""

import numpy as np

from room2move.detection.coco import COCO_CLASSES
from room2move.detection.onnx_model import OnnxDetector


def _raw_with_box(cx, cy, w, h, label, score, n_anchors=10):
    """Build a YOLOv8-shaped output [1, 84, N] with one populated anchor."""
    raw = np.zeros((1, 84, n_anchors), dtype=np.float32)
    raw[0, 0, 0] = cx
    raw[0, 1, 0] = cy
    raw[0, 2, 0] = w
    raw[0, 3, 0] = h
    raw[0, 4 + COCO_CLASSES.index(label), 0] = score
    return raw


class _FakeSession:
    def __init__(self, raw):
        self._raw = raw

    def run(self, _outputs, _feed):
        return [self._raw]


def test_decode_maps_box_to_original_coords():
    det = OnnxDetector(conf=0.25, imgsz=640)
    raw = _raw_with_box(320, 240, 100, 80, "couch", 0.9)
    # scale=1, no padding -> letterbox space == original space
    out = det._decode(raw, scale=1.0, left=0, top=0)
    assert len(out) == 1
    d = out[0]
    assert d.label == "couch"
    assert abs(d.confidence - 0.9) < 1e-5
    assert d.box == (270.0, 200.0, 370.0, 280.0)


def test_decode_filters_low_confidence():
    det = OnnxDetector(conf=0.5)
    raw = _raw_with_box(100, 100, 40, 40, "chair", 0.3)  # below threshold
    assert det._decode(raw, 1.0, 0, 0) == []


def test_decode_undoes_letterbox_padding():
    det = OnnxDetector(conf=0.25)
    # Simulate an image scaled by 0.5 and padded by (left=20, top=60).
    raw = _raw_with_box(120, 160, 40, 40, "tv", 0.8)  # xyxy = 100,140,140,180
    out = det._decode(raw, scale=0.5, left=20, top=60)
    d = out[0]
    # ((100-20)/0.5, (140-60)/0.5, (140-20)/0.5, (180-60)/0.5)
    assert d.box == (160.0, 160.0, 240.0, 240.0)


def test_nms_suppresses_overlapping_same_class():
    boxes = np.array([[0, 0, 100, 100], [10, 10, 105, 105]], dtype=np.float32)
    scores = np.array([0.9, 0.8], dtype=np.float32)
    classes = np.array([0, 0])
    keep = OnnxDetector._nms(boxes, scores, classes, iou_thr=0.45)
    assert keep == [0]  # second box suppressed


def test_nms_keeps_overlapping_different_classes():
    boxes = np.array([[0, 0, 100, 100], [10, 10, 105, 105]], dtype=np.float32)
    scores = np.array([0.9, 0.8], dtype=np.float32)
    classes = np.array([0, 1])  # different classes -> both survive
    keep = OnnxDetector._nms(boxes, scores, classes, iou_thr=0.45)
    assert sorted(keep) == [0, 1]


def test_detect_end_to_end_with_fake_session():
    det = OnnxDetector(conf=0.25, imgsz=640)
    det._session = _FakeSession(_raw_with_box(320, 240, 100, 80, "bed", 0.95))
    det._input_name = "images"
    image = np.zeros((640, 640, 3), dtype=np.uint8)
    out = det.detect(image)
    assert [d.label for d in out] == ["bed"]
