"""Fine-tune a YOLO model on labelled room images.

Thin, documented wrapper over Ultralytics' training loop so the project has
one reproducible entry point and sensible defaults for this domain.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TrainConfig:
    data: str = "configs/data.yaml"
    model: str = "yolov8n.pt"   # pretrained checkpoint to start from
    epochs: int = 50
    imgsz: int = 640
    batch: int = 16
    patience: int = 15          # early-stopping patience
    project: str = "runs"
    name: str = "room2move"


def train(cfg: TrainConfig):
    """Fine-tune and return the Ultralytics results object.

    Starting from a COCO-pretrained checkpoint means only a few hundred
    labelled room images are needed to adapt to a customer's furniture mix.
    """
    try:
        from ultralytics import YOLO
    except ImportError as exc:  # pragma: no cover
        raise ImportError(
            "Training needs the 'detection' extra: pip install 'room2move[detection]'"
        ) from exc

    model = YOLO(cfg.model)
    return model.train(
        data=cfg.data,
        epochs=cfg.epochs,
        imgsz=cfg.imgsz,
        batch=cfg.batch,
        patience=cfg.patience,
        project=cfg.project,
        name=cfg.name,
    )
