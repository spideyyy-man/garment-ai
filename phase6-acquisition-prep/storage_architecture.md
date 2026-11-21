# Phase 6 — Storage Architecture (Google Drive + Colab)

**Project:** Wardrobe OS — Garment Intelligence
**Date:** 2026-11-19
**Rule honored:** Original datasets remain **untouched** (read-only). Every transformation writes to a *separate* stage folder — nothing is ever edited in place.

---

## Why a staged layout

The pipeline has distinct trust levels and reversibility needs:

- **Raw downloads** are untrusted bytes from the internet and may be re-verified against checksums — never mutate them.
- **Derived artifacts** (unified annotations, resized images, splits) are reproducible from raw + scripts, so they can be deleted and rebuilt freely.

Keeping these in different trees means a mistake in a later stage can never corrupt the originals, and a rebuild never risks the only copy of the source data.

---

## Canonical directory tree

Root: `MyDrive/wardrobe-os/` (your Google Drive). In Colab this mounts at
`/content/drive/MyDrive/wardrobe-os/`.

```
wardrobe-os/
├── 00_original_datasets/        # RAW downloaded archives, exactly as fetched. READ-ONLY. Never edit/delete.
│   ├── fashionpedia/            #   train2020.zip, val_test2020.zip  (+ the annotation JSONs)
│   ├── deepfashion2/            #   train.zip, validation.zip, test.zip (password-protected)
│   ├── modanet/                 #   annotation JSONs (git clone); paperdoll pipeline artifacts
│   ├── imaterialist_2019/       #   train.csv(.zip), train images zip
│   └── deepfashion_v1/          #   img.zip + list_*.txt
│
├── 01_original_annotations/     # Annotations extracted AS-SHIPPED (unmodified). Phase 5 reads from HERE.
│   ├── fashionpedia/            #   instances_attributes_train2020.json, ..._val2020.json, attributes_*.json
│   ├── deepfashion2/            #   train/annos/*.json, validation/annos/*.json  (per-image)
│   ├── modanet/                 #   modanet2018_instances_train.json, ..._val.json
│   ├── imaterialist_2019/       #   train.csv
│   └── deepfashion_v1/          #   list_category_cloth.txt, list_category_img.txt, list_bbox.txt
│
├── 02_extracted_images/         # Images unzipped from originals, AS-IS (no resize). Large.
│   ├── fashionpedia/{train,test}/
│   ├── deepfashion2/{train,validation,test}/image/
│   ├── modanet/                 #   images reconstructed via PaperDoll/Chictopia (see download_instructions.md)
│   ├── imaterialist_2019/train/
│   └── deepfashion_v1/img/
│
├── 03_unified_annotations/      # OUR canonical/COCO-merged annotations (Phase 3 schema). Generated, rebuildable.
│   ├── unified_coco_train.json
│   ├── unified_coco_val.json
│   └── provenance/              #   per-record source dataset + original label + mapping type/confidence
│
├── 04_processed_images/         # Resized/normalized images for training. Generated, rebuildable.
│   └── 640/                     #   e.g. 640px long-edge copies; keep resolution in the folder name
│
├── 05_splits/                   # train/val/test manifests + (sym)links into 04. Generated, rebuildable.
│   ├── train.txt  val.txt  test.txt
│   └── split_manifest.json      #   records seed, ratios, per-class stratification
│
├── 06_reports_logs/             # Phase 5 outputs, download logs, checksums, audits. Append-only.
│   ├── checksums/               #   <dataset>.md5  (computed at download time)
│   ├── download_logs/
│   ├── phase5_outputs/          #   the 5 CSVs/md produced by run_all.py
│   └── phase5_outputs/raw/      #   per-dataset raw extraction
│
├── config/
│   └── paths.json               # absolute Drive paths -> consumed by Phase 5 scripts
│
└── scripts/                     # Phase 5 extraction scripts (copied from phase5-count-extraction/scripts)
    ├── common.py
    ├── extract_*.py (x5)
    ├── aggregate.py  run_all.py  selftest_fixtures.py
```

---

## Stage-to-requirement mapping (what the brief asked to separate)

| Requested separation | Folder |
|---|---|
| Original datasets (untouched) | `00_original_datasets/` (raw archives) + `01_original_annotations/` (as-shipped annos) |
| Original annotations | `01_original_annotations/` |
| Extracted images | `02_extracted_images/` |
| Unified annotations | `03_unified_annotations/` |
| Processed images | `04_processed_images/` |
| Training/validation/test splits | `05_splits/` |
| Reports and logs | `06_reports_logs/` |

---

## Read-only enforcement (practical, since Drive has no true chmod)

1. **Convention:** nothing writes to `00_` or `01_` except the download/extract step. Every script opens files there in `'r'` mode only — the Phase 5 extractors already do (verified read-only).
2. **Checksums as tripwire:** store `06_reports_logs/checksums/<dataset>.md5` at download time; a periodic `md5sum -c` proves the originals were not altered.
3. **Keep the raw archives.** Do not delete `00_` zips after extracting — they are your re-verification baseline and let you rebuild `02_` without re-downloading.
4. **Separate scripts from data.** `scripts/` is never inside a dataset folder, so an interpreter run there cannot import planted code from an extracted archive (run all Python with `python -I`).

---

## Storage budget (plan before downloading)

| Dataset | Download | After extract | Verified? |
|---|---|---|---|
| Fashionpedia | ~3.86 GB | ~7 GB (zips kept + extracted) | **Yes** (sizes measured 2026-11-19) |
| DeepFashion2 | ~20–25 GB | ~25–30 GB | No — confirm in Drive folder |
| iMaterialist 2019 | ~20–23 GB | ~23 GB | No — confirm on Kaggle data tab |
| DeepFashion v1 | img.zip size disputed | — | No — confirm on CUHK page |
| ModaNet | annotations tiny; images via PaperDoll (~40+ GB source set) | varies | No |

**Guidance:** Free Google Drive is 15 GB — insufficient for all five. Options, cheapest first:
- **Fashionpedia only fits comfortably** in a free account and is the commercial-safe backbone — do it first.
- For the rest, either a **Google One 100 GB/2 TB** plan, or download **annotations only** (tiny) to run counts, and stream/resize images later.
- **Counting (Phase 5) needs annotations, not images** for 4 of 5 datasets — so you can produce real per-class counts with only a few hundred MB of annotation files, deferring the big image pulls until after you decide which datasets are worth it.
