# CivicLens AI — Phase 2: Dataset Audit Report

**Audit Date:** `2026-12-22`  
**Audited Directory:** `c:\Users\yashr\Downloads\civil\data\`  
**Model Training Status:** Not started (audit-only pass; original datasets preserved untouched)

---

## 1. Executive Summary & Readiness Verdict

| Dataset | Scope / Files Audited | Key Issues Found | Verdict |
|---|---|---|---|
| **RDD2022 (`road_damage`)** | `30,223` processed images (`43,773` YOLO boxes) + `6,995` raw unlabeled test images | `Norway` (`10.61 GB`) excluded due to disk limit (`S3` URL returned `403`); `2,894` XMLs contained only non-canonical labels (`D44`/`D50`/`Repair`) and became empty background `.txt` files | **READY** *(6-country canonical 4-class YOLO subset; document non-Norway scope & background images)* |
| **TACO (`garbage` → `garbage_fixed`)** | `1,500` images (`4,784` YOLO boxes; fixed into `10` classes) | Initial `60`-class `garbage` failed (`7` OOB boxes, `667:1` imbalance, `0`-instance class); fixed in `data/processed/garbage_fixed/` (`0` OOB, `6.07:1` raw / `3.35:1` oversampled train, `0` leakage; see [GARBAGE_DATASET_FIX_REPORT.md](GARBAGE_DATASET_FIX_REPORT.md)) | **READY** *(via `garbage_fixed`)* |
| **Water Leakage (`water_leakage`)** | `3,435` images (`6,294` YOLO boxes, `1` class `'0'`, `CC BY 4.0`) | Downloaded via official Roboflow API; grouped into `2,783` dHash clusters (`2,487` train / `491` val / `457` test), `0` corrupt, `0` OOB, `0` leakage (see [WATER_LEAKAGE_DATASET_REPORT.md](WATER_LEAKAGE_DATASET_REPORT.md)) | **READY** |
| **NYC 311 (`complaints`)** | `23,559` unique structured complaint records (`train`/`val`/`test`) | Optional geo/address nulls (`incident_address` 16.1%, `latitude`/`longitude` 4.2%, `location_type` 37.9%); structured fields only (no free-text narrative); NYC domain vs Pune target | **READY** *(for structured routing/classification baseline; requires Pune domain adaptation later)* |
| **Custom Pune/MH (`custom/`) & Synthetic (`synthetic/`)** | Template & README scaffolding only (`0` images, `0` rows) | No Pune field data collected yet; `0` fabricated or mixed records | **NOT READY** *(collection not started)* |

---

## 2. Directory & Disk Inventory (`data/`)

| Directory | Files | Total Size | `.part` / Incomplete Files | Notes |
|---|---:|---:|---:|---|
| `data/raw/road_damage/` | `67,458` | `5,457,359,317` B (`5.08 GiB`) | `0` | 6 country ZIPs + extracted XMLs/images + Figshare metadata |
| `data/raw/garbage/` | `1,795` | `5,466,473,629` B (`5.09 GiB`) | `0` | `TACO.zip` (`2.53 GiB`) + extracted `TACO/` repo & 15 batches |
| `data/raw/water_leakage/` | `1` | `0` B | `0` | `.gitkeep` only (download not authenticated) |
| `data/raw/complaints/` | `4` | `18,718,898` B (`17.85 MiB`) | `0` | `nyc_311_raw.json`, `.csv`, manifest, `.gitkeep` |
| `data/processed/road_damage/` | `60,448` | `2,257,674,678` B (`2.10 GiB`) | `0` | `data.yaml`, `classes.txt`, `train`/`val`/`test` YOLO pairs |
| `data/processed/garbage/` | `3,003` | `2,617,634,437` B (`2.44 GiB`) | `0` | `data.yaml`, `classes.txt`, `supercategory_map.json`, YOLO pairs |
| `data/processed/water_leakage/` | `1` | `0` B | `0` | `.gitkeep` only |
| `data/processed/complaints/` | `7` | `19,658,123` B (`18.75 MiB`) | `0` | `train`/`val`/`test` `.csv` & `.jsonl` + `.gitkeep` |
| `data/custom/` | `8` | `1,238` B | `0` | `README.md`, `pune_complaints_template.csv` (header only), `.gitkeep`s |
| `data/synthetic/` | `1` | `557` B | `0` | `complaints/README.md` only |
| `data/metadata/` | `5` | `28,475` B | `0` | `dataset_sources.json`, `download_log.json`, `dataset_stats.json`, `validation_report.json`, `licenses.md` |

---

## 3. Per-Dataset Audit Findings

### 3.1 RDD2022 – Road Damage (`road_damage`)
- **Raw Integrity (`data/raw/road_damage/RDD2022/`):**
  - `China_Drone`: `2,401` train images / `2,401` XMLs (`0` unpaired), `0` raw unlabeled test images
  - `China_MotorBike`: `1,977` train images / `1,977` XMLs (`0` unpaired), `500` raw unlabeled test images
  - `Czech`: `2,829` train images / `2,829` XMLs (`0` unpaired), `709` raw unlabeled test images
  - `India`: `7,706` train images / `7,706` XMLs (`0` unpaired), `1,959` raw unlabeled test images
  - `Japan`: `10,506` train images / `10,506` XMLs (`0` unpaired), `2,627` raw unlabeled test images
  - `United_States`: `4,805` train images / `4,805` XMLs (`0` unpaired), `1,200` raw unlabeled test images
  - **Total raw labeled:** `30,224` images + XMLs (`0` missing XMLs, `0` orphan XMLs); `6,995` unlabeled challenge test images preserved.
- **Processed YOLO Audit (`data/processed/road_damage/`):**
  - **Total images / labels:** `30,223` image-label pairs (`1` exact SHA-256 duplicate dropped during preparation).
  - **Missing / Orphan / Corrupt:** `0` missing `.txt` files, `0` orphan `.txt` files, `0` corrupted images, `0` within-split exact duplicates.
  - **YOLO Label & BBox Validity:** `43,773` bounding boxes across `4` classes (`D00`, `D10`, `D20`, `D40`). `0` invalid label lines, `0` out-of-bounds boxes, `0` tiny/degenerate boxes (`< 0.002`).
  - **EXIF Orientation:** `2` images (`1` train, `1` val) carry non-default EXIF orientation; `30,221` are standard orientation `1`.
  - **Empty Label Files (Background Images):** `9,371` / `30,223` (`31.0%`) have empty `.txt` files (`train: 6,750`, `val: 1,325`, `test: 1,296`). Raw XML audit reveals:
    - `20,853` XMLs contain canonical `D00`/`D10`/`D20`/`D40` boxes.
    - `6,477` XMLs have `0` `<object>` tags (true negative road scenes).
    - **`2,894` XMLs** contained *only* non-canonical labels (`D44`: 5,057, `D50`: 3,581, `Repair`: 1,046, `D43`: 793, `D01`: 179, `D11`: 45, `Block crack`: 3, `D0w0`: 1) which were dropped, making those images negative/background samples.
  - **Split Distribution & Imbalance:**
    - `train`: `21,634` images (`71.6%`), `31,171` boxes — `D00: 12,425`, `D10: 7,075`, `D20: 7,254`, `D40: 4,417`
    - `val`: `4,356` images (`14.4%`), `6,403` boxes — `D00: 2,508`, `D10: 1,568`, `D20: 1,468`, `D40: 859`
    - `test`: `4,233` images (`14.0%`), `6,199` boxes — `D00: 2,510`, `D10: 1,456`, `D20: 1,426`, `D40: 807`
    - **Max:Min Class Imbalance Ratio:** **`2.87 : 1`** (`D00: 17,443` vs `D40: 6,083`) — mild and well-balanced across all splits.
  - **Data Leakage Check:**
    - Cross-split exact SHA-256 hash overlap: **`0`**
    - Cross-split filename stem overlap: **`0`**
    - Cross-split perceptual dHash near-duplicate overlap (Hamming distance `<= 4`): **`0`**
- **Exact Issues & Recommended Fixes:**
  1. *Issue:* Primary S3 URL (`bigdatacup.s3.ap-northeast-1.amazonaws.com/.../RDD2022.zip`) returned `HTTP 403`; `Norway.zip` (`10.61 GB`) was skipped automatically due to `17.47 GB` free disk limit on `C:\`.  
     *Fix:* Optional — if Nordic/wet-asphalt coverage is needed, free `>= 15 GB` on `C:\` (or download to `D:\`/`E:\`) and run `python scripts/download_datasets.py --datasets road_damage --rdd-mode subset --rdd-countries India Japan United_States Czech China_MotorBike China_Drone Norway`.
  2. *Issue:* `2,894` images had non-canonical labels (`Repair`, `D44`, `D50`) converted to empty backgrounds, and `2` images have non-default EXIF orientation.  
     *Fix:* Verify whether `Repair` (patched road) should be kept as background or mapped to an auxiliary class; bake EXIF orientation during preprocessing if using non-EXIF-aware loaders.

---

### 3.2 TACO – Garbage Detection (`garbage`)
- **Raw & EXIF Alignment Audit (`data/raw/garbage/extracted/TACO/data/annotations.json`):**
  - `1,500` raw images across `15` batches, `4,784` annotations, `60` categories (`0` missing raw images).
  - **EXIF Orientation Check:** `575` of `1,500` images (`38.3%`) have non-default EXIF orientation tags (`6`: 558, `3`: 13, `8`: 4; plus `1`: 917, `0`: 8). Direct verification confirms **`560` transposed-dimension images match `ImageOps.exif_transpose()` (`COCO_matches_TRANSPOSED = 560`, `COCO_matches_RAW = 0`)**. Thus Ultralytics/PIL-EXIF-aware loaders align properly with the converted YOLO labels, though raw `Image.open` without `exif_transpose` would misalign `575` images.
- **Processed YOLO Audit (`data/processed/garbage/`):**
  - **Total images / labels:** `1,500` image-label pairs, `4,784` boxes, `60` declared classes (`nc: 60`).
  - **Missing / Orphan / Corrupt:** `0` missing labels, `0` orphan labels, `0` corrupted images, `0` empty label files, `0` within-split exact duplicates.
  - **YOLO Bounding Box Issues Found:**
    - **`7` out-of-bounds boxes in `train`:** Boxes whose edges (`xc ± bw/2` or `yc ± bh/2`) exceed `[0.0, 1.0]` slightly (by up to `0.0028` / `0.28%`), e.g.:
      - `batch_10_000008_id109.txt` (class `36`): `yc=0.051125, bh=0.10275` (`ymin = -0.00025`)
      - `batch_14_000048_id549.txt` (class `5`): `yc=0.433333, bh=0.872222` (`ymin = -0.002778`)
      - Also `batch_10_000011_id112.txt`, `batch_11_000008_id209.txt`, `batch_11_000077_id278.txt`, `batch_13_000056_id457.txt`, `batch_15_000078_id679.txt`.
      - *Root Cause:* `prepare_datasets.py` clamped `(xc, yc, nw, nh)` independently instead of clamping `[x1, y1, x2, y2]` to `[0, width]` and `[0, height]` first.
    - **`2` tiny boxes (`width` or `height < 0.002`)** in `train`.
  - **Class Imbalance & Missing Split Classes (Severe):**
    - **`1` zero-instance class across entire dataset:** `Plastified paper bag` (`0` annotations in `train`, `val`, and `test`).
    - **Imbalance Ratio (`max / min` non-zero):** **`667.0 : 1`** (`Cigarette: 667`, `Unlabeled litter: 517`, `Plastic film: 451` vs `Carded blister pack: 1`, `Battery: 2`, `Other plastic cup: 2`, `Pizza box: 3`, `Polypropylene bag: 3`).
    - **`12` classes have `0` instances in `val`** (`Battery`, `Carded blister pack`, `Toilet tube`, `Pizza box`, `Glass cup`, `Other plastic cup`, `Magazine paper`, `Plastified paper bag`, `Six pack rings`, `Polypropylene bag`, `Shoe`, `Paper straw`).
    - **`9` classes have `0` instances in `test`** (`Carded blister pack`, `Pizza box`, `Other plastic cup`, `Food waste`, `Plastified paper bag`, `Polypropylene bag`, `Tupperware`, `Other plastic container`, `Paper straw`).
  - **Split Counts:** `train: 1,052` (`70.1%`, `3,403` boxes), `val: 220` (`14.7%`, `764` boxes), `test: 228` (`15.2%`, `617` boxes).
  - **Data Leakage Check:**
    - Cross-split exact SHA-256 hash overlap: **`0`**
    - Cross-split filename stem overlap: **`0`**
    - Cross-split perceptual dHash overlap (`<= 4`): **`0`**
- **Exact Issues & Recommended Fixes:**
  1. *Fix 1 (Box Clamping):* Update `prepare_datasets.py` to clamp `[bx, by, bx + bw, by + bh]` inside `[0, meta_w]` and `[0, meta_h]` before computing normalized `(xc, yc, nw, nh)`, eliminating all `7` out-of-bounds boxes.
  2. *Fix 2 (EXIF Baking):* Optionally save EXIF-baked pixels in `processed/garbage/` (instead of hardlinking raw EXIF-tagged JPEGs) if any non-EXIF-aware pipeline component will read them.
  3. *Fix 3 (Class Consolidation):* Map the `60` fine-grained TACO classes into consolidated supercategories (using `data/processed/garbage/supercategory_map.json` or `6–10` CivicLens waste classes) and remove `Plastified paper bag` (0 instances) so every class has sufficient train/val/test samples.

---

### 3.3 Water Leakage Detection (`water_leakage`)
- **Findings:**
  - `data/raw/water_leakage/` and `data/processed/water_leakage/` contain only `.gitkeep` (`0` images, `0` labels, no `data.yaml`).
  - `data/metadata/download_log.json` records `status = "auth_required"` for `https://universe.roboflow.com/water-leakage-detection/water-leakage/dataset/1`.
