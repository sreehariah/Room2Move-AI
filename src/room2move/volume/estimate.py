"""Turn detections into a priced inventory.

Two volume strategies, both transparent on purpose:

* ``catalog``  -- each class takes its typical packed volume from the
  catalogue. Robust and explainable; the default.
* ``scaled``   -- when a reference object of known real-world width is in
  frame, estimate a pixels-per-metre scale from it and adjust each item's
  volume by how its apparent width compares to the class's typical width.
  Falls back to ``catalog`` for any item when no reference is available.

The scaled strategy is a pragmatic stand-in for true metric depth; the
codebase is structured so a depth/segmentation estimator can replace it
without touching the API or the catalogue.
"""

from __future__ import annotations

from typing import Iterable, List, Optional

from room2move.types import Detection, Inventory, InventoryItem
from room2move.volume.catalog import FurnitureCatalog


class VolumeModel:
    def __init__(
        self,
        catalog: Optional[FurnitureCatalog] = None,
        strategy: str = "catalog",
        min_confidence: float = 0.25,
    ):
        if strategy not in ("catalog", "scaled"):
            raise ValueError("strategy must be 'catalog' or 'scaled'")
        self.catalog = catalog or FurnitureCatalog.load()
        self.strategy = strategy
        self.min_confidence = min_confidence

    def _scale_factor(
        self, detections: List[Detection], reference_label: Optional[str]
    ) -> Optional[float]:
        """pixels-per-metre inferred from the reference object, or None."""
        if not reference_label:
            return None
        refs = [d for d in detections if d.label == reference_label]
        if not refs:
            return None
        # Use the most confident reference instance.
        ref = max(refs, key=lambda d: d.confidence)
        real_w = self.catalog.get(reference_label).reference_width_m
        if real_w <= 0 or ref.width_px <= 0:
            return None
        return ref.width_px / real_w  # px per metre

    def estimate(
        self,
        detections: Iterable[Detection],
        reference_label: Optional[str] = None,
    ) -> Inventory:
        dets = [d for d in detections if d.confidence >= self.min_confidence]
        px_per_m = (
            self._scale_factor(dets, reference_label)
            if self.strategy == "scaled"
            else None
        )

        items: List[InventoryItem] = []
        for d in dets:
            entry = self.catalog.get(d.label)
            volume = entry.volume_m3

            if px_per_m:
                apparent_w_m = d.width_px / px_per_m
                ratio = apparent_w_m / entry.reference_width_m
                # Volume scales with the cube of a linear dimension; clamp to
                # a sane band so one bad box can't explode the quote.
                ratio = max(0.5, min(2.0, ratio))
                volume = round(entry.volume_m3 * (ratio**3), 3)

            items.append(
                InventoryItem(
                    label=d.label,
                    confidence=d.confidence,
                    volume_m3=volume,
                    needs_disassembly=entry.needs_disassembly,
                    box=d.box,
                )
            )
        return Inventory(items=items)


def build_inventory(
    detections: Iterable[Detection],
    catalog: Optional[FurnitureCatalog] = None,
    **kwargs,
) -> Inventory:
    """Convenience one-shot: detections -> Inventory with default settings."""
    return VolumeModel(catalog=catalog, **kwargs).estimate(detections)
