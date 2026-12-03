# Room2Move-AI

> 📘 **New here? Start with the [Usage & Testing Guide](docs/USAGE.md)** — a
> module-by-module walkthrough with screenshots and how to verify each part.

Turn a photo or video of a room into a **moving inventory** — a list of
items, their estimated **volume in cubic metres**, and whether each item
likely needs **disassembly**. This is the kind of pipeline a moving or
storage business uses to produce a quote in minutes.

It is built around a fine-tunable **YOLO** object detector (Ultralytics),
**OpenCV** for pre-processing, a transparent **volume model**, and a
**FastAPI** service that the app layer (TypeScript / Next.js) can call over
REST.

```
image / video ──► preprocess (OpenCV) ──► YOLO detect ──► volume model ──► inventory JSON
```

## Why it is built this way

- **Detection** uses the YOLO family through Ultralytics. Out of the box a
  COCO-pretrained model already recognises common furniture (`chair`,
  `couch`, `bed`, `dining table`, `tv`, `refrigerator`, …), so the API runs
  with zero training. For production accuracy you fine-tune on your own
  labelled room images — see [Training](#training).
- **Volume** is deliberately a simple, auditable model: each class maps to a
  typical packed volume (m³) from a catalogue, optionally scaled by the
  detection's apparent size when a reference object of known width is in
  frame. A moving company needs numbers it can defend to a customer, not a
  black box.
- **Disassembly** is a per-class flag in the same catalogue (a wardrobe or a
  large dining table usually comes apart; a microwave does not).

## Run the whole stack with Docker

```bash
docker compose up --build
```

- Frontend → http://localhost:3000
- API docs → http://localhost:8000/docs

The frontend alone works in demo mode without the API. For free hosting and
GitHub-connected live deploys, see [docs/DEPLOY.md](docs/DEPLOY.md); for the
security posture, [docs/SECURITY.md](docs/SECURITY.md).

When a live API is configured, the frontend shows its status (`live API` /
`live API · asleep`) and wakes a sleeping free-tier backend on demand — with
no background polling, so it won't exhaust the host's free hours.

## Install

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[full]"      # full = detection + API + dev
# or, to run the volume model and tests without torch/ultralytics:
pip install -e ".[dev]"
```

## Quick start — run the API

```bash
uvicorn room2move.api.main:app --reload
# then:
curl -F "file=@data/sample/living_room.jpg" http://127.0.0.1:8000/inventory
```

Response (abridged):

```json
{
  "items": [
    {"label": "couch", "confidence": 0.91, "volume_m3": 1.5, "needs_disassembly": false},
    {"label": "dining table", "confidence": 0.84, "volume_m3": 0.8, "needs_disassembly": true}
  ],
  "total_volume_m3": 2.3,
  "item_count": 2
}
```

## Web frontend

A polished Next.js + TypeScript + Tailwind UI lives in [`web/`](web/):
drag-and-drop a room photo, watch detection boxes animate onto it, and read
an inventory panel with per-item volumes and disassembly badges. It has a
built-in **demo mode**, so it looks the part even with no backend running.

```bash
cd web && npm install && npm run dev   # http://localhost:3000
```

With the API running on port 8000 it analyses your own uploads; otherwise it
falls back to a bundled sample room. See [`web/README.md`](web/README.md).

## CLI

```bash
# single image → inventory JSON
room2move detect data/sample/living_room.jpg

# evaluate a fine-tuned model against a labelled set (precision / recall / mAP)
room2move evaluate --model runs/detect/train/weights/best.pt --data configs/data.yaml
```

## Training

1. Label room images in YOLO format and point `configs/data.yaml` at the
   splits. See [`docs/labelling_guidelines.md`](docs/labelling_guidelines.md).
2. Fine-tune from a pretrained checkpoint:

   ```bash
   room2move train --data configs/data.yaml --model yolov8n.pt --epochs 50
   ```

3. Evaluate; the report prints precision, recall, mAP@50 and mAP@50-95 per
   class and in aggregate.

## Project layout

```
src/room2move/
  preprocessing/   OpenCV image & video operations
  detection/       YOLO wrapper, training, evaluation
  volume/          volume + disassembly model and the furniture catalogue loader
  api/             FastAPI service and request/response schemas
configs/           furniture catalogue + YOLO dataset config
tests/             unit + API tests (run without torch)
docs/              labelling guidelines, metrics notes
```

## Testing

```bash
pytest            # volume model, preprocessing and API routes
```

The detector is mocked in API/CLI tests, so the suite runs on CI without
GPU, torch or model weights.
