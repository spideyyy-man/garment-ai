"""DeepFashion v1 (Category & Attribute Prediction) count extractor (READ-ONLY).
IMAGE-LEVEL labels only: one category per image, NO instance masks.
Files:
  list_category_cloth.txt : header N, then 'category_name  category_type'(1 up/2 low/3 full)
  list_category_img.txt   : header N, 'image_path  category_label'(1-indexed into cloth list)
  list_bbox.txt (optional): header N, 'image_path  x1 y1 x2 y2'  (one bbox/image)
Required: config['deepfashion_v1']['list_category_cloth','list_category_img'] (list_bbox optional).
License: non-commercial research only. Masks: NONE (n_masks=0)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DS = "deepfashion_v1"
NEEDED = ["list_category_cloth.txt", "list_category_img.txt", "list_bbox.txt (optional, for bbox counts)"]

def _read_list(path):
    with open(path, encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f]
    # first line = count, second = column header (per DeepFashion convention); be tolerant
    body = lines[2:] if len(lines) > 2 and not lines[0].strip().split()[0].isalpha() else lines
    return body

def main():
    paths = C.load_paths().get(DS, {})
    cloth = paths.get("list_category_cloth"); imgf = paths.get("list_category_img")
    if not (cloth and imgf and os.path.exists(cloth) and os.path.exists(imgf)):
        C.report_missing(DS, NEEDED); return
    # category index -> name
    cats = {}
    for i, ln in enumerate(_read_list(cloth), start=1):
        parts = ln.split()
        if not parts: continue
        name = " ".join(parts[:-1]) if len(parts) > 1 and parts[-1].isdigit() else " ".join(parts)
        cats[i] = name
    entries = C.name_group_lookup(DS)
    from collections import defaultdict
    per = defaultdict(lambda: {"images":0,"bbox":0,"invalid":0})
    issues = []; n_img = 0; bbox_available = False
    has_bbox = defaultdict(int)
    bboxf = paths.get("list_bbox")
    if bboxf and os.path.exists(bboxf):
        bbox_available = True
        for ln in _read_list(bboxf):
            p = ln.split()
            if len(p) >= 5:
                has_bbox[p[0]] += 1
    for ln in _read_list(imgf):
        p = ln.split()
        if len(p) < 2:
            issues.append(f"[{DS}] malformed img row: '{ln[:40]}'"); continue
        path, lab = p[0], p[-1]
        try:
            idx = int(lab)
        except ValueError:
            issues.append(f"[{DS}] non-int label '{lab}'"); continue
        n_img += 1
        name = cats.get(idx)
        if name is None:
            issues.append(f"[{DS}] image references category index {idx} not in cloth list");
            per["__INVALID__"]["invalid"] += 1; continue
        rec = per[name]; rec["images"] += 1
        if bbox_available and has_bbox.get(path):
            rec["bbox"] += 1
    rows = []
    for name, rec in sorted(per.items()):
        e = C.match_name(entries, name) if name != "__INVALID__" else None
        rows.append({"dataset":DS,"original_id":"image-level","original_name":name,
            "n_images":rec["images"],
            "n_instances":rec["images"],            # image-level: 1 garment label per image
            "n_bbox":rec["bbox"] if bbox_available else 0,
            "n_masks":0,                            # DeepFashion v1 has NO masks
            "n_invalid":rec["invalid"],
            "canonical_ids":"|".join(str(x) for x in (e["canonical_ids"] if e else [])),
            "mapping_type":(e["mapping_type"] if e else "unmapped"),
            "confidence":(e["confidence"] if e else 0.0)})
    if not bbox_available:
        issues.append(f"[{DS}] list_bbox.txt not provided -> n_bbox=0.")
    issues.append(f"[{DS}] NO instance masks exist in this dataset (n_masks=0); counts are IMAGE-LEVEL.")
    stats={"dataset":DS,"n_images":n_img,"n_instances":n_img,
           "n_bbox_total":sum(r["n_bbox"] for r in rows),"n_masks_total":0,
           "n_invalid_total":sum(r["n_invalid"] for r in rows),"n_duplicate_image_ids":0}
    C.write_raw(DS, rows, stats, issues)
    print(f"[{DS}] images={n_img} (image-level, no masks) -> outputs/raw/{DS}_by_original_category.csv")

if __name__ == "__main__":
    main()
