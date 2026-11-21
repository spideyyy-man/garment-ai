# Phase 6 — Google Colab Setup Plan

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
Beginner-friendly, reproducible, nothing hidden. Run the cells **in order**, top to bottom. Each cell is independent and rerun-safe.

---

## Cell 0 — Mount Google Drive

```python
from google.colab import drive
drive.mount('/content/drive')   # click the link, pick your account, paste the code
```
Everything persists in Drive, so a disconnected Colab runtime never loses your downloads.

---

## Cell 1 — Define the root and build the folder tree

```bash
%%bash
export ROOT=/content/drive/MyDrive/wardrobe-os
# dataset storage stages (00_-06_)
mkdir -p "$ROOT"/{00_original_datasets,01_original_annotations,02_extracted_images,03_unified_annotations,04_processed_images,05_splits,06_reports_logs}
mkdir -p "$ROOT"/00_original_datasets/{fashionpedia,deepfashion2,modanet,imaterialist_2019,deepfashion_v1}
mkdir -p "$ROOT"/01_original_annotations/{fashionpedia,deepfashion2,modanet,imaterialist_2019,deepfashion_v1}
mkdir -p "$ROOT"/06_reports_logs/{checksums,download_logs}
# code + specs tree (the Phase 5 scripts resolve phase3/phase4/outputs RELATIVE to this layout)
mkdir -p "$ROOT"/research
echo "tree ready under $ROOT"; ls "$ROOT"
```
> **Layout matters:** the Phase 5 `common.py` computes `phase3-taxonomy-spec/`, `phase4-requirements/`, `config/paths.json` and `outputs/` *relative to the scripts folder*. So the code must sit at `$ROOT/research/phase5-count-extraction/` with `phase3-*` and `phase4-*` as siblings — see Cell 2. (Verified in `integration_audit.md`.)
> `ROOT` is a shell var inside one `%%bash` cell only. Re-export it at the top of every bash cell (the download cells already do).

---

## Cell 2 — Copy the Phase 5 code **and the Phase 3/4 specs** into Drive

The scripts need three sibling folders. Upload the whole research tree once, preserving structure, into `$ROOT/research/`:
```
$ROOT/research/phase3-taxonomy-spec/     canonical_categories.json, dataset_mapping.json
$ROOT/research/phase4-requirements/      class_requirements.csv
$ROOT/research/phase5-count-extraction/  scripts/ , config/
```
Then drop the new `verify_downloads.py` into `scripts/`:
```bash
%%bash
export ROOT=/content/drive/MyDrive/wardrobe-os
P5="$ROOT/research/phase5-count-extraction"
# sanity-check the tree the extractors depend on:
for f in "$ROOT/research/phase3-taxonomy-spec/dataset_mapping.json" \
         "$ROOT/research/phase3-taxonomy-spec/canonical_categories.json" \
         "$ROOT/research/phase4-requirements/class_requirements.csv" \
         "$P5/scripts/common.py" "$P5/scripts/verify_downloads.py"; do
  [ -f "$f" ] && echo "OK  $f" || echo "MISSING  $f"
done
```
These are the **validated, read-only** scripts from Phase 5 — do not rewrite them (self-tested: `ALL SELF-TESTS PASSED`). **Do not** drop `scripts/` loose at `$ROOT/scripts` — the relative-path resolution in `common.py` would fail to find phase3/phase4.

---

## Cell 3 — Kaggle credentials (only for iMaterialist 2019)

1. Kaggle → Account → **Create New API Token** → downloads `kaggle.json`.
2. Upload it to Colab:
```python
from google.colab import files
files.upload()            # choose kaggle.json
```
```bash
%%bash
mkdir -p ~/.kaggle && cp kaggle.json ~/.kaggle/ && chmod 600 ~/.kaggle/kaggle.json
pip -q install kaggle && kaggle --version
```
3. **In a browser, accept the competition rules once** at the competition page, or the API returns 403.
> **Privacy:** `kaggle.json` is a personal secret. Keep it out of `00_`–`06_` and out of any git repo; it is fine transiently in the Colab runtime only.

---

## Cell 4 — Download (per dataset)

Paste the dataset's block from `download_instructions.md`. **Order: Fashionpedia first** (public, commercial-safe, fits free Drive). Each uses `wget -c` / `gdown --continue` so a dropped connection is fixed by re-running the same cell.

