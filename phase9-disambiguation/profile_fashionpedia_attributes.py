"""
profile_fashionpedia_attributes.py  -  Phase 9 one-to-many disambiguation (STRICTLY READ-ONLY).
Audited & hardened in Phase 9.1.

Reads the ALREADY-DOWNLOADED Fashionpedia instances_attributes JSON(s), discovers the REAL attribute
vocabulary (no attribute names are assumed), applies the explicit rules in the corrected rules CSV, and
writes the real recovered-instance accounting. It NEVER downloads, trains, rewrites annotations, or
fabricates counts: an instance is recovered only if a rule's evidence attribute is actually present on it.

Phase 9.1 hardening:
  * train / val processed as SEPARATE splits (no cross-split instance or image mixing).
  * unique images counted per (split, image_id); duplicate annotation IDs detected WITHIN a split.
  * BROAD_ONLY names resolved per (category, target) -> no name collision on the generic id 0.
  * unknown / missing attribute IDs counted and reported (never silently matched).
  * each matched SAFE rule logs the REAL attribute name AND its supercategory (verifiability).
  * per (split, category): SAFE + BROAD_ONLY + UNRESOLVED == category_total  (asserted).

Usage (Colab, after Phase 7 download):
    python -I profile_fashionpedia_attributes.py \
        --instances .../fashionpedia/instances_attributes_train2020.json \
        --val       .../fashionpedia/instances_attributes_val2020.json \
        --rules     corrected_disambiguation_rules.csv \
        --out       ./outputs
"""
import os, sys, json, csv, re, argparse
from collections import defaultdict

def load_json(path):
    with open(path, encoding="utf-8") as f:          # READ-ONLY
        return json.load(f)

def attr_key_of(ann):
    if isinstance(ann.get("attributes"), list):    return "attributes"
    if isinstance(ann.get("attribute_ids"), list): return "attribute_ids"
    return None

def build_attr_defs(coco):
    defs = {}
    raw = coco.get("attributes")
    if isinstance(raw, list):
        for a in raw:
            try: aid = int(a.get("id"))
            except (TypeError, ValueError): continue
            defs[aid] = {"name": str(a.get("name", "")).strip(),
                         "supercategory": str(a.get("supercategory", "")).strip()}
    return defs

