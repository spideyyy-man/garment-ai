# Count Extraction Issues & Status

Data present: **NO - scaffolds only**.

## No annotation files configured
All count columns are `PENDING_NO_DATA`. No counts were fabricated.
Provide inputs in `config/paths.json` (copy `config/paths.example.json`) and rerun `python -I scripts/run_all.py`.

## Required input files per dataset
- **fashionpedia** — `instances_attributes_train2020.json (+val)` — license: CC BY 4.0 (per HuggingFace mirror; verify underlying image rights before commercial use) (commercial: yes)
- **imaterialist_2019** — `train.csv (ImageId,EncodedPixels,ClassId)` — license: Kaggle competition / research use (commercial: no)
- **deepfashion2** — `train/annos/*.json (per-image items)` — license: Access via Google Form; license unstated in repo -> TREAT AS NON-COMMERCIAL / research-only (commercial: no)
- **modanet** — `modanet2018_instances_train.json` — license: CC BY-NC 4.0 (annotations, NON-COMMERCIAL); PaperDoll source images licensed separately (commercial: no)
- **deepfashion_v1** — `list_category_cloth.txt + list_category_img.txt (+list_bbox.txt)` — license: Non-commercial research only (CUHK MMLAB release agreement) (commercial: no)

## Per-dataset issue logs

### fashionpedia
```
INPUT_NOT_AVAILABLE for fashionpedia. Required files:
  - instances_attributes_train2020.json (COCO: images/annotations/categories)
  - instances_attributes_val2020.json (optional)
Configure paths in config/paths.json (copy paths.example.json). No counts produced.
```

### imaterialist_2019
```
INPUT_NOT_AVAILABLE for imaterialist_2019. Required files:
  - train.csv (columns: ImageId, EncodedPixels, ClassId[, Height, Width])
Configure paths in config/paths.json (copy paths.example.json). No counts produced.
```

### deepfashion2
```
INPUT_NOT_AVAILABLE for deepfashion2. Required files:
  - train/annos/  directory of per-image JSON files (item1..itemN with category_id/bounding_box/segmentation)
Configure paths in config/paths.json (copy paths.example.json). No counts produced.
```

### modanet
```
INPUT_NOT_AVAILABLE for modanet. Required files:
  - modanet2018_instances_train.json (COCO: images/annotations/categories)
Configure paths in config/paths.json (copy paths.example.json). No counts produced.
```

### deepfashion_v1
```
INPUT_NOT_AVAILABLE for deepfashion_v1. Required files:
  - list_category_cloth.txt
  - list_category_img.txt
  - list_bbox.txt (optional, for bbox counts)
Configure paths in config/paths.json (copy paths.example.json). No counts produced.
```
