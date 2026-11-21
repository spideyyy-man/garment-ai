# Phase 6 — Download Instructions (per dataset)

**Project:** Wardrobe OS — Garment Intelligence · **Date:** 2026-11-19
**Mode:** Instructions only. Nothing was downloaded. You run these step by step in Google Colab.

> **Before you start:** read `storage_architecture.md` and create the folder tree. All commands below assume
> `ROOT=/content/drive/MyDrive/wardrobe-os` is set and Drive is mounted (see `colab_setup_plan.md`).
> **Licenses:** only Fashionpedia's **annotations** are commercial-safe (CC BY 4.0); its **images are not** (per-source Flickr/Unsplash/Pexels terms — verified 2026-11-19). Treat all other datasets as **non-commercial research only**. Do not assume otherwise.

---

## Universal robustness rules (apply to every download)

- **Resume interrupted downloads:** always use `wget -c` (continue) or `gdown --continue`. If a transfer dies, re-run the *same* command — it picks up where it stopped.
- **Checksums:** no dataset except ModaNet publishes official hashes. So **compute your own at download time** and store them, then you can detect silent corruption later:
  ```bash
  md5sum "$FILE" | tee -a "$ROOT/06_reports_logs/checksums/<dataset>.md5"
  # re-verify any time:
  md5sum -c "$ROOT/06_reports_logs/checksums/<dataset>.md5"
  ```
  For ModaNet, compare against the md5 printed in the eBay repo.
- **Duplicate files:** download into an **empty** per-dataset folder. Before unzipping, check you are not re-extracting on top of a partial run:
  ```bash
  unzip -l archive.zip | tail -1        # expected file count/size
  ```
  After extraction, detect accidental dupes by content hash, not name:
  ```bash
  find "$DIR" -type f -exec md5sum {} + | sort | uniq -w32 -D   # lists any identical-content files
  ```
- **Insufficient storage:** check free space *before* a big pull and fail early:
  ```bash
  df -h "$ROOT"                          # Drive free space
  need_gb=4; free_gb=$(df -Pm "$ROOT" | awk 'NR==2{print int($4/1024)}')
  [ "$free_gb" -ge "$need_gb" ] || { echo "NOT ENOUGH SPACE: ${free_gb}GB < ${need_gb}GB"; }
  ```
- **Integrity of zips:** test an archive before trusting it: `unzip -t archive.zip` (or `jar tf`/`tar tzf`). A truncated download fails this.
- **Verify size against expectation:** `curl -sI <url> | grep -i content-length` then compare to the actual downloaded byte count.

---

## 1. Fashionpedia  — PRIORITY 1  (commercial-safe, easiest)

**Why first:** its **annotations are CC BY 4.0** (the only commercially licensable annotation set — images are a separate, per-source matter, see license note below), hosted on **public S3** (no login, no form), sizes **verified**, and its 46-category COCO annotations are the richest single public source we map to our taxonomy.

**Official source:** https://fashionpedia.github.io/home/Fashionpedia_download.html
(files hosted by CVDF at `s3.amazonaws.com/ifashionist-dataset`). API: https://github.com/KMnP/fashionpedia-api

**Exact files & verified sizes (measured 2026-11-19):**

| File | URL | Size |
|---|---|---|
| Train images | `.../images/train2020.zip` | 3.11 GiB |
| Val+Test images | `.../images/val_test2020.zip` | 225 MiB |
| Train annotations | `.../annotations/instances_attributes_train2020.json` | 517 MiB |
| Val annotations | `.../annotations/instances_attributes_val2020.json` | 13.9 MiB |
| Global attributes (train) | `.../annotations/attributes_train2020.json` | 26 MiB |
| Global attributes (val) | `.../annotations/attributes_val2020.json` | small |

> **For counting only (Phase 5) you need just the two `instances_attributes_*` JSONs (~531 MB).** Images are optional until training.

**Download (Colab bash):**
```bash
DS="$ROOT/00_original_datasets/fashionpedia"; AN="$ROOT/01_original_annotations/fashionpedia"
mkdir -p "$DS" "$AN" "$ROOT/06_reports_logs/checksums"
BASE=https://s3.amazonaws.com/ifashionist-dataset

# annotations (small, needed for counts) -> straight into 01_original_annotations
for f in instances_attributes_train2020.json instances_attributes_val2020.json \
         attributes_train2020.json attributes_val2020.json; do
  wget -c "$BASE/annotations/$f" -O "$AN/$f"
  md5sum "$AN/$f" | tee -a "$ROOT/06_reports_logs/checksums/fashionpedia.md5"
done

# images (optional for counting; needed for training) -> archives stay in 00_
for z in train2020.zip val_test2020.zip; do
  wget -c "$BASE/images/$z" -O "$DS/$z"
  md5sum "$DS/$z" | tee -a "$ROOT/06_reports_logs/checksums/fashionpedia.md5"
done
```

