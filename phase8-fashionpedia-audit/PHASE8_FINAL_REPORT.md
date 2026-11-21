# Phase 8 — Fashionpedia Mapping & Data Quality Audit (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Analysis of the first real Fashionpedia extraction. **No downloads, no training, no dataset merging; Phase 3 taxonomy and Phase 5 scripts unchanged; no counts fabricated; every unmapped label preserved.** Deliverables in `research/phase8-fashionpedia-audit/`. All numbers trace to the Colab run (342,182 instances) and `dataset_mapping.json`.

---

## Headline

Fashionpedia gives **342,182 clean annotations**, but **only ~49% are wearable items and only 57,535 (16.8%) map cleanly 1:1 to a canonical class.** The rest are garment parts/trims (51%), a single generic "shoe" bucket that can't populate our footwear subtypes (14%), or ambiguous one-to-many labels (14%). The usable core is excellent for a first experiment — but it must be taken as the **exact 1:1 classes only**, not the raw total.

---

## Task 1 — Label classification (all 46 categories)

Full table in `fashionpedia_label_classification.csv`. Totals:

| Bucket | categories | instances | wearable item? |
|---|---|---|---|
| garment_part (sleeve, pocket, neckline, collar, lapel, hood, epaulette) | 7 | **142,427** | no |
| whole_garment (dress, jacket, pants, top, shirt, skirt, coat, …) | 13 | 79,052 | yes |
| footwear (generic "shoe") | 1 | 47,940 | yes |
| accessory (bag, belt, glasses, hat, watch, scarf, sock, …) | 12 | 40,616 | yes |
| decorative_construction (zipper, buckle, bead, rivet, bow, …) | 12 | 32,007 | no |
| other (umbrella) | 1 | 140 | no |

**Key fact:** **174,574 instances (51.0%) are NOT wearable items** — they are parts and decorations. An annotation ≠ a garment. (Evidence: Phase-8 annotation quality report §3.4.)

## Task 2 — Mapping audit (every Fashionpedia row vs the taxonomy)

Full per-label audit in `mapping_quality_audit.csv`. By cardinality:

- **1:1 exact (13 labels, 57,535 inst)** — semantically correct, safe to train: sweater→108, cardigan→305, jacket→301, shorts→204, skirt→207, dress→401, jumpsuit→402, belt→704, watch→707, hat→708, sock→713, glove→712, tie→711.
- **1:1 approximate (4 labels)** — single target, usable with the approximate flag kept: coat→303 (0.8), scarf→710 (0.8), vest→306 (0.6), headband→708 (**0.4, low — do not use blindly**).
- **1:many approximate (5 labels, 48,432 inst)** — correct but **fused**; must NOT be split into per-class training data without disambiguation:
  - `top, t-shirt, sweatshirt` → **101 | 109** (17,025)
  - `pants` → **201 | 202 | 203** (12,728)
  - `bag, wallet` → **701 | 703** (7,431)
  - `shirt, blouse` → **103 | 105** (6,263)
  - `glasses` → **705 | 706** (4,985)
- **Macro-only (1 label, 47,940 inst):** generic `shoe` → footwear macro-6, **no subtype**. Cannot populate any of our 11 footwear classes (601–611). Fine footwear needs custom data.
- **1:none (23 labels):** 7 parts + 12 trims (→ attributes/landmarks, never a class) + 4 "unavailable" (cape, umbrella, tights/stockings, leg warmer → `other`).

**Approximate mappings were NOT promoted to exact** (rule honored). Two subtleties found and reported:
1. The grouped part/trim mapping rows (original_id is a *list*) are **not applied by the Phase 5 extractor** (its `id_lookup` only takes integer ids), so those 19 categories surface as `unmapped` rather than the intended `unavailable`. Functionally identical (no class, not used), but worth noting — not a bug to fix in Phase 5, a behavior to remember.
2. `shoe` is typed `approximate` yet carries an **empty canonical target** (macro-only), so it correctly contributes **0** to every specific class.

## Task 3 — Annotation quality

Full findings in `annotation_quality_report.md`. In short: reconciliation **OK**, **0 invalid**, **100% masks**, **0 duplicate/orphan references**, and the **10 missing bboxes** (neckline 1, belt 1, bead 2, rivet 6) are derivable from their polygons (only 1 touches a usable class). Parts are annotated as separate instances (sleeve = 2.02/image), which is why half the data is non-item.

## Task 4 — Usable training coverage (no double-counting)

Disjoint partition of all 342,182 (asserted to sum exactly) — full per-class rows in `usable_training_coverage.csv`:

