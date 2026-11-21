# Phase 5 — Public Dataset Count Extraction (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Read-only tooling + planning. No datasets downloaded, no models trained, no application code modified.

Goal: replace Phase 4's `UNKNOWN_COMPUTE` cells with **actual** per-category instance counts.

---

## Headline status

**The datasets are not present on this machine, so actual counts cannot be produced yet — and were not fabricated.** Instead this phase delivers:

1. **Validated, read-only extraction scripts** for all five datasets (logic proven on synthetic fixtures — self-test passes).
2. **Honest scaffold outputs** where every count cell = `PENDING_NO_DATA`, while all *structural* facts (targets, mapping relationships, license, which classes have exact/approximate/no public source) are real and filled in.
3. A one-command path to real numbers: configure `config/paths.json` → `python -I scripts/run_all.py`.

## Task 1 — Local availability check

Searched `Downloads`, `Desktop`, the project tree, and both drives for the signature files (`instances_attributes_train2020.json`, `modanet2018_instances_train.json`, `list_category_img.txt`, `train.csv`, etc.) and dataset-named directories. **None found — zero of five datasets are local.** (No auto-download performed, per rules.)

## Task 2 — Extraction scripts (built & validated)

`scripts/` — independent, reusable, read-only:

| Script | Dataset | Input format handled |
|---|---|---|
| `extract_fashionpedia.py` | Fashionpedia | COCO JSON (train+val) |
| `extract_imaterialist.py` | iMaterialist 2019 | `train.csv` RLE; reuses Fashionpedia's 46-cat map |
| `extract_deepfashion2.py` | DeepFashion2 | per-image `annos/*.json` (item1..itemN) |
| `extract_modanet.py` | ModaNet | COCO JSON |
| `extract_deepfashion_v1.py` | DeepFashion v1 | `list_category_*.txt` (image-level, **no masks**) |
| `common.py` | shared | COCO counter, mapping lookups, validation, safe CSV I/O |
| `aggregate.py` | — | builds the 5 deliverables; PENDING scaffolds when no data |
| `run_all.py` / `selftest_fixtures.py` | — | orchestrator / logic self-test |

Each script counts images and **instances** (distinct), groups by original category, maps to canonical, separates **exact vs approximate**, counts bboxes and masks, flags missing/invalid/malformed annotations, and writes CSV. **Self-test result: `ALL SELF-TESTS PASSED`** — instance/bbox/mask tallies, exact-vs-approx preservation, duplicate-image-id detection, orphan-category and malformed-annotation detection, and total reconciliation all verified on synthetic fixtures.

## Task 3 — Unified analysis (outputs/)

All five generated. Count columns are `PENDING_NO_DATA`; structural columns are real:

- `public_counts_by_original_category.csv`
- `public_counts_by_canonical_class.csv` — per class: initial target · exact · approximate · approx-discounted (advisory) · **verified usable (exact only)** · remaining custom
- `public_counts_by_mapping_confidence.csv`
- `dataset_image_statistics.csv`
- `count_extraction_issues.md`

**Structural findings available now (no data needed):**

| Fact | Value |
|---|---|
| Canonical classes total | 66 |
| Classes with **≥1 exact** public source (reliable once counted) | **20** |
| Classes with **only approximate** public source | ~16 |
| Classes with **zero** public source → 100% custom | **30** |
| Mapping-confidence spread (classes) | exact 20 · approx-high 10 · approx-mid 22 · approx-low 4 |

## Task 4 — Validation

- **Logic validated** on fixtures (see above). Reconciliation rule enforced: Σ per-category instances == total annotations.
- **Duplicate image IDs** and **invalid category references** are detected and logged (proven in self-test).
- **Provenance & license preserved** end-to-end: every output row/record carries dataset, original label, mapping type/confidence, license, commercial flag.
- **Rerun-safe & read-only**: scripts open dataset files `'r'` only and write solely under `outputs/`.
- **Totals-reconcile-with-source** check will run automatically once real files are present (compares Σ category instances to raw annotation count; mismatches → `count_extraction_issues.md`).

## Class-by-class shortages

- **Confirmed now (independent of counts):** the **30 zero-public-support classes** — all 15 Indian ethnic classes (501–515), all fine footwear subtypes (601–608, 610, 611), `backpack`, `palazzo`, `headwear_ethnic`, `watch` (approx-only/rare) — have a shortage equal to their **entire** Phase-4 target. Their custom requirement is firm and unaffected by the pending extraction.
- **Pending counts:** the 36 publicly-supported classes' shortages = `max(0, target − verified_usable)`, computable only after extraction. For the ~16 approximate-only classes, `verified_usable` will likely be **0** (approximate never counts as reliable fine-grained), so their shortage may approach the full target too.

## Revised custom-collection requirements

- **No downward revision is justified yet.** The Phase-4 custom total (**15,400 instances**) stands. It can only *decrease* for the 20 exact-supported classes, and only after real counts show a surplus above pilot/initial targets.
- **Likely direction:** because most mappings are approximate (and thus not verified-usable), the realistic custom requirement may end up **higher**, not lower, than a naive "public covers 36 classes" reading suggested.

## Differences from Phase 4

| Phase 4 assumption | Phase 5 finding |
|---|---|
| "~3,600 of 19,000 instances may come from public data" | **Unquantified until extraction** — and only the **20 exact-supported** classes can contribute *verified* labels; approximate-only classes contribute 0 verified. |
| 30 classes zero-support | **Confirmed** (structural). |
| Per-class public counts retrievable | **Confirmed retrievable**, but **not yet retrieved** (datasets absent). Tooling now ready. |

## Remaining blockers before dataset acquisition / training

1. **Datasets must be downloaded** (by you, respecting each license) and pointed to via `config/paths.json`. This is the one hard blocker to real counts.
2. **Commercial vs non-commercial decision** — only Fashionpedia is commercial-safe; it alone determines how much public data is usable in a shipped model.
3. **Confirm two Phase-3 partial-verifications** before trusting ingestion: DeepFashion-v1 lower-body strings, ModaNet numeric category-id order (scripts tolerate both but counts should be audited).
4. **DeepFashion2 per-image JSON schema** (`bounding_box`, `segmentation` keys) assumed from docs; validate on first real file (self-test covers the logic, not the exact field spelling).

## Next action (one command once data is in place)
```
cp config/paths.json.example config/paths.json   # edit absolute paths
python -I scripts/selftest_fixtures.py            # expect ALL SELF-TESTS PASSED
python -I scripts/run_all.py                      # fills every PENDING with real counts
```

*End of Phase 5. Scripts validated and ready; no counts invented; nothing downloaded, trained, or modified outside this research folder.*