**Extraction (images; keep the zips):**
```bash
IMG="$ROOT/02_extracted_images/fashionpedia"; mkdir -p "$IMG"
unzip -t "$DS/train2020.zip" && unzip -n "$DS/train2020.zip" -d "$IMG"
unzip -t "$DS/val_test2020.zip" && unzip -n "$DS/val_test2020.zip" -d "$IMG"
# -n = never overwrite (rerun-safe, no dup clobber)
```

**Verification:** `unzip -t` passes; `python -c "import json;d=json.load(open('$AN/instances_attributes_train2020.json'));print(len(d['images']),len(d['annotations']),len(d['categories']))"` → expect ~45,623 images, 46 categories. **License (verified 2026-11-19 at `data_license.html`):** *annotations/ontology* are **CC BY 4.0** (keep the attribution string). The *images* are **not** — "Fashionpedia does not own the copyright of the images"; they follow Flickr/Unsplash/Burst/Freestocks/Kaboompics/Pexels per-source terms. **Do not treat the images as blanket commercial-use.**

---

## 2. DeepFashion2  — PRIORITY 2  (password-gated, non-commercial)

**Why:** 491K images, **13 categories with instance masks + landmarks**, the strongest multi-garment detection/segmentation source. Non-commercial research only.

**Official source:** https://github.com/switchablenorms/DeepFashion2

**Access (manual steps — cannot be automated):**
1. Open the **Google Drive folder**: `https://drive.google.com/drive/folders/125F48fsMBz2EF0Cpqk6aaHet5VH399Ok`
2. Fill the **Google Form** to receive the unzip password: `https://docs.google.com/forms/d/e/1FAIpQLSeIoGaFfCQILrtIZPykkr8q_h9qQ5BoTYbjvf95aXbid0v2Bw/viewform`
   (The test-set password is the same as train/validation.)
3. Note the password when it is returned — the zips are **password-protected**.

**Exact items (folder, not single-named zips):** `train/` (image + per-image `annos/*.json`), `validation/` (image + annos), `test/` (image only), plus `deepfashion2_to_coco.py`. Source does **not** publish sizes — read them in the Drive folder (total ~20–25 GB, unverified).

**Download (Colab):**
```bash
DS="$ROOT/00_original_datasets/deepfashion2"; mkdir -p "$DS"
pip -q install gdown
# download the shared folder (resumable). If a file ID is needed, copy it from the Drive UI.
gdown --folder "https://drive.google.com/drive/folders/125F48fsMBz2EF0Cpqk6aaHet5VH399Ok" -O "$DS" --continue
```
> If `gdown --folder` is rate-limited (common for large Drive folders), download each zip individually with `gdown <FILE_ID>`, taking the ID from the Drive UI. This is the known friction point — expect to babysit it.

**Extraction (needs the password from step 2):**
```bash
AN="$ROOT/01_original_annotations/deepfashion2"; IMG="$ROOT/02_extracted_images/deepfashion2"; mkdir -p "$AN" "$IMG"
unzip -P "$PASSWORD" "$DS/train.zip" -d "$DS/_train" && \
  mv "$DS/_train/train/annos" "$AN/train_annos" && mv "$DS/_train/train/image" "$IMG/train"
# repeat for validation.zip
```
**Annotation shape (verified 2026-11-19):** one JSON per image; each item has `category_id` (1–13), `bounding_box` = `[x1,y1,x2,y2]` (**corners, not COCO x,y,w,h**), `segmentation` (polygons), `landmarks`, `style`, `pair_id`. The Phase 5 counter reads these directly; any later COCO merge must convert `[x1,y1,x2,y2] → [x,y,w-h]`.
**Verification:** `ls "$AN/train_annos" | wc -l` (per-image count) and spot-check one JSON's keys.

---

## 3. ModaNet  — PRIORITY 3  (annotations easy, images hard)

**Why:** 55,176 street images, COCO-style polygons, 13 categories — but **eBay distributes only the annotations**, not the photos.

**Official source:** https://github.com/eBay/modanet (annotations; CC BY-NC 4.0). Images come from the **PaperDoll** dataset: https://github.com/kyamagu/paperdoll

**Annotations (easy, enough for counting):**
```bash
AN="$ROOT/01_original_annotations/modanet"; mkdir -p "$AN"
git clone --depth 1 https://github.com/eBay/modanet "$ROOT/00_original_datasets/modanet"
# copy the COCO JSONs into 01_; verify against the md5 printed in the repo README
cp "$ROOT/00_original_datasets/modanet"/*.json "$AN"/ 2>/dev/null || true
md5sum "$AN"/*.json | tee -a "$ROOT/06_reports_logs/checksums/modanet.md5"
```

**Images (hard — plan for partial success):**
- PaperDoll ships a PostgreSQL dump (`chictopia.sql.gz`) plus **image URLs only** (copyright). You must load the dump, then bulk-fetch the Chictopia photos, then keep the subset whose IDs appear in the ModaNet annotations.
- **Link rot is expected:** users deleted photos, so some ModaNet images are permanently unavailable. Record misses; do not treat a gap as a bug.
- This pipeline is heavy and only partially Colab-friendly (a DB + tens of GB of fetches). **Recommendation: run counting on annotations now; defer image reconstruction** until ModaNet is confirmed worth the effort.

