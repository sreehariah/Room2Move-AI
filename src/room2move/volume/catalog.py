"""Loader for the furniture catalogue (typical volumes & disassembly flags)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict

import yaml


def _default_catalog_path() -> Path:
    """Locate furniture_catalog.yaml for dev (editable) and installed layouts.

    Order: ROOM2MOVE_CATALOG env, repo-relative (editable install), then the
    working dir's configs/ (set by the Docker image's WORKDIR). Falls back to
    the repo-relative path so a missing-file error is clear.
    """
    env = os.getenv("ROOM2MOVE_CATALOG")
    if env:
        return Path(env)
    candidates = [
        Path(__file__).resolve().parents[3] / "configs" / "furniture_catalog.yaml",
        Path.cwd() / "configs" / "furniture_catalog.yaml",
    ]
    for c in candidates:
        if c.exists():
            return c
    return candidates[0]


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
        path = Path(path) if path else _default_catalog_path()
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
