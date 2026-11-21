"""selftest_fixtures.py - validate counting logic on SYNTHETIC fixtures (no real data needed).
Proves: instance/bbox/mask tallies, exact-vs-approx preservation, duplicate-id & invalid detection,
and total reconciliation. Run: python -I scripts/selftest_fixtures.py"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C

def test_coco():
    lookup = C.id_lookup("fashionpedia")
    assert lookup[2]["mapping_type"] == "exact" and lookup[2]["canonical_ids"] == [108], "sweater exact->108"
    assert lookup[0]["mapping_type"] == "approximate", "shirt/blouse approximate"

    coco = {
        "images": [{"id":1},{"id":2},{"id":3},{"id":1}],  # 3 unique + 1 duplicate
        "categories": [{"id":0,"name":"shirt, blouse"},{"id":2,"name":"sweater"},{"id":18,"name":"watch"}],
        "annotations": [
            {"image_id":1,"category_id":2,"bbox":[0,0,10,10],"segmentation":[[0,0,1,0,1,1,0,1]]},  # inst,bbox,mask
            {"image_id":1,"category_id":0,"bbox":[0,0,5,5],"segmentation":[]},                      # inst,bbox
            {"image_id":2,"category_id":2,"segmentation":{"size":[5,5],"counts":"abc"}},            # inst,mask(RLE)
            {"image_id":2,"category_id":18,"bbox":[1,1,4,4],"segmentation":[]},                     # inst,bbox
            {"image_id":3,"category_id":999,"bbox":[0,0,3,3]},                                      # inst,bbox,invalid(orphan cat)
            {"image_id":3,"category_id":0},                                                         # inst,invalid(no bbox/no mask)
        ],
    }
    rows, stats, issues = C.count_coco(coco, "fashionpedia", lookup)
    by = {r["original_id"]: r for r in rows}

    assert stats["n_instances"] == 6, stats
    assert stats["n_duplicate_image_ids"] == 1, stats
    assert by[2]["n_instances"]==2 and by[2]["n_bbox"]==1 and by[2]["n_masks"]==2 and by[2]["n_invalid"]==0, by[2]
    assert by[0]["n_instances"]==2 and by[0]["n_bbox"]==1 and by[0]["n_masks"]==0 and by[0]["n_invalid"]==1, by[0]
    assert by[18]["n_instances"]==1 and by[18]["n_bbox"]==1, by[18]
    assert by[999]["n_invalid"]==1 and by[999]["original_name"]=="UNKNOWN_CATEGORY", by[999]
    assert stats["n_bbox_total"]==4, stats
    assert stats["n_masks_total"]==2, stats
    assert stats["n_invalid_total"]==2, stats
    # reconciliation: per-category instance sum == total annotations
    assert sum(r["n_instances"] for r in rows) == len(coco["annotations"]), "reconcile"
    # mapping-type preserved
    assert by[2]["mapping_type"]=="exact" and by[0]["mapping_type"]=="approximate"
    # orphan-category + malformed issues raised
    assert any("not in 'categories'" in i for i in issues) and any("neither valid bbox nor mask" in i for i in issues)
    print("PASS test_coco (fashionpedia/modanet/imaterialist COCO logic)")

def test_name_group():
    entries = C.name_group_lookup("deepfashion_v1")
    e = C.match_name(entries, "Hoodie")
    assert e and e["mapping_type"]=="exact" and 109 in e["canonical_ids"], "Hoodie->109 exact"
    e2 = C.match_name(entries, "Kimono")
    assert e2 and e2["mapping_type"]=="unavailable", "Kimono unavailable (not forced to ethnic)"
    print("PASS test_name_group (deepfashion_v1 name mapping; non-forced ethnic)")

if __name__ == "__main__":
    test_coco(); test_name_group()
    print("ALL SELF-TESTS PASSED")
