"""iMaterialist Fashion 2019 (FGVC6) count extractor (READ-ONLY).
Format: train.csv columns ImageId, EncodedPixels (RLE mask), ClassId.
  ClassId is "categoryId" or "categoryId_attr_attr..."; the leading int is the category.
Taxonomy = SAME 46 categories as Fashionpedia -> reuse fashionpedia id-mapping.
Required: config['imaterialist_2019']['train_csv']
Masks: RLE present per row. Bbox: NOT provided (derivable from mask) -> counted as 'derivable'."""
import os, csv, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DS = "imaterialist_2019"
NEEDED = ["train.csv (columns: ImageId, EncodedPixels, ClassId[, Height, Width])"]

def main():
    paths = C.load_paths().get(DS, {})
    fp = paths.get("train_csv")
    if not fp or not os.path.exists(fp):
        C.report_missing(DS, NEEDED); return
    lookup = C.id_lookup("fashionpedia")  # identical 46-category taxonomy
    from collections import defaultdict
    per = defaultdict(lambda: {"instances":0,"masks":0,"invalid":0,"images":set()})
    issues = []; imgs = set(); n_rows = 0
    with open(fp, encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        for row in rdr:
            n_rows += 1
            iid = row.get("ImageId"); imgs.add(iid)
            raw = (row.get("ClassId") or "").strip()
            if not raw:
                issues.append(f"[{DS}] row {n_rows} missing ClassId"); continue
            try:
                cid = int(raw.split("_")[0])
            except ValueError:
                issues.append(f"[{DS}] row {n_rows} unpar.ClassId '{raw}'"); continue
            rec = per[cid]; rec["instances"] += 1; rec["images"].add(iid)
            if (row.get("EncodedPixels") or "").strip():
                rec["masks"] += 1
            if cid not in lookup:
                rec["invalid"] += 1
    rows = []
    for cid, rec in sorted(per.items(), key=lambda kv:(kv[0] is None, kv[0])):
        info = lookup.get(cid, {})
        rows.append({"dataset":DS,"original_id":cid,
            "original_name":info.get("name","UNKNOWN_CATEGORY"),
            "n_images":len(rec["images"]),"n_instances":rec["instances"],
            "n_bbox":0,  # not provided; derivable from RLE mask extent
            "n_masks":rec["masks"],"n_invalid":rec["invalid"],
            "canonical_ids":"|".join(str(x) for x in info.get("canonical_ids",[])),
            "mapping_type":info.get("mapping_type","unmapped"),"confidence":info.get("confidence",0.0)})
    issues.append(f"[{DS}] bbox not provided in source; n_bbox=0 (derivable from RLE mask extent).")
    stats={"dataset":DS,"n_images":len(imgs),"n_instances":n_rows,
           "n_bbox_total":0,"n_masks_total":sum(r["n_masks"] for r in rows),
           "n_invalid_total":sum(r["n_invalid"] for r in rows),"n_duplicate_image_ids":0}
    C.write_raw(DS, rows, stats, issues)
    print(f"[{DS}] images={len(imgs)} instances={n_rows} -> outputs/raw/{DS}_by_original_category.csv")

if __name__ == "__main__":
    main()
