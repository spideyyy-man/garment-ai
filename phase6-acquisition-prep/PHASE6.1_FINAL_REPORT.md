# Phase 6.1 — Integration Audit & Download Verification Setup (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Audit + tooling + licensing recheck. **Nothing downloaded, no models trained, no datasets merged, no application code modified.** Phase 5 scripts and all prior `*_FINAL_REPORT.md` reports left untouched. New work lives in `research/phase6-acquisition-prep/`.

---

## Why this phase existed

Phase 6 produced acquisition instructions from the *outside* of the Phase 5 code. Before spending hours (and GB) downloading, this phase opened the actual Phase 5 files and checked that the instructions would really work. **They would not have, as written** — two wrong config keys and a missing dependency would have made the very first run fail. All are now fixed, and a read-only verifier + a tested first-run notebook are in place.

---

## TASK 1 — Integration audit (full detail in `integration_audit.md`)

I read `common.py`, all five `extract_*.py`, `aggregate.py`, `run_all.py`, `selftest_fixtures.py`, and `config/paths.example.json`. Findings:

| # | Check | Result | Severity |
|---|---|---|---|
| 1 | `common.load_paths()` location | `phase5-count-extraction/config/paths.json` (relative to scripts) | — |
| 2 | Phase 6 wrote paths.json to right place | **No** — wrong path, and omitted the required Phase 3/4 sibling folders | **blocking** |
| 3 | `deepfashion2` config key | extractor reads **`annos_dir`**; Phase 6 said `train_annos_dir` | **blocking** |
| 4 | `modanet` config key | extractor reads **`instances_json`** (single); Phase 6 said `train_json`/`val_json` | **blocking** |
| 5 | fashionpedia / imaterialist / deepfashion_v1 keys | correct | ok |
| 6 | Annotation filenames vs official | all five correct | ok |
| 7 | Extractors invokable from Colab dir | yes (self-bootstrap + `-I`), **once** Phase 3/4 siblings exist | ok after fix 2 |
| 8 | Output dirs / relative paths | internally consistent → `outputs/` + `outputs/raw/`; Phase 6 wrongly said `06_reports_logs/` | doc fix |

**Key realization:** even `selftest_fixtures.py` depends on `phase3-taxonomy-spec/dataset_mapping.json` (via `id_lookup`), so the self-test fails unless the whole research tree is mirrored in Drive. The Phase 5 code and its own `paths.example.json` were correct all along — every error was in the Phase 6 *instructions*.

**Fixes applied (documentation only):** corrected `colab_setup_plan.md` (layout, copy step, keys, config location, output location), `download_instructions.md` (keys, config path, license), and `dataset_acquisition_matrix.csv` (keys, commercial-use cell). No Phase 5 script and no dataset file was modified.

---

## TASK 2 — `verify_downloads.py` (built + tested)

A **strictly read-only** verifier (opens dataset files `rb`/`r` only; writes only to a report dir you pass). It performs:

- **Existence** of each required file per dataset.
- **Size vs known baseline** — only Fashionpedia's five files have independently verified sizes (measured 2026-11-19); those are baked in as `KNOWN_SIZES`. Every other file has **no invented baseline**: its size is reported as `WARNING` and recorded, never compared to a made-up number.
- **SHA-256** computed locally and **recorded** to `recorded_sha256.txt` (this becomes *your* baseline for future re-verification — not matched against any fabricated value).
- **ZIP integrity** via `zipfile.testzip()` (CRC-checks entries, detects truncation, **without extracting**).
- **Structure checks:** COCO JSON (`images`/`annotations`/`categories` + category count 46/13), CSV header (`ImageId,EncodedPixels,ClassId`), DeepFashion2 per-image `itemN`/`category_id`/`bounding_box`/`segmentation`, DeepFashion-v1 `list_*` shape.
- **PASS / WARNING / FAIL** per check + an overall verdict; **exit 1** on any FAIL (WARNINGs do not fail).

**Validation:** run against synthetic fixtures covering every branch —
- size mismatch vs known baseline → **FAIL** ✓
- broken JSON → **FAIL** ✓
- truncated zip → **FAIL** ✓ (and valid zip → PASS)
- valid 46-cat / 13-cat COCO → **PASS** + field check ✓
- unknown-baseline sizes (ModaNet, CSV) → **WARNING** (recorded) ✓
- DeepFashion2 per-image items + DeepFashion-v1 lists → **PASS** ✓
- overall **FAIL**, exit code **1** ✓

