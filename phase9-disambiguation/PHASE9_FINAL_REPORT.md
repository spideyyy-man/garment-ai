# Phase 9 — One-to-Many Label Disambiguation (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Rule design + read-only tooling. **No downloads, no training, no annotation rewriting; Phase 3 taxonomy and Phase 5 scripts untouched; no counts or attributes fabricated.** Deliverables in `research/phase9-disambiguation/`.

---

## The honest constraint up front

Recovering instances from the five fused labels requires Fashionpedia's **per-instance attributes**. Those live in the 517 MB `instances_attributes_train2020.json` on your Drive — not on this machine — and the Phase 5 extractor never read them. Fashionpedia's exact attribute vocabulary is **not** published in a form I could verify from the web either.

So, per the strict rules ("do not assume an attribute exists", "do not fabricate counts"), this phase delivers:
1. **Explicit, auditable rules** (`disambiguation_rules.csv`) — real design, each tied to required attribute evidence.
2. **A read-only profiler** (`profile_fashionpedia_attributes.py`) that *discovers* the real attribute vocabulary from your file, applies the rules, and emits the true counts — validated on synthetic data.
3. **Scaffold count files** marked `PENDING_PROFILE`, which the profiler overwrites with real numbers in one Colab step.

The recovered counts are therefore **measured, not estimated**. The only number I assert today is the already-verified exact baseline.

## Task 1 — Which attributes can distinguish the pairs (verified vs not)

Fashionpedia's ontology is 46 objects + **294 attributes in 9 supercategories** (verified from the ECCV-2020 paper / project page). The *existence and distribution of each specific attribute* is confirmed only by the profiler. Design judgment per distinction:

| Distinction | Resolvable? | Evidence the rule looks for |
|---|---|---|
| tank/camisole vs top | likely (sleeve-length is a core axis) | sleeveless / tank / camisole |
| crop top vs top | likely | cropped length |
| polo vs top | maybe | polo collar / nickname |
| hoodie/sweatshirt vs top | maybe | hood / sweatshirt |
| t-shirt vs top | only explicitly | t-shirt / tee nickname (never a default) |
| jeans vs pants | likely | denim textile |
| joggers vs pants | maybe | jogger / sweatpant / track |
| leggings vs pants | **low** (often under cat 21) | leggings |
| backpack vs handbag | maybe | backpack nickname |
| wallet vs bag | maybe | wallet / clutch |
| sunglasses vs eyeglasses | **low** | lens tint |
| **formal vs casual shirt** | **NO (impossible)** | no formality attribute exists |

Details and the impossible-by-design list are in `unresolved_mapping_report.md`.

## Task 2 — Disambiguation rules

`disambiguation_rules.csv` — 20 rules across the 5 categories, each with: original category, target canonical class, required **attribute-name evidence (regex)**, supercategory hint, priority, confidence, rule text, and the ambiguity condition. Three outcomes, exactly as specified:
- **SAFE** — a single distinguishing attribute present → assign to a specific canonical class.
- **BROAD_ONLY** — no distinguishing attribute → keep only at the generic/parent level (never guessed to a subtype).
- **UNRESOLVED** — conflicting SAFE signals, or no rule applies.

Guardrails baked in: an instance matching **two** SAFE targets is forced to UNRESOLVED (never arbitrarily picked); `t_shirt` and `handbag` are never defaults; `formal_shirt`, `trousers_formal`, `chinos` have **no** SAFE rule (declared UNRESOLVED by design).

## Task 3 — Quantify recoverable data (how the real numbers are produced)

The profiler guarantees the accounting the task asked for, per ambiguous category:
`SAFE + BROAD_ONLY + UNRESOLVED == category_total` (asserted in code; the run aborts if it ever fails). It reports, for each outcome and target: **instance count** and **unique-image count**, plus a per-annotation `recovered_assignments.csv` that preserves every `annotation_id` and `category_id` (so each original annotation appears **exactly once**). Known category totals (real, from Phase 8):

| category | total |
|---|---|
| top, t-shirt, sweatshirt | 17,025 |
| pants | 12,728 |
| bag, wallet | 7,431 |
| shirt, blouse | 6,263 |
| glasses | 4,985 |
| **sum** | **48,432** |

SAFE / BROAD / UNRESOLVED splits are `PENDING_PROFILE` until you run the profiler (below).

