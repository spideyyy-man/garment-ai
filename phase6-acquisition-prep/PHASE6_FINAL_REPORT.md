# Phase 6 — Dataset Acquisition & Ingestion Preparation (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Research & preparation only. **No datasets downloaded, no models trained, no application code modified.** Everything saved under `research/phase6-acquisition-prep/`; Phases 1–5 untouched.

---

## Headline

Phase 5 built validated, read-only count tooling but had **no data to count**. Phase 6 turns that into an **executable acquisition plan**: where each of the five datasets really lives, exactly how to pull it in Google Colab, how to store it so originals stay untouched, and **precisely when the Phase 5 scripts run** to produce the real per-class counts.

**Key practical finding:** you do **not** need the big image downloads to unblock counting. For four of five datasets, Phase 5 counts from **annotation files only** (a few hundred MB total). Fashionpedia alone — commercial-safe, public, ~531 MB of annotations — gives you real numbers today and fits a free Drive account.

---

## Task 1 — Acquisition research (summary; full detail in the matrix + instructions)

| Dataset | Source | Access | Registration | Manual approval | Images from source? | Colab? | License / commercial |
|---|---|---|---|---|---|---|---|
| Fashionpedia | CVDF public S3 | direct `wget` | no | no | yes | **yes, clean** | **CC BY 4.0 → commercial OK** |
| DeepFashion2 | GitHub → Google Drive | `gdown` + **password form** | Google acct | **yes (form)** | yes | partial (manual unzip) | research only |
| ModaNet | eBay GitHub (+ PaperDoll) | `git clone` annos; images via PaperDoll | no | no | **no — annotations only** | annos yes / images hard | CC BY-NC 4.0 |
| iMaterialist 2019 | Kaggle | `kaggle` CLI | **Kaggle acct** | **yes (accept rules)** | yes | yes (after token) | research/competition |
| DeepFashion v1 | CUHK MMLab | Dropbox/Drive links | no | no | yes | partial | research only |

Full per-field detail (exact files, verified/estimated sizes, limitations, broken-link notes) is in **`dataset_acquisition_matrix.csv`**.

**Verified vs assumed:**
- **Verified (measured 2026-11-19):** all Fashionpedia file URLs resolve on public S3 with sizes — train.zip 3.11 GiB, val_test.zip 225 MiB, train anno 517 MiB, val anno 13.9 MiB, attrs 26 MiB. DeepFashion2 per-image JSON schema (`category_id` 1–13, `bounding_box` = `[x1,y1,x2,y2]`, `segmentation` polygons). ModaNet images not distributed by eBay (annotations only, CC BY-NC 4.0). iMaterialist on Kaggle requires rules acceptance.
- **Unverified / estimated (and labelled as such everywhere):** DeepFashion2 total size (~20–25 GB), iMaterialist total (~20–23 GB, from a third-party mirror), DeepFashion v1 `img.zip` (mirrors report 2.5–42 GB — conflicting). **No sizes were invented; unknowns are marked "confirm on the page."**

**Broken-link / access risks found:**
- **ModaNet images** suffer permanent link rot (Chictopia users deleted photos) — some images are unrecoverable by design.
- **DeepFashion2** `gdown --folder` is frequently rate-limited for large folders → fall back to per-file IDs.
- **iMaterialist** API returns 403 until the rules are accepted once in a browser.

---

## Task 2 — Acquisition priority & the value of each dataset

**Order: Fashionpedia → DeepFashion2 → ModaNet → iMaterialist 2019 → DeepFashion v1.** Rationale:

1. **Fashionpedia (do first).** The *only* commercially licensable source, so it is the one dataset that can sit in a shipped product without a licensing problem. Public S3, no gatekeeping, verified sizes, and 46 fine-grained categories with instance masks + attributes — the richest single mapping into our taxonomy. It is also the cheapest to count (annotations only). Everything downstream is lower-risk once this is in place.
2. **DeepFashion2.** The segmentation workhorse: 491K images, 13 categories with masks, landmarks and multi-garment scenes — exactly the multi-garment detection signal the app needs. Costs a manual form + password and ~25 GB, so it comes after the free win.
3. **ModaNet.** Adds street-fashion polygon diversity across 13 categories. Annotations are trivial to get and countable immediately; images are the hard part (PaperDoll reconstruction + link rot), so its *counting* value is cheap but its *training* value is gated on effort — hence mid-priority.
4. **iMaterialist 2019.** Shares Fashionpedia's 46-category taxonomy (our extractor reuses the map) with RLE masks — a strong volume complement, but behind a Kaggle account + rules click and ~20 GB, so it follows the free/easier sources.
5. **DeepFashion v1.** Lowest priority: **image-level labels only, no masks.** It contributes classification signal but nothing for segmentation, so it is optional and last.