| Segment | categories | instances |
|---|---|---|
| whole-garment **exact 1:1** | 7 | **38,910** |
| accessory **exact 1:1** | 6 | **18,625** |
| whole-garment **approx 1:1 (safe)** (coat, vest) | 2 | 3,969 |
| accessory **approx 1:1** (scarf 0.8, headband 0.4) | 2 | 5,001 |
| whole-garment **ambiguous 1:many** (top, shirt, pants) | 3 | 36,016 |
| accessory **ambiguous 1:many** (bag, glasses) | 2 | 12,416 |
| footwear generic (macro-only, no class) | 1 | 47,940 |
| garment parts | 7 | 142,427 |
| decorative/construction | 12 | 32,007 |
| unavailable / other | 4 | 4,871 |
| **TOTAL** | **46** | **342,182** |

The four distinctions the task asked to separate:

- **Raw annotation count:** 342,182.
- **Usable training instance count (clean, 1:1, no double-count):** **66,505** = 57,535 exact + 8,970 approx-1:1. (If restricted to exact-only: **57,535**.)
- **Unique image count:** reported **per label** in the CSV (e.g. dress 19,172 images). Unique images **cannot be summed across labels** that share a class (e.g. hat+headband both → 708) because of overlap — so per-class unique-image totals are given only for 1:1 labels; multi-source classes are marked "≤ sum (overlap unknown)".
- **Safe canonical mapping count:** **16 distinct canonical classes** receive a 1:1 exact or approx-≥0.6 mapping → `[108, 204, 207, 301, 303, 305, 306, 401, 402, 704, 707, 708, 710, 711, 712, 713]`.

**Per the no-double-count rule:** the 48,432 one-to-many instances are a **shared ambiguous pool** and are counted as usable for **no** specific class (they'd otherwise be double-counted across 2–3 classes each).

## Coverage vs the taxonomy

Fashionpedia touches **27 of 66** canonical classes; **39 have zero Fashionpedia coverage** (all 15 Indian ethnic 501–515, all 11 footwear subtypes 601–611, plus polo, formal_shirt, tank_camisole, crop_top, joggers, leggings, palazzo, blazer, puffer, raincoat, romper, backpack, headwear_ethnic). These remain custom-collection or other-dataset work — **0 from Fashionpedia, not fabricated** (full list in the Colab report §[5]).

---

## RECOMMENDATION — which Fashionpedia classes are safe for the first training experiment

**Train on the 13 exact 1:1 classes (57,535 instances).** They are semantically unambiguous, have valid masks + bboxes, no double-counting, and every one clears the Phase-4 initial target:

| Tier | canonical classes | instances | use in first run |
|---|---|---|---|
| **A — exact 1:1 (use)** | dress(401) 19,247 · jacket(301) 8,016 · belt(704) 7,015 · skirt(207) 5,208 · watch(707) 3,473 · shorts(204) 2,862 · sock(713) 2,669 · hat(708) 2,592 · sweater(108) 1,515 · tie(711) 1,460 · glove(712) 1,416 · cardigan(305) 1,119 · jumpsuit(402) 943 | **57,535** | **YES** |
| **B — approx 1:1 (optional, keep flag)** | coat(303) 3,228 · scarf(710) 1,422 · vest(306) 741 | 5,391 | optional, single-target |
| **C — do NOT use as classes yet** | top/shirt/pants/bag/glasses (one-to-many, 48,432) · generic shoe (47,940) · all parts & trims (174,434) · unavailable (4,871) | — | hold / route to attributes / custom |

**Concrete first experiment:** an instance-segmentation model on the **13 Tier-A classes** (optionally +coat +scarf for 15). This is a clean, honest, well-populated starter — no ambiguous labels, no inflated counts.

**Before training, do two cheap things** (both evidence-based, neither requires new data):
1. Derive bboxes from polygons so the 10 mask-only annotations (1 in Tier A) aren't lost.
2. Run a geometric polygon-validity pass (point-count is already 100%; check self-intersection/area).

**Defer, with a plan:** write a disambiguation rule (attributes) to recover the 48,432 one-to-many instances into 101/103/105/109/201/202/203/701/703/705/706 — that nearly **doubles** usable whole-garment data when done. Fashionpedia **cannot** help footwear subtypes or Indian ethnic classes at all; those stay custom / other-dataset.

---

## Deliverables

| File | Contents |
|---|---|
| `fashionpedia_label_classification.csv` | all 46 labels → bucket, wearable flag, counts |
| `mapping_quality_audit.csv` | every mapping row: targets, type, cardinality, semantics, safety, action |
| `annotation_quality_report.md` | bbox/mask gap, polygon validity, image refs, part-of-same-garment evidence |
| `usable_training_coverage.csv` | per canonical target: raw pool, unique images, usable instances, tier |
| `PHASE8_FINAL_REPORT.md` | this report |

**Strict rules honored:** no downloads, no training, no merging, Phase 3/5 untouched, no counts invented, all unmapped labels preserved and reported, nothing discarded silently; every recommendation ties to a specific count above.
