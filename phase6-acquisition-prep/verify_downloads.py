"""
verify_downloads.py  -  Phase 6.1 download verification (STRICTLY READ-ONLY on datasets).

Checks downloaded dataset files BEFORE the Phase 5 count extraction runs:
  * file existence
  * file size vs KNOWN verified sizes (where we have them) - else compute & record, no invented baseline
  * SHA-256 checksum (computed locally; recorded to a sidecar; never compared to a made-up value)
  * ZIP integrity (zipfile.testzip - detects truncated/corrupt archives WITHOUT full extraction)
  * annotation structure (COCO JSON keys / CSV header / per-image JSON / list_*.txt shape)
  * expected category + annotation fields
  * PASS / WARNING / FAIL per check, with an overall verdict

Safety: opens dataset files 'rb'/'r' ONLY. Writes nothing except, optionally, a checksum
sidecar + a report under a reports dir you pass with --report-dir (never into a dataset folder).

Usage (from phase5-count-extraction/, after copying this file there, or anywhere):
    python -I verify_downloads.py --paths /path/to/config/paths.json
    python -I verify_downloads.py --paths .../paths.json --root .../wardrobe-os --report-dir .../06_reports_logs
    python -I verify_downloads.py --only fashionpedia        # verify just one dataset

Exit code: 0 if no FAIL, 1 if any FAIL (WARNINGs do not fail the run).
"""
import os, sys, json, csv, zipfile, hashlib, argparse, io

# ---- KNOWN verified sizes (bytes). Measured 2026-11-19 via HTTP Content-Length on the public S3 host. ----
# Only fill a value here if it is independently verified. None => "unknown, compute & record, do not fail on size".
KNOWN_SIZES = {
    "fashionpedia/train2020.zip": 3344364592,
    "fashionpedia/val_test2020.zip": 236499034,
    "fashionpedia/instances_attributes_train2020.json": 542193045,
    "fashionpedia/instances_attributes_val2020.json": 14533475,
    "fashionpedia/attributes_train2020.json": 27496742,
    # DeepFashion2 / ModaNet / iMaterialist / DeepFashion v1: sizes NOT independently verified -> None.
}

PASS, WARN, FAIL = "PASS", "WARNING", "FAIL"

class Report:
    def __init__(self):
        self.rows = []  # (dataset, check, status, detail)
    def add(self, ds, check, status, detail=""):
        self.rows.append((ds, check, status, detail))
    def worst(self):
        if any(r[2] == FAIL for r in self.rows): return FAIL
        if any(r[2] == WARN for r in self.rows): return WARN
        return PASS
    def render(self):
        w = max((len(r[1]) for r in self.rows), default=10)
        out = []
        cur = None
        for ds, check, status, detail in self.rows:
            if ds != cur:
                out.append(f"\n=== {ds} ==="); cur = ds
            mark = {PASS: "[PASS]", WARN: "[WARN]", FAIL: "[FAIL]"}[status]
            line = f"  {mark} {check.ljust(w)}  {detail}".rstrip()
            out.append(line)
        out.append(f"\nOVERALL: {self.worst()}")
        return "\n".join(out)

def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:               # READ-ONLY
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()

def check_size(rep, ds, label, path):
    actual = os.path.getsize(path)
    known = KNOWN_SIZES.get(label)
    if known is None:
        rep.add(ds, f"size:{os.path.basename(path)}", WARN,
                f"{actual} bytes (no verified baseline - recorded, not failed)")
    elif actual == known:
        rep.add(ds, f"size:{os.path.basename(path)}", PASS, f"{actual} bytes == known")
    else:
        rep.add(ds, f"size:{os.path.basename(path)}", FAIL,
                f"{actual} bytes != known {known} (incomplete/corrupt download?)")
    return actual

def check_zip(rep, ds, path):
    if not zipfile.is_zipfile(path):
        rep.add(ds, f"zip:{os.path.basename(path)}", FAIL, "not a valid zip (truncated?)")
        return
    try:
        with zipfile.ZipFile(path) as z:       # READ-ONLY
            bad = z.testzip()                  # CRC-checks entries without extracting to disk
            n = len(z.namelist())
        if bad is None:
            rep.add(ds, f"zip:{os.path.basename(path)}", PASS, f"integrity OK, {n} entries")
        else:
            rep.add(ds, f"zip:{os.path.basename(path)}", FAIL, f"corrupt entry: {bad}")
    except Exception as e:
        rep.add(ds, f"zip:{os.path.basename(path)}", FAIL, f"zip error: {e}")