- **Exact Issue & Recommended Fix:**
  - *Issue:* Requires personal Roboflow API key (`ROBOFLOW_API_KEY`).
  - *Fix:* Export/set `ROBOFLOW_API_KEY` from https://app.roboflow.com/settings/api and run `download_datasets.py`, `prepare_datasets.py`, and `validate_datasets.py` for `--datasets water_leakage`.

---

### 3.4 NYC 311 Complaints (`complaints`)
- **Raw & Processed Counts:**
  - Raw (`nyc_311_raw.csv`): `24,000` fetched records (`24,000` unique `unique_key`s), `441` near-exact content duplicates removed during preparation.
  - Processed: **`23,559` unique records** (`train: 16,491` [70.0%], `val: 3,534` [15.0%], `test: 3,534` [15.0%]), saved in both `.csv` and `.jsonl`.
  - Cross-split `unique_key` overlap: **`0`**.
  - `is_synthetic == True` rows: **`0`** (all verified real NYC Open Data records).
- **Class Balance:**
  - `complaint_type` (`12` classes): `1,755` (`UNSANITARY CONDITION`) to `2,000` (`Damaged Tree`, `Illegal Dumping`, `Missed Collection`, `Sidewalk Condition`, `WATER LEAK`) → **Imbalance Ratio: `1.14 : 1`** (very balanced).
  - `civic_category` (`4` classes): `garbage_sanitation` (`7,754`), `water_leakage` (`5,991`), `street_infrastructure` (`5,829`), `road_damage` (`3,985`) → **Imbalance Ratio: `1.95 : 1`**.
