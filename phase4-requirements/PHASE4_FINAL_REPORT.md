# Phase 4 — Dataset Requirements & Collection Planning (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Research & planning only — no datasets downloaded, no models trained, no application code modified.

Answers the four questions: **how much data we need · what we already have · what is missing · how much work before Colab.**

---

## Deliverables (this folder: `wardrobe-os/research/phase4-requirements/`)

| File | Contents |
|---|---|
| `class_requirements.csv` | 66 classes × pilot / initial / strong targets + difficulty + rationale |
| `public_dataset_availability.csv` | 118 rows: per class × dataset, mapping type/confidence, reliability, count status, **exact file to compute the count**, license, commercial flag |
| `custom_collection_plan.csv` | 66 classes × custom instances + flat-lay/hanger/folded/on-person split + priority |
| `annotation_workload.md` | Workload maths + assumptions (~470–663 h) |
| `dataset_preparation_plan.md` | Split / balance / leakage / QA / versioning |
| `PHASE4_FINAL_REPORT.md` | This file |

All targets are **defensible, not arbitrary** (see "Basis" below).

## Basis for the targets (no made-up numbers)

Grounded in published guidance (cited in chat): **VIAME** tiers (50–200 small / 200–500 medium / 500+ large annotations per class), the commonly-cited **~200 boxes/class** floor, **Shahinfar et al. 2020** diminishing-returns band of **150–500 images/class**, and **YOLOv5's** ≥1,500 images / ~10k instances/class as the strong-performance ceiling. Few-shot (<10/class) was rejected as too low for production. Targets scale by difficulty: low-variation accessories sit at the small/medium tier; high-variation drape/ethnic/fine-grained footwear scale toward the large tier.

## 1. How much we need (initial fine-tuning tier)

| | Instances |
|---|---|
| Pilot (pipeline sanity) | **~3,850** |
| **Initial fine-tuning** | **~19,000** |
| Strong / future | ~56,600 |

Images ≠ instances: one on-person image yields ~3 garment instances; a flat-lay ~1. All targets are counted in **annotated instances**.

## 2. What we already have (public datasets)

**Honest status: per-class counts are UNKNOWN until computed.** The public datasets publish *totals*, not per-category instance counts in text (DeepFashion2's are in Figure 3(b); ModaNet's require grouping the JSON). So `public_dataset_availability.csv` records, for every supported class, **the exact file and operation needed to get the number** rather than a fabricated count.

- **36 of 66 classes** have *some* public support; **30 have zero** (all Indian ethnic, all fine footwear subtypes, backpack, palazzo, ethnic headwear).
- Of the 36 supported, **most mappings are approximate** — flagged `reliable_fine_grained = NO` so they are never silently trusted as fine-grained labels.
- **Licensing gates usable volume:** only Fashionpedia (CC BY 4.0) is commercial-safe. DeepFashion2 / ModaNet / DeepFashion v1 / iMaterialist are research/non-commercial — usable for pretraining/benchmarking, not a shipped commercial model.

**To turn "unknown" into real numbers (next action), compute from:**
- Fashionpedia: `instances_attributes_train2020.json` → count annotations by `category_id`
- DeepFashion2: `train/annos/*.json` → count `category_id` (or read Fig 3(b))
- ModaNet: `modanet2018_instances_train.json` → group by `category_id`
- DeepFashion v1: `Anno_coarse/list_category_img.txt` → per-category **image** counts (image-level, no masks)

## 3. What is missing (the custom gap)

**15,400 custom instances (~14,042 images)** must be collected and annotated:

| Priority | What | Instances |
|---|---|---|
| **P1** | Indian traditional/ethnic (15 classes) | ~5,000 |
| **P2** | Fine footwear subtypes + ethnic footwear/headwear/backpack/palazzo | ~5,400 |
| **P3** | Wardrobe-condition top-ups (flat-lay/hanger/folded) for 36 public classes | ~5,000 |
| P4 | Deferred (raincoat etc.) | 0 now |

Capture distribution across the whole custom set: **flat-lay 5,917 · hanger 4,861 · folded 2,568 · on-person 2,060** — reflecting that a wardrobe app mostly sees flat/hung/folded garments, the exact conditions **no public dataset contains**.

## 4. How much work before Colab

- **Custom annotation: ~663 h manual, ~470 h with SAM-assisted masking** (~110 / 78 person-days solo; ~26–37 days for a 3-person team).
- Attribute labelling is ~⅓ of that — tool it with dropdowns/defaults.
- Public ingestion adds only ~tens of QC hours (scripted conversion + targeted spot-checks of approximate labels).
- Preparation gate chain (quality → dedup → validate → leakage-safe split → balance → freeze/version) must run before training.

## Verified vs assumed (per standing rule)

- **Verified:** dataset totals & licenses (Phase 1), category mappings (Phase 3), the *fact* that per-class public counts are not published in text (confirmed this phase).
- **Assumed / recommended:** per-class targets (from published tiers, not dataset facts); annotation timings (industry mid-range — replace with your measured rates); the 15,400 custom figure follows directly from the targets × scope.
- **Not invented:** every public per-class count is marked `UNKNOWN_COMPUTE` with its source file. No count was fabricated.

## Open items before Phase 5 (training)

1. **Run the four count-computations above** to replace `UNKNOWN_COMPUTE` with real availability (this decides how much public data offsets the 19,000 target).
2. **Commercial vs non-commercial decision** — fixes whether DF2/ModaNet/DFv1 may feed the shipped model.
3. **Confirm annotation timings** against a 50-image calibration batch to firm up the hour estimate.
4. Confirm the two Phase-3 partial-verification items (DFv1 lower-body strings, ModaNet id order) before writing ingestion code.

*End of Phase 4. Nothing downloaded, trained, or modified outside this research folder.*