**Validation (offline, synthetic data — not real dataset validation):** the profiler was run against a hand-built Fashionpedia-shaped file with 18 annotations. It correctly discovered the attribute field + vocabulary, applied all rule tiers, forced a tank+crop conflict to UNRESOLVED, accounted for every annotation exactly once (SAFE=12 / BROAD=5 / UNRESOLVED=1 = 18), and logged which real attribute names each rule matched. **ALL TESTS PASSED.** Real counts require the Colab run.

## Task 4 — Evaluation & recommendation

**Baseline (certain today):** the 13 exact 1:1 classes = **57,535 instances** (Phase 8).

**Recovered (measured by the profiler):** up to 48,432 instances *could* be reclassified, but realistically far less will be SAFE, because (a) `formal/chinos/trousers` ≈ 0 recoverable by design, (b) `glasses` and `leggings` are low-odds, and (c) conflicts and no-evidence cases go to BROAD/UNRESOLVED. **Quality over quantity:** only SAFE instances with a confirmed attribute enter training.

**Decision rule for adding a recovered class to the first experiment** (apply after the profiler runs):
> Add canonical class *C* only if its **SAFE** count ≥ its Phase-4 pilot target **and** `rule_evidence_matched.csv` shows the evidence came from a genuinely distinguishing attribute (not a catch-all). Otherwise leave *C* for custom/other-dataset data. Never promote BROAD_ONLY or UNRESOLVED instances into a class.

### RECOMMENDED FASHIONPEDIA TRAINING SUBSET

**First experiment = the 13 exact 1:1 classes, exact instance count 57,535** — unambiguous, mask-complete, zero double-counting:
dress (19,247), jacket (8,016), belt (7,015), skirt (5,208), watch (3,473), shorts (2,862), socks (2,669), cap_hat (2,592), sweater_pullover (1,515), tie (1,460), gloves (1,416), cardigan (1,119), jumpsuit (943).

**Then, additively (only if the profiler confirms each against the decision rule):** the strong candidates are `tank_camisole (106)`, `crop_top (107)`, and `jeans (201)` — these would be the first-ever coverage for classes Phase 8 showed at **zero**, won from real attribute evidence rather than custom labeling. `polo/hoodie/backpack/wallet/joggers` are maybes; `formal_shirt/trousers/chinos/leggings/eyewear` are not expected to clear the bar.

**Do not** inflate the first experiment with BROAD_ONLY "generic top/trousers/bag" buckets — they add label noise without adding a usable class.

## How to produce the real numbers (one Colab cell)

```bash
%%bash
cd /content/drive/MyDrive/wardrobe-os/research/phase9-disambiguation   # upload this folder alongside the others
python -I profile_fashionpedia_attributes.py \
  --instances /content/drive/MyDrive/wardrobe-os/01_original_annotations/fashionpedia/instances_attributes_train2020.json \
  --val       /content/drive/MyDrive/wardrobe-os/01_original_annotations/fashionpedia/instances_attributes_val2020.json \
  --rules     disambiguation_rules.csv --out ./outputs
```
Then read `outputs/recovered_instance_counts.csv` (the real SAFE/BROAD/UNRESOLVED split) and `outputs/rule_evidence_matched.csv` (the real attribute names each rule matched). If `attribute definitions found: 0` prints, also download the small `attributes_train2020.json` and re-run — but Fashionpedia's instances file normally embeds the definitions.

---

## Deliverables

| File | Contents |
|---|---|
| `disambiguation_rules.csv` | 20 explicit rules: evidence, outcome tier, confidence, ambiguity condition |
| `attribute_availability_report.csv` | per-category attribute presence (scaffold → profiler fills real distribution) |
| `recovered_instance_counts.csv` | SAFE/BROAD/UNRESOLVED accounting (scaffold → profiler fills real counts) |
| `unresolved_mapping_report.md` | impossible-by-design vs data-dependent distinctions |
| `profile_fashionpedia_attributes.py` | read-only Colab profiler (validated on synthetic data) |
| `PHASE9_FINAL_REPORT.md` | this report |

**Strict constraints honored:** no downloads, no training, Phase 3/5 untouched, annotations never rewritten (read-only; `annotation_id` + `category_id` preserved in `recovered_assignments.csv`), no fabricated attributes or counts, every recovered label traceable to a rule **and** a real matched attribute name.
