# Phase 9 — Unresolved Mapping Report

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
What Fashionpedia attributes **cannot** disambiguate, split into "impossible by design" (no attribute could ever resolve it) and "data-dependent" (resolvable only if the profiler finds the attribute present with enough instances). Nothing here is a count — counts come from `profile_fashionpedia_attributes.py`.

---

## A. UNRESOLVED by design — no attribute can fix these

These distinctions have **no corresponding attribute** in Fashionpedia's ontology, so they are UNRESOLVED regardless of the data. Do not attempt them from Fashionpedia; they need another dataset or custom labels.

| Distinction | Why impossible | Consequence |
|---|---|---|
| **formal_shirt (104) vs casual_shirt (103)** | Fashionpedia has no "formality"/"occasion" attribute. Collar/cuff hints are not a reliable formality signal. | `shirt, blouse` with no "blouse" signal → **BROAD_ONLY** (generic woven shirt); 104 stays 0 from Fashionpedia. |
| **trousers_formal (202) vs chinos (203)** | No fabric-weight/formality attribute separates dress trousers from chinos. | `pants` with no denim/jogger/legging signal → **BROAD_ONLY** trousers; 202 and 203 stay 0. |

## B. Data-dependent — SAFE only if the profiler confirms the attribute

For these, a plausible attribute **may** exist in Fashionpedia; whether it is usable depends on (1) the attribute actually being in the vocabulary and (2) enough instances carrying it. The profiler (`rule_evidence_matched.csv`) shows exactly which real attribute names matched and how many instances — **if a rule matches nothing, that target stays UNRESOLVED and the instances fall to BROAD_ONLY or UNRESOLVED, never guessed.**

| Target | Rule | Risk that it resolves to little/nothing |
|---|---|---|
| tank_camisole (106) | R01 (sleeveless/tank/camisole) | Likely present (sleeve-length is a core Fashionpedia axis). Good odds. |
| crop_top (107) | R02 (cropped length) | "length" axis likely exists; moderate odds. |
| polo (102) | R03 (polo collar/nickname) | Depends on a polo collar/nickname attribute existing. Uncertain. |
| sweatshirt_hoodie (109) | R04 (hood/sweatshirt) | Hood as a part/attribute plausibly present. Moderate. |
| t_shirt (101) | R05 (explicit t-shirt/tee nickname) | Only on an explicit nickname — deliberately NOT a default, so may recover few. |
| jeans (201) | R09 (denim textile) | Textile-pattern/material axis likely exists; good odds. |
| leggings (206) | R10 (leggings) | **Low** — leggings are often annotated under category 21 (tights,stockings), not 6. |
| joggers_trackpants (205) | R11 (jogger/sweatpant/track) | Uncertain; depends on nickname granularity. |
| backpack (702) | R15 (backpack) | Depends on a backpack nickname existing. Moderate. |
| wallet_clutch (703) | R16 (wallet/clutch) | Moderate. |
| sunglasses (705) / eyeglasses (706) | R18 / R19 (lens tint) | **Low** — if Fashionpedia has no lens-tint attribute, the whole `glasses` category stays BROAD_ONLY/UNRESOLVED. |

## C. Hard rule for conflicts

When an instance matches **two different SAFE targets** (e.g. an attribute set containing both a "tank" and a "cropped" signal, or "backpack" and "wallet"), the profiler marks it **UNRESOLVED**, never arbitrarily picks one. This is why the recovered SAFE counts are a floor, not an inflated figure.

## D. What this means for coverage

- `formal_shirt (104)`, `trousers_formal (202)`, `chinos (203)` get **zero** help from Fashionpedia — confirmed impossible here, so they remain custom/other-dataset work (consistent with Phase 8's "no coverage" list).
- Everything in section B is a **measured maybe**: the profiler's real output decides. No class is added to training on the strength of a rule alone — only on the strength of the rule **plus** a confirmed, sufficiently populated attribute.
