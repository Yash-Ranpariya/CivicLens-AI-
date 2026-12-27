# CivicLens AI — `v2` Dataset Validation Report

**Validation Executed:** 2026-12-25 via independent validator [scripts/validate_v2_datasets.py](file:///c:/Users/yashr/Downloads/civil/scripts/validate_v2_datasets.py)  
**Verified Configs:** `data/processed/garbage_v2/data.yaml` and `data/processed/pothole_v2/data.yaml`

---

## 1. Automated Integrity & Leakage Gate Results

| Validation Gate | `garbage_v2` | `pothole_v2` | Status |
|---|---|---|---|
| **Ultralytics `check_det_dataset(data.yaml)`** | Passed (`nc=10`, all paths valid) | Passed (`nc=4`, all paths valid) | **PASS** |
| **Total Images (`train / val / test`)** | `3,814` / `224` / `225` (`4,263`) | `18,801` / `4,356` / `4,233` (`27,390`) | **PASS** |
| **Total Boxes (`train / val / test`)** | `10,157` / `734` / `758` (`11,649`) | `36,979` / `6,403` / `6,199` (`49,581`) | **PASS** |
| **Corrupt Images (`PIL.verify` + `cv2.imdecode`)** | `0` / `0` / `0` | `0` / `0` / `0` | **PASS** |
| **Missing Labels / Orphan Labels** | `0` / `0` | `0` / `0` | **PASS** |
| **Invalid Class IDs / Out-of-Bounds / Zero-Area** | `0` / `0` / `0` | `0` / `0` / `0` | **PASS** |
| **Same-Class Duplicate Boxes (`IoU >= 0.85` in `train`/`val`)** | `0` | `0` | **PASS** |
| **All Classes Present in Every Split** | `10/10` (`train`, `val`, `test`) | `4/4` (`train`, `val`, `test`) | **PASS** |
| **Cross-Split `SHA256` Leakage** | `0` | `0` | **PASS** |
| **Cross-Split Exact Bitwise `dHash <= 4` (`train–val`, `train–test`)** | `0` | `0` | **PASS** |
| **Original `test` Split Exact `SHA256` Integrity** | **`225 / 225`** exact image+label matches | **`4,233 / 4,233`** exact image+label matches | **PASS** |
| **Original Raw & v1 Files Untouched (`git status`)** | Unmodified (`0` edits) | Unmodified (`0` edits) | **PASS** |

---

## 2. Visual Comparison Grids Generated (`reports/v2_comparison/`)

1. [reports/v2_comparison/garbage_v2_before_after.jpg](file:///c:/Users/yashr/Downloads/civil/reports/v2_comparison/garbage_v2_before_after.jpg) — Shows original full frame (`batch_12_000062_id363.jpg`) vs overlapping `q00`/`q10` small-object tiles (`13` and `14` tightly aligned boxes) and flipped+jittered minority frame.
2. [reports/v2_comparison/pothole_v2_before_after.jpg](file:///c:/Users/yashr/Downloads/civil/reports/v2_comparison/pothole_v2_before_after.jpg) — Shows same-class duplicate box cleanup (`Japan_007903`, `United_States_003216`) and `D40` pothole flip/contrast augmentation (`India_003565`) with pixel-accurate alignment.

---

## 3. Approval Readiness Verdict

- **`garbage_v2`:** **`READY FOR TRAINING`** *(awaiting user approval before starting training)*
- **`pothole_v2`:** **`READY FOR TRAINING`** *(awaiting user approval before starting training)*

*Note on Known Structural Constraints (Preserved Intentionally Without Falsifying `test`):** `garbage_v2/test` keeps all `53` `glass` shards inside the `1` original `test` photo untouched because rule `"Never modify the original test dataset"` strictly forbids changing `test`. Once trained and evaluated against the legacy `test` benchmark for comparison, future external municipal field testing should supplement `data/custom/garbage/` with varied glass bottle scenes.*
