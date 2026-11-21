# Phase 9.2 — Unresolved Mapping Report

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
Which of the five fused Fashionpedia labels **cannot** be split into specific canonical classes, and why. Split into "impossible by design" (no attribute could ever resolve it) and "data-dependent" (resolvable only if the profiler confirms the attribute). Tied to `corrected_disambiguation_rules.csv`. No counts are asserted here — real SAFE/BROAD/UNRESOLVED counts come from the profiler.

---

## A. UNRESOLVED by design — no Fashionpedia attribute can fix these

| Distinction | Rule | Why impossible | Result |
|---|---|---|---|
| **formal_shirt (104) vs casual_shirt (103)** | R08 (BROAD) | Fashionpedia has no formality/occasion attribute | `shirt, blouse` with no `blouse` token → **BROAD_ONLY** generic shirt; 103/104 stay 0 |
| **trousers_formal (202) vs chinos (203)** | R12, R13 (declared UNRESOLVED) | No fabric-weight/formality attribute separates dress trousers from chinos | `pants` with no denim/jogger/legging token → **BROAD_ONLY** generic trousers; 202/203 stay 0 |

These are firm: they need another dataset or custom labels, consistent with Phase 8's zero-coverage finding.

## B. Data-dependent — SAFE only if the profiler confirms a distinctive attribute

Each target below has a plausible attribute; whether it yields SAFE instances depends on the real vocabulary (`rule_evidence_matched.csv`). If a rule matches nothing, its instances fall to BROAD_ONLY/UNRESOLVED — never guessed.

| Target | Rule | Expectation |
|---|---|---|
| tank_camisole (106) | R01 (tank/camisole/strap nickname — NOT bare sleeveless) | decent odds; sleeve-length is a core axis but nickname required |
| crop_top (107) | R02 (cropped length) | **verify** the match came from a *length* supercategory (notebook flags otherwise) |
| polo (102) | R03 (polo collar/nickname) | uncertain |
| sweatshirt_hoodie (109) | R04 (hoodie/sweatshirt nickname — NOT bare hood) | moderate |
| t_shirt (101) | R05 (explicit tee nickname only) | may recover few (deliberately not a default) |
| jeans (201) | R09 (denim textile) | good odds |
| joggers_trackpants (205) | R11 (jogger/sweatpant/track) | uncertain |
| leggings (206) | R10 (leggings) | **low** (leggings often under category 21, not 6) |
| backpack (702) / wallet_clutch (703) | R15 / R16 (distinctive nickname) | moderate; generic bag → BROAD |
| sunglasses (705) / eyeglasses (706) | R18 / R19 (lens tint) | **low**; if no lens attribute, whole `glasses` category → BROAD |

## C. Conflict handling

An instance matching two different SAFE targets (e.g. tank + cropped, or backpack + wallet) is preserved as **UNRESOLVED**, never arbitrarily assigned. SAFE counts are therefore a floor, not an inflated figure.

## D. Generic (BROAD_ONLY) buckets are not classes

The BROAD_ONLY outcomes (`upperwear_top_generic`, `shirt_woven_generic`, `trousers_generic`, `bag_generic`, `eyewear_generic`) are explicitly **not trainable classes**. They capture instances we can only safely place at a parent level, and are never added to any subtype count.
