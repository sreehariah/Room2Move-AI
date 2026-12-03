import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from room2move.api.main import app, get_pipeline
from room2move.pipeline import InventoryPipeline
from room2move.volume.estimate import VolumeModel


@pytest.fixture
def client(stub_detector):
    pipeline = InventoryPipeline(
        detector=stub_detector, volume_model=VolumeModel(), preprocess=True
    )
    app.dependency_overrides[get_pipeline] = lambda: pipeline
    yield TestClient(app)
    app.dependency_overrides.clear()


def _jpeg_bytes() -> bytes:
    img = np.full((120, 160, 3), 127, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def test_health():
    assert TestClient(app).get("/health").json()["status"] == "ok"


def test_inventory_happy_path(client):
    resp = client.post("/inventory", files={"file": ("room.jpg", _jpeg_bytes(), "image/jpeg")})
    assert resp.status_code == 200
    body = resp.json()
    assert body["item_count"] == 3
    assert body["total_volume_m3"] == 2.6
    assert body["disassembly_count"] == 1
    labels = {i["label"] for i in body["items"]}
    assert "book" not in labels


def test_inventory_empty_upload(client):
    resp = client.post("/inventory", files={"file": ("x.jpg", b"", "image/jpeg")})
    assert resp.status_code == 400


def test_inventory_undecodable(client):
    resp = client.post(
        "/inventory", files={"file": ("x.jpg", b"not-an-image", "image/jpeg")}
    )
    assert resp.status_code == 422
