# Phase 7 — Execution Guide: Fashionpedia Annotation-Only Run

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**You run this manually in Google Colab.** Nothing here downloads images or trains anything. The notebook is
`fashionpedia_annotation_first_run.ipynb`.

---

## What this run does (and does not)

**Does:** downloads only the two Fashionpedia annotation JSONs (~531 MB), verifies them, runs the validated Phase 5
counter, and prints real per-category counts + mapping coverage + a saved report.

**Does not:** download image archives, train a model, modify any dataset file after download, or invent any count.

---

## Prerequisites (do once, before opening the notebook)

1. **Upload the research tree to Drive**, preserving structure, at `MyDrive/wardrobe-os/research/`:
   ```
   research/phase3-taxonomy-spec/     canonical_categories.json, dataset_mapping.json
   research/phase4-requirements/      class_requirements.csv
   research/phase5-count-extraction/  scripts/ , config/
   ```
   (Zip the three folders locally, drag the zip into Drive, and unzip with a one-line Colab cell, **or** drag the
   folders straight in. Keep the exact names.)
2. **Copy `verify_downloads.py` into** `research/phase5-count-extraction/scripts/`.
3. Upload `fashionpedia_annotation_first_run.ipynb` and open it in Colab (File → Upload notebook).
4. Runtime type can be **CPU** — no GPU needed (this is I/O + counting).

> **Why the tree layout matters:** the Phase 5 `common.py` finds the taxonomy, mapping, targets, config and output
> folders by walking *up* from `scripts/`. If `scripts/` is loose at the Drive root, it cannot find phase3/phase4 and
> every step fails. This was the main bug fixed in Phase 6.1 — see `integration_audit.md`.

---

## Cell-by-cell walkthrough

| Step | Cell does | You should see | If it goes wrong |
|---|---|---|---|
| **1. Mount** | mounts Drive, sets `ROOT` | an auth prompt, then `ROOT = /content/drive/MyDrive/wardrobe-os` | re-run and authorise; the cell asserts the mount exists |
| **2. Check tree** | confirms 8 required files exist | a list of `OK` lines + "All required … present." | a `SystemExit: MISSING: …` names exactly what to upload |
| **3. Configure** | writes `config/paths.json` (fashionpedia only, keys `train_json`/`val_json`) | the JSON printed back | none expected; rerun just overwrites |
| **4. Download** | free-space guard, then `wget -c` the 2 JSONs | a progress bar per file, then `… bytes (expected …) [OK]` | on `FAILED` or `SIZE != expected`, **re-run the same cell** — `wget -c` resumes |
| **5. Verify** | runs `verify_downloads.py` (read-only) | checks ending in `OVERALL: PASS`, `VERIFY exit code: 0` | any `[FAIL]` → usually re-run Step 4; don't proceed until PASS |
| **6. Self-test** | runs `selftest_fixtures.py` on synthetic data | `ALL SELF-TESTS PASSED` | failure means phase3/phase4 specs missing → revisit Step 2 |
| **7. Extract** | `extract_fashionpedia.py` + `aggregate.py` | listing of `outputs/` and `outputs/raw/` | read the traceback; most often a path from Step 3 |
| **8. Report** | prints + saves the full count report | sections [1]–[6] and a saved `.md` path | if "No extraction output", Step 7 didn't complete |

---

## Reading the Step 8 report

- **[1] Totals** — categories present, total instances, bbox/mask totals, invalid count, and a **reconciliation** check
  (Σ per-category instances must equal the dataset's total annotations).
- **[2] Per-category counts** — image and instance counts per original Fashionpedia label, with its mapping type and
  the canonical class id(s) it maps to.
- **[3] Mapping coverage** — how many labels (and instances) are `exact` / `approximate` / `unavailable` / `unmapped`.
- **[4] Unmapped labels** — Fashionpedia labels with **no** canonical class (typically garment *parts* like sleeve,
  pocket, zipper). **These are shown with their counts, never silently dropped.**
- **[5] Canonical classes with no Fashionpedia coverage** — classes from our taxonomy that Fashionpedia does not
  supply (e.g. all Indian ethnic classes). Reported as **0 from Fashionpedia — not fabricated**; they may be covered
  by other datasets later or need custom collection.
- **[6] Extraction warnings** — anything the counter flagged (duplicate ids, orphan categories, malformed annotations).

The same report is saved to `06_reports_logs/fashionpedia_first_run_report.md`, and your SHA-256 baseline to
`06_reports_logs/recorded_sha256.txt`.

---

## Restart-safety (why rerunning is safe)

- **Download** uses `wget -c` → a re-run resumes a partial file; a complete file is left as-is.
- **Configure / extract / aggregate / report** all **overwrite** their own outputs — no appends, so no duplicate rows.
- **Verify** is read-only on the data and rewrites its report fresh each time.
- Nothing writes into `00_`/`01_` except the single download step; the originals are never edited.

If a Colab runtime disconnects mid-download, just reconnect and re-run Step 4 — everything is on Drive.

---

## Troubleshooting quick table

| Symptom | Cause | Action |
|---|---|---|
| `MISSING: …` in Step 2 | tree not fully uploaded | upload the named files under `research/` |
| Step 4 `SIZE != expected` | interrupted download | re-run Step 4 (resumes) |
| Step 5 `[FAIL] size:` | still-partial file | re-run Step 4, then Step 5 |
| Step 5 `[FAIL] struct:` | corrupt/incomplete JSON | delete the file, re-run Step 4 |
| Step 6 fails | phase3/phase4 missing | fix Step 2 layout |
| Step 8 "No extraction output" | Step 7 didn't finish | re-run Steps 4→7 in order |
| "not enough space" in Step 4 | Drive near full | free space; note the check reflects the mount, also check Drive quota in the UI |

---

## When this run is done

You will have **real Fashionpedia per-class counts** — the first actual numbers filling the Phase 5 analysis for one
dataset. To add another dataset later, download its annotations, add its block to `paths.json` with the **exact keys**
(`deepfashion2.annos_dir`, `modanet.instances_json`, `imaterialist_2019.train_csv`,
`deepfashion_v1.list_category_cloth`/`list_category_img`), and re-run Steps 4–8.
