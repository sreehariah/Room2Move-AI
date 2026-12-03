# Metrics

The job is two problems in a trench coat: **find the items** and **get the
number right**. We track both.

## Detection quality

Reported by `room2move evaluate` (Ultralytics validator):

- **Precision** — of the boxes we predict, how many are real. Low precision
  means phantom items inflate a quote.
- **Recall** — of the real items, how many we find. Low recall means we
  miss things the mover then has to add by hand.
- **mAP@50** — mean average precision at IoU 0.5; the headline "is detection
  working" number.
- **mAP@50-95** — the stricter COCO metric averaged over IoU 0.5–0.95;
  rewards tight, well-placed boxes. This is the one to optimise for.

Watch **per-class** recall, not just the mean: a 0.9 mean can hide a 0.4 on
`dining table` that quietly loses the most disassembly-heavy item.

### Overfitting

Compare train vs val mAP across epochs. A rising train mAP with a flat or
falling val mAP is overfitting — add data/augmentation or stop earlier
(`patience` in `TrainConfig`). The validation split must be of *rooms the
model never trained on*, ideally different homes, not random frames from the
same walk-through.

## Measurement quality

Reported by `evaluate_measurement` against ground-truth volumes:

- **MAE (m³)** — average absolute error on an item's volume.
- **MAPE (%)** — the same relative to the true volume; easier to reason
  about across big and small items.

A quote is the **sum** of item volumes, so also track error on the room
total — per-item errors partly cancel, and the total is what the customer
is billed on.

## Speed

Log inference latency per image (and FPS on sampled video frames). The
product promises a quote "in minutes"; a 4 K phone photo must detect in well
under a second on the target hardware for a video walk-through to stay
interactive.