**What none of them provide:** the 15 Indian ethnic classes and the fine footwear/accessory subtypes — confirmed zero across all five in Phases 3–5. Those remain 100% custom-collection regardless of acquisition. Acquisition does not change the Phase-4 custom requirement.

---

## Task 3 — Storage architecture

Full tree and rationale in **`storage_architecture.md`**. Seven separated stages under `MyDrive/wardrobe-os/`:
`00_original_datasets` (raw archives, **read-only**) · `01_original_annotations` (as-shipped, Phase 5 reads here) · `02_extracted_images` · `03_unified_annotations` (our canonical merge) · `04_processed_images` · `05_splits` · `06_reports_logs`. Originals are never edited in place; derived stages are freely rebuildable; checksums act as a tripwire proving the originals were not altered.

---

## Task 4 — Download strategy

Full per-dataset commands in **`download_instructions.md`**: official source, exact files, download method (`wget -c` / `gdown --continue` / `kaggle`), extraction commands, expected storage, and a verification step each. Robustness is built in:
- **Interrupted downloads:** `-c` / `--continue` — re-run the same cell to resume.
- **Checksums:** none are officially published (except ModaNet), so you **compute and store your own** at download time and re-verify with `md5sum -c`.
- **Duplicate files:** download into empty folders, extract with `unzip -n` (never overwrite), detect identical content by hash.
- **Insufficient storage:** `df` guard fails early; annotations-only path avoids the big pulls entirely.

---

## Task 5 — Ingestion readiness: the sequential workflow

```
Download → Verify → Extract → Inspect → Count → Map → Validate → Merge → Split
```

| Step | What happens | Tool | Where Phase 5 fits |
|---|---|---|---|
| **Download** | pull archives/annotations into `00_` (images) and `01_` (annos) | `wget`/`gdown`/`kaggle` | — |
| **Verify** | `unzip -t`, `md5sum -c`, size vs `Content-Length` | shell | — |
| **Extract** | unzip images → `02_`; keep originals in `00_`/`01_` | `unzip -n` | — |
| **Inspect** | confirm annotation schema & counts look sane | `python -c`/notebook | — |
| **Count** | per-category image+instance counts, exact vs approximate, masks/bboxes, invalid flags | **Phase 5 `run_all.py`** | ◀ **runs here** |
| **Map** | original labels → canonical taxonomy (Phase 3) | **inside Phase 5 `common.py`** | ◀ (done during Count) |
| **Validate** | reconcile Σ category == totals; dup image-ids; orphan categories; license/provenance preserved | **Phase 5 `selftest` + aggregate checks** | ◀ **here** |
| **Merge** | build unified COCO in `03_unified_annotations/` (Phase 7) | future phase | after counts |
| **Split** | stratified train/val/test manifests in `05_splits/` (Phase 7) | future phase | after merge |

**Exactly when the Phase 5 scripts run:** at the **Count** step (which performs Map and part of Validate in the same pass), **as soon as a dataset's annotation files are present** — not after all five are downloaded. The correct sequence per dataset is: Download annotations → Verify → point `config/paths.json` at them → `python -I scripts/selftest_fixtures.py` (sanity) → `python -I scripts/run_all.py` (real counts). Re-run after each new dataset arrives; the pipeline is incremental and read-only. **Merge and Split (Phases 7+) do not start until counts are in and the commercial-vs-research scope is decided.**

---

## Deliverables (this folder)

1. `dataset_acquisition_matrix.csv` — one row per dataset, 17 fields.
2. `download_instructions.md` — reproducible per-dataset download/verify/extract.
3. `storage_architecture.md` — the 7-stage Drive layout, originals read-only.
4. `colab_setup_plan.md` — ordered, beginner-friendly Colab cells.
5. `PHASE6_FINAL_REPORT.md` — this document.

---

## Blockers & honest caveats before you execute

1. **Manual gates you must clear yourself:** DeepFashion2 Google Form (password), Kaggle rules acceptance. These cannot be automated and are flagged in the instructions.
2. **Storage:** all five exceed a free 15 GB Drive. Fashionpedia fits; for the rest, count from annotations first and decide on images before buying storage.
3. **Licensing is still the gating design constraint:** only Fashionpedia is commercial-safe. Do **not** assume the others permit commercial use — a shipped model's usable public data may be Fashionpedia-only. Decide commercial vs research scope before Merge.
4. **ModaNet & DeepFashion v1 images are optional** for everything Phase 5 does; ModaNet image reconstruction may never fully succeed (link rot).
5. **One glue point to confirm on first run:** that the Phase 5 `common.load_paths()` reads `config/paths.json` from the location Cell 5 writes it — adjust the path if the script expects the config beside `scripts/`.

**Nothing was downloaded, trained, or modified outside this research folder. All counts remain to be produced by the existing Phase 5 pipeline once the annotation files are in place.**
