"""DeepFashion2 count extractor (READ-ONLY).
Format: one JSON per image in annos dir (00000001.json ...), each with
  item1..itemN -> {category_id, category_name, bounding_box[4], segmentation[[...]], ...}
Required: config['deepfashion2']['annos_dir']  (train/annos)
License: access-form, unstated -> treat NON-COMMERCIAL."""
import os, glob, json, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DS = "deepfashion2"
NEEDED = ["train/annos/  directory of per-image JSON files (item1..itemN with category_id/bounding_box/segmentation)"]

def main():
    paths = C.load_paths().get(DS, {})
    annos = paths.get("annos_dir")
    if not annos or not os.path.isdir(annos):
        C.report_missing(DS, NEEDED); return
    lookup = C.id_lookup(DS)
    from collections import defaultdict
    per = defaultdict(lambda: {"instances":0,"bbox":0,"masks":0,"invalid":0,"images":set()})
    issues = []; n_img = 0; n_inst = 0; seen = set()
    for fp in glob.glob(os.path.join(annos, "*.json")):
        img_id = os.path.splitext(os.path.basename(fp))[0]
        if img_id in seen:
            issues.append(f"[{DS}] duplicate image file id {img_id}")
        seen.add(img_id); n_img += 1
        try:
            d = json.load(open(fp, encoding="utf-8"))
        except Exception as e:
            issues.append(f"[{DS}] malformed JSON {os.path.basename(fp)}: {e}"); continue
        for k, v in d.items():
            if not k.startswith("item") or not isinstance(v, dict):
                continue
            n_inst += 1
            cid = v.get("category_id")
            rec = per[cid]; rec["instances"] += 1; rec["images"].add(img_id)
            bb = v.get("bounding_box")
            if isinstance(bb, list) and len(bb) == 4 and bb[2] > bb[0] and bb[3] > bb[1]:
                rec["bbox"] += 1
            seg = v.get("segmentation")
            if isinstance(seg, list) and len(seg) > 0 and any(isinstance(p, list) and len(p) >= 6 for p in seg):
                rec["masks"] += 1
            if cid not in lookup:
                rec["invalid"] += 1
                issues.append(f"[{DS}] category_id {cid} not in mapping (img {img_id})")
    rows = []
    for cid, rec in sorted(per.items(), key=lambda kv:(kv[0] is None, kv[0])):
        info = lookup.get(cid, {})
        rows.append({"dataset":DS,"original_id":cid,
            "original_name":info.get("name","UNKNOWN_CATEGORY"),
            "n_images":len(rec["images"]),"n_instances":rec["instances"],"n_bbox":rec["bbox"],
            "n_masks":rec["masks"],"n_invalid":rec["invalid"],
            "canonical_ids":"|".join(str(x) for x in info.get("canonical_ids",[])),
            "mapping_type":info.get("mapping_type","unmapped"),"confidence":info.get("confidence",0.0)})
    stats={"dataset":DS,"n_images":n_img,"n_instances":n_inst,
           "n_bbox_total":sum(r["n_bbox"] for r in rows),"n_masks_total":sum(r["n_masks"] for r in rows),
           "n_invalid_total":sum(r["n_invalid"] for r in rows),"n_duplicate_image_ids":0}
    C.write_raw(DS, rows, stats, issues)
    print(f"[{DS}] images={n_img} instances={n_inst} -> outputs/raw/{DS}_by_original_category.csv")

if __name__ == "__main__":
    main()
