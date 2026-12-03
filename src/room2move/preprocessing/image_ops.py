"""OpenCV pre-processing used before detection.

These operations are the sort of thing that improves detection on real
phone photos of rooms: consistent letterboxed input size, exposure
normalisation for dim or back-lit rooms, and frame sampling for video walk-
throughs.
"""

from __future__ import annotations

from typing import Iterator, Tuple

import cv2
import numpy as np


def letterbox(
    image: np.ndarray,
    new_size: int = 640,
    color: Tuple[int, int, int] = (114, 114, 114),
) -> Tuple[np.ndarray, float, Tuple[int, int]]:
    """Resize keeping aspect ratio and pad to a square ``new_size``.

    Returns the padded image, the scale factor applied, and the (left, top)
    padding in pixels, so detections can be mapped back to the original
    image coordinates.
    """
    if image.ndim != 3:
        raise ValueError("expected an HxWx3 image")
    h, w = image.shape[:2]
    scale = min(new_size / h, new_size / w)
    nh, nw = int(round(h * scale)), int(round(w * scale))
    resized = cv2.resize(image, (nw, nh), interpolation=cv2.INTER_LINEAR)

    canvas = np.full((new_size, new_size, 3), color, dtype=image.dtype)
    top = (new_size - nh) // 2
    left = (new_size - nw) // 2
    canvas[top : top + nh, left : left + nw] = resized
    return canvas, scale, (left, top)


def auto_orient(image: np.ndarray, angle: int) -> np.ndarray:
    """Rotate by a multiple of 90 degrees (phone EXIF orientation fix)."""
    angle = angle % 360
    if angle == 0:
        return image
    if angle == 90:
        return cv2.rotate(image, cv2.ROTATE_90_CLOCKWISE)
    if angle == 180:
        return cv2.rotate(image, cv2.ROTATE_180)
    if angle == 270:
        return cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    raise ValueError("angle must be a multiple of 90")


def enhance(image: np.ndarray, clip_limit: float = 2.0) -> np.ndarray:
    """CLAHE on the luminance channel to lift detail in dim rooms.

    Works on a copy; contrast-limited adaptive histogram equalisation keeps
    colours natural while recovering under/over-exposed areas.
    """
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(8, 8))
    l = clahe.apply(l)
    return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)


def sample_video_frames(path: str, every_n: int = 15) -> Iterator[np.ndarray]:
    """Yield every ``every_n``-th frame of a video.

    A room walk-through has huge frame-to-frame overlap; sampling keeps
    detection cheap while still seeing every item at least once.
    """
    if every_n < 1:
        raise ValueError("every_n must be >= 1")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise FileNotFoundError(f"could not open video: {path}")
    try:
        idx = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % every_n == 0:
                yield frame
            idx += 1
    finally:
        cap.release()