- **Missing Field Analysis (Nulls across `23,559` processed records):**
  - **Core fields (`0` nulls):** `unique_key`, `created_date`, `agency`, `agency_name`, `complaint_type`, `descriptor`, `borough`, `status`, `civic_category`, `is_synthetic`, `data_source`.
  - **Optional geo/meta fields with nulls:**
    - `location_type`: `8,931` nulls (`37.9%`)
    - `closed_date`: `7,264` nulls (`30.8%` — expected for open/in-progress tickets)
    - `incident_address` / `street_name`: `3,799` / `3,800` nulls (`16.1%`)
    - `city`: `1,280` nulls (`5.4%`)
    - `latitude` / `longitude`: `993` nulls (`4.2%`)
    - `incident_zip`: `258` nulls (`1.1%`)
- **Exact Issues & Recommended Fixes:**
  1. *Issue:* NYC 311 records contain structured categorical fields (`complaint_type`, `descriptor`, `location_type`) rather than free-text citizen descriptions, and reflect NYC agencies/streets rather than Pune/Maharashtra.
  2. *Fix:* Use NYC 311 for initial structured triage/routing & SLA analytics; collect verified Pune/PMC complaints in `data/custom/complaints/` (and optional labeled multilingual synthetic benchmarks in `data/synthetic/complaints/`) before training citizen free-text NLP classifiers.

