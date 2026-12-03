# Room2Move-AI — usage & testing guide

A hands-on walkthrough you can follow top-to-bottom. Each **module** has a
_what it is_, a _how to run it_, and a _how to verify it_ so you can test the
system one piece at a time.

Modules covered:

1. [Setup](#1-setup)
2. [Preprocessing (OpenCV)](#2-preprocessing-opencv)
3. [Volume model](#3-volume-model)
4. [Detection (YOLO)](#4-detection-yolo)
5. [CLI](#5-cli)
6. [REST API (FastAPI)](#6-rest-api-fastapi)
7. [Web frontend (Next.js)](#7-web-frontend-nextjs)
8. [Running the test suite](#8-running-the-test-suite)
9. [Training & evaluation](#9-training--evaluation)

---

## 1. Setup

```bash
# backend
python -m venv .venv && source .venv/bin/activate

# light install: volume model, preprocessing, API, tests — no torch
pip install -e ".[dev]"

# OR full install incl. YOLO/torch for real detection and training
pip install -e ".[full]"
```

**Verify:**

```bash
python -c "import room2move; print(room2move.__version__)"   # -> 0.1.0
```

The two installs matter: `[dev]` is enough to exercise every module **except**
real model inference, and it installs in seconds with no GPU. Reach for
`[full]` only when you want the detector to actually run on images.

---

## 2. Preprocessing (OpenCV)

**What it is.** Image/video operations applied before detection —
letterboxing to a square input, EXIF orientation fixes, CLAHE exposure
correction for dim rooms, and frame sampling for video walk-throughs.
See [`image_ops.py`](../src/room2move/preprocessing/image_ops.py).

**Try it:**

```python
import numpy as np
from room2move.preprocessing import letterbox, enhance, auto_orient

img = np.full((480, 640, 3), 127, dtype=np.uint8)

padded, scale, (left, top) = letterbox(img, new_size=640)
print(padded.shape, scale, (left, top))   # (640, 640, 3) 1.0 (0, 160)

print(enhance(img).shape)                  # (480, 640, 3) — contrast-corrected
print(auto_orient(img, 90).shape)          # (640, 480, 3) — rotated
```

**Verify:** `letterbox` returns a square canvas plus the `scale` and padding
you need to map boxes back to original coordinates; `enhance`/`auto_orient`
preserve dtype and expected shapes. Covered by
[`tests/test_preprocessing.py`](../tests/test_preprocessing.py).

---

## 3. Volume model

**What it is.** Turns detections into a priced inventory. Each class maps to
a typical packed volume (m³) and a disassembly flag from
[`configs/furniture_catalog.yaml`](../configs/furniture_catalog.yaml).
Optionally scales volume by apparent size when a reference object of known
width is in frame. Deliberately auditable — see
[`estimate.py`](../src/room2move/volume/estimate.py).

**Try it:**

```python
from room2move.types import Detection
from room2move.volume import build_inventory

inv = build_inventory([
    Detection("couch", 0.91, (10, 20, 210, 120)),
    Detection("dining table", 0.84, (300, 50, 500, 180)),
    Detection("book", 0.10, (600, 10, 620, 30)),   # dropped: low confidence
])
print(inv.total_volume_m3)      # 2.3
print(inv.item_count)           # 2
print(inv.disassembly_count)    # 1  (dining table)
```

**Verify:** low-confidence detections are filtered, unknown labels fall back
to catalogue defaults (no crash), and the `scaled` strategy adjusts volumes
only when the reference object is present. Covered by
[`tests/test_volume.py`](../tests/test_volume.py).

---

## 4. Detection (YOLO)

**What it is.** A thin Ultralytics wrapper, [`Detector`](../src/room2move/detection/model.py),
lazy-importing torch so the rest of the package stays light. Works on a
COCO-pretrained `yolov8n.pt` out of the box (it already knows couch, bed,
table, chair, tv, fridge…).

**Try it** (needs `pip install -e ".[full]"`):

```python
import cv2
from room2move.detection import Detector

det = Detector(weights="yolov8n.pt", conf=0.25)   # downloads weights first run
dets = det.detect(cv2.imread("data/sample/living_room.jpg"))
for d in dets:
    print(d.label, round(d.confidence, 2), d.box)
```

**Verify:** you get `Detection` objects with sensible labels and boxes. With
only the `[dev]` install, `Detector.detect` raises a clear
`ImportError` telling you to install the `detection` extra — that is expected.

---

## 5. CLI

**What it is.** One entry point — `room2move` — for `detect`, `train` and
`evaluate`. See [`cli.py`](../src/room2move/cli.py).

**Try it:**

```bash
room2move --help

# single image -> inventory JSON (needs the full install + an image)
room2move detect data/sample/living_room.jpg

# a video walk-through, sampling every 15th frame
room2move detect walkthrough.mp4 --every-n 15
```

**Verify:** `--help` lists the three sub-commands; `detect` prints inventory
JSON (`items`, `total_volume_m3`, `item_count`, `disassembly_count`).

---

## 6. REST API (FastAPI)

**What it is.** The service the frontend (and any client) calls —
[`main.py`](../src/room2move/api/main.py). Endpoints: `GET /health`,
`POST /inventory` (multipart image upload). CORS is open to
`localhost:3000` for the web app.

**Run it:**

```bash
uvicorn room2move.api.main:app --reload       # http://127.0.0.1:8000
```

**Try it:**

```bash
curl http://127.0.0.1:8000/health
# {"status":"ok","version":"0.1.0"}

curl -F "file=@data/sample/living_room.jpg" http://127.0.0.1:8000/inventory
```

Interactive docs are auto-generated at **http://127.0.0.1:8000/docs** —
upload an image straight from the Swagger UI.

**Verify:** `/health` returns `ok`; `/inventory` returns an inventory JSON;
an empty upload gives `400`, an undecodable file gives `422`. The API routes
are tested with a mocked detector in
[`tests/test_api.py`](../tests/test_api.py), so you can verify behaviour
without torch.

---

## 7. Web frontend (Next.js)

**What it is.** A Next.js + TypeScript + Tailwind UI in [`web/`](../web). Drag
a room photo in, watch detection boxes animate onto it, and read an inventory
panel with per-item volumes and disassembly badges.

**Run it:**

```bash
cd web
npm install
npm run dev            # http://localhost:3000
```

Optionally point it at the API (defaults to `http://127.0.0.1:8000`):

```bash
echo 'NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000' > web/.env.local
```

### Landing

Drag-and-drop zone, with a one-click sample so you can try it with no
backend. The status pill (top right) shows **API connected** when the backend
is up, or **demo mode** when it isn't.

![Landing page](screenshots/01-landing.png)

### Results

Press **"Try it with a sample room"** (or upload your own photo with the API
running). Detection boxes animate onto the image, colour-coded per class, and
the panel shows total m³, item count, items to dismantle, and a hoverable
list. Hovering an item highlights its box, and vice-versa.

![Detection results](screenshots/02-results.png)

**Verify, step by step:**

| Step | Expected |
|------|----------|
| Open `localhost:3000` | Hero + dashed dropzone; status pill reads *demo mode* or *API connected*. |
| Click *Try it with a sample room* | Spinner, then a sample room with 6 coloured boxes. |
| Read the stat tiles | `3.15 m³ total`, `6 items`, `1 to dismantle`. |
| Hover a list row | Its box brightens; the others dim. |
| *Dining table* row | Shows an amber **DISMANTLE** badge. |
| *New photo* → drag your own | With the API up, your photo is analysed live; without it, a prompt to start the API. |

---

## 8. Running the test suite

```bash
pytest -q
```

**Expected:** `23 passed`. The detector is mocked throughout, so the suite
runs on CI with no GPU, torch or weights. Scope:

- `test_preprocessing.py` — OpenCV ops
- `test_volume.py` — catalogue + volume strategies
- `test_evaluate.py` — measurement metrics (MAE / MAPE)
- `test_api.py` — API routes (mocked detector)
- `test_pipeline.py` — end-to-end wiring

---

## 9. Training & evaluation

**What it is.** Fine-tune YOLO on your own labelled rooms, then report
detection and measurement metrics. See
[`train.py`](../src/room2move/detection/train.py),
[`evaluate.py`](../src/room2move/detection/evaluate.py),
[`labelling_guidelines.md`](labelling_guidelines.md) and
[`metrics.md`](metrics.md).

**Run it** (needs the full install + labelled data in
[`configs/data.yaml`](../configs/data.yaml) format):

```bash
room2move train --data configs/data.yaml --model yolov8n.pt --epochs 50

room2move evaluate --model runs/room2move/weights/best.pt --data configs/data.yaml
```

**Verify:** `evaluate` prints aggregate **precision, recall, mAP@50,
mAP@50-95** plus a per-class breakdown. For measurement accuracy, compare
predicted vs ground-truth volumes with `evaluate_measurement` (MAE in m³ and
MAPE %) — see [`metrics.md`](metrics.md) for how to read each number and how
to watch for overfitting.
