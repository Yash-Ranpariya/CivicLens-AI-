# CivicLens AI — Dataset Collection, Preparation & Validation Report

Generated: `2026-12-22T07:13:00Z`  
Workspace: `c:\Users\yashr\Downloads\civil`  
Model Training Status: **Not started** (deferred per project instructions until dataset setup & validation are verified)

---

## 1. Executive Summary

| Dataset | Status | Raw Size | Processed Size | Records / Images | Splits (Train / Val / Test) | Validation |
|---|---|---:|---:|---:|---:|---|
| **RDD2022 – Road Damage** | Partial subset (6/7 countries) | 5.08 GiB (`5,457,359,317` B) | 2.10 GiB (`2,257,674,678` B) | 30,223 deduplicated labeled images + 6,995 raw unlabeled test images | `21,634` / `4,356` / `4,233` | **PASSED** (0 errors, 0 leakage) |
| **TACO – Garbage Detection** | Complete (MD5 verified) | 5.09 GiB (`5,466,473,629` B) | 2.44 GiB (`2,617,634,437` B) | 1,500 images, 4,784 bounding boxes | `1,052` / `220` / `228` | **PASSED** (0 errors, 0 leakage) |
| **Water Leakage Detection** | **Auth required (missing)** | 0 B | 0 B | 0 | 0 / 0 / 0 | **MISSING** (`ROBOFLOW_API_KEY` needed) |
| **NYC 311 Civic Complaints** | Complete (filtered sample) | 17.85 MiB (`18,718,898` B) | 18.75 MiB (`19,658,123` B) | 24,000 fetched → 23,559 unique records | `16,491` / `3,534` / `3,534` | **PASSED** (0 errors, 0 leakage) |

> **Storage Note:** Processed YOLO image splits use NTFS hardlinks (`os.link`) to `data/raw/` on `C:\` so `data/processed/` avoids duplicating ~4.5 GB of image data on disk while remaining directory-independent.

---

## 2. Detailed Dataset Breakdown

### 2.1 RDD2022 – Road Damage
- **Requested URL:** `https://bigdatacup.s3.ap-northeast-1.amazonaws.com/2022/CRDDC2022/RDD2022/RDD2022.zip` (**HTTP 403 Forbidden / AccessDenied**)
- **Official Source & Fallback Used:**
  - Repository: https://github.com/sekilab/RoadDamageDetector
  - CRDDC 2022 Data Page: https://crddc2022.sekilab.global/data/
  - Official Figshare Article: https://figshare.com/articles/dataset/RDD2022_-_The_multi-national_Road_Damage_Dataset_released_through_CRDDC_2022/21431547 (`13,264,172,619` bytes full archive, MD5 `b62bd51d2ffcfaa76c60f234f0cc2bb3`)
