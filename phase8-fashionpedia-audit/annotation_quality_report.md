# Phase 8 — Fashionpedia Annotation Quality Report

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Source:** the real Phase 5 extraction of Fashionpedia (train+val annotations), 342,182 instances. Every figure below is from that run (`fashionpedia_first_run_report.md` / `outputs/raw/fashionpedia_by_original_category.csv`). Nothing is fabricated.

---

## Task 3 — annotation quality investigation (actual findings)

### 3.1 Masks vs bounding boxes: 342,182 masks vs 342,172 bboxes (10 missing)

Every one of the 342,182 annotations has a valid segmentation mask (`n_masks == n_instances` for all 46 categories, `n_invalid == 0`). **10 annotations have a mask but no valid bounding box.** They are confined to exactly four categories:

| Category | instances | bboxes | missing |
|---|---|---|---|
| neckline | 35,187 | 35,186 | 1 |
| belt | 7,015 | 7,014 | 1 |
| bead | 5,191 | 5,189 | 2 |
| rivet | 5,036 | 5,030 | 6 |
| **total** | | | **10** |

**Why:** the extractor counts a bbox only when the `bbox` field is a 4-list with positive width and height (`bb[2]>0 and bb[3]>0`). These 10 annotations have a degenerate/zero-area or absent bbox while still carrying a valid polygon. 9 of the 10 are garment parts/trims (neckline, bead, rivet); **only 1 (a single belt) touches a class we would train.**

**Impact & fix:** negligible (0.003% of annotations; 1 instance in any usable class). At ingestion, **derive the bbox from the polygon extent** (standard COCO practice) so no usable instance is dropped. No data is discarded now — the 10 are counted and surfaced here.

### 3.2 Are segmentation polygons valid?

**Proven:** `n_masks == n_instances` across all categories and `n_invalid == 0`, meaning every annotation passed the extractor's polygon test — at least one polygon with ≥ 6 coordinates (≥ 3 points), or a valid RLE. So there are **no empty, stub, or mask-less annotations.**
**Not yet proven (needs the polygons themselves, available in Colab):** geometric soundness beyond point-count — self-intersections, out-of-image vertices, sub-pixel area. Recommend a one-pass geometric check (shapely `is_valid` + area > threshold) before training; it was out of scope for the count extractor.

### 3.3 Do annotation records have valid image references?

**Yes — clean.** The extractor's issue log reads **"no issues detected"**, which means its three reference checks all passed:
- **0 duplicate image IDs** (`n_duplicate_image_ids = 0`),
- **0 annotations pointing to an image_id not in `images`** (no orphan-image issue raised),
- **0 annotations referencing a category_id not in `categories`** (no orphan-category issue raised).

Every annotation resolves to a real image and a real category.

### 3.4 Do multiple annotations refer to parts of the same garment?

**Yes — heavily, and this is the single most important quality fact.** Fashionpedia annotates garment **parts as separate instances on the same garment**. Evidence from instances-per-image ratios:

| Part | instances | images with it | instances / image |
|---|---|---|---|
| sleeve | 60,890 | 30,207 | **2.02** (two sleeves per top) |
| pocket | 27,720 | 13,462 | 2.06 |
| neckline | 35,187 | 34,055 | 1.03 |
| collar | 10,377 | 10,009 | 1.04 |

A single photographed shirt yields one "shirt" instance **plus** a neckline, a collar, two sleeves, two pockets, buttons/zippers, etc. — each a separate annotation. Therefore **the raw annotation count (342,182) massively overstates the number of wearable items.** Counting annotations as items would inflate every downstream estimate.

### 3.5 Summary of quality

| Check | Result |
|---|---|
| Reconciliation (Σ category == total) | **OK** (342,182 == 342,182) |
| Invalid annotations (no bbox & no mask) | **0** |
| Masks present | **100%** (342,182) |
| Valid bboxes | 342,172 (10 derivable-from-mask gaps, 1 in a usable class) |
| Duplicate image IDs | **0** |
| Orphan image / category refs | **0** |
| Polygon point-count validity | **100%** pass; geometric validity not yet checked |
| Parts annotated as separate instances | **Yes** — ~51% of all annotations are parts/trims, not items |

**Bottom line:** the annotation set is clean and internally consistent. The only real caveat is conceptual, not corrupt — **an annotation is not a wearable item**, because half of them are garment parts and decorations.
