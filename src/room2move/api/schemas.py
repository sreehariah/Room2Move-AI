"""Pydantic response models for the REST API."""

from __future__ import annotations

from typing import List, Tuple

from pydantic import BaseModel, Field

from room2move.types import Inventory


class ItemOut(BaseModel):
    label: str
    confidence: float
    volume_m3: float
    needs_disassembly: bool
    box: Tuple[float, float, float, float]


class InventoryOut(BaseModel):
    items: List[ItemOut]
    total_volume_m3: float = Field(..., description="Sum of item volumes, m^3")
    item_count: int
    disassembly_count: int

    @classmethod
    def from_inventory(cls, inv: Inventory) -> "InventoryOut":
        return cls(
            items=[
                ItemOut(
                    label=i.label,
                    confidence=round(i.confidence, 4),
                    volume_m3=i.volume_m3,
                    needs_disassembly=i.needs_disassembly,
                    box=i.box,
                )
                for i in inv.items
            ],
            total_volume_m3=inv.total_volume_m3,
            item_count=inv.item_count,
            disassembly_count=inv.disassembly_count,
        )
