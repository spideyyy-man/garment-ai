# Dataset Preparation Plan — Phase 4

**Date:** 2026-11-19 · Preparation strategy only — no data processed. Operates on the unified records defined in Phase 3's `annotation_schema.json`.

## 1. Splitting strategy

- **Ratios:** 70% train / 15% val / 15% test (per class).
- **Stratify on three axes simultaneously:** `canonical_class_id` × `capture_condition` × `source_dataset`. This keeps rare classes, each wardrobe condition (flat-lay/hanger/folded/on-person), and each dataset proportionally represented in every split.
- **Group-aware (leakage-safe) splitting — critical:**
  - **DeepFashion2** contains 873K consumer↔commercial **pairs** and multiple images of the same clothing identity → split by **clothing identity / pair id**, never by image, so the same garment never appears in two splits.
  - **ModaNet** sits on PaperDoll street images → near-duplicate frames possible; group by source image id.
  - **Custom data:** group by **physical garment id** — the same real shirt shot flat-lay + hanger + folded must land in ONE split, or the model memorizes the item.
- **Held-out "wardrobe realism" test slice:** reserve an extra test set that is 100% custom flat-lay/hanger/folded, to measure true in-app performance separate from public-data test metrics.

## 2. Class-balancing approach

- **Collection-level:** the Phase-4 targets already flatten the distribution (per-class floors), which is the primary balancer.
- **Rare classes (ethnic 501–515, footwear subtypes, watch):**
  - Oversampling / class-balanced sampler during training.
  - **Class-weighted loss** (inverse-frequency) as a backstop.
  - **Copy-paste augmentation** of segmented instances onto varied backgrounds — high leverage for masked ethnic garments.
- **Dominant classes (t_shirt, dress, trousers from public data):** cap per-class instances fed per epoch to avoid swamping; do NOT delete, just sample down.
- Track the live class histogram each dataset version; treat any class below its pilot target as "not yet trainable" and flag it.

## 3. Duplicate & leakage prevention

- **Perceptual-hash (pHash/dHash) dedup** across the whole pool before splitting; drop exact and near-duplicates.
- **Cross-dataset dedup:** Fashionpedia/iMaterialist share imagery lineage; DF1/DF2 share the DeepFashion family — hash-check for overlap between them.
- **Pair/identity grouping** (see §1) enforced as a hard constraint in the splitter.
- **Custom-vs-public bleed:** never let an augmented copy of a train image appear in val/test.
- Log every dropped duplicate with its reason in the version manifest.

## 4. Image-quality checks (gate before annotation)

- **Min resolution:** reject < 256 px on the short side (configurable).
- **Blur:** variance-of-Laplacian threshold; flag low-sharpness.
- **Exposure:** reject clipped (over/under-exposed) histograms.
- **Aspect/backgrounds:** allow varied, but log distribution so one background doesn't dominate a class.
- **Occlusion/crop:** if the garment is >X% cut off, label region `not_visible` rather than forcing a class.

## 5. Annotation validation

- **Schema validation:** every record must validate against `annotation_schema.json` (required fields, enum values, bbox/mask present where expected). Automated gate.
- **Mask↔bbox consistency:** bbox must equal polygon extent within tolerance; mask area > 0; mask inside image bounds.
- **Category sanity:** `canonical_class_id` exists in `canonical_categories.json`; approximate-origin labels carry `mapped_from_approximate=true`.
- **Inter-annotator agreement:** double-annotate a 5% sample; require IoU ≥ 0.85 (mask) and category agreement ≥ 0.95; arbitrate disagreements.
- **Attribute audit:** spot-check enum drift (e.g. color over-use of "unknown").
- **Ethnic-class expert review:** a domain reviewer verifies Indian-garment labels (saree vs lehenga vs anarkali are easy to confuse for non-experts).

## 6. Dataset versioning

- **Semantic versioning** of the dataset: `MAJOR` (taxonomy/schema change) . `MINOR` (new classes or large data add) . `PATCH` (fixes/relabels).
- **Immutable releases:** each version frozen with a content hash manifest (image ids, annotation ids, split assignment).
- **Tooling:** DVC or git-LFS for binaries + git for the JSON/CSV specs; never commit raw images to plain git.
- **Data card per release:** class histogram, condition distribution, source/license breakdown, known issues, diff vs previous version.
- **Provenance preserved:** every record keeps `source_dataset`, original label, mapping type/confidence, and license — so any version can be re-filtered for commercial-only (Fashionpedia + custom) at any time.

## Preparation order (gate chain)

1. Pool ingest → 2. Quality gate → 3. Dedup + overlap check → 4. Annotation (custom) / mapping apply (public) → 5. Schema + consistency validation → 6. Group-aware stratified split → 7. Balance config → 8. Freeze + version + data card → **ready for Colab training.**
