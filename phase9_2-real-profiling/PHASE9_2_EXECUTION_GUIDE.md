# Phase 9.2 — Execution Guide (run the profiler on real Fashionpedia)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
You run this manually in Google Colab. It executes the **validated, read-only** Phase 9 profiler against your real annotations using the **corrected** Phase 9.1 rules. No downloads, no training, no annotation changes, no fabricated counts.

**Step-1 inspection result:** the profiler and corrected rules were re-inspected — **no execution-blocking defect found; no source file was modified.** One operational requirement: run with the **corrected** rules file (path below), never the original.

---

## Prerequisites (one-time)

In Google Drive, confirm these exist (upload the folders if not):
```
MyDrive/wardrobe-os/research/phase9-disambiguation/profile_fashionpedia_attributes.py
MyDrive/wardrobe-os/research/phase9_1-rule-validation/corrected_disambiguation_rules.csv
MyDrive/wardrobe-os/research/phase9_2-real-profiling/validate_phase9_2_outputs.py
MyDrive/wardrobe-os/01_original_annotations/fashionpedia/instances_attributes_train2020.json   (from Phase 7)
MyDrive/wardrobe-os/01_original_annotations/fashionpedia/instances_attributes_val2020.json
```
Then open **`phase9_2_profiling.ipynb`** in Colab (File → Upload notebook). CPU runtime is fine.

---

## What each cell does

| Step | Cell | You should see | STOP if… |
|---|---|---|---|
| 1 | Mount + path check | `OK` for all 5 inputs | any `!!` → upload that file |
| 2 | Run profiler (read-only) | full stdout; `>>> attribute definitions discovered: N` | profiler non-zero exit |
| 3 | **Attribute STOP-gate** | vocabulary, each SAFE rule's matched attribute + supercategory, R02 length check | **`N == 0`** → stop, also download `attributes_train2020.json`, re-run |
| 4 | Independent validation | `OVERALL: PASS` | any `FAIL` → do not use counts |
| 5 | Summary | SAFE-by-class, totals, usable = 57,535 + SAFE | — |
| 6 | Save & hand-off | lists output files | — |

## Manual command (if you prefer a bash cell instead of the notebook)

```bash
%%bash
ROOT=/content/drive/MyDrive/wardrobe-os
python -I "$ROOT/research/phase9-disambiguation/profile_fashionpedia_attributes.py" \
  --instances "$ROOT/01_original_annotations/fashionpedia/instances_attributes_train2020.json" \
  --val       "$ROOT/01_original_annotations/fashionpedia/instances_attributes_val2020.json" \
  --rules     "$ROOT/research/phase9_1-rule-validation/corrected_disambiguation_rules.csv" \
  --out       "$ROOT/research/phase9_2-real-profiling/outputs"
python -I "$ROOT/research/phase9_2-real-profiling/validate_phase9_2_outputs.py" \
  --out "$ROOT/research/phase9_2-real-profiling/outputs" --expect-ambiguous-total 48432
```

## The three verification gates (Step 3 & 4, in plain terms)

1. **Schema real?** `attribute definitions found` must be > 0, and the vocabulary must list sensible `name` + `supercategory` values. If 0 → the file didn't carry definitions → **stop**, grab `attributes_train2020.json`, re-run.
2. **Evidence distinctive?** In `rule_evidence_matched.csv`, every SAFE rule should have matched a genuinely distinctive attribute. **R02 crop_top specifically must match a `length` supercategory** — the notebook flags it if not; if flagged, treat crop_top as UNRESOLVED.
3. **Accounting sound?** The validator must print `OVERALL: PASS` — that proves exactly-once, no multi-class assignment, train/val separation, unique-image sanity, and total reconciliation.

## What to send back for final analysis

From `research/phase9_2-real-profiling/outputs/` (right-click the `outputs` folder in Drive → Download), send:
- `recovered_instance_counts.csv`
- `rule_evidence_matched.csv`
- `attribute_availability_report.csv`
- `attribute_vocabulary.csv`

I'll fill `PHASE9_2_FINAL_REPORT.md` with the real SAFE-by-class numbers, the Phase-4 pilot comparison, and the recommended first-training class list.

---

**Read-only guarantee:** the profiler opens dataset files `'r'`/`rb` only and writes solely under `outputs/`; the validator only reads those outputs. Your original annotations are never modified.