- **Downloaded Countries (CRC32 verified via HTTP Range):**
  - `Japan`: 10,506 labeled images (`Japan.zip`, `1,072,598,857` B)
  - `India`: 7,706 labeled images (`India.zip`, `526,709,145` B)
  - `United_States`: 4,805 labeled images (`United_States.zip`, `444,335,958` B)
  - `Czech`: 2,829 labeled images (`Czech.zip`, `257,117,218` B)
  - `China_Drone`: 2,401 labeled images (`China_Drone.zip`, `160,193,541` B)
  - `China_MotorBike`: 1,977 labeled images (`China_MotorBike.zip`, `192,030,116` B)
  - **Excluded:** `Norway` (`Norway.zip`, `10,611,186,814` B / 10.61 GB) was excluded automatically because `C:\` had only `17.47 GB` free (`~25.94 GB` recommended for full archive + extraction).
- **Format & Preparation:**
  - Original format: PASCAL VOC XML (preserved in `data/raw/road_damage/RDD2022/`).
  - Converted format: YOLOv8 (`data/processed/road_damage/data.yaml`).
  - Integrity & deduplication: 30,224 labeled images scanned, `0` corrupted images removed, `1` exact SHA-256 duplicate removed, grouped into `27,178` perceptual dHash clusters so near-duplicates never cross split boundaries.
  - Extra unlabeled challenge images preserved in raw: `6,995` (from country `test/images/` directories, which have no public ground-truth XMLs).
- **Classes & Annotation Counts (43,773 total YOLO boxes across 4 canonical classes):**
  - `0: D00` (Longitudinal Crack) — Train: `12,425` | Val: `2,508` | Test: `2,510` (Total: `17,443`)
  - `1: D10` (Transverse Crack) — Train: `7,075` | Val: `1,568` | Test: `1,456` (Total: `10,099`)
  - `2: D20` (Alligator Crack) — Train: `7,254` | Val: `1,468` | Test: `1,426` (Total: `10,148`)
  - `3: D40` (Pothole) — Train: `4,417` | Val: `859` | Test: `807` (Total: `6,083`)
  - *Note on non-challenge XML labels ignored during YOLO conversion:* `D44` (5,057), `D50` (3,581), `Repair` (1,046), `D43` (793), `D01` (179), `D11` (45), `Block crack` (3), `D0w0` (1) — original XMLs remain untouched in `data/raw/road_damage/` if needed later.
- **Train / Validation / Test Counts:**
  - Train: `21,634` images (`31,171` boxes)
  - Val: `4,356` images (`6,403` boxes)
  - Test: `4,233` images (`6,199` boxes)
- **License & Attribution:** CC BY-SA 4.0 (per `sekilab/RoadDamageDetector`). Cite Arya et al. (2022) & Maeda et al. (2018).

---

### 2.2 TACO – Garbage Detection
- **Source URL:** https://zenodo.org/records/3587843 (`TACO.zip`, `2,719,810,615` bytes, verified MD5: `e9149407d883e21a8d224feef8210920`)
- **Official Repository:** https://github.com/pedropro/TACO
- **Format & Preparation:**
  - Original format: COCO JSON (`annotations.json` preserved in `data/raw/garbage/extracted/data/`).
  - Converted format: YOLOv8 (`data/processed/garbage/data.yaml` + `supercategory_map.json`).
  - Integrity & deduplication: `1,500` images scanned, `0` missing, `0` corrupted, `0` exact duplicates, `1,494` near-duplicate perceptual clusters.
- **Classes & Annotations:**
  - **60 classes** (`0..59`) matching official TACO taxonomy; **4,784 total bounding boxes** (`Train: 3,403`, `Val: 764`, `Test: 617`).
  - Top classes by box count (across splits): `Cigarette` (667), `Unlabeled litter` (517), `Plastic film` (451), `Clear plastic bottle` (285), `Other plastic` (273), `Other plastic wrapper` (260), `Drink can` (229), `Plastic bottle cap` (209), `Plastic straw` (157), `Broken glass` (138), `Glass bottle` (104), `Styrofoam piece` (112). Full per-class breakdown is stored in `data/metadata/dataset_stats.json`.
- **Train / Validation / Test Counts:**
  - Train: `1,052` images (`3,403` boxes)
  - Val: `220` images (`764` boxes)
  - Test: `228` images (`617` boxes)
- **License & Attribution:** CC BY 4.0. Cite Proença, P. F., & Simões, P. (2020), *TACO: Trash Annotations in Context for Litter Detection*, arXiv:2003.06975.

---

### 2.3 Water Leakage Detection
- **Source URL:** https://universe.roboflow.com/water-leakage-detection/water-leakage/dataset/1
- **Status:** **Not Downloaded (`auth_required`)**
- **Details:** Downloading via the official Roboflow Universe Python SDK (`yolov8` export) requires a personal `ROBOFLOW_API_KEY`. No credentials were invented or hardcoded.
- **Validation Status:** `missing` (`data/processed/water_leakage/data.yaml` not found).

---

### 2.4 NYC 311 Complaint Dataset
- **Portal URL:** https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9
- **API Docs / Endpoint:** https://dev.socrata.com/foundry/data.cityofnewyork.us/erm2-nwe9 (`https://data.cityofnewyork.us/resource/erm2-nwe9.json`)
- **Sample Size & Filtering:**
  - Downloaded a manageable, stratified sample of `24,000` records (`created_date >= 2023-01-01`) across 12 civic complaint types (`~2,000` per type) instead of all 23.5M+ rows.
  - Deduplication: `441` duplicate records removed → **`23,559` unique verified records** (`is_synthetic = false`).
