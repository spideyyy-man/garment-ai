"""aggregate.py - merge per-dataset raw extraction into the 5 Phase-5 deliverables.
Honest-by-design: if no real counts exist in outputs/raw/, emits PENDING_NO_DATA scaffolds
(structure + targets + mapping relationships are real; counts are never fabricated)."""
import os, csv, json, glob, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DATASETS = ["fashionpedia","imaterialist_2019","deepfashion2","modanet","deepfashion_v1"]
PENDING = "PENDING_NO_DATA"

def read_raw_rows():
    rows = []
    for ds in DATASETS:
        fp = os.path.join(C.RAW, f"{ds}_by_original_category.csv")
        if os.path.exists(fp):
            with open(fp, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    rows.append(r)
    return rows

def read_image_stats():
    out = {}
    for ds in DATASETS:
        fp = os.path.join(C.RAW, f"{ds}_image_stats.json")
        if os.path.exists(fp):
            out[ds] = json.load(open(fp, encoding="utf-8"))
    return out

def main():
    cats = C.load_categories()
    classes = cats["classes"]
    targets = C.load_targets()
    raw = read_raw_rows()
    have_data = len(raw) > 0

    # ---- 1. by_original_category ----
    f1 = os.path.join(C.OUT, "public_counts_by_original_category.csv")
    with open(f1, "w", newline="", encoding="utf-8") as f:
        cols = ["dataset","original_id","original_name","n_images","n_instances","n_bbox",
                "n_masks","n_invalid","canonical_ids","mapping_type","confidence","status"]
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
        if have_data:
            for r in raw:
                r = dict(r); r["status"] = "counted"; w.writerow(r)
        else:
            for ds in DATASETS:
                w.writerow({"dataset":ds,"original_id":"-","original_name":"-","n_images":PENDING,
                    "n_instances":PENDING,"n_bbox":PENDING,"n_masks":PENDING,"n_invalid":PENDING,
                    "canonical_ids":"-","mapping_type":"-","confidence":"-","status":PENDING})

    # index raw rows by canonical class
    exact_by_cls, approx_by_cls, approx_disc = {}, {}, {}
    src_exact, src_approx = {}, {}
    for r in raw:
        if not r.get("canonical_ids"): continue
        try: inst = int(r["n_instances"])
        except (ValueError, TypeError): continue
        conf = float(r.get("confidence") or 0)
        for cid in [int(x) for x in r["canonical_ids"].split("|") if x]:
            if r["mapping_type"] == "exact":
                exact_by_cls[cid] = exact_by_cls.get(cid,0) + inst
                src_exact.setdefault(cid,set()).add(r["dataset"])
            elif r["mapping_type"] == "approximate":
                approx_by_cls[cid] = approx_by_cls.get(cid,0) + inst
                approx_disc[cid] = approx_disc.get(cid,0) + round(inst*conf)
                src_approx.setdefault(cid,set()).add(r["dataset"])

    # structural: which classes have exact/approx sources per the MAPPING (not data)
    m = C.load_mapping()
    map_exact_src, map_approx_src = {}, {}
    for row in m["mappings"]:
        for cid in [c for c in row.get("canonical_class_id",[]) if c != 900]:
            if row["mapping_type"] == "exact": map_exact_src.setdefault(cid,set()).add(row["dataset"])
            elif row["mapping_type"] == "approximate": map_approx_src.setdefault(cid,set()).add(row["dataset"])

    # ---- 2. by_canonical_class ----
    f2 = os.path.join(C.OUT, "public_counts_by_canonical_class.csv")
    with open(f2, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["class_id","class_name","macro_category","scope","initial_target",
                    "exact_public_instances","approximate_public_instances","approx_discounted_advisory",
                    "verified_usable_instances","remaining_custom_requirement",
                    "n_exact_sources","n_approx_sources","has_public_support","note"])
        for c in classes:
            cid = c["class_id"]; tgt = targets.get(cid,"")
            ne = len(map_exact_src.get(cid,set())); na = len(map_approx_src.get(cid,set()))
            support = "yes" if (ne or na) else "no"
            if have_data:
                ex = exact_by_cls.get(cid,0); ap = approx_by_cls.get(cid,0); ad = approx_disc.get(cid,0)
                verified = ex  # approximate NEVER counted as verified fine-grained
                remain = max(0, tgt - verified) if isinstance(tgt,int) else ""
                note = "approx shared across multiple canonical classes" if (ap and len(c.get("name","")) ) and cid in approx_by_cls and ne==0 else ""
            else:
                ex=ap=ad=verified=remain=PENDING
                note = "no public source" if support=="no" else "awaiting extraction run"
            w.writerow([cid,c["name"],c["parent_category"],c["scope"],tgt,ex,ap,ad,verified,remain,ne,na,support,note])

    # ---- 3. by_mapping_confidence ----
    buckets = [("exact","==1.0"),("approx_high","0.7-0.8"),("approx_mid","0.5-0.6"),
               ("approx_low","<0.5"),("unavailable","0.0")]
    def bucket_of(mt, conf):
        if mt=="exact": return "exact"
        if mt=="approximate":
            return "approx_high" if conf>=0.7 else ("approx_mid" if conf>=0.5 else "approx_low")
        return "unavailable"
    binst = {b[0]:0 for b in buckets}; bcls = {b[0]:set() for b in buckets}
    for r in raw:
        try: inst=int(r["n_instances"])
        except (ValueError,TypeError): inst=0
        b = bucket_of(r.get("mapping_type"), float(r.get("confidence") or 0))
        binst[b]+=inst
        for cid in [x for x in (r.get("canonical_ids") or "").split("|") if x]:
            bcls[b].add(cid)
    # structural class counts from mapping even without data
    mstruct = {b[0]:set() for b in buckets}
    for row in m["mappings"]:
        b = bucket_of(row["mapping_type"], row["confidence"])
        for cid in [c for c in row.get("canonical_class_id",[]) if c!=900]:
            mstruct[b].add(cid)
    f3 = os.path.join(C.OUT, "public_counts_by_mapping_confidence.csv")
    with open(f3,"w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["confidence_bucket","confidence_range",
            "n_canonical_classes_mapped","n_public_instances","reliable_fine_grained"])
        for name,rng in buckets:
            reliable = "yes" if name=="exact" else ("no" if name!="unavailable" else "n/a")
            ninst = binst[name] if have_data else PENDING
            w.writerow([name,rng,len(mstruct[name]),ninst,reliable])

    # ---- 4. dataset_image_statistics ----
    stats = read_image_stats()
    f4 = os.path.join(C.OUT, "dataset_image_statistics.csv")
    with open(f4,"w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["dataset","n_images","n_instances","n_bbox_total","n_masks_total",
            "n_invalid_total","n_duplicate_image_ids","license","commercial_use_allowed","status"])
        for ds in DATASETS:
            lic,comm = C.dataset_license("fashionpedia" if ds=="imaterialist_2019" else ds)
            if ds=="imaterialist_2019": lic,comm = C.dataset_license(ds)
            if ds in stats:
                s=stats[ds]
                w.writerow([ds,s["n_images"],s["n_instances"],s["n_bbox_total"],s["n_masks_total"],
                    s["n_invalid_total"],s.get("n_duplicate_image_ids",0),lic,comm,"counted"])
            else:
                w.writerow([ds,PENDING,PENDING,PENDING,PENDING,PENDING,PENDING,lic,comm,PENDING])

    # ---- 5. issues md ----
    f5 = os.path.join(C.OUT, "count_extraction_issues.md")
    with open(f5,"w",encoding="utf-8") as f:
        f.write("# Count Extraction Issues & Status\n\n")
        f.write(f"Data present: **{'yes' if have_data else 'NO - scaffolds only'}**.\n\n")
        if not have_data:
            f.write("## No annotation files configured\n")
            f.write("All count columns are `PENDING_NO_DATA`. No counts were fabricated.\n")
            f.write("Provide inputs in `config/paths.json` (copy `config/paths.example.json`) and rerun `python -I scripts/run_all.py`.\n\n")
        f.write("## Required input files per dataset\n")
        reqs = {
          "fashionpedia":"instances_attributes_train2020.json (+val)",
          "imaterialist_2019":"train.csv (ImageId,EncodedPixels,ClassId)",
          "deepfashion2":"train/annos/*.json (per-image items)",
          "modanet":"modanet2018_instances_train.json",
          "deepfashion_v1":"list_category_cloth.txt + list_category_img.txt (+list_bbox.txt)",
        }
        for ds,req in reqs.items():
            lic,comm = C.dataset_license(ds)
            f.write(f"- **{ds}** — `{req}` — license: {lic} (commercial: {comm})\n")
        f.write("\n## Per-dataset issue logs\n")
        for ds in DATASETS:
            fp=os.path.join(C.RAW,f"{ds}_issues.txt")
            txt = open(fp,encoding="utf-8").read().strip() if os.path.exists(fp) else "(not run)"
            f.write(f"\n### {ds}\n```\n{txt}\n```\n")

    print("Aggregation complete. have_data =", have_data)
    for p in (f1,f2,f3,f4,f5): print("  wrote", os.path.relpath(p, C.PHASE5))

if __name__ == "__main__":
    main()
