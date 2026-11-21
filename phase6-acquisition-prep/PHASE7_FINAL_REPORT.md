# Phase 7 — Fashionpedia Execution Package (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Hardening + validation of the manual-run package. **No datasets downloaded, no training, no merging;
Phase 3/4/5 source files and the Wardrobe OS app untouched.** Deliverables in `research/phase6-acquisition-prep/`.

This was not a new research phase — it prepared `fashionpedia_annotation_first_run.ipynb` for your manual Colab run.

---

## TASK 1–2 — Cell-by-cell audit vs the real Phase 5 scripts

Audited the notebook against `common.py`, `extract_fashionpedia.py`, `aggregate.py`, `selftest_fixtures.py`,
`verify_downloads.py`, and the corrected folder layout. Verified for **every** cell: paths, config keys, imports,
download URLs, expected filenames, execution order.

| Dimension | Finding | Resolution |
|---|---|---|
| **Config key** | `fashionpedia.train_json` / `val_json` match the extractor | kept |
| **paths.json location** | must be `phase5-count-extraction/config/paths.json` | notebook writes exactly there |
| **Spec dependencies** | `common.py` needs phase3 + phase4 siblings (even the self-test does) | Step 2 asserts all 8 files before anything runs |
| **Download URLs** | `s3.amazonaws.com/ifashionist-dataset/annotations/instances_attributes_{train,val}2020.json` | verified live 2026-11-19; only these two fetched |
| **Expected filenames** | match the extractor's `NEEDED` + official S3 names | checked |
| **Output location** | hardwired to `outputs/` + `outputs/raw/` | report cell reads from there |
| **Execution order** | old notebook told you to run Verify "after Step 5" — an ordering wart | **reordered**: Configure (3) → Download (4) → Verify (5); wart removed |
| **Imports / magics** | replaced all `%%bash` with pure-Python `subprocess` cells | every code cell is now offline-syntax-checkable |

---

## TASK 3 — Restart-safety

- **Download:** `wget -c` resumes a partial file; a complete file is a no-op. No duplication.
- **Configure / extract / aggregate / report:** overwrite their own outputs (no appends → no duplicate rows).
- **Verify:** read-only on data; rewrites its report each run.
- Only the single download step writes to `00_`/`01_`; originals are never edited. Re-running any cell is safe.

## TASK 4 — Resumption, capacity, progress, error messages

- **Resumption:** `wget -c`, with an explicit "re-run this cell to resume" message on non-zero exit or size mismatch.
- **Capacity:** a free-space guard (`shutil.disk_usage`) stops with an actionable message if < ~2 GB; it also notes the
  figure reflects the mount and to confirm Drive quota in the UI (FUSE free-space can be misleading).
- **Progress:** `wget --show-progress` bar per file, plus a byte-count-vs-expected line.
- **Errors:** each subprocess step checks its return code and prints what to do (re-run download, fix Step 2 layout,
  don't proceed until Verify PASS); no bare tracebacks for the common failures.

## TASK 5 — No images, no training (enforced + tested)

The notebook fetches only the two annotation JSONs. A structural guardrail test asserts the notebook code contains
**no** image-archive URL (`images/`, `train2020.zip`, `val_test2020.zip`) and no training call. The extractor itself
reads annotations only. **Confirmed: no images, no training.**

## TASK 6 — Final report content

Step 8 produces, data-driven from the real output (and saved to `06_reports_logs/fashionpedia_first_run_report.md`):
per-category **image & instance counts**, **mapping coverage** (exact/approximate/unavailable/unmapped),
**unmapped labels surfaced with counts**, **canonical classes with no Fashionpedia coverage**, and **extraction
warnings**, plus a Σ==total reconciliation check.

## TASK 7 — No invented counts, no silent discards

- Every number in the report comes from the extractor's actual output CSVs; missing coverage is reported as
  "**0 from Fashionpedia — not fabricated**".
- Unmapped Fashionpedia labels (e.g. garment parts) are **listed with their instance counts**, never dropped. The
  report explicitly labels them "SURFACED, NOT DISCARDED".

## TASK 8 — Validation performed (tests vs real-data clearly separated)

Ran three **offline** validations (no real dataset needed):

- **A — Structural / syntax (code test):** notebook is valid nbformat-4; all 8 code cells compile; guardrails pass
  (no image URLs, resumable download present, fashionpedia-only keys). **PASS**
- **B — Real-spec logic (code test):** `python -I selftest_fixtures.py` against the **actual** phase3/phase4 specs →
  `ALL SELF-TESTS PASSED` (counting tallies, exact-vs-approx, duplicate/invalid detection, reconciliation). **PASS**
- **C — Report-cell logic (code test):** the Step 8 aggregation logic run on **synthetic** output CSVs with the
  **real** taxonomy file → coverage grouping correct, unmapped surfaced (pocket+sleeve, 35 instances preserved),
  missing computed against all 66 classes (saree/501 correctly reported as no-coverage, not fabricated). **PASS**

> **These are code/logic tests.** Real **dataset** validation — the actual Fashionpedia category counts — happens only
> when you run the notebook in Colab against the downloaded files. That step is intentionally yours (manual download).

---

## Deliverables

| File | Status |
|---|---|
| `fashionpedia_annotation_first_run.ipynb` | corrected & hardened (18 cells; reordered; pure-Python; restart-safe) |
| `PHASE7_EXECUTION_GUIDE.md` | beginner-friendly cell-by-cell run guide + troubleshooting |
| `PHASE7_FINAL_REPORT.md` | this report |

Unchanged: all Phase 3/4/5 source files, the Wardrobe OS app, and prior `*_FINAL_REPORT.md` reports.

---

## Readiness

**The package is ready for your manual Colab execution.** Upload the research tree + `verify_downloads.py`, open the
notebook, and run top to bottom. Expected end state: `OVERALL: PASS` from the verifier and a full Fashionpedia count
report — the first real numbers in the Phase 5 analysis. No further preparation is needed from me; I have not
downloaded anything and will not until you ask.