**Storage guard — run before any big pull:**
```bash
%%bash
export ROOT=/content/drive/MyDrive/wardrobe-os
df -h "$ROOT"
free_gb=$(df -Pm "$ROOT" | awk 'NR==2{print int($4/1024)}'); echo "Free on Drive: ${free_gb} GB"
```

---

## Cell 5 — Write `config/paths.json`

Only point at files you have actually downloaded; leave the rest absent (the extractor reports them as missing and keeps going).
```python
import json, os
ROOT = "/content/drive/MyDrive/wardrobe-os"
AN   = f"{ROOT}/01_original_annotations"
CFG  = f"{ROOT}/research/phase5-count-extraction/config"   # common.load_paths() reads HERE
# keys below are the EXACT keys each extractor reads (see integration_audit.md / paths.example.json).
# There is NO configurable output dir — results always go to phase5-count-extraction/outputs/.
paths = {
  "fashionpedia": {
    "train_json": f"{AN}/fashionpedia/instances_attributes_train2020.json",
    "val_json":   f"{AN}/fashionpedia/instances_attributes_val2020.json",
  },
  "deepfashion2":      {"annos_dir": f"{AN}/deepfashion2/train_annos",
                        "image_dir": f"{ROOT}/02_extracted_images/deepfashion2/train/image"},
  "modanet":           {"instances_json": f"{AN}/modanet/modanet2018_instances_train.json"},
  "imaterialist_2019": {"train_csv": f"{AN}/imaterialist_2019/train.csv"},
  "deepfashion_v1":    {"list_category_cloth": f"{AN}/deepfashion_v1/list_category_cloth.txt",
                        "list_category_img":   f"{AN}/deepfashion_v1/list_category_img.txt",
                        "list_bbox":           f"{AN}/deepfashion_v1/list_bbox.txt"},
}
os.makedirs(CFG, exist_ok=True)
json.dump(paths, open(f"{CFG}/paths.json","w"), indent=2)
print("wrote", f"{CFG}/paths.json")
```
> Only include datasets you have actually downloaded; omit the rest (the extractor reports them "not available" and keeps going). For the **annotation-only first run, keep just the `fashionpedia` block** — see `fashionpedia_annotation_first_run.ipynb`.

---

## Cell 6 — Self-test, then run the counts

```bash
%%bash
export ROOT=/content/drive/MyDrive/wardrobe-os
cd "$ROOT/research/phase5-count-extraction"
python -I scripts/verify_downloads.py --paths config/paths.json --report-dir "$ROOT/06_reports_logs"  # PASS/WARN/FAIL
python -I scripts/selftest_fixtures.py     # expect: ALL SELF-TESTS PASSED (synthetic data, no datasets needed)
python -I scripts/run_all.py               # fills counts for every dataset whose paths exist
```
> `python -I` runs isolated — it ignores `$PYTHONPATH` and the current dir, so an extracted dataset folder cannot inject code. The scripts bootstrap their own import path (fixed in Phase 5). **Outputs land in `research/phase5-count-extraction/outputs/`** (and `outputs/raw/`) — this is hardwired in `common.py`, not configurable. Copy them into `06_reports_logs/` afterward if you want them archived with the logs.

**Incremental:** run Cell 6 after Fashionpedia alone to get your first real counts, then re-run as each further dataset's annotations arrive. Re-runs are read-only on data and overwrite only the output CSVs.

---

## Colab gotchas (so you are not surprised)

- **Runtime disconnects / 12h cap:** downloads go straight to Drive, so a disconnect loses only the in-flight file — re-run the cell (`-c`/`--continue` resumes).
- **Drive quota / rate limits:** very large `gdown --folder` pulls (DeepFashion2) can throttle; fall back to per-file `gdown <ID>`.
- **Free Drive = 15 GB:** only Fashionpedia fits comfortably. For the rest, download **annotations only** for counting, or upgrade storage before pulling images.
- **Session scratch vs Drive:** `/content/` (not under `/content/drive/`) is wiped on disconnect — never download there if you want to keep it.
- **GPU not needed** for Phase 6 — this is download + count, pure I/O. Use a CPU runtime to save quota.
