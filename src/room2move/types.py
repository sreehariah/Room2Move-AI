"""Plain dataclasses shared across the pipeline.

Kept dependency-free (no torch, no pydantic) so every layer -- preprocessing,
detection, volume -- and the test suite can import them cheaply. The API layer
converts these to pydantic response models at the edge.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple


@dataclass(frozen=True)
class Detection:
    """A single detected object in an image."""

    label: str
    confidence: float
    # Bounding box in pixels, (x1, y1, x2, y2), top-left origin.
    box: Tuple[float, float, float, float]

    @property
    def width_px(self) -> float:
        return abs(self.box[2] - self.box[0])

    @property
    def height_px(self) -> float:
        return abs(self.box[3] - self.box[1])

    @property
    def area_px(self) -> float:
        return self.width_px * self.height_px


@dataclass(frozen=True)
class InventoryItem:
    """A detection enriched with moving-quote information."""

    label: str
    confidence: float
    volume_m3: float
    needs_disassembly: bool
    box: Tuple[float, float, float, float]


@dataclass
class Inventory:
    """The full result for one image or video."""

    items: List[InventoryItem] = field(default_factory=list)

    @property
    def total_volume_m3(self) -> float:
        return round(sum(i.volume_m3 for i in self.items), 3)

    @property
    def item_count(self) -> int:
        return len(self.items)

    @property
    def disassembly_count(self) -> int:
        return sum(1 for i in self.items if i.needs_disassembly)

    def to_dict(self) -> dict:
        return {
            "items": [
                {
                    "label": i.label,
                    "confidence": round(i.confidence, 4),
                    "volume_m3": i.volume_m3,
                    "needs_disassembly": i.needs_disassembly,
                    "box": [round(c, 1) for c in i.box],
                }
                for i in self.items
            ],
            "total_volume_m3": self.total_volume_m3,
            "item_count": self.item_count,
            "disassembly_count": self.disassembly_count,
        }
