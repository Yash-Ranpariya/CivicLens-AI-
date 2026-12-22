# CivicLens AI — Phase 3B: Water Leakage Dataset Report

**Report Date:** `2026-12-22`  
**Official Source:** https://universe.roboflow.com/water-leakage-detection/water-leakage/dataset/1  
**Raw Directory:** `data/raw/water_leakage/`  
**Processed Directory:** `data/processed/water_leakage/`  
**Status:** **READY FOR TRAINING** (`status = "valid"`, `passed = True`, `0` errors, `0` data leakage)

---

## 1. Environment & Authentication Verification

| Check | Result |
|---|---|
| `roboflow` Python SDK | Installed (`roboflow==1.7.5`) |
| `ROBOFLOW_API_KEY` handling | Loaded securely from `.env` (git-ignored; never hardcoded or exposed) |
| Official Roboflow download (`yolov8` format) | **Succeeded** (`6,882` files extracted to `data/raw/water_leakage/`) |
| License (verified in `README.roboflow.txt` & `data.yaml`) | **CC BY 4.0** |

---

## 2. Raw vs. Processed Dataset Summary

- **Pre-processing applied by Roboflow export:** Auto-orientation (EXIF stripped) and resize to `640 × 640` (Stretch); no synthetic image augmentation applied (`README.roboflow.txt`).
- **Raw Roboflow splits (`data/raw/water_leakage/`):**
  - `train`: `1,855` images, `1,855` label files (`3,440` boxes)
  - `valid`: `1,237` images, `1,237` label files (`2,259` boxes)
  - `test`: `343` images, `343` label files (`595` boxes)
  - **Total raw:** `3,435` images, `6,294` bounding boxes (`127,489,521` B / `121.58 MiB`)

- **Processed Leak-Free Splits (`data/processed/water_leakage/`):**
  - During preparation (`scripts/prepare_datasets.py`), all `3,435` images were integrity-checked (`0` corrupted, `0` exact SHA-256 duplicates) and grouped into **`2,783` perceptual dHash clusters** (`<= 4` Hamming distance) before splitting so the ~`652` near-duplicate frames never span across `train`, `val`, and `test`.
  - **Processed splits:**
    - `train`: **`2,487`** images (`72.4%`), **`4,485`** bounding boxes
    - `val`: **`491`** images (`14.3%`), **`925`** bounding boxes
    - `test`: **`457`** images (`13.3%`), **`884`** bounding boxes
    - **Total processed:** **`3,435`** images, **`6,294`** bounding boxes (`127,492,901` B / `121.59 MiB`, NTFS hardlinked)

---

## 3. Class & Annotation Validation

- **Classes (`nc = 1`):**
  - `0`: `'0'` *(original Roboflow class label representing water leakage / water spills per `README.roboflow.txt`; preserved identically in `data/processed/water_leakage/data.yaml` and `classes.txt`)*
- **Validation (`validate_yolo_dataset` + edge/leakage audit):**
  - `status`: **`valid`** (`passed = True`, `error_count = 0`)
  - Missing / orphan label files: **`0`** (`0` empty label files)
  - Corrupted / unreadable images: **`0`**
  - Out-of-bounds bounding boxes (`xc ± w/2` or `yc ± h/2` outside `[0, 1]`): **`0`**
  - Cross-split SHA-256 hash overlap: **`0`**
  - Cross-split filename stem overlap: **`0`**
  - Cross-split perceptual dHash near-duplicate overlap (`<= 4`): **`0`**

---

## 4. Next Step (Training Ready)

`data/processed/water_leakage/data.yaml` is validated and ready for [configs/train_water_leakage.yaml](configs/train_water_leakage.yaml). Training has not been started yet; run `scripts/train_yolo.py --config configs/train_water_leakage.yaml` once `DATASET_AUDIT_REPORT.md` readiness is updated or when ready to train.
