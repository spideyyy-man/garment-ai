# Phase 10 — Acquire & Profile ModaNet + DeepFashion2 (execution guide)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Goal:** fill the gaps Fashionpedia cannot (Phase 9.2) by extracting real counts from ModaNet and DeepFashion2 — **reusing the existing, validated Phase 5 read-only extractor**. No new tooling. You run the downloads in Colab; nothing is downloaded or trained here.

> **Licensing:** both datasets are **non-commercial research only** (ModaNet CC BY-NC 4.0 annotations; DeepFashion2 research-only). Only Fashionpedia annotations are CC BY 4.0. Use ModaNet/DF2 for research/first experiments; a commercial model still needs custom licensed data for the gaps.

---

## Why these two (the specific gains)

From Phase 9.2, Fashionpedia left these **zero**: eyewear, footwear subtypes, bag subtypes, several tops/bottoms below target. ModaNet + DF2 add, per the Phase 3 mapping (`dataset_mapping.json`):

| Source | Adds (mapping type) | Fills a Fashionpedia gap? |
|---|---|---|
| ModaNet `sunglasses` → 705 | **exact** | ✅ eyewear (0 in Fashionpedia) |
| ModaNet `boots` → 609 | **exact** | ✅ footwear subtype (0 in Fashionpedia) |
| ModaNet `belt/skirt/shorts` → 704/207/204 | exact | reinforces exact classes |
| ModaNet `bag` → 701, `outer` → 301\|303, `dress` → 401 | approx | volume |
| DeepFashion2 short/long-sleeve tops → 101/103 | approx | lifts t_shirt/polo/shirt volume |
| DeepFashion2 trousers/shorts/skirt/dress → 201-203/204/207/401 | exact+approx | lifts bottoms/dress volume |

**Caveat:** generic `footwear` (ModaNet id 4) and generic `shoe` stay macro-only — fine footwear subtypes (601–608, 610, 611) still need custom data. Indian ethnic (501–515) remain custom.

---

## Step 1 — Download (Colab, you run it)

Follow the existing, verified instructions you already have:
- `research/phase6-acquisition-prep/download_instructions.md` → sections **3 (ModaNet)** and **2 (DeepFashion2)**.
- ModaNet annotations are easy (`git clone https://github.com/eBay/modanet`, COCO JSON). DeepFashion2 needs the Google-Form password (see that doc). **For counting you only need the annotation files, not the images.**

Place them under the project's annotation stage:
```
01_original_annotations/modanet/modanet2018_instances_train.json
01_original_annotations/deepfashion2/train_annos/      (per-image *.json from train/annos)
```

## Step 2 — Configure paths (reuse Phase 5 config, correct keys)

Edit `research/phase5-count-extraction/config/paths.json` (keys verified in Phase 6.1):
```json
{
  "modanet":      { "instances_json": ".../01_original_annotations/modanet/modanet2018_instances_train.json" },
  "deepfashion2": { "annos_dir":      ".../01_original_annotations/deepfashion2/train_annos" }
}
```

## Step 3 — Run the existing extractor (read-only)

```bash
%%bash
cd .../research/phase5-count-extraction
python -I scripts/selftest_fixtures.py          # expect ALL SELF-TESTS PASSED
python -I scripts/extract_modanet.py             # writes outputs/raw/modanet_*
python -I scripts/extract_deepfashion2.py        # writes outputs/raw/deepfashion2_*
python -I scripts/aggregate.py                   # merges into the 5 unified outputs
```
This is the **same validated Phase 5 pipeline** (no changes to it). Outputs land in `phase5-count-extraction/outputs/`.

## Step 4 — Validate & send back

Confirm the extractor's `count_extraction_issues.md` shows no orphan/duplicate problems, then send back:
`outputs/public_counts_by_canonical_class.csv`, `outputs/raw/modanet_by_original_category.csv`, `outputs/raw/deepfashion2_by_original_category.csv`.

I'll then produce a **Phase 10 final report**: real ModaNet+DF2 counts, updated per-class coverage (which gaps are now filled vs still custom), and a refreshed first-training class list combining Fashionpedia (73,223) + the new exact/approx contributions.

---

**Status:** package ready; this is a **you-run-in-Colab** step. Nothing was downloaded or trained here. Phase 3 taxonomy and Phase 5 tooling are untouched (this guide only reuses them).
