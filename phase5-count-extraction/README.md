# Phase 5 — Public Dataset Count Extraction

Read-only scripts that replace Phase 4's `UNKNOWN_COMPUTE` cells with **actual** per-category instance counts, once you have downloaded the public annotation files yourself.

## Safety / rules honored
- **Read-only** on datasets (annotation files opened `'r'` only). Nothing is written back into dataset folders.
- **No auto-download.** You download the datasets (respecting each license) and point `config/paths.json` at them.
- **No invented counts.** If inputs are absent, scripts emit `PENDING_NO_DATA` scaffolds and list the exact files needed.
- **Rerun-safe.** Only `outputs/` is written; reruns overwrite Phase-5 outputs, never source data.

## How to run
1. `cp config/paths.example.json config/paths.json` and edit the absolute paths to your files.
2. `python -I scripts/selftest_fixtures.py`   # validates the counting logic (no data needed)
3. `python -I scripts/run_all.py`             # runs every extractor + aggregation

Individual: `python -I scripts/extract_fashionpedia.py` (etc.).

## Required input files & licenses
| Dataset | File(s) | License | Commercial |
|---|---|---|---|
| Fashionpedia | `instances_attributes_train2020.json` (+val) | CC BY 4.0 (verify image rights) | yes* |
| iMaterialist 2019 | `train.csv` (ImageId, EncodedPixels, ClassId) | Kaggle / research | no |
| DeepFashion2 | `train/annos/*.json` | access-form, unstated → non-commercial | no |
| ModaNet | `modanet2018_instances_train.json` | CC BY-NC 4.0 (annotations) | no |
| DeepFashion v1 | `list_category_cloth.txt`, `list_category_img.txt` (+`list_bbox.txt`) | non-commercial research | no |

\* with attribution; confirm underlying photo rights before commercial use.

## Outputs (`outputs/`)
- `public_counts_by_original_category.csv`
- `public_counts_by_canonical_class.csv` — target / exact / approximate / verified-usable / remaining-custom per class
- `public_counts_by_mapping_confidence.csv`
- `dataset_image_statistics.csv`
- `count_extraction_issues.md`
- `raw/` — per-dataset intermediate counts + issue logs

## Counting rules
- **Instances ≠ images.** DeepFashion2/Fashionpedia/ModaNet/iMaterialist are instance-level (multiple garments/image); DeepFashion v1 is **image-level, no masks**.
- **Approximate ≠ reliable.** `verified_usable_instances` counts **exact** mappings only. Approximate counts are reported separately plus a confidence-discounted *advisory* figure, never as verified fine-grained labels.
- A fused label mapping to several canonical classes is flagged; its instances are not silently attributed to one class.
