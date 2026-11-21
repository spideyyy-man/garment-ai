# Phase 9.2 — Real Fashionpedia Attribute Profiling (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Status: FINALIZED** against the real Colab profiler outputs (`research/phase9_2-real-profiling/outputs/`). Validator result: **OVERALL PASS**. **No counts fabricated; the five original CSV outputs were not modified.**
**Mode:** read-only analysis. No downloads, no training, no annotation rewriting, no Phase 3/5 changes.

---

## Verification summary (before trusting any count)

- Attribute definitions discovered: **present** (schema valid; every SAFE match carries a real attribute name + supercategory).
- Independent validator (`validate_phase9_2_outputs.py`) on the real outputs: **OVERALL PASS** — exactly-once, combined==train+val, grand totals, assignment reconciliation, no multi-class assignment, train/val separation, unique-image sanity, ambiguous total == 48,432.
- Assignment file: **48,432 rows, 0 duplicate `(split, annotation_id)`, 0 annotations with more than one `(outcome, target)`.**
- All SAFE evidence came from the **`nickname`** supercategory (distinctive garment names), consistent with the corrected rules.

## 1. Original ambiguous instances — 48,432

| category | instances |
|---|---:|
| top, t-shirt, sweatshirt | 17,025 |
| pants | 12,728 |
| bag, wallet | 7,431 |
| shirt, blouse | 6,263 |
| glasses | 4,985 |
| **total** | **48,432** |

Outcome split (grand totals, validator-reconciled): **SAFE 15,688 · BROAD_ONLY 32,741 · UNRESOLVED 3** (= 48,432, exactly-once).

## 2. SAFE recovered instances by canonical class (combined train+val)

| canonical class | rule | matched attribute(s) | SAFE instances | unique images | pilot(50) | initial |
|---|---|---|---:|---:|:--:|:--:|
| 101 t_shirt | R05 | classic/raglan/ringer (t-shirt) | **5,858** | 5,817 | ✅ | ✅ (≥250) |
| 201 jeans | R09 | jeans | **3,873** | 3,854 | ✅ | ✅ |
| 106 tank_camisole | R01 | tank (top), camisole | **3,344** | 3,313 | ✅ | ✅ |
| 206 leggings | R10 | leggings | **1,877** | 1,847 | ✅ | ✅ |
| 109 sweatshirt_hoodie | R04 | hoodie | **418** | 418 | ✅ | ✅ (≥250) |
| 102 polo | R03 | polo (shirt) | **199** | 199 | ✅ | ❌ (<250) |
| 205 joggers_trackpants | R11 | sweatpants | **119** | 117 | ✅ | ❌ (<250) |
| **SAFE total** | | | **15,688** | | | |

Unique images are reported **per class** and are **not summed** across classes (classes share images).

## 3. BROAD_ONLY instances — 32,741 (NOT training classes)

| source category | generic bucket | instances |
|---|---|---:|
| bag, wallet | bag_generic | 7,431 |
| top, t-shirt, sweatshirt | upperwear_top_generic | 7,203 |
| pants | trousers_generic | 6,859 |
| shirt, blouse | shirt_woven_generic | 6,263 |
| glasses | eyewear_generic | 4,985 |
| **total** | | **32,741** |

These are instances with no distinctive attribute. They are **excluded from every subtype class count** and are not trainable classes.

## 4. UNRESOLVED instances — 3

All 3 are in `top, t-shirt, sweatshirt`, where an instance matched **two** SAFE targets (polo/hoodie co-occurring with another signal) and was correctly preserved as UNRESOLVED rather than arbitrarily assigned. This exactly accounts for the small gap between rule-evidence hits (polo 200, hoodie 420) and SAFE counts (polo 199, hoodie 418).

## 5. R02 crop_top — NOT RECOVERED / NOT VERIFIED

- `crop (top)` exists in the vocabulary, but under the **`nickname`** supercategory.
- R02 requires **genuine garment-length** evidence; `rule_evidence_matched.csv` contains **no R02 match**.
- Therefore **0 crop_top instances were recovered as SAFE.**
- **Not promoted.** No length evidence was fabricated and the outcome was not changed to SAFE. crop_top (107) remains uncovered by Fashionpedia — correct fail-safe behaviour.

