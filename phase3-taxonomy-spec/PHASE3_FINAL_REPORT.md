# Phase 3 — Final Taxonomy & Dataset Specification Report

**Project:** Wardrobe OS — Garment Intelligence
**Date:** 2026-11-19
**Mode:** Research & specification only — no datasets downloaded, no models trained, no application code modified, no architecture finalized.

---

## 1. What was produced

Four machine-readable/structured deliverables in this folder (`wardrobe-os/research/phase3-taxonomy-spec/`), all validated:

| File | Purpose | Validation |
|---|---|---|
| `canonical_categories.json` | The finalized taxonomy: 7 macro-categories, **66 classes**, 3 special outcomes, definitions, aliases, inclusion/exclusion rules, scope tags. | ✅ parses; append-only ID blocks |
| `dataset_mapping.json` | **75 mapping rows** from Fashionpedia / iMaterialist / DeepFashion2 / ModaNet / DeepFashion v1 → canonical, with type, confidence, verbatim original labels, conversion notes, unresolved-ambiguity list. | ✅ parses; all canonical IDs resolve |
| `annotation_schema.json` | Unified COCO-compatible record: image metadata, bbox, masks, one category + separate attribute fields, capture conditions, provenance + licensing. 2 sample records. | ✅ parses |
| `training_scope.md` | Tier 1 (public-trainable ~31) / Tier 2 (custom ~26) / Tier 3 (deferred). | ✅ |

**Integrity check run:** every `canonical_class_id` referenced in the mapping exists in the taxonomy (0 dangling references). Scope split: 36 initial / 29 custom / 1 deferred classes.

## 2. Decisions applied (from your Phase-3 brief)

- ✅ Kept the six macro-categories; **added `one_piece` (id 4)** containing `dress`, `jumpsuit`, `romper`.
- ✅ Indian traditional clothing kept as its own macro-category (`traditional_ethnic`, id 5; classes 501–515).
- ✅ Full target taxonomy (66 classes) **distinguished from the smaller initial ML scope** (~31) via `scope` tags and `training_scope.md`.
- ✅ **Overlaps resolved** with explicit rules: `hoodie`→upperwear `sweatshirt_hoodie` (soft material) vs jacket-weight→`jacket`; `vest`→`waistcoat_vest` (layering) vs `tank_camisole` (base); `kurta`→men's ethnic 509 vs women's `kurti` 504 vs Western `blouse_top`; `jacket` (≤hip) vs `coat_overcoat` (below hip) vs `blazer` (tailored).
- ✅ `other` / `unknown` / `not_visible` added as distinct outcomes (900/901/902).
- ✅ **Classification separated from attributes** — one `canonical_class_id` per garment, plus independent fields: colour, pattern, style, material, fit, sleeve_length, occasion, neckline, length, work_type (ethnic), closure.
- ✅ Original labels preserved verbatim; **approximate mappings never relabeled exact** (`mapped_from_approximate` flag carries through to every annotation record).

## 3. Honest limits (verified vs assumed)

- **Verified from official docs this session:** Fashionpedia's 46 category strings (API file), DeepFashion2's 13 (README), DeepFashion-v1 upper/full groups (CVPR supplementary), iMaterialist = same 46-cat taxonomy as Fashionpedia.
- **Partially verified:** DeepFashion-v1 lower-body 16 strings; ModaNet numeric ID order (names verified, order assumed from standard repo). Both flagged in `dataset_mapping.json` → `unresolved_ambiguities`.
- **Design proposals (not dataset facts):** the taxonomy itself, class granularity, tier assignments. These are recommendations to ratify.
- **No invented annotations:** where a dataset lacks a label (all Indian ethnic, footwear subtypes, flat-lay/hanger/folded conditions), the spec says so explicitly rather than fabricating support.

## 4. How this feeds Phase 4 (requirements, balance, workload, collection)

These specs are the inputs the next phase needs to compute real numbers:

1. **Dataset requirements** — `dataset_mapping.json` (confidence + mapping type per label) lets you estimate *usable* instances per canonical class from each public source, weighting approximate mappings down. Tier 1 of `training_scope.md` is the candidate pretraining set.
2. **Class balance** — the taxonomy's 66 classes + the mapping give the target distribution. You can now quantify the imbalance: ~31 classes with public support vs ~26 with **zero** (all ethnic + footwear subtypes), which tells you exactly where augmentation/oversampling and custom collection must concentrate.
3. **Annotation workload** — `annotation_schema.json` fixes what every annotation must contain (mask + one category + attribute fields + provenance). Multiply required-instances-per-class × fields-per-instance to size the labeling effort; custom (`native`) data needs full attribute labeling, public data needs only mapping + condition tagging.
4. **Custom image collection** — Tier 2 + the four capture conditions (flat_lay/hanger/folded/on_person) define the shot list. Priority: Indian ethnic (501–515) → footwear subtypes → flat-lay/hanger/folded views of Tier-1 garments. Owned data is also the only commercially-clean source.

## 5. Open decisions for you before Phase 4

1. **Per-class target instance counts** — set the numbers (e.g. 150–300 initial, 500+ for high-variance ethnic classes) so Phase 4 can compute totals.
2. **Commercial vs non-commercial** — this determines whether DeepFashion2/ModaNet/DFv1 may feed the *shipped* model or only research. It changes the usable public volume dramatically.
3. **Watch (707)** — keep in Tier 1 (Fashionpedia, likely too few) or move to Tier 2 custom?
4. **Confirm the two partial-verification items** (DFv1 lower-body strings, ModaNet ID order) by reading the official files before ingestion tooling is built.

---

### Provenance & licensing (carried through, unchanged)
Fashionpedia = CC BY 4.0 (verify image rights) · iMaterialist 2019 = Kaggle/research · DeepFashion2 = access-form, unstated → non-commercial · ModaNet = CC BY-NC 4.0 (annotations; PaperDoll images separate) · DeepFashion v1 = non-commercial research only. Encoded per-record in `annotation_schema.json` (`license`, `commercial_use_allowed`, `attribution_required`).

*End of Phase 3. Nothing was downloaded, trained, finalized, or written outside this research folder.*
