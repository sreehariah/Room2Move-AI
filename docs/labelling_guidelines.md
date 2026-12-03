# Labelling guidelines (room inventory)

These guidelines keep annotations consistent across labellers, which is the
single biggest lever on fine-tuned mAP.

## Classes

Label only the classes listed in `configs/data.yaml`. Keep the names
identical to the keys in `configs/furniture_catalog.yaml` so the volume
model can look each one up. Propose a new class in review before adding it —
a one-off class with 20 boxes hurts more than it helps.

## Boxes

- **Tight boxes.** The box hugs the visible extent of the object, including
  parts that stick out (chair legs, table legs). Do **not** include the
  shadow.
- **Occlusion.** Label the object if **≥ 30%** is visible; draw the box
  around the visible part only, not the guessed full extent.
- **Truncation (cut off by frame edge).** Label it; the box stops at the
  image border.
- **Groups.** Label each item separately when they are distinguishable
  (four dining chairs = four boxes). Only use a single box when individual
  items genuinely cannot be separated.
- **Minimum size.** Skip objects smaller than ~16 px on the long side — too
  small to detect or to quote.

## Ambiguous cases (decide once, write it down)

| Situation | Rule |
|-----------|------|
| Sofa-bed | Label as `couch` unless shown unfolded. |
| Bench vs small couch | Upholstered back → `couch`; flat/wooden → `bench`. |
| Built-in oven under a counter | Label `oven`; it still affects disassembly. |
| Wall-mounted TV | Label `tv`; mounting is noted in disassembly, not geometry. |
| Reflections in mirrors/windows | Never label reflected objects. |

## Quality bar

- Two labellers on a 50-image sample should reach **IoU ≥ 0.7** agreement
  on matched boxes and the same class on **≥ 95%** of items.
- Spot-check 10% of every batch; send disagreements back with the rule that
  settles them, and update this file when a new rule is needed.
