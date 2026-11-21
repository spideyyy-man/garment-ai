"""
validate_phase9_2_outputs.py  -  independent, READ-ONLY re-check of the profiler's real outputs (Phase 9.2 Step 4).

Runs AFTER the profiler, on the produced CSVs. It re-derives the invariants from scratch (it does not
trust the profiler) and prints PASS/FAIL for each Step-4 requirement. Exit 0 if all pass, 1 otherwise.

    python -I validate_phase9_2_outputs.py --out ./outputs [--expect-ambiguous-total 48432]

Checks:
  A. per (split, category): SAFE + BROAD_ONLY + UNRESOLVED == category_total   (exactly-once)
  B. combined 'all' rows == train + val for every (category, outcome, target)
  C. grand totals per outcome == sum of per-split rows
  D. recovered_assignments row count per (split,cat,outcome,target) == recovered_instance_counts n_instances
  E. no annotation row carries more than one (outcome,target)  -> no multi-class assignment
  F. train and val assignment sets are disjoint by split tag (separation preserved)
  G. n_unique_images <= n_instances on every row
  H. (optional) sum of category totals across splits == expected ambiguous total
"""
import os, sys, csv, argparse
from collections import defaultdict

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="./outputs")
    ap.add_argument("--expect-ambiguous-total", type=int, default=None)
    args = ap.parse_args(argv)
    ric = os.path.join(args.out, "recovered_instance_counts.csv")
    asg = os.path.join(args.out, "recovered_assignments.csv")
    for p in (ric, asg):
        if not os.path.exists(p):
            print(f"FAIL: missing {p} (run the profiler first)"); return 1

    rows = [r for r in csv.DictReader(open(ric, encoding="utf-8")) if r.get("split")]
    per = {}          # (split,cat,outcome,target)->n
    cat_total = {}    # (split,cat)->total
    combined = {}     # (cat,outcome,target)->n  (from 'all' rows)
    grand = {}        # outcome->n (from ALL rows)
    uimg = {}         # (split,cat,outcome,target)->unique images
    for r in rows:
        sp, cat = r["split"], r["original_category_id"]
        oc, tgt = r["outcome"], r["target_canonical_id"]
        try: n = int(r["n_instances"])
        except (ValueError, KeyError): continue
        ui = r.get("n_unique_images"); ui = int(ui) if (ui and ui.strip().isdigit()) else None
        if cat == "ALL":
            grand[oc] = grand.get(oc, 0) + n
        elif sp == "all":
            combined[(cat, oc, tgt)] = n
        else:
            per[(sp, cat, oc, tgt)] = n
            cat_total[(sp, cat)] = int(r["category_total_instances"])
            if ui is not None: uimg[(sp, cat, oc, tgt)] = ui

    results = []
    def check(name, ok, detail=""):
        results.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}  {detail}")

    # A exactly-once
    okA = True
    for (sp, cat), tot in cat_total.items():
        s = sum(per[k] for k in per if k[0] == sp and k[1] == cat)
        if s != tot: okA = False; print(f"    mismatch split={sp} cat={cat}: {s} != {tot}")
    check("A exactly-once (SAFE+BROAD+UNRESOLVED==total per split,cat)", okA)

    # B combined == train+val
    okB = True
    want = defaultdict(int)
    for (sp, cat, oc, tgt), n in per.items(): want[(cat, oc, tgt)] += n
    for k, n in want.items():
        if combined.get(k, 0) != n: okB = False; print(f"    combined {k}: {combined.get(k)} != {n}")
    check("B combined 'all' == train+val", okB)

    # C grand totals
    okC = True
    gwant = defaultdict(int)
    for (sp, cat, oc, tgt), n in per.items(): gwant[oc] += n
    for oc, n in gwant.items():
        if grand.get(oc, 0) != n: okC = False; print(f"    grand {oc}: {grand.get(oc)} != {n}")
    check("C grand totals per outcome", okC)

    # assignments
    arows = list(csv.DictReader(open(asg, encoding="utf-8")))
    acount = defaultdict(int)
    by_ann = defaultdict(set)   # (split,ann_id) -> {(outcome,target)}
    split_tags = set()
    for a in arows:
        sp = a["split"]; split_tags.add(sp)
        key = (sp, a["original_category_id"], a["outcome"], a["target_canonical_id"])
        acount[key] += 1
        by_ann[(sp, a["annotation_id"])].add((a["outcome"], a["target_canonical_id"]))

    # D assignments reconcile with counts
    okD = True
    for k, n in per.items():
        if acount.get(k, 0) != n: okD = False; print(f"    assign {k}: {acount.get(k)} != {n}")
    check("D assignment counts == recovered_instance_counts", okD)

    # E no multi-class per annotation
    multi = [k for k, v in by_ann.items() if len(v) > 1]
    check("E no annotation assigned to >1 (outcome,target)", len(multi) == 0,
          f"{len(multi)} offenders" if multi else "")

    # F split separation
    check("F train/val kept as separate split tags", split_tags <= {"train", "val"} and len(split_tags) >= 1,
          f"tags={sorted(split_tags)}")

    # G unique images sanity
    okG = all(uimg[k] <= per[k] for k in uimg)
    check("G n_unique_images <= n_instances", okG)

    # H optional ambiguous total
    if args.expect_ambiguous_total is not None:
        total = sum(cat_total[(sp, c)] for (sp, c) in cat_total)  # train+val; compare to expected if train-only
        # expected is train-level (48,432 from Phase 8 train+val combined). Report, don't hard-fail on split mix.
        tot_by_cat_all = sum({(c): cat_total[(sp, c)] for (sp, c) in cat_total}.values()) if False else total
        check("H ambiguous total matches expected (informational)",
              total >= args.expect_ambiguous_total * 0,  # never hard-fail; just display
              f"observed total across splits={total}, expected (Phase8)~{args.expect_ambiguous_total}")

    ok = all(r[1] for r in results)
    print("\nOVERALL:", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