## 6. Final usable Fashionpedia count

```
exact baseline (Phase 8)      : 57,535   (13 exact 1:1 classes)
+ SAFE recovered (this phase) : 15,688   (7 classes, from the ambiguous pool)
= USABLE total                : 73,223   instances   (disjoint sets, no double-count)
```
BROAD_ONLY (32,741) and UNRESOLVED (3) are **not** included in any class count.

## 7. Pilot/initial readiness vs Phase 4

Phase-4 targets for these classes: **pilot 50 / initial 250**.
- **Initial-ready (≥250):** t_shirt, jeans, tank_camisole, leggings, sweatshirt_hoodie — **5 classes**.
- **Pilot-ready only (50–249):** polo (199), joggers_trackpants (119) — **2 classes** (need augmentation to reach initial).
- All **7** recovered classes clear the pilot threshold. Each was a **zero-coverage** class in Phase 8 — this is their first real data.

## 8. Final recommendation — first training experiment

**Core (strongly recommended) — 18 classes, 72,905 instances:**
- the **13 exact 1:1 classes** (57,535): dress, jacket, belt, skirt, watch, shorts, socks, cap_hat, sweater_pullover, tie, gloves, cardigan, jumpsuit;
- **+ 5 initial-ready recovered** (15,370): t_shirt, jeans, tank_camisole, leggings, sweatshirt_hoodie.

**Optional pilot-tier (include to seed coverage, flag as below-initial) — +2 classes, +318 → 20 classes, 73,223 instances:** polo (199), joggers_trackpants (119).

**Rule honoured:** only SAFE + exact instances enter class counts; BROAD_ONLY/UNRESOLVED never do.

## Limitations & remaining dataset gaps (0 from Fashionpedia)

- **crop_top (107):** nickname exists but no length evidence → not recovered.
- **shirt subtypes (103 casual, 104 formal, 105 blouse):** `shirt, blouse` 100% BROAD — no `blouse` token matched; formal vs casual impossible by design.
- **trousers subtypes (202 formal, 203 chinos):** impossible by design (no formality attribute).
- **bags (701 handbag, 702 backpack, 703 wallet_clutch):** `bag, wallet` 100% BROAD — no backpack/wallet nickname matched.
- **eyewear (705 sunglasses, 706 eyeglasses):** `glasses` 100% BROAD — Fashionpedia has no lens-tint attribute.
- Plus all Phase-8 zero-coverage classes: **15 Indian ethnic (501–515), fine footwear subtypes (601–611), headwear_ethnic (709)** — no Fashionpedia support.

## Exact next-phase recommendation

**Phase 10 — Acquire & profile ModaNet + DeepFashion2 (annotations) to fill Fashionpedia's gaps**, reusing the existing Phase 6 download instructions and the Phase 5 read-only extractor (no new tooling needed):
- **ModaNet** contributes **sunglasses (705, exact)** and **boots (609, exact)** — gaps Fashionpedia cannot fill — plus more bag/outer/dress volume.
- **DeepFashion2** adds high-volume upper/lower garments with masks (sleeve-split tops, trousers, dress, skirt) to lift polo/joggers past the initial target.
- **Licensing caveat:** both are **non-commercial research only**; only Fashionpedia's annotations are CC BY 4.0. For a *commercial* first model, the Fashionpedia-only set (73,223 across 20 classes) stands, and the gaps (ethnic, fine footwear, eyewear, bag subtypes) require **custom licensed data**.
- **Indian ethnic (501–515) and fine footwear subtypes remain custom-collection** regardless of dataset acquisition.

---

## Deliverables status

| File | Status |
|---|---|
| `outputs/recovered_instance_counts.csv` (+4 CSVs) | original profiler outputs — **unchanged** |
| `validate_phase9_2_outputs.py` | ran on real outputs → OVERALL PASS |
| `unresolved_mapping_report.md` | final |
| `PHASE9_2_FINAL_REPORT.md` | **finalized (this file)** |

**Constraints honoured:** no downloads, no training, no annotation rewriting, no Phase 3 taxonomy or Phase 5 tooling changes, original CSVs not overwritten, no fabricated evidence, no silent label removal (all 48,432 accounted for exactly once).