---

### 3.5 Custom & Synthetic Folders (`data/custom/`, `data/synthetic/`)
- `data/custom/` contains only folder scaffolding, `README.md`, and `pune_complaints_template.csv` (`0` data rows, `0` images).
- `data/synthetic/complaints/` contains only `README.md` (`0` records).
- Zero synthetic or fabricated samples were mixed into real datasets.

---

## 4. License & Attribution Audit

| Dataset | Metadata Recorded | License Details & Observations |
|---|---|---|
| **RDD2022** | `licenses.md` & `dataset_sources.json` | **CC BY-SA 4.0** (per `sekilab/RoadDamageDetector` repository; note Figshare API returned `license: None` in JSON metadata, so `licenses.md` preserves the official repo's CC BY-SA 4.0 and paper citations). |
| **TACO** | `licenses.md`, `dataset_sources.json`, `TACO/LICENSE`, `annotations.json` | Zenodo record `3587843` specifies **CC BY 4.0**; `TACO/LICENSE` specifies **MIT** for the TACO codebase; `annotations.json` per-image metadata contains `466` images marked **`ODBL (c) OpenLitterMap & Contributors`**, `319` marked **`CC`**, and `715` **`None`**. *(Audit note: respect ODbL share-alike / attribution terms for those 466 images alongside CC BY 4.0.)* |
| **Water Leakage** | `licenses.md` & `dataset_sources.json` | Placeholder attribution recorded; exact Roboflow project license (`README.roboflow.txt`) will be verified upon authenticated download. |
| **NYC 311** | `licenses.md` & `dataset_sources.json` | **NYC Open Data Terms of Use** (public government open data; attribution to City of New York). |

---

## 5. Final Readiness Status by Dataset

1. **RDD2022 (`road_damage`):** **READY** *(6-country subset: India, Japan, United States, Czech, China_Drone, China_MotorBike; 0 corruptions, 0 leakage, 0 invalid boxes; note Norway excluded & 2,894 non-canonical-only XMLs treated as background).*
2. **TACO (`garbage`):** **NOT READY** *(raw 60-class version retained as historical audit reference; superseded by `garbage_fixed`).*
3. **TACO Fixed (`garbage_fixed`):** **READY** *(10 consolidated classes, all 7 OOB boxes clamped, `Plastified paper bag` [0 instances] removed & documented in `garbage_class_mapping.json`, train-only oversampling, 0 leakage).*
4. **Water Leakage Detection (`water_leakage`):** **READY** *(3,435 images, 6,294 boxes, CC BY 4.0, 2,783 dHash clusters split leak-free with 0 errors).*
5. **NYC 311 (`complaints`):** **READY** *(For structured complaint categorization & routing baselines; requires Pune field/free-text data for local NLP generalization).*
6. **Custom Pune/Maharashtra (`custom/`) & Synthetic (`synthetic/`):** **NOT READY** *(Scaffolding only; 0 samples collected).*