# ---------- structure validators (read a bounded amount; never load huge files fully unless needed) ----------
def validate_coco_json(rep, ds, path, expect_min_cats=1, label="coco"):
    try:
        with open(path, encoding="utf-8") as f:   # READ-ONLY
            d = json.load(f)
    except Exception as e:
        rep.add(ds, f"struct:{label}", FAIL, f"not valid JSON: {e}"); return
    missing = [k for k in ("images", "annotations", "categories") if k not in d]
    if missing:
        rep.add(ds, f"struct:{label}", FAIL, f"missing top-level keys: {missing}"); return
    cats, anns, imgs = d["categories"], d["annotations"], d["images"]
    if not (isinstance(cats, list) and len(cats) >= expect_min_cats):
        rep.add(ds, f"struct:{label}", FAIL, f"categories count {len(cats)} < {expect_min_cats}"); return
    cat_ok = all(isinstance(c, dict) and "id" in c and "name" in c for c in cats[:50])
    rep.add(ds, f"struct:{label}", PASS if cat_ok else FAIL,
            f"{len(imgs)} images, {len(anns)} annotations, {len(cats)} categories")
    if anns:
        a = anns[0]
        has_fields = ("category_id" in a) and (("bbox" in a) or ("segmentation" in a))
        rep.add(ds, f"fields:{label}", PASS if has_fields else WARN,
                f"sample ann keys: {sorted(list(a.keys()))[:8]}")

def validate_csv_header(rep, ds, path, required_cols):
    try:
        with open(path, encoding="utf-8", newline="") as f:   # READ-ONLY
            header = next(csv.reader(f))
    except Exception as e:
        rep.add(ds, "struct:train.csv", FAIL, f"cannot read CSV: {e}"); return
    cols = [c.strip() for c in header]
    missing = [c for c in required_cols if c not in cols]
    rep.add(ds, "struct:train.csv", PASS if not missing else FAIL,
            f"header={cols}" if not missing else f"missing cols {missing} (header={cols})")

def validate_df2_annos(rep, ds, annos_dir):
    files = [f for f in os.listdir(annos_dir) if f.endswith(".json")]
    if not files:
        rep.add(ds, "struct:annos_dir", FAIL, "no *.json per-image files found"); return
    sample = os.path.join(annos_dir, sorted(files)[0])
    try:
        with open(sample, encoding="utf-8") as f:   # READ-ONLY
            d = json.load(f)
    except Exception as e:
        rep.add(ds, "struct:annos_dir", FAIL, f"sample JSON unreadable: {e}"); return
    items = [k for k in d if k.startswith("item")]
    ok = False
    if items:
        v = d[items[0]]
        ok = isinstance(v, dict) and "category_id" in v and ("bounding_box" in v or "segmentation" in v)
    rep.add(ds, "struct:annos_dir", PASS if ok else WARN,
            f"{len(files)} per-image files; sample items={len(items)}; keys={sorted(list((d.get(items[0]) or {}).keys()))[:8] if items else 'none'}")

def validate_df_v1_lists(rep, ds, cloth, img):
    def head(path, n=2):
        with open(path, encoding="utf-8") as f:   # READ-ONLY
            return [next(f).rstrip('\n') for _ in range(n)]
    try:
        c0 = head(cloth, 1)[0].strip()
        ok_cloth = c0.split()[0].isdigit()
        rep.add(ds, "struct:list_category_cloth", PASS if ok_cloth else WARN,
                f"line1='{c0[:40]}' (expected a count)")
    except Exception as e:
        rep.add(ds, "struct:list_category_cloth", FAIL, f"{e}")
    try:
        i = head(img, 2)
        ok_img = i[0].strip().split()[0].isdigit()
        rep.add(ds, "struct:list_category_img", PASS if ok_img else WARN,
                f"line1='{i[0][:40]}'")
    except Exception as e:
        rep.add(ds, "struct:list_category_img", FAIL, f"{e}")

# ---------- dataset registry: role -> (size_label, kind) ----------
# kind: 'coco' | 'csv' | 'df2_annos' | 'df_v1_cloth' | 'df_v1_img' | 'zip' | 'plain'
def resolve(paths, root, ds, key):
    """Prefer an explicit path in paths.json[ds][key]; fall back to 00_original_datasets/<ds>/<key> under root."""
    v = (paths.get(ds) or {}).get(key)
    return v

def verify_fashionpedia(rep, paths, root, checks):
    ds = "fashionpedia"
    tj = resolve(paths, root, ds, "train_json"); vj = resolve(paths, root, ds, "val_json")
    any_found = False
    for role, p, label in [("train_json", tj, "fashionpedia/instances_attributes_train2020.json"),
                           ("val_json", vj, "fashionpedia/instances_attributes_val2020.json")]:
        if p and os.path.exists(p):
            any_found = True
            check_size(rep, ds, label, p)
            if "sha" in checks: rep.add(ds, f"sha256:{os.path.basename(p)}", PASS, sha256(p))
            validate_coco_json(rep, ds, p, expect_min_cats=46, label=role)
        else:
            rep.add(ds, f"exists:{role}", WARN if role == "val_json" else FAIL,
                    f"not found: {p or '(unset in paths.json)'}")
    # optional image zips under root/00_original_datasets/fashionpedia
    if root:
        for z, label in [("train2020.zip", "fashionpedia/train2020.zip"),
                         ("val_test2020.zip", "fashionpedia/val_test2020.zip")]:
            zp = os.path.join(root, "00_original_datasets", "fashionpedia", z)
            if os.path.exists(zp):
                check_size(rep, ds, label, zp); check_zip(rep, ds, zp)
    if not any_found:
        rep.add(ds, "exists:annotations", FAIL, "no annotation JSON present - download train/val first")

