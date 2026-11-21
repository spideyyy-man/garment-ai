"""Fashionpedia count extractor (READ-ONLY). COCO-style instance JSON.
Required: config['fashionpedia']['train_json'] (and optional 'val_json').
  file: instances_attributes_train2020.json  (and val2020)
Counts images, instances, bbox, masks; groups by category_id; maps to canonical."""
import os, csv, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DS = "fashionpedia"
NEEDED = ["instances_attributes_train2020.json (COCO: images/annotations/categories)",
          "instances_attributes_val2020.json (optional)"]

def main():
    paths = C.load_paths().get(DS, {})
    files = [paths.get("train_json"), paths.get("val_json")]
    files = [f for f in files if f and os.path.exists(f)]
    if not files:
        C.report_missing(DS, NEEDED); return
    lookup = C.id_lookup(DS)
    from collections import defaultdict
    agg = defaultdict(lambda: {"instances":0,"bbox":0,"masks":0,"invalid":0,"images":0})
    all_issues, tot_img, tot_ann = [], 0, 0
    for fp in files:
        coco = C.load_json(fp)
        rows, stats, issues = C.count_coco(coco, DS, lookup)
        all_issues += [f"({os.path.basename(fp)}) {i}" for i in issues]
        tot_img += stats["n_images"]; tot_ann += stats["n_instances"]
        for r in rows:
            k = r["original_id"]
            a = agg[k]
            a["instances"]+=r["n_instances"]; a["bbox"]+=r["n_bbox"]; a["masks"]+=r["n_masks"]
            a["invalid"]+=r["n_invalid"]; a["images"]+=r["n_images"]
            a["_row"]=r
    per = []
    for k,a in sorted(agg.items(), key=lambda kv:(kv[0] is None, kv[0])):
        r=a["_row"]
        per.append({"dataset":DS,"original_id":k,"original_name":r["original_name"],
            "n_images":a["images"],"n_instances":a["instances"],"n_bbox":a["bbox"],
            "n_masks":a["masks"],"n_invalid":a["invalid"],"canonical_ids":r["canonical_ids"],
            "mapping_type":r["mapping_type"],"confidence":r["confidence"]})
    stats={"dataset":DS,"n_images":tot_img,"n_instances":tot_ann,
           "n_bbox_total":sum(p["n_bbox"] for p in per),"n_masks_total":sum(p["n_masks"] for p in per),
           "n_invalid_total":sum(p["n_invalid"] for p in per),"n_duplicate_image_ids":0}
    C.write_raw(DS, per, stats, all_issues)
    print(f"[{DS}] images={tot_img} instances={tot_ann} -> outputs/raw/{DS}_by_original_category.csv")

if __name__ == "__main__":
    main()
