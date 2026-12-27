# CivicLens AI — `pothole_v2` Cleaning, De-Leaking & Balancing Report

**Created:** 2026-12-24  
**Builder Script:** [scripts/build_v2_datasets.py](file:///c:/Users/yashr/Downloads/civil/scripts/build_v2_datasets.py) (`--dataset pothole_v2`)  
**Manifest / Transformation Backup Log:** [data/metadata/pothole_v2_manifest.json](file:///c:/Users/yashr/Downloads/civil/data/metadata/pothole_v2_manifest.json)  
**Source Preserved Untouched:** `data/raw/road_damage/` and `data/processed/road_damage/` (`0` files modified or deleted)  
**Storage Path:** `D:\civiclens_datasets\pothole_v2` exposed cleanly at `data/processed/pothole_v2` (`data/processed/pothole_v2/data.yaml`)

---

## 1. Transformations Applied (`road_damage` → `pothole_v2`)

1. **Test Split Preserved Byte-for-Byte Identical (`4,233` images / `6,199` boxes):**
   - Copied `road_damage/test/` verbatim and verified **`4,233 / 4,233` exact `SHA256` matches** on images and `.txt` labels (leaving legacy `test` annotations intact for apples-to-apples future evaluation).
2. **Validation Split Preserved Cleanly (`4,356` images / `6,403` boxes):**
   - Preserved all `4,356` validation images and `6,403` boxes with `[0.0, 1.0]` coordinate clamping check (`0` duplicate boxes present in `val`).
3. **Zero Cross-Split Leakage Cleanup (`-139` leaking `train` frames removed without altering `val`/`test`):**
   - Removed **`132`** sequential `train` frames within `dHash <= 4` of `val`/`test` during LSH pass (e.g., `China_Drone_China_Drone_000966.jpg`, `000514.jpg`), plus **`7`** additional `dist <= 4` cross-split matches caught via exact bitwise vectorized `dHash` verification (`China_Drone_000715`, `001523`, `002315`, `India_007670`, `008285`, `India_008285__d40aug`, `India_009415__d40aug`), achieving **`0` cross-split `dHash <= 4` pairs between `train↔val` and `train↔test`**.
4. **Image Quality & Deduplication Cleanup (`train` ONLY):**
   - **Severe Motion/Defocus Blur Dropped (`-127` images):** Excluded `train` dashcam frames below `Laplacian variance < 30` (e.g., `China_Drone_China_Drone_000029.jpg`, `India_India_006523.jpg`).
   - **Intra-Train Burst Deduplication (`-200` images):** Dropped consecutive `dHash <= 2` burst frames inside `train`, keeping `D40`-rich and sharpest shots first (e.g., `India_India_003535.jpg`).
   - **Same-Class Duplicate Boxes Deduplicated (`3` boxes removed):** Removed `3` stacked `IoU >= 0.85` duplicate boxes inside `train` (`China_Drone_China_Drone_000599.jpg` `D10` `IoU=0.938`, `Japan_Japan_007903.jpg` `D40` `IoU=0.865`, `United_States_United_States_003216.jpg` `D10` `IoU=0.859`).
   - **Extreme Hairline Crack Stabilization (`5` boxes):** Padded `aspect > 25` slivers to minimum normalized dimension `0.015` (`>= 9.6 px` at `640px`).
5. **Rebalanced Excessive Empty-Background Ratio (`31.20%` → `10.51%`):**
   - Curated **`1,976` sharp, non-glare empty-background frames** (`Laplacian >= 60`, `65 <= brightness <= 185`, balanced round-robin across countries) instead of `6,750` (`31.2%`) mixed/glare negatives — trimming **`4,666` excess or glare-heavy empty frames** from `train`.
6. **Targeted `D40` Pothole Balancing Augmentation (`+2,297` net sharp `D40` augmented frames):**
   - Added horizontally flipped + mild contrast/brightness variations (`xc -> 1.0 - xc`) specifically for sharp eye-level `D40` pothole scenes (`India`, `Japan`, `Czech`, `China_MotorBike`, `Laplacian >= 60`), nearly doubling `D40` training boxes from `4,417` → **`8,434`**!

---

## 2. Class Distribution Before vs. After (`pothole_v2`)

| Class | Meaning | `road_damage` `train` Boxes (`Share`) | **`pothole_v2` `train` Boxes (`Share`)** | `pothole_v2` `train` Imgs | `val` Boxes | `test` Boxes *(Untouched)* |
|---|---|---:|---:|---:|---:|---:|
| `D00` | Longitudinal Crack | `12,425` (`39.86%`) | `12,755` (`34.49%`) | `8,095` | `2,508` | `2,510` |
| `D10` | Transverse Crack | `7,075` (`22.70%`) | `7,264` (`19.64%`) | `4,791` | `1,568` | `1,456` |
| `D20` | Alligator Crack | `7,254` (`23.27%`) | `8,526` (`23.06%`) | `6,743` | `1,468` | `1,426` |
| **`D40`** | **Pothole** | **`4,417` (`14.17%`)** | **`8,434` (`22.81%`, `+90.9%`)** | **`4,744`** *(vs `2,504`)* | `859` | `807` |
| **Total** | **`4` classes** | `31,171` (`21,634` imgs) | **`36,979` (`18,801` imgs)** | `18,801` *(10.51% empty)* | `6,403` | `6,199` |

- **Class Imbalance Ratio (`max / min` boxes in `train`):** Reduced from **`2.81×` → `1.76×`**.
- **Visual Verification:** Side-by-side deduplication (`Japan_007903`, `United_States_003216`) and `D40` flip/contrast augmentation (`India_003565`) verified at [reports/v2_comparison/pothole_v2_before_after.jpg](file:///c:/Users/yashr/Downloads/civil/reports/v2_comparison/pothole_v2_before_after.jpg).
