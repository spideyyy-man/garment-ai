# Phase 6 → Phase 5 Integration Audit

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Scope:** Verify the Phase 6 acquisition docs actually line up with the Phase 5 extractor code before any download. **Read-only inspection; no dataset files touched; no Phase 5 script logic changed** (only the Phase 6 operational docs were corrected — see "Fixes applied").

I read the real files: `phase5-count-extraction/scripts/common.py`, all five `extract_*.py`, `aggregate.py`, `run_all.py`, `selftest_fixtures.py`, and `config/paths.example.json`.

---

## TASK 1 — Integration audit results

### A. `common.load_paths()` configuration location

`common.py` (lines 13–21) computes paths **relative to the scripts directory**:

```
HERE     = <...>/scripts
PHASE5   = dirname(HERE)                      # phase5-count-extraction
RESEARCH = dirname(PHASE5)                    # research
PHASE3   = RESEARCH/phase3-taxonomy-spec
PHASE4   = RESEARCH/phase4-requirements
OUT      = PHASE5/outputs      RAW = OUT/raw
CONFIG   = PHASE5/config/paths.json
```

- **`paths.json` must live at `phase5-count-extraction/config/paths.json`.** `load_paths()` returns `{}` if it is absent (scripts then report "not configured" — they do **not** crash).
- **Outputs are hardwired to `phase5-count-extraction/outputs/`** (and `outputs/raw/`). There is **no** configurable output directory.

### B. Did Phase 6 write `paths.json` to the right place? — **NO (now fixed)**

| Item | Phase 6 doc said | Reality in `common.py` | Verdict |
|---|---|---|---|
| paths.json location | `MyDrive/wardrobe-os/config/paths.json` | `.../phase5-count-extraction/config/paths.json` | **MISMATCH** |
| Phase 3/4 spec files | not copied to Drive at all | **required** at `research/phase3-taxonomy-spec` + `research/phase4-requirements` | **MISSING — would crash** |
| Output location | `06_reports_logs/phase5_outputs/` | `phase5-count-extraction/outputs/` | **MISMATCH** |
| `_output_dir` key | invented in Cell 5 | **ignored** by all scripts | **MISLEADING** |

**Root cause:** Phase 6 treated `scripts/` as a loose folder under the Drive root. But `common.py` needs the **whole research tree** (`phase3-*`, `phase4-*`, `phase5-*` as siblings). Even `selftest_fixtures.py` imports `common` and calls `id_lookup()`/`name_group_lookup()`, which read `phase3-taxonomy-spec/dataset_mapping.json` — so **the self-test itself fails** if Phase 3 is not present.

**Correct Drive layout (now documented everywhere):**
```
MyDrive/wardrobe-os/
├── research/
│   ├── phase3-taxonomy-spec/     canonical_categories.json, dataset_mapping.json
│   ├── phase4-requirements/      class_requirements.csv
│   └── phase5-count-extraction/
│       ├── scripts/              common.py, extract_*.py, aggregate.py, run_all.py,
│       │                         selftest_fixtures.py, verify_downloads.py
│       ├── config/paths.json     ← load_paths() reads HERE
│       └── outputs/              ← results land HERE (+ outputs/raw/)
├── 00_original_datasets/ … 06_reports_logs/   (dataset storage; paths.json points here by absolute path)
```

### C. Every dataset config key vs the extractor's expected key

Authoritative source: `paths.example.json` + each extractor's `paths.get(...)`.

| Dataset | Key the extractor reads | Phase 6 doc had | Verdict |
|---|---|---|---|
| fashionpedia | `train_json`, `val_json` | `train_json`, `val_json` | ✅ match |
| imaterialist_2019 | `train_csv` (+ optional `label_descriptions`) | `train_csv` | ✅ match |
| deepfashion2 | **`annos_dir`** (+ optional `image_dir`) | `train_annos_dir` | ❌ **WRONG → fixed** |
| modanet | **`instances_json`** (single file) | `train_json` / `val_json` | ❌ **WRONG → fixed** |
| deepfashion_v1 | `list_category_cloth`, `list_category_img`, `list_bbox` | same | ✅ match |