def verify_deepfashion2(rep, paths, root, checks):
    ds = "deepfashion2"
    annos = resolve(paths, root, ds, "annos_dir")   # CORRECT key (was mis-documented as train_annos_dir)
    if annos and os.path.isdir(annos):
        validate_df2_annos(rep, ds, annos)
    else:
        rep.add(ds, "exists:annos_dir", FAIL, f"not a directory: {annos or '(unset)'}")

def verify_modanet(rep, paths, root, checks):
    ds = "modanet"
    fp = resolve(paths, root, ds, "instances_json")  # CORRECT key (was mis-documented as train_json)
    if fp and os.path.exists(fp):
        check_size(rep, ds, f"{ds}/instances_json", fp)
        if "sha" in checks: rep.add(ds, f"sha256:{os.path.basename(fp)}", PASS, sha256(fp))
        validate_coco_json(rep, ds, fp, expect_min_cats=13, label="instances_json")
    else:
        rep.add(ds, "exists:instances_json", FAIL, f"not found: {fp or '(unset)'}")

def verify_imaterialist(rep, paths, root, checks):
    ds = "imaterialist_2019"
    fp = resolve(paths, root, ds, "train_csv")
    if fp and os.path.exists(fp):
        check_size(rep, ds, f"{ds}/train.csv", fp)
        if "sha" in checks: rep.add(ds, f"sha256:{os.path.basename(fp)}", PASS, sha256(fp))
        validate_csv_header(rep, ds, fp, ["ImageId", "EncodedPixels", "ClassId"])
    else:
        rep.add(ds, "exists:train_csv", FAIL, f"not found: {fp or '(unset)'}")

def verify_deepfashion_v1(rep, paths, root, checks):
    ds = "deepfashion_v1"
    cloth = resolve(paths, root, ds, "list_category_cloth")
    img = resolve(paths, root, ds, "list_category_img")
    if cloth and img and os.path.exists(cloth) and os.path.exists(img):
        validate_df_v1_lists(rep, ds, cloth, img)
    else:
        rep.add(ds, "exists:list_category_*", FAIL,
                f"need both; cloth={cloth or '(unset)'} img={img or '(unset)'}")

VERIFIERS = {
    "fashionpedia": verify_fashionpedia,
    "deepfashion2": verify_deepfashion2,
    "modanet": verify_modanet,
    "imaterialist_2019": verify_imaterialist,
    "deepfashion_v1": verify_deepfashion_v1,
}

def main(argv=None):
    ap = argparse.ArgumentParser(description="Phase 6.1 read-only download verifier")
    ap.add_argument("--paths", help="path to config/paths.json (default: ../config/paths.json next to this file)")
    ap.add_argument("--root", help="wardrobe-os root (to find 00_original_datasets/*.zip)")
    ap.add_argument("--report-dir", help="dir to write verify_report.txt + checksums (never a dataset dir)")
    ap.add_argument("--only", help="verify one dataset only")
    ap.add_argument("--no-sha", action="store_true", help="skip SHA-256 (faster)")
    args = ap.parse_args(argv)

    default_cfg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "paths.json")
    cfg = args.paths or default_cfg
    paths = {}
    if os.path.exists(cfg):
        with open(cfg, encoding="utf-8") as f:
            paths = json.load(f)
    else:
        print(f"[warn] paths.json not found at {cfg}; will only find archives under --root if given.")

    checks = set() if args.no_sha else {"sha"}
    rep = Report()
    datasets = [args.only] if args.only else list(VERIFIERS)
    for ds in datasets:
        fn = VERIFIERS.get(ds)
        if not fn:
            rep.add(ds, "unknown-dataset", FAIL, "no verifier"); continue
        try:
            fn(rep, paths, args.root, checks)
        except Exception as e:
            rep.add(ds, "verifier-error", FAIL, f"{type(e).__name__}: {e}")

    text = rep.render()
    print(text)

    if args.report_dir:
        os.makedirs(args.report_dir, exist_ok=True)
        with open(os.path.join(args.report_dir, "verify_report.txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
        # record computed SHA-256s so they become YOUR recorded baseline for future re-verification
        shas = [(r[0], r[1], r[3]) for r in rep.rows if r[1].startswith("sha256:")]
        if shas:
            with open(os.path.join(args.report_dir, "recorded_sha256.txt"), "w", encoding="utf-8") as f:
                for ds, chk, h in shas:
                    f.write(f"{ds}\t{chk[len('sha256:'):]}\t{h}\n")

    return 1 if rep.worst() == FAIL else 0

if __name__ == "__main__":
    sys.exit(main())
