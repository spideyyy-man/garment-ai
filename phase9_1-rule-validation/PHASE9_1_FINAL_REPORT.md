# Phase 9.1 — Disambiguation Rule Validation (Final Report)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Pre-flight audit of the Phase 9 rules + profiler. **No downloads, no training, no execution against real data, no annotation changes.** Deliverables in `research/phase9_1-rule-validation/`; the Phase 9 profiler was hardened in place; original `disambiguation_rules.csv` kept for history.

**Verdict up front: the profiler is SAFE to run in Colab**, using `corrected_disambiguation_rules.csv`, provided the one runtime check below passes (attribute definitions load). Four semantic defects and two implementation bugs were found and fixed; all validated on synthetic data.

---

## 1. Attribute evidence audit

How the profiler joins annotation attributes to definitions (reviewed in code):
- Each annotation's attribute list is read from `attributes` **or** `attribute_ids` (detected per-annotation — robust to either spelling).
- Definitions come from the file's top-level `attributes` list → `{id: {name, supercategory}}`.
- Each attribute id is resolved to a **name**, lowercased, and rule regexes match against that name. Supercategory is now logged alongside every match.

**Can every rule's attribute be verified to exist?** Not offline — Fashionpedia's exact attribute vocabulary is not published in verifiable form, and the data is on your Drive. **This is handled honestly, not assumed:**
- The profiler prints `attribute definitions found: N`. If `N = 0`, it warns and every instance becomes BROAD/UNRESOLVED (no fabricated matches).
- `rule_evidence_matched.csv` lists the **real attribute name + supercategory** each rule actually matched, so existence and relevance are **confirmed at run time**, per rule. A rule that matches nothing simply recovers nothing (fail-safe).

Audit status per rule: `rule_validation_audit.csv` (existence = `UNVERIFIED_UNTIL_PROFILE` for SAFE rules, confirmed by that evidence file).

## 2. Semantic safety audit — 4 defects found and fixed

Every SAFE rule was reviewed against the principle *"never classify a subtype from weak (necessary-not-sufficient) evidence."*

| Rule | Defect | Fix |
|---|---|---|
| **R01 tank_camisole** | `sleeveless` triggered SAFE — but a sleeveless crop/blouse is not a tank | removed `sleeveless`; now needs a **tank/camisole/strap nickname** |
| **R04 sweatshirt_hoodie** | bare `hood` triggered SAFE — coats/parkas have hoods | removed `hood`; now needs **`hoodie`/`sweatshirt`** |
| **R18 sunglasses** | weak `shade` token (collides with colour names) | removed `shade`; needs explicit **sunglasses/tinted/dark-lens** |
| **R08, R17 (BROAD)** | BROAD_ONLY was assigned to **specific classes** casual_shirt(103) / handbag(701) — i.e. guessing a subtype with no evidence | retargeted to **generic buckets** (id 0); 103/104/701 left unassigned here |

All four required-by-the-brief cases now hold: sleeveless-alone, hood-alone, generic glasses, and generic bag **cannot** produce a subtype — they route to BROAD_ONLY. Confirmed by test (section 4). One residual caution: R02 `crop_top` keeps `cropped`, which could in principle match a cropped-*sleeve* attribute; mitigated by logging the matched supercategory and flagging confidence=low — **confirm length-context from `rule_evidence_matched.csv` before trusting crop_top counts.**

## 3. Rule-implementation audit — 2 bugs found and fixed

| Check | Finding | Resolution |
|---|---|---|
| Multiple matching rules (same target) | de-duped by target → counted once | OK |
| Conflicting attributes (different targets) | forced to **UNRESOLVED**, no priority preference | OK (rule text corrected to match: no "prefer hoodie") |
| Missing attribute IDs (no attribute field) | counted, treated as no-evidence → BROAD | OK, now **reported** |
| Unknown attribute IDs (id not in defs) | **was silently ignored** | now **counted & reported** per split; never matched |
| Duplicate annotation IDs | **not checked** | now detected & reported **within each split** |
| Train/validation separation | **train+val were merged** (instance & image mixing risk) | now processed as **separate splits**; combined totals shown explicitly, not implicitly |
| Unique-image counting | correct within a set, but cross-split collision possible | now keyed by **(split, image_id)** |
| BROAD name resolution | **BUG:** all generics share id 0 → global name lookup collided (last-writer-wins) | now resolved per **(category, target)** → correct distinct names |
| Exactly-once accounting | held | now **asserted per (split, category)**: SAFE+BROAD+UNRESOLVED == total; run aborts otherwise |

