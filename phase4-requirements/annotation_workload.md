# Annotation Workload Estimate — Phase 4

**Date:** 2026-11-19 · Derived from `custom_collection_plan.csv` and `class_requirements.csv`. Estimate only — no annotation performed.

## Scope aggregates (initial fine-tuning tier, 66 classes)

| Metric | Instances | Basis |
|---|---|---|
| Pilot total | **~3,850** | sum of per-class pilot targets |
| **Initial fine-tuning total** | **~19,000** | sum of per-class initial targets |
| Strong/future total | ~56,600 | sum of per-class strong targets |
| **Custom instances to collect+annotate** | **15,400** | `custom_collection_plan.csv` (29 custom-scope classes in full + wardrobe-condition top-ups for 36 public classes) |
| Custom images (approx) | ~14,042 | flat-lay/hanger/folded ≈1 instance/image; on-person ≈3 instances/image |

> The ~19,000 initial target minus the 15,400 custom instances means roughly **3,600 instance-labels are expected to come from public datasets** for the 36 publicly-supported classes — but the exact available public counts are still **UNKNOWN until computed** from the annotation files named in `public_dataset_availability.csv`.

## Assumptions (stated explicitly)

1. **One bounding box + one instance mask per annotated garment instance.** Bbox is derived for free from the polygon's extent, so mask time subsumes bbox time.
2. Custom annotation is done on the **15,400 custom instances** (public data already carries masks/bboxes — we reuse, not redraw).
3. Per-instance manual timings (mid-skill annotator, polygon tool): **mask = 90 s**, **attributes (8 fields) = 45 s**, **QC review = 20 s**. These are mid-range industry figures; adjust to your team's measured throughput.
4. **8 attribute fields** labelled per instance on average (color, pattern, style, material, fit, sleeve_length, occasion + one of neckline/length/work_type).
5. Productive annotation day = **6 focused hours**.
6. SAM/auto-mask assist roughly **halves** mask time (90 s → 45 s) where it works; quoted as a second scenario.

## Custom-data annotation workload

| Task | Count | Rate | Time (manual) | Time (SAM-assisted) |
|---|---|---|---|---|
| Bounding boxes | 15,400 | (from mask) | — | — |
| Instance masks (polygons) | 15,400 | 90 s / 45 s | **385.0 h** | 192.5 h |
| Attribute labels (values) | 123,200 (15,400 × 8) | 45 s / instance | **192.5 h** | 192.5 h |
| QC / manual review | 15,400 | 20 s | **85.6 h** | 85.6 h |
| **Total** | | | **≈ 663 h** | **≈ 470 h** |

**In person-days (6 h/day):** ~**110 days manual**, ~**78 days SAM-assisted**. With a 3-person annotation team: ~**37 / 26 working days** respectively.

## Public-data ingestion review (rate-based — totals pending count computation)

No mask/bbox drawing (already annotated). Manual effort is **verification of mappings**, especially approximate ones:

| Activity | Policy | Rate | Example (per 10,000 ingested instances) |
|---|---|---|---|
| Approximate-label verification | 10% human spot-check | 15 s / checked | 1,000 × 15 s = **4.2 h** |
| Exact-label verification | 2% human spot-check | 15 s / checked | 200 × 15 s = **0.8 h** |
| Automated (mapping apply, condition tag, polygon↔RLE) | engineering, scripted | n/a | ~0 annotation h |

**Example:** ingesting ~60,000 public instances (mostly approximate) ≈ **~25 annotation-hours** of spot-check QC — small next to the custom workload, but **do not skip it**: approximate labels are the main label-noise risk.

## Headline

- **Custom annotation is the dominant cost: ~470–663 hours.**
- Attribute labelling is ~⅓ of it — worth tooling (dropdowns, class-conditioned defaults) to cut.
- Public-data reuse is cheap in annotation hours but needs scripted conversion + targeted QC.
- **Biggest lever:** SAM-assisted masking + good attribute UX ≈ 30% total reduction.
