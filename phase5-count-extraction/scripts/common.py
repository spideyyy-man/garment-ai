"""
common.py - shared, READ-ONLY helpers for Wardrobe OS Phase 5 count extraction.

Safety contract:
  * Never writes to any dataset directory. Opens annotation files 'r' only.
  * All outputs go under phase5-count-extraction/outputs/ (rerun-safe: overwrites own outputs).
  * Never invents counts: missing/unreadable inputs -> status recorded, no numbers fabricated.

Run extractors with:  python -I scripts/extract_<dataset>.py
"""
import os, json, csv

HERE = os.path.dirname(os.path.abspath(__file__))
PHASE5 = os.path.dirname(HERE)
RESEARCH = os.path.dirname(PHASE5)
PHASE3 = os.path.join(RESEARCH, "phase3-taxonomy-spec")
PHASE4 = os.path.join(RESEARCH, "phase4-requirements")
OUT = os.path.join(PHASE5, "outputs")
RAW = os.path.join(OUT, "raw")
CONFIG = os.path.join(PHASE5, "config", "paths.json")
CONFIG_EXAMPLE = os.path.join(PHASE5, "config", "paths.example.json")

os.makedirs(RAW, exist_ok=True)

# ---------------- spec loaders ----------------
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def load_categories():
    return load_json(os.path.join(PHASE3, "canonical_categories.json"))

def load_mapping():
    return load_json(os.path.join(PHASE3, "dataset_mapping.json"))