Two breaking key errors. Note also: **ModaNet's extractor reads a single `instances_json`**, not separate train/val — the Phase 6 "val_json" idea does not exist for ModaNet.

### D. Annotation filenames vs actual official filenames

| Dataset | Extractor `NEEDED` / default | Official filename | Verdict |
|---|---|---|---|
| fashionpedia | `instances_attributes_train2020.json`, `..._val2020.json` | identical (CVDF S3) | ✅ |
| modanet | `modanet2018_instances_train.json` | identical (eBay repo) | ✅ |
| deepfashion2 | per-image `annos/*.json` (`itemN`→`category_id`/`bounding_box`/`segmentation`) | matches repo (verified 2026-11-19: `bounding_box`=`[x1,y1,x2,y2]`, `category_id` 1–13) | ✅ |
| imaterialist_2019 | `train.csv` (`ImageId,EncodedPixels,ClassId`) | matches Kaggle | ✅ |
| deepfashion_v1 | `list_category_cloth.txt`, `list_category_img.txt` | matches CUHK `Anno_coarse/` | ✅ |

All filenames correct.

### E. Can all five extractors be invoked from the proposed Colab directory? — **YES (once B is fixed)**

Each extractor starts with `sys.path.insert(0, dirname(abspath(__file__)))` then `import common`, so running `python -I scripts/extract_<ds>.py` (or `run_all.py`) from inside `phase5-count-extraction/` resolves `common` correctly. `python -I` isolation does **not** break this (the self-bootstrap re-adds the script dir). The **only** precondition is that the Phase 3/4 sibling folders exist (fix B). Confirmed the `-I` bootstrap is present in all entry scripts.

### F. Output directories & relative paths consistent? — **YES internally; Phase 6 doc was wrong**

`common.write_raw()` → `outputs/raw/<ds>_by_original_category.csv` + `_image_stats.json` + `_issues.txt`; `aggregate.py` → five files in `outputs/`. All relative to `PHASE5`. Internally consistent and rerun-safe. Phase 6's claim that results go to `06_reports_logs/phase5_outputs/` was wrong (now corrected; you may copy `outputs/` into `06_` afterward for archival, but the scripts write to `outputs/`).

---

## Fixes applied (documentation only — Phase 5 code untouched)

1. **`colab_setup_plan.md`** — corrected the Drive layout (mirror the research tree), the copy step (copy phase3 + phase4 + phase5, not just scripts), the `paths.json` keys (`annos_dir`, `instances_json`) and location, removed the ignored `_output_dir`, and fixed the output location + `cd` path.
2. **`download_instructions.md`** — corrected the "after a dataset lands" section (right keys, right config path, right output path) and the Fashionpedia license line (annotations CC BY 4.0; images not).
3. **`dataset_acquisition_matrix.csv`** — corrected the `phase5_input_configured` keys for deepfashion2/modanet and the Fashionpedia commercial-use cell.
4. **New:** `verify_downloads.py`, `fashionpedia_annotation_first_run.ipynb`, this audit, `PHASE6.1_FINAL_REPORT.md`.

**Not changed:** any Phase 5 script, any dataset file, and the existing `*_FINAL_REPORT.md` reports (kept untouched as the strict rules require). The two wrong config keys are a **Phase 6 documentation** error, not a Phase 5 code bug — the Phase 5 code and its own `paths.example.json` were correct all along.

---

## TASK 1 verdict

**Integration is sound once the Drive layout mirrors the research tree and `paths.json` uses the real keys.** The Phase 5 extractors, self-test, and aggregator are internally consistent, read-only, and correctly self-bootstrap their imports. All five annotation filenames match official sources. The blocking issues were all in the Phase 6 *instructions*, and are corrected above and in the new first-run notebook.