**Verification (annotations):** `md5sum -c` against repo values; `python -c "import json;d=json.load(open('$AN/modanet2018_instances_train.json'));print(len(d['images']),len(d['annotations']),len(d['categories']))"`.

---

## 4. iMaterialist Fashion 2019 (FGVC6)  — PRIORITY 4  (Kaggle)

**Why:** ~50K images, **same 46-category taxonomy as Fashionpedia** (our extractor reuses that map) with RLE masks — a strong complement. Separate Kaggle license; treat as non-commercial.

**Official source:** https://www.kaggle.com/c/imaterialist-fashion-2019-FGVC6/data
GitHub spec: https://github.com/visipedia/imat_fashion_comp

**Access (one manual step):**
1. Create a Kaggle account; create an API token → downloads `kaggle.json`.
2. **In a browser, open the competition page and click "I Understand and Accept" the rules once** — the API returns 403 until you do.

**Download (Colab, after `kaggle.json` is in place — see colab_setup_plan.md):**
```bash
DS="$ROOT/00_original_datasets/imaterialist_2019"; AN="$ROOT/01_original_annotations/imaterialist_2019"; mkdir -p "$DS" "$AN"
pip -q install kaggle
# labels only (small) — all that Phase 5 counting needs:
kaggle competitions download -c imaterialist-fashion-2019-FGVC6 -f train.csv -p "$DS"
unzip -n "$DS/train.csv.zip" -d "$AN" 2>/dev/null || cp "$DS/train.csv" "$AN/"
md5sum "$AN/train.csv" | tee -a "$ROOT/06_reports_logs/checksums/imaterialist_2019.md5"
# full competition data (images, ~20+ GB) only if/when training:
# kaggle competitions download -c imaterialist-fashion-2019-FGVC6 -p "$DS"
```
> **Known quirk:** `train.csv` has a documented parsing issue (see the Kaggle discussion). If `csv.DictReader` chokes, check column headers `ImageId,EncodedPixels,ClassId,Height,Width`. The extractor parses the leading int of `ClassId`.

**Verification:** `wc -l "$AN/train.csv"`; header matches expected columns.

---

## 5. DeepFashion v1 (Category & Attribute Prediction)  — PRIORITY 5  (lowest value)

**Why last:** **image-level labels only — NO masks**, so it contributes classification signal but nothing for segmentation. Non-commercial.

**Official source:** https://mmlab.ie.cuhk.edu.hk/projects/DeepFashion/AttributePrediction.html
(Dropbox / Google Drive / Baidu links on the page; the Category & Attribute benchmark is released **without a password**.)

**Exact files:** `list_category_cloth.txt`, `list_category_img.txt`, `list_bbox.txt` (optional), `img.zip`.
> **For counting you need only the two `list_category_*.txt` files (a few MB).** `img.zip` size is reported inconsistently across mirrors (2.5–42 GB) — **confirm on the CUHK page before pulling it**.

**Download (Colab):**
```bash
DS="$ROOT/00_original_datasets/deepfashion_v1"; AN="$ROOT/01_original_annotations/deepfashion_v1"; mkdir -p "$DS" "$AN"
pip -q install gdown
# Use the exact Google Drive IDs listed on the CUHK page (they change; copy them from the page):
# gdown <ID_list_category_cloth> -O "$AN/list_category_cloth.txt"
# gdown <ID_list_category_img>   -O "$AN/list_category_img.txt"
# gdown <ID_list_bbox>           -O "$AN/list_bbox.txt"
# gdown <ID_img_zip>             -O "$DS/img.zip"   # LARGE, optional
md5sum "$AN"/list_*.txt | tee -a "$ROOT/06_reports_logs/checksums/deepfashion_v1.md5"
```
**Format:** `list_category_img.txt` — line 1 = count, line 2 = header, then `image_path  category_label` (1-indexed into `list_category_cloth.txt`). Image-level: 1 garment label per image, `n_masks = 0`.
**Verification:** line-1 count equals the number of data rows; category indices resolve against the cloth list.

---

## After any dataset lands → run the count (Phase 5)

Once a dataset's annotation files sit in `01_original_annotations/<dataset>/` (and, for DeepFashion2, `train_annos/`), add its entry to **`research/phase5-count-extraction/config/paths.json`** using the **exact extractor keys** — `fashionpedia.{train_json,val_json}`, `deepfashion2.annos_dir`, `modanet.instances_json`, `imaterialist_2019.train_csv`, `deepfashion_v1.{list_category_cloth,list_category_img,list_bbox}` (see `integration_audit.md`) — then run the **existing, validated, read-only** Phase 5 pipeline (see `colab_setup_plan.md`). Counting is incremental: run it after Fashionpedia alone, then re-run as each further dataset arrives. Results land in `research/phase5-count-extraction/outputs/`.