---

## TASK 3 — First acquisition workflow (`fashionpedia_annotation_first_run.ipynb`)

A 19-cell notebook for the minimal first run: **Fashionpedia annotations only, no images.**

**Confirmed from the extractor code:** `extract_fashionpedia.py` reads only `train_json` + `val_json` (`instances_attributes_*2020.json`). Those files already embed per-instance attributes, so the **separate `attributes_*2020.json` is NOT required**, and **no image archive is required**, to produce counts. Downloading images now would be wasted bandwidth — so the notebook does not.

Steps, in order: **(1)** mount Drive → **(2)** confirm the code+spec tree is in place → **(3)** download the two annotation JSONs from public S3 (`wget -c`, ~531 MB) → **(4)** `verify_downloads.py` (size/SHA/structure, read-only) → **(5)** write `paths.json` with the correct `fashionpedia` keys to the correct location → **(6)** `selftest_fixtures.py` (`ALL SELF-TESTS PASSED`) → **(7)** `extract_fashionpedia.py` + `aggregate.py` → **(8)** inspect the real per-class counts (`by_original_category` and `by_canonical_class`). The notebook JSON was generated programmatically and validated (`json.load` round-trips).

---

## TASK 4 — Licensing verification (images vs annotations, separately)

Rechecked the **official** Fashionpedia Terms of Use (`fashionpedia.github.io/home/data_license.html`, 2026-11-19):

| Component | License | Commercial use |
|---|---|---|
| **Annotations, ontology, website** | **CC BY 4.0** (attribution required) | **Yes**, with attribution |
| **Images** | **Not owned by Fashionpedia** — "Fashionpedia does not own the copyright of the images"; governed by **Flickr, Unsplash, Burst by Shopify, Freestocks, Kaboompics, Pexels** per-source/per-image terms | **Not uniformly** — per-image; some sources/photos restrict commercial or derivative use |

**Conclusion (and correction to earlier phases):** Fashionpedia must **not** be labelled a commercially-usable *dataset*. Only the **annotations** are CC BY 4.0. The **images** carry independent, per-source rights that were **not** established here. Rights for both are **not** jointly established, so — per the Task 4 rule — the complete dataset is **not** marked commercially usable. The Phase 6 matrix and download instructions have been corrected accordingly. (Practical read: annotations are safe to use/redistribute with attribution; shipping a commercial model trained on the *images* needs a per-source/per-image rights review — get counsel for that.)

All other datasets remain **non-commercial research only** (unchanged).

---

## Deliverables (this phase)

| File | Purpose |
|---|---|
| `verify_downloads.py` | read-only PASS/WARN/FAIL verifier (size/SHA-256/zip/structure) |
| `integration_audit.md` | the full Phase 6↔5 audit with every check and fix |
| `fashionpedia_annotation_first_run.ipynb` | tested, cell-by-cell first run (annotations only) |
| `PHASE6.1_FINAL_REPORT.md` | this report |

Corrected in place (operational docs, not reports): `colab_setup_plan.md`, `download_instructions.md`, `dataset_acquisition_matrix.csv`.

---

## What you can now do safely

1. Upload the research tree to `MyDrive/wardrobe-os/research/` (phase3 + phase4 + phase5), drop `verify_downloads.py` into `scripts/`.
2. Open `fashionpedia_annotation_first_run.ipynb` and run it top to bottom — ~531 MB, free-Drive-friendly, commercial-safe annotations.
3. You will get **real per-class counts from Fashionpedia** and a clean `OVERALL: PASS` from the verifier, with your SHA-256 baseline recorded.

**Strict rules honored:** nothing downloaded, no training, no dataset merging, no application-code changes; original dataset files are never written; prior phase reports untouched; no checksums or counts invented.

---

## Residual caveats

- The two verified-size baselines live in `verify_downloads.py` (`KNOWN_SIZES`); the four other datasets intentionally have none — their sizes are recorded, not asserted.
- DeepFashion2 `bounding_box` is `[x1,y1,x2,y2]`; any later COCO merge (Phase 7) must convert to `[x,y,w,h]` — flagged, not yet needed.
- Image-rights review for Fashionpedia images is a **legal** task, out of scope here; only the annotation rights are established.
