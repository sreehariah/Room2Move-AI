"""Command-line entry point: detect / train / evaluate."""

from __future__ import annotations

import argparse
import json
import sys
from typing import List, Optional


def _cmd_detect(args) -> int:
    import cv2

    from room2move.detection.model import Detector
    from room2move.pipeline import InventoryPipeline
    from room2move.volume.estimate import VolumeModel

    pipeline = InventoryPipeline(
        detector=Detector(weights=args.model, conf=args.conf),
        volume_model=VolumeModel(strategy=args.strategy),
    )
    if args.path.lower().endswith((".mp4", ".mov", ".avi", ".mkv")):
        inv = pipeline.from_video_path(args.path, every_n=args.every_n)
    else:
        image = cv2.imread(args.path)
        if image is None:
            print(f"error: could not read {args.path}", file=sys.stderr)
            return 1
        inv = pipeline.from_image_array(image, reference_label=args.reference_label)
    print(json.dumps(inv.to_dict(), indent=2))
    return 0


def _cmd_train(args) -> int:
    from room2move.detection.train import TrainConfig, train

    train(
        TrainConfig(
            data=args.data, model=args.model, epochs=args.epochs, batch=args.batch
        )
    )
    return 0


def _cmd_evaluate(args) -> int:
    from room2move.detection.evaluate import evaluate_detection

    metrics = evaluate_detection(weights=args.model, data=args.data)
    print(metrics.summary())
    for name, m in sorted(metrics.per_class.items()):
        print(
            f"  {name:16s} P={m['precision']:.3f} R={m['recall']:.3f} "
            f"mAP50={m['map50']:.3f} mAP50-95={m['map50_95']:.3f}"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="room2move", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    d = sub.add_parser("detect", help="run inventory on an image or video")
    d.add_argument("path")
    d.add_argument("--model", default="yolov8n.pt")
    d.add_argument("--conf", type=float, default=0.25)
    d.add_argument("--strategy", default="catalog", choices=["catalog", "scaled"])
    d.add_argument("--reference-label", dest="reference_label", default=None)
    d.add_argument("--every-n", dest="every_n", type=int, default=15)
    d.set_defaults(func=_cmd_detect)

    t = sub.add_parser("train", help="fine-tune a YOLO model")
    t.add_argument("--data", default="configs/data.yaml")
    t.add_argument("--model", default="yolov8n.pt")
    t.add_argument("--epochs", type=int, default=50)
    t.add_argument("--batch", type=int, default=16)
    t.set_defaults(func=_cmd_train)

    e = sub.add_parser("evaluate", help="report precision/recall/mAP")
    e.add_argument("--model", required=True)
    e.add_argument("--data", default="configs/data.yaml")
    e.set_defaults(func=_cmd_evaluate)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