**An annotation cannot be counted twice across target classes:** each annotation is resolved to exactly one outcome/target in a single pass, written once to `recovered_assignments.csv` (with its preserved `annotation_id` and split), and the per-(split,category) assertion enforces the invariant.

## 4. Test improvements — all scenarios covered and passing

A synthetic Fashionpedia-shaped fixture (train + val) exercises every required scenario against the **corrected rules + fixed profiler**:

| Scenario | Expectation | Result |
|---|---|---|
| Strong evidence | tank→106, hoodie→109, denim→201, backpack→702 = SAFE | PASS |
| Weak evidence | sleeveless-only, hood-only, generic glasses, generic bag → **BROAD, never a subtype** | PASS |
| Conflicting attributes | tank + cropped → **UNRESOLVED** | PASS |
| Missing attributes | annotation with no attribute field → BROAD, reported | PASS |
| Unknown attribute IDs | id not in defs → counted, reported, not matched | PASS |
| Multiple matching rules | different targets → UNRESOLVED; same target → counted once | PASS |
| No matching rule | unrelated attribute → BROAD | PASS |
| Split separation | val tank kept separate from train; combined = 3+1 | PASS |
| Unique-image counting | 3 tank instances across 2 images → unique=2, instances=3 | PASS |
| Duplicate annotation ID | flagged within split | PASS |
| Per-category BROAD names | distinct (upperwear / eyewear / bag generics), no id-0 collision | PASS |
| Exactly-once | train cat1 total 10 = SAFE4+BROAD5+UNRES1 | PASS |

Console output confirmed `duplicate annotation ids: 1`, `unknown attribute ids: 1`, and the missing-attribute note. **All assertions passed.** These are code/logic tests on synthetic data — **not** real-dataset validation.

## 5. Deliverables

| File | Contents |
|---|---|
| `rule_validation_audit.csv` | per-rule audit: defect, fix, final tier, status (5 FIXED, 15 PASS) |
| `corrected_disambiguation_rules.csv` | the audited rules to run (supersedes `disambiguation_rules.csv`) |
| `PHASE9_1_FINAL_REPORT.md` | this report |
| (updated) `../phase9-disambiguation/profile_fashionpedia_attributes.py` | hardened profiler (splits, BROAD names, unknown/dup handling, supercategory logging) |

---

## Is the profiler safe to run in Colab?

**YES — safe to run**, with these conditions:

1. Run it with **`corrected_disambiguation_rules.csv`** (not the original), e.g.:
   ```bash
   python -I profile_fashionpedia_attributes.py \
     --instances .../instances_attributes_train2020.json \
     --val       .../instances_attributes_val2020.json \
     --rules     corrected_disambiguation_rules.csv --out ./outputs
   ```
2. **First thing to check in the output:** `attribute definitions found: N`. If `N = 0`, the file didn't carry attribute definitions — also download `attributes_train2020.json` (26 MB) and confirm the schema before trusting any SAFE count (until then everything correctly falls to BROAD/UNRESOLVED — safe, just empty).
3. It is **read-only** (opens files `'r'`/`rb` only, writes solely under `--out`), performs **no training and no downloads**, never rewrites annotations, and **fabricates no counts** — an instance is SAFE only when a real, logged attribute matched a distinctive rule.
4. After the run, **sanity-check `rule_evidence_matched.csv`**: confirm each SAFE rule matched a genuinely distinctive attribute (especially R02 crop via a *length* supercategory), before promoting any recovered class into training.

With those steps, Phase 9.1 clears the profiler for its real-data run.
