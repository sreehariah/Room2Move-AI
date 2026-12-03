"""Evaluate a detector and report detection + measurement metrics.

Detection quality comes from Ultralytics' validator (precision, recall,
mAP@50, mAP@50-95, per class and aggregate). Measurement quality -- how
close the estimated volume is to a ground-truth volume -- is reported
separately with MAE and mean absolute percentage error, because for this
product the number the customer sees matters as much as the box.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence


@dataclass
class DetectionMetrics:
    precision: float
    recall: float
    map50: float
    map50_95: float
    per_class: Dict[str, Dict[str, float]] = field(default_factory=dict)

    def summary(self) -> str:
        return (
            f"precision={self.precision:.3f}  recall={self.recall:.3f}  "
            f"mAP@50={self.map50:.3f}  mAP@50-95={self.map50_95:.3f}"
        )


def evaluate_detection(weights: str, data: str) -> DetectionMetrics:
    """Run validation on the val/test split declared in ``data``."""
    try:
        from ultralytics import YOLO
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "Evaluation needs the 'detection' extra: pip install 'room2move[detection]'"
        ) from exc

    model = YOLO(weights)
    metrics = model.val(data=data, verbose=False)
    box = metrics.box

    per_class: Dict[str, Dict[str, float]] = {}
    names = metrics.names
    for i, class_idx in enumerate(box.ap_class_index):
        per_class[names[int(class_idx)]] = {
            "precision": float(box.p[i]),
            "recall": float(box.r[i]),
            "map50": float(box.ap50[i]),
            "map50_95": float(box.ap[i]),
        }

    return DetectionMetrics(
        precision=float(box.mp),
        recall=float(box.mr),
        map50=float(box.map50),
        map50_95=float(box.map),
        per_class=per_class,
    )


@dataclass
class MeasurementMetrics:
    mae_m3: float
    mape_pct: float
    n: int

    def summary(self) -> str:
        return (
            f"volume MAE={self.mae_m3:.3f} m3  "
            f"MAPE={self.mape_pct:.1f}%  (n={self.n})"
        )


def evaluate_measurement(
    predicted_m3: Sequence[float], ground_truth_m3: Sequence[float]
) -> MeasurementMetrics:
    """Mean absolute error and MAPE between predicted and true volumes.

    Pure-Python so it runs in CI without numpy-heavy deps or weights.
    """
    if len(predicted_m3) != len(ground_truth_m3):
        raise ValueError("predicted and ground_truth must be the same length")
    if not predicted_m3:
        raise ValueError("need at least one sample")

    abs_errors: List[float] = []
    pct_errors: List[float] = []
    for p, g in zip(predicted_m3, ground_truth_m3):
        abs_errors.append(abs(p - g))
        if g != 0:
            pct_errors.append(abs(p - g) / abs(g) * 100.0)

    mae = sum(abs_errors) / len(abs_errors)
    mape = sum(pct_errors) / len(pct_errors) if pct_errors else float("nan")
    return MeasurementMetrics(mae_m3=mae, mape_pct=mape, n=len(predicted_m3))