def load_rules(path):
    rules = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["original_category_id"] = int(r["original_category_id"])
            r["target_canonical_id"] = int(r["target_canonical_id"])
            r["priority"] = int(r["priority"] or 0)
            rx = (r.get("evidence_regex") or "").strip()
            r["_rx"] = re.compile(rx, re.IGNORECASE) if rx else None
            rules.append(r)
    return rules

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--instances", required=True)
    ap.add_argument("--val")
    ap.add_argument("--rules", default="corrected_disambiguation_rules.csv")
    ap.add_argument("--out", default="./outputs")
    args = ap.parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    rules = load_rules(args.rules)
    amb_cats = sorted({r["original_category_id"] for r in rules})
    safe_rules = defaultdict(list); broad_rule = {}
    name_by_cat_target = {}
    for r in rules:
        c = r["original_category_id"]; t = r["target_canonical_id"]
        name_by_cat_target[(c, t)] = r["target_canonical_name"]
        if r["outcome_tier"] == "SAFE" and r["_rx"] is not None:
            safe_rules[c].append(r)
        elif r["outcome_tier"] == "BROAD_ONLY":
            broad_rule[c] = r
    for c in safe_rules: safe_rules[c].sort(key=lambda x: -x["priority"])

    files = [("train", args.instances)] + ([("val", args.val)] if args.val else [])
    files = [(s, f) for s, f in files if f and os.path.exists(f)]
    if not files:
        print("INPUT NOT AVAILABLE: no instances JSON found. Nothing profiled (no counts fabricated).")
        return 2

    attr_defs = {}
    ann_attr_key = None
    cat_names = {}
    cat_total = defaultdict(int)                    # (split,cid)->n
    attr_hits = defaultdict(lambda: defaultdict(int))   # (split,cid)->aid->n
    outcome_counts = defaultdict(int)               # (split,cid,outcome,target)->n
    outcome_imgs = defaultdict(set)                 # (split,cid,outcome,target)->{image_id}
    rule_match = defaultdict(lambda: defaultdict(lambda: [0, ""]))  # rule_id->name->[n,supercat]
    assignments = []
    missing_attr_field = 0
    unknown_attr_ids = defaultdict(int)             # split->n (aid not in defs)
    dup_ann = defaultdict(int)                      # split->n duplicate annotation ids

    for split, fp in files:
        coco = load_json(fp)
        attr_defs.update(build_attr_defs(coco))
        for cat in coco.get("categories", []):
            try: cat_names[int(cat["id"])] = cat.get("name", "")
            except (KeyError, TypeError, ValueError): pass
        anns = coco.get("annotations", [])
        if anns and ann_attr_key is None:
            for a in anns[:5000]:
                k = attr_key_of(a)
                if k: ann_attr_key = k; break
        seen_ann = set()
        for a in anns:
            cid = a.get("category_id")
            if cid not in amb_cats: continue
            aid_ann = a.get("id")
            if aid_ann in seen_ann: dup_ann[split] += 1
            seen_ann.add(aid_ann)
            cat_total[(split, cid)] += 1
            img = a.get("image_id")
            k = attr_key_of(a)
            if k is None:
                missing_attr_field += 1; aids = []
            else:
                aids = a.get(k) or []
            names = []
            for aid in aids:
                try: aid = int(aid)
                except (TypeError, ValueError): continue
                attr_hits[(split, cid)][aid] += 1
                d = attr_defs.get(aid)
                if d is None:
                    unknown_attr_ids[split] += 1
                elif d["name"]:
                    names.append(d["name"].lower())

            matched = {}   # target -> (rule_id, name, supercat)
            for r in safe_rules.get(cid, []):
                for nm in names:
                    if r["_rx"].search(nm):
                        if r["target_canonical_id"] not in matched:
                            # find supercat of the attribute whose name is nm
                            sc = ""
                            for aid in aids:
                                try: aid = int(aid)
                                except (TypeError, ValueError): continue
                                dd = attr_defs.get(aid)
                                if dd and dd["name"].lower() == nm: sc = dd["supercategory"]; break
                            matched[r["target_canonical_id"]] = (r["rule_id"], nm, sc)
                            cell = rule_match[r["rule_id"]][nm]; cell[0] += 1; cell[1] = sc
                        break
            if len(matched) == 1:
                tgt, (rid, nm, sc) = next(iter(matched.items()))
                outcome, target, evid = "SAFE", tgt, f"{rid}:{nm}"
            elif len(matched) > 1:
                outcome, target, evid = "UNRESOLVED", -1, "conflict:" + "+".join(str(t) for t in matched)
            else:
                br = broad_rule.get(cid)
                if br is not None:
                    outcome, target, evid = "BROAD_ONLY", br["target_canonical_id"], br["rule_id"]
                else:
                    outcome, target, evid = "UNRESOLVED", -1, "no_rule"
            outcome_counts[(split, cid, outcome, target)] += 1
            outcome_imgs[(split, cid, outcome, target)].add(img)
            assignments.append((split, aid_ann, img, cid, outcome, target, evid))

    # ---- attribute_vocabulary.csv ----
    with open(os.path.join(args.out, "attribute_vocabulary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["attribute_id", "name", "supercategory"])
        for aid in sorted(attr_defs): w.writerow([aid, attr_defs[aid]["name"], attr_defs[aid]["supercategory"]])

    # ---- attribute_availability_report.csv ----
    with open(os.path.join(args.out, "attribute_availability_report.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["split", "original_category_id", "original_name", "category_instances",
                    "attribute_id", "attribute_name", "supercategory", "n_instances_with_attr", "pct_of_category"])
        for (split, cid) in sorted(cat_total):
            tot = cat_total[(split, cid)]
            for aid, n in sorted(attr_hits[(split, cid)].items(), key=lambda kv: -kv[1]):
                d = attr_defs.get(aid, {"name": "(UNKNOWN id not in defs)", "supercategory": ""})
                w.writerow([split, cid, cat_names.get(cid, ""), tot, aid, d["name"], d["supercategory"],
                            n, f"{100.0*n/tot:.1f}" if tot else "0.0"])

    # ---- recovered_instance_counts.csv (per split + combined + grand) ----
    def tname(cid, target):
        if target == -1: return "(unresolved)"
        return name_by_cat_target.get((cid, target), f"canonical_{target}")
    with open(os.path.join(args.out, "recovered_instance_counts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["split", "original_category_id", "original_name", "category_total_instances",
                    "outcome", "target_canonical_id", "target_canonical_name", "n_instances", "n_unique_images", "pct_of_category"])
        # per split rows + assert
        combined = defaultdict(int); combined_imgs = defaultdict(set); grand = defaultdict(int)
        for (split, cid) in sorted(cat_total):
            tot = cat_total[(split, cid)]; check = 0
            keys = sorted([k for k in outcome_counts if k[0] == split and k[1] == cid],
                          key=lambda k: (k[2], -outcome_counts[k]))
            for (sp, c, outcome, target) in keys:
                n = outcome_counts[(sp, c, outcome, target)]; check += n
                w.writerow([sp, c, cat_names.get(c, ""), tot, outcome, target, tname(c, target),
                            n, len(outcome_imgs[(sp, c, outcome, target)]), f"{100.0*n/tot:.1f}" if tot else "0.0"])
                combined[(c, outcome, target)] += n
                combined_imgs[(c, outcome, target)] |= outcome_imgs[(sp, c, outcome, target)]
                grand[outcome] += n
            assert check == tot, f"EXACTLY-ONCE FAILED split={split} cat={cid}: {check} != {tot}"
        # combined (train+val) rows
        for (c, outcome, target) in sorted(combined, key=lambda k: (k[0], k[1], -combined[k])):
            tot = sum(cat_total[(s, c)] for s in {sp for (sp, cc) in cat_total if cc == c})
            w.writerow(["all", c, cat_names.get(c, ""), tot, outcome, target, tname(c, target),
                        combined[(c, outcome, target)], len(combined_imgs[(c, outcome, target)]),
                        f"{100.0*combined[(c, outcome, target)]/tot:.1f}" if tot else "0.0"])
        w.writerow([])
        for oc in ("SAFE", "BROAD_ONLY", "UNRESOLVED"):
            w.writerow(["all", "ALL", "(grand totals)", sum(cat_total.values()), oc, "", "", grand[oc], "", ""])

    # ---- recovered_assignments.csv (preserve split + annotation_id) ----
    with open(os.path.join(args.out, "recovered_assignments.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["split", "annotation_id", "image_id", "original_category_id", "outcome", "target_canonical_id", "evidence"])
        for row in assignments: w.writerow(row)

    # ---- rule_evidence_matched.csv (name + supercategory) ----
    with open(os.path.join(args.out, "rule_evidence_matched.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["rule_id", "matched_real_attribute_name", "matched_supercategory", "n_instances"])
        for rid in sorted(rule_match):
            for nm, (n, sc) in sorted(rule_match[rid].items(), key=lambda kv: -kv[1][0]):
                w.writerow([rid, nm, sc, n])

    # ---- console summary ----
    print("=== Phase 9 disambiguation profile (9.1-hardened) ===")
    print("attribute field used:", ann_attr_key or "NONE FOUND")
    print("attribute definitions found:", len(attr_defs))
    if not attr_defs:
        print("  WARNING: no attribute definitions in these files -> every instance will be BROAD/UNRESOLVED.")
        print("  Also download attributes_train2020.json (26 MB) and confirm the schema, then re-run.")
    for split in sorted({s for s, _ in files}):
        print(f"  [{split}] unknown attribute ids: {unknown_attr_ids.get(split,0)}  |  duplicate annotation ids: {dup_ann.get(split,0)}")
    if missing_attr_field:
        print(f"  NOTE: {missing_attr_field} ambiguous-category annotations had no attribute field (counted, no evidence).")
    print("\nper (split, category) accounting (SAFE+BROAD+UNRESOLVED == total):")
    for (split, cid) in sorted(cat_total):
        tot = cat_total[(split, cid)]
        g = {oc: sum(outcome_counts[k] for k in outcome_counts if k[0]==split and k[1]==cid and k[2]==oc)
             for oc in ("SAFE", "BROAD_ONLY", "UNRESOLVED")}
        print(f"  [{split}] cat {cid:2} {cat_names.get(cid,''):26} total={tot:6}  "
              f"SAFE={g['SAFE']:6}  BROAD={g['BROAD_ONLY']:6}  UNRESOLVED={g['UNRESOLVED']:6}")
    print("\nWrote outputs to", os.path.abspath(args.out))
    print("Check rule_evidence_matched.csv: the REAL attribute name + supercategory each rule matched.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
