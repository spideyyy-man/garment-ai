"""ModaNet count extractor (READ-ONLY). COCO-style instance JSON.
Required: config['modanet']['instances_json'] = modanet2018_instances_train.json
NOTE: numeric category-id order should be confirmed against the repo (Phase 3 flag).
License: CC BY-NC 4.0 (annotations) - NON-COMMERCIAL."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

DS = "modanet"
NEEDED = ["modanet2018_instances_train.json (COCO: images/annotations/categories)"]

def main():
    paths = C.load_paths().get(DS, {})
    fp = paths.get("instances_json")
    if not fp or not os.path.exists(fp):
        C.report_missing(DS, NEEDED); return
    coco = C.load_json(fp)
    lookup = C.id_lookup(DS)
    per, stats, issues = C.count_coco(coco, DS, lookup)
    C.write_raw(DS, per, stats, issues)
    print(f"[{DS}] images={stats['n_images']} instances={stats['n_instances']} -> outputs/raw/{DS}_by_original_category.csv")

if __name__ == "__main__":
    main()