def load_targets():
    """class_id -> initial_target_instances (from Phase 4)."""
    t = {}
    p = os.path.join(PHASE4, "class_requirements.csv")
    with open(p, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            t[int(row["class_id"])] = int(row["initial_target_instances"])
    return t

def load_paths():
    """User-editable dataset file locations. Absent -> {} (scripts then report 'not configured')."""
    if os.path.exists(CONFIG):
        return load_json(CONFIG)
    return {}

def dataset_license(ds):
    m = load_mapping()
    e = m["datasets"].get(ds, {})
    lic = e.get("license", "unknown")
    low = lic.lower()
    comm = "no" if ("non-commercial" in low or "research" in low) else ("yes" if "cc by 4.0" in low else "unverified")
    return lic, comm

# ---------------- mapping lookups ----------------
def id_lookup(dataset):
    """For id-based datasets: {int original_id: {name, canonical_ids[], mapping_type, confidence, notes}}.
    Skips rows whose original_id is a list (garment parts/decorations) or a string group."""
    m = load_mapping()
    out = {}
    for row in m["mappings"]:
        if row["dataset"] != dataset:
            continue
        oid = row.get("original_id")
        if not isinstance(oid, int):
            continue
        out[oid] = {
            "name": row["original_name"],
            "canonical_ids": [c for c in row.get("canonical_class_id", []) if c != 900],
            "mapping_type": row["mapping_type"],
            "confidence": row["confidence"],
            "notes": row.get("conversion_notes", ""),
        }
    return out

def name_group_lookup(dataset):
    """For name/group-based datasets (deepfashion_v1): list of entries with a 'names' set."""
    m = load_mapping()
    entries = []
    for row in m["mappings"]:
        if row["dataset"] != dataset:
            continue
        names = row["original_name"]
        names = names if isinstance(names, list) else [names]
        entries.append({
            "names": {n.lower() for n in names},
            "canonical_ids": [c for c in row.get("canonical_class_id", []) if c != 900],
            "mapping_type": row["mapping_type"],
            "confidence": row["confidence"],
            "notes": row.get("conversion_notes", ""),
        })
    return entries

def match_name(entries, label):
    lab = label.strip().lower()
    for e in entries:
        if lab in e["names"]:
            return e
    return None

# ---------------- COCO-style counting ----------------
def count_coco(coco, dataset, lookup):
    """
    coco: dict with 'images','annotations','categories' (COCO style).
    Returns (per_cat rows, image_stats dict, issues list).
    Never fabricates: counts only what is present and well-formed.
    """
    issues = []
    images = coco.get("images", [])
    anns = coco.get("annotations", [])
    cats = {c["id"]: c.get("name", str(c["id"])) for c in coco.get("categories", [])}

    # image-level validation
    seen = set(); dup = set()
    for im in images:
        iid = im.get("id")
        if iid in seen:
            dup.add(iid)
        seen.add(iid)
    if dup:
        issues.append(f"[{dataset}] duplicate image_id count: {len(dup)} (e.g. {list(dup)[:5]})")
    img_ids = seen

    from collections import defaultdict
    per = defaultdict(lambda: {"instances": 0, "bbox": 0, "masks": 0, "invalid": 0, "images": set()})
    orphan_cat = 0; malformed = 0; orphan_img = 0
    for a in anns:
        cid = a.get("category_id")
        rec = per[cid]
        rec["instances"] += 1
        if cid not in cats:
            orphan_cat += 1
            rec["invalid"] += 1
        img = a.get("image_id")
        if img is not None:
            rec["images"].add(img)
            if img not in img_ids:
                orphan_img += 1
        # bbox
        bb = a.get("bbox")
        if isinstance(bb, (list, tuple)) and len(bb) == 4 and bb[2] and bb[3] and bb[2] > 0 and bb[3] > 0:
            rec["bbox"] += 1
        # segmentation mask (polygon list or RLE dict)
        seg = a.get("segmentation")
        has_mask = (isinstance(seg, list) and len(seg) > 0 and any(len(p) >= 6 for p in seg if isinstance(p, list))) \
                   or (isinstance(seg, dict) and seg.get("counts"))
        if has_mask:
            rec["masks"] += 1
        if (not bb) and (not has_mask):
            malformed += 1
            rec["invalid"] += 1
    if orphan_cat:
        issues.append(f"[{dataset}] {orphan_cat} annotations reference a category_id not in 'categories'")
    if orphan_img:
        issues.append(f"[{dataset}] {orphan_img} annotations reference an image_id not in 'images'")
    if malformed:
        issues.append(f"[{dataset}] {malformed} annotations have neither valid bbox nor mask")

    rows = []
    for cid, rec in sorted(per.items(), key=lambda kv: (kv[0] is None, kv[0])):
        info = lookup.get(cid) if isinstance(cid, int) else None
        rows.append({
            "dataset": dataset,
            "original_id": cid,
            "original_name": (info["name"] if info else cats.get(cid, "UNKNOWN_CATEGORY")),
            "n_images": len(rec["images"]),
            "n_instances": rec["instances"],
            "n_bbox": rec["bbox"],
            "n_masks": rec["masks"],
            "n_invalid": rec["invalid"],
            "canonical_ids": "|".join(str(x) for x in (info["canonical_ids"] if info else [])),
            "mapping_type": (info["mapping_type"] if info else "unmapped"),
            "confidence": (info["confidence"] if info else 0.0),
        })
    image_stats = {
        "dataset": dataset,
        "n_images": len(img_ids),
        "n_instances": len(anns),
        "n_bbox_total": sum(r["n_bbox"] for r in rows),
        "n_masks_total": sum(r["n_masks"] for r in rows),
        "n_invalid_total": sum(r["n_invalid"] for r in rows),
        "n_duplicate_image_ids": len(dup),
    }
    return rows, image_stats, issues

# ---------------- output ----------------
def write_raw(dataset, per_rows, image_stats, issues):
    """Write a dataset's per-original-category rows + image stats + issues to outputs/raw/."""
    fcat = os.path.join(RAW, f"{dataset}_by_original_category.csv")
    with open(fcat, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["dataset","original_id","original_name","n_images",
            "n_instances","n_bbox","n_masks","n_invalid","canonical_ids","mapping_type","confidence"])
        w.writeheader(); w.writerows(per_rows)
    fimg = os.path.join(RAW, f"{dataset}_image_stats.json")
    with open(fimg, "w", encoding="utf-8") as f:
        json.dump(image_stats, f, indent=2)
    fiss = os.path.join(RAW, f"{dataset}_issues.txt")
    with open(fiss, "w", encoding="utf-8") as f:
        f.write("\n".join(issues) if issues else "no issues detected")
    return fcat

def report_missing(dataset, needed):
    """Record that a dataset's inputs are not available. No counts fabricated."""
    fiss = os.path.join(RAW, f"{dataset}_issues.txt")
    with open(fiss, "w", encoding="utf-8") as f:
        f.write(f"INPUT_NOT_AVAILABLE for {dataset}. Required files:\n" +
                "\n".join(f"  - {n}" for n in needed) +
                f"\nConfigure paths in config/paths.json (copy paths.example.json). No counts produced.")
    # marker so aggregate knows this dataset ran but had no data
    with open(os.path.join(RAW, f"{dataset}_by_original_category.csv"), "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(["dataset","original_id","original_name","n_images","n_instances",
            "n_bbox","n_masks","n_invalid","canonical_ids","mapping_type","confidence"])
    print(f"[{dataset}] INPUT NOT AVAILABLE - wrote issue marker, no counts (see outputs/raw/{dataset}_issues.txt)")
