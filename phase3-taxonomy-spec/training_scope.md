# Training Scope — Wardrobe OS Garment Intelligence (Phase 3)

**Date:** 2026-11-19 · **Status:** Specification (no training performed) · Companion to `canonical_categories.json`, `dataset_mapping.json`, `annotation_schema.json`.

This document separates **what can be trained now from public data**, **what needs custom collection**, and **what is deferred**. The full target taxonomy is 7 macro-categories / ~63 classes; the *initial ML training scope* is deliberately smaller.

> **Licensing reminder (applies to any model trained on these):** DeepFashion2, DeepFashion v1, ModaNet (annotations), and iMaterialist are **non-commercial / research-only or unverified**. Fashionpedia is the only permissively-licensed source. If Wardrobe OS has any commercial path, the shippable model must be trained on **Fashionpedia + owned custom data** only; the others are for research/benchmarking.

---

## Tier 1 — Initial trainable categories (supported by public datasets)

These classes have **real mask/bbox annotations** in at least one public dataset (exact or usable-approximate). They form the first detector/segmenter.

| Canonical class | id | Public support | Mapping quality | Caveat |
|---|---|---|---|---|
| t_shirt | 101 | Fashionpedia, DF2, DFv1, ModaNet | approximate | fused with sweatshirt/top labels |
| casual_shirt / formal_shirt | 103/104 | Fashionpedia, DFv1 | approximate | woven-shirt labels fused |
| blouse_top | 105 | Fashionpedia, DFv1 | approximate | |
| tank_camisole | 106 | DF2 (sling), DFv1 (tank/halter) | approximate | |
| sweater_pullover | 108 | Fashionpedia, DFv1 | exact/approx | |
| sweatshirt_hoodie | 109 | Fashionpedia, DFv1 | exact | |
| jeans / trousers_formal / chinos | 201/202/203 | all four seg datasets | approximate | sub-type not separable from label |
| shorts | 204 | all four | **exact** | strong |
| joggers_trackpants | 205 | DFv1 | approximate | |
| leggings | 206 | DFv1 | exact | |
| skirt | 207 | all four | **exact** | strong |
| jacket | 301 | Fashionpedia, DF2, DFv1, ModaNet | exact/approx | |
| blazer | 302 | DFv1 | exact | |
| coat_overcoat | 303 | Fashionpedia, DFv1, ModaNet | exact/approx | |
| puffer_winter_coat | 304 | DFv1 | approximate | fused with jacket |
| cardigan | 305 | Fashionpedia, DFv1 | exact | |
| waistcoat_vest | 306 | Fashionpedia, DF2 | approximate | vest ambiguity |
| dress | 401 | all four | exact/approx | strongest-represented one-piece |
| jumpsuit | 402 | Fashionpedia, DFv1 | exact/approx | |
| romper | 403 | DFv1 | approximate | |
| boots | 609 | ModaNet | **exact** | only exact footwear subtype |
| handbag | 701 | Fashionpedia, ModaNet | exact/approx | |
| wallet_clutch | 703 | Fashionpedia | approximate | fused with bag |
| belt | 704 | Fashionpedia, ModaNet | **exact** | |
| sunglasses | 705 | ModaNet | **exact** | |
| eyeglasses | 706 | Fashionpedia (glasses) | approximate | tint not split |
| cap_hat | 708 | Fashionpedia, ModaNet | exact/approx | |
| scarf_stole | 710 | Fashionpedia, ModaNet | exact/approx | |
| tie | 711 | Fashionpedia, ModaNet | exact/approx | |
| gloves | 712 | Fashionpedia | exact | |
| socks | 713 | Fashionpedia | exact | |
| watch | 707 | Fashionpedia | exact (rare) | very few instances — may slip to Tier 2 |

**Tier 1 count: ~31 classes.** Masks come from the four COCO-style datasets; DeepFashion v1 adds bbox + attributes only (no masks).

---

## Tier 2 — Requires custom data collection (public coverage absent or inadequate)

| Canonical class(es) | id(s) | Why custom is required |
|---|---|---|
| **All Indian traditional/ethnic** | 501–515 | **Zero** public-dataset coverage. Highest collection priority. |
| ethnic_footwear | 611 | Not in any dataset. |
| headwear_ethnic | 709 | Not distinguished anywhere. |
| Footwear subtypes: sneakers, casual_shoes, formal_shoes, loafers, sandals, slippers_flipflops, heels, flats, sports_shoes | 601–608, 610 | Public labels are only generic `shoe`/`footwear` (macro-level). |
| palazzo | 208 | Not reliably separable in public data. |
| backpack | 702 | Fused into generic `bag`. |
| watch (if Tier 1 counts too low) | 707 | Fashionpedia count likely insufficient. |
| **Wardrobe capture conditions** for ALL classes: flat_lay, hanger, folded | (conditions) | No public dataset contains flat-lay, on-hanger, or folded imagery — the core domain of a wardrobe app. |

**Collection priority order:** (1) Indian ethnic classes, (2) footwear subtypes, (3) flat-lay/hanger/folded views of Tier-1 garments to close the domain gap, (4) watches/backpacks/ethnic accessories.

---

## Tier 3 — Deferred to later versions

| Item | id | Reason deferred |
|---|---|---|
| raincoat | 307 | Low wardrobe frequency. |
| Fine jewelry (rings, earrings, necklaces), bindi, nose-pin | — (not in v1 taxonomy) | Small-object detection; high annotation cost, low v1 value. |
| cape / poncho / kaftan / kimono | — | Rare; currently routed to `other`. |
| Legwear (tights, stockings, leg warmers) | — | Out of v1 scope. |
| Unified landmark space | — | Per-dataset landmark schemes incompatible; not needed for wardrobe v1. |
| Garment sub-attributes (detailed necklines, trims) | — | Expand attribute enums once base model is stable. |

---

## Scope summary

| Tier | Classes | Data source | Commercial-safe source |
|---|---|---|---|
| Tier 1 (initial) | ~31 | Public datasets (+ custom top-up) | Fashionpedia + custom |
| Tier 2 (custom) | ~26 | Custom collection required | Owned custom data |
| Tier 3 (deferred) | remainder | Later | — |

**Recommended model-build path:** pretrain on public Tier-1 data → fine-tune on custom data (ethnic + footwear subtypes + flat-lay/hanger/folded) → add Tier-2 classes as custom data accrues → revisit Tier-3. Taxonomy IDs are append-only, so new classes slot in without renumbering.
