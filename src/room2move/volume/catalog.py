"""Loader for the furniture catalogue (typical volumes & disassembly flags)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import yaml

_DEFAULT_PATH = Path(__file__).resolve().parents[3] / "configs" / "furniture_catalog.yaml"


@dataclass(frozen=True)
class CatalogEntry:
    volume_m3: float
    needs_disassembly: bool
    reference_width_m: float


class FurnitureCatalog:
    """Maps a detector class label to its moving-quote properties.

    Unknown labels fall back to the catalogue's ``defaults`` block, so a
    newly fine-tuned class still produces a (conservative) quote instead of
    crashing the pipeline.
    """

    def __init__(self, entries: Dict[str, CatalogEntry], default: CatalogEntry):
        self._entries = entries
        self._default = default

    @classmethod
    def load(cls, path: str | Path | None = None) -> "FurnitureCatalog":
        path = Path(path) if path else _DEFAULT_PATH
        with open(path, "r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)

        defaults = raw.get("defaults", {})
        default = CatalogEntry(
            volume_m3=float(defaults.get("volume_m3", 0.2)),
            needs_disassembly=bool(defaults.get("needs_disassembly", False)),
            reference_width_m=float(defaults.get("reference_width_m", 0.5)),
        )

        entries: Dict[str, CatalogEntry] = {}
        for label, props in (raw.get("classes") or {}).items():
            entries[str(label)] = CatalogEntry(
                volume_m3=float(props.get("volume_m3", default.volume_m3)),
                needs_disassembly=bool(
                    props.get("needs_disassembly", default.needs_disassembly)
                ),
                reference_width_m=float(
                    props.get("reference_width_m", default.reference_width_m)
                ),
            )
        return cls(entries, default)

    def get(self, label: str) -> CatalogEntry:
        return self._entries.get(label, self._default)

    def __contains__(self, label: str) -> bool:
        return label in self._entries

    @property
    def labels(self) -> list[str]:
        return list(self._entries)
