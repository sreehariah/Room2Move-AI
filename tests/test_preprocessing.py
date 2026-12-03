import numpy as np
import pytest

from room2move.preprocessing import auto_orient, enhance, letterbox


def test_letterbox_square_and_mapping(blank_image):
    out, scale, (left, top) = letterbox(blank_image, new_size=640)
    assert out.shape == (640, 640, 3)
    # 640x480 image -> scale by 640/640 width? min(640/480, 640/640)=1.0
    assert scale == pytest.approx(1.0)
    assert top == (640 - 480) // 2
    assert left == 0


def test_letterbox_preserves_aspect():
    img = np.zeros((200, 400, 3), dtype=np.uint8)
    out, scale, (left, top) = letterbox(img, new_size=640)
    assert out.shape == (640, 640, 3)
    assert scale == pytest.approx(640 / 400)
    # scaled height 320 -> vertical padding 160 each side
    assert top == 160
    assert left == 0


def test_auto_orient_roundtrip(blank_image):
    rotated = auto_orient(blank_image, 90)
    assert rotated.shape == (640, 480, 3)
    assert auto_orient(blank_image, 0).shape == blank_image.shape


def test_auto_orient_rejects_non_90():
    with pytest.raises(ValueError):
        auto_orient(np.zeros((10, 10, 3), np.uint8), 45)


def test_enhance_keeps_shape(blank_image):
    out = enhance(blank_image)
    assert out.shape == blank_image.shape
    assert out.dtype == blank_image.dtype


def test_letterbox_rejects_non_image():
    with pytest.raises(ValueError):
        letterbox(np.zeros((10, 10), np.uint8))