- **Civic Category & Complaint Type Distribution (`23,559` records):**
  - `garbage_sanitation` (`7,754`): `Illegal Dumping` (2,000), `Missed Collection` (2,000), `Dirty Condition` (1,999), `UNSANITARY CONDITION` (1,755)
  - `water_leakage` (`5,991`): `WATER LEAK` (2,000), `Water System` (1,998), `Sewer` (1,993)
  - `street_infrastructure` (`5,829`): `Damaged Tree` (2,000), `Traffic Signal Condition` (1,919), `Street Light Condition` (1,910)
  - `road_damage` (`3,985`): `Sidewalk Condition` (2,000), `Street Condition` (1,985)
- **Train / Validation / Test Counts (stratified on `complaint_type`):**
  - Train: `16,491` records (`data/processed/complaints/train.csv`, `train.jsonl`)
  - Val: `3,534` records (`data/processed/complaints/val.csv`, `val.jsonl`)
  - Test: `3,534` records (`data/processed/complaints/test.csv`, `test.jsonl`)
- **File Sizes:** Raw (`nyc_311_raw.json` + `.csv` + manifest): `18,718,898` B (`17.85 MiB`); Processed splits: `19,658,123` B (`18.75 MiB`).
- **License & Attribution:** NYC Open Data Terms of Use (Public Open Government Data — City of New York).

---

## 3. Custom & Synthetic Data Scaffolding

- **`data/custom/`** (Pune / Maharashtra authentic civic data):
  - Subfolders prepared: `road_damage/{images,labels}`, `garbage/{images,labels}`, `water_leakage/{images,labels}`, `complaints/pune_complaints_template.csv`.
  - Contains `0` fabricated images or complaints. See `data/custom/README.md`.
- **`data/synthetic/complaints/`**:
  - Reserved for explicitly labeled synthetic multilingual NLP test cases (`is_synthetic=true`). Currently empty (`README.md` only).

---

## 4. Missing or Failed Downloads & Required Manual Steps

### Missing / Failed Downloads
1. **`https://bigdatacup.s3.ap-northeast-1.amazonaws.com/2022/CRDDC2022/RDD2022/RDD2022.zip`**
   - Failed with **HTTP 403 Forbidden (AccessDenied)**.
   - Handled gracefully using the official `sekilab/RoadDamageDetector` Figshare release (`https://ndownloader.figshare.com/files/38030910`).
   - `Norway.zip` (10.61 GB) was excluded automatically because `C:\` only had `17.47 GB` free.
2. **Water Leakage Detection (`https://universe.roboflow.com/water-leakage-detection/water-leakage/dataset/1`)**
   - Status: **`auth_required`** — Roboflow API key was not provided in the environment.

### Required Manual Steps
1. **Provide your Roboflow API Key to complete `water_leakage`:**
   - Sign in at https://app.roboflow.com/settings/api and copy your private API key.
   - Run:
     ```bash
     set ROBOFLOW_API_KEY=your_actual_api_key
     python scripts/download_datasets.py --datasets water_leakage
     python scripts/prepare_datasets.py --datasets water_leakage
     python scripts/validate_datasets.py
     ```
2. **(Optional) Download `Norway` or Full RDD2022 Archive:**
   - If you also want `Norway.zip` (`10.61 GB`), free at least `15 GB` more space on `C:\` (or move raw storage to `D:\`/`E:\`) and run:
     ```bash
     python scripts/download_datasets.py --datasets road_damage --rdd-mode subset --rdd-countries India Japan United_States Czech China_MotorBike China_Drone Norway
     python scripts/prepare_datasets.py --datasets road_damage
     python scripts/validate_datasets.py
     ```
3. **(Optional) Clean up ZIP archives after verification:**
   - Once you no longer need the raw `.zip` archives on `C:\`, removing `data/raw/garbage/TACO.zip` (`2.53 GiB`) and `data/raw/road_damage/RDD2022/*.zip` (`2.47 GiB`) reclaims ~`5.0 GiB` on `C:\` while keeping all extracted raw files and processed splits intact (note: re-running `download_datasets.py` would re-download deleted archives).
