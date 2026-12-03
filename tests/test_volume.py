from room2move.types import Detection
from room2move.volume.catalog import FurnitureCatalog
from room2move.volume.estimate import VolumeModel, build_inventory


def test_catalog_known_and_fallback():
    cat = FurnitureCatalog.load()
    assert cat.get("couch").volume_m3 == 1.5
    assert cat.get("dining table").needs_disassembly is True
    # Unknown label falls back to defaults, not a crash.
    fallback = cat.get("spaceship")
    assert fallback.volume_m3 == 0.2
    assert fallback.needs_disassembly is False


def test_estimate_filters_low_confidence(sample_detections):
    inv = VolumeModel(min_confidence=0.25).estimate(sample_detections)
    labels = [i.label for i in inv.items]
    assert "book" not in labels           # 0.10 confidence dropped
    assert labels == ["couch", "dining table", "chair"]


def test_total_volume_and_disassembly_count(sample_detections):
    inv = build_inventory(sample_detections)
    # couch 1.5 + dining table 0.8 + chair 0.3
    assert inv.total_volume_m3 == 2.6
    assert inv.item_count == 3
    assert inv.disassembly_count == 1     # dining table


def test_scaled_strategy_uses_reference():
    # A couch twice its typical apparent width given a chair reference.
    dets = [
        Detection("chair", 0.9, (0.0, 0.0, 50.0, 100.0)),       # 50px = 0.5m -> 100 px/m
        Detection("couch", 0.9, (0.0, 0.0, 400.0, 100.0)),      # 400px = 4.0m vs typ 2.0m
    ]
    model = VolumeModel(strategy="scaled")
    inv = model.estimate(dets, reference_label="chair")
    couch = next(i for i in inv.items if i.label == "couch")
    # ratio 2.0 clamped -> volume 1.5 * 2^3 = 12.0
    assert couch.volume_m3 == 12.0


def test_scaled_falls_back_without_reference(sample_detections):
    model = VolumeModel(strategy="scaled")
    inv = model.estimate(sample_detections, reference_label="refrigerator")
    couch = next(i for i in inv.items if i.label == "couch")
    assert couch.volume_m3 == 1.5  # no reference in frame -> catalogue value


def test_invalid_strategy():
    import pytest

    with pytest.raises(ValueError):
        VolumeModel(strategy="magic")


def test_catalog_honours_env_path(tmp_path, monkeypatch):
    # Regression: installed/container layout resolves the catalog via env.
    import shutil
    from pathlib import Path
    from room2move.volume import catalog as cat_mod

    src = Path("configs/furniture_catalog.yaml")
    dst = tmp_path / "furniture_catalog.yaml"
    shutil.copy(src, dst)
    monkeypatch.setenv("ROOM2MOVE_CATALOG", str(dst))
    c = cat_mod.FurnitureCatalog.load()
    assert c.get("couch").volume_m3 == 1.5
