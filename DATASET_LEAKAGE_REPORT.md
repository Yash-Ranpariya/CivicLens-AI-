# CivicLens AI — Pairwise Dataset Split Leakage Report (Phase 4)

**Methods Applied (Read-Only):**
1. **Exact File Leakage:** Byte-for-byte `SHA256` hash across `train`, `val`, and `test`.
2. **Perceptual Near-Duplicate Leakage:** 64-bit grayscale `dHash` Hamming distance `<= 4` (using 4×16-bit LSH pigeonhole buckets so every pair at `dist <= 3` and nearly all `dist = 4` pairs are caught deterministically).
3. **Source / Video-Stem Group Overlap:** Base filename stem matching (`_mp4-<frame>` and Roboflow `.rf.<hash>` stripped) to detect pre-split augmented or video-burst frames landing across splits.

---

## 1. Pairwise Leakage Summary Matrix

| Dataset | Exact `SHA256` (`train–val` / `train–test` / `val–test`) | Within-Split `dHash <= 4` (`train` / `val` / `test`) | Cross-Split `dHash <= 4`: **`train–val`** | Cross-Split `dHash <= 4`: **`train–test`** | Cross-Split `dHash <= 4`: **`val–test`** | Cross-Split Source/Video Groups (`train–val` / `train–test` / `val–test`) | Leakage Verdict |
|---|---|---|---|---|---|---|---|
| **`garbage_fixed`** (`1,500` imgs) | `0` / `0` / `0` | `4` / `0` / `1` | **`0`** | **`0`** | **`0`** | `0` / `0` / `0` | **CLEAN (Zero Leakage)** |
| **`road_damage`** (`30,223` imgs) | `0` / `0` / `0` | `3,157` / `594` / `80` | **`100`** | **`66`** | **`6`** *(total `172`)* | `0` exact stems | **MODERATE SEQUENCE LEAKAGE** |
| **`water_leakage`** (`3,435` imgs) | `0` / `0` / `0` | `347` / `75` / `32` | **`12`** | **`18`** | **`4`** *(total `34`)* | **`100` / `98` / `83`** *(`237` unique groups crossing)* | **SEVERE SOURCE/FRAME LEAKAGE** |

---

## 2. Confirmed Cross-Split Leakage Examples (Disk Evidence)

### 2.1 Road Damage (`172` cross-split sequential frame pairs)
Official RDD2022 captures continuous road passes from UAVs, motorbikes, and dashcams, then splits at the individual frame level rather than by road corridor:
- **`train–val` (`100` pairs):**
  - `data/processed/road_damage/train/images/China_Drone_China_Drone_000966.jpg` ↔ `val/images/China_Drone_China_Drone_002397.jpg` (`dHash dist = 4` — overlapping overhead tree & lane stripe; verified visually in [cross_split_near_duplicate_pairs.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/diagnostics/cross_split_near_duplicate_pairs.jpg))
  - `train/images/China_MotorBike_China_MotorBike_000967.jpg` ↔ `val/images/China_MotorBike_China_MotorBike_000789.jpg` (`dHash dist = 3`)
  - `train/images/India_India_004870.jpg` ↔ `val/images/India_India_004105.jpg` (`dHash dist = 4`)
- **`train–test` (`66` pairs):**
  - `train/images/China_Drone_China_Drone_000514.jpg` ↔ `test/images/China_Drone_China_Drone_002025.jpg` (`dHash dist = 2`)
  - `train/images/India_India_007654.jpg` ↔ `test/images/India_India_009467.jpg` (`dHash dist = 3`)
  - `train/images/China_Drone_China_Drone_001943.jpg` ↔ `test/images/China_Drone_China_Drone_001972.jpg` (`dHash dist = 4`)
- **`val–test` (`6` pairs):**
  - `val/images/China_Drone_China_Drone_000450.jpg` ↔ `test/images/China_Drone_China_Drone_000684.jpg` (`dHash dist = 3`)
  - `val/images/United_States_United_States_004080.jpg` ↔ `test/images/United_States_United_States_002746.jpg` (`dHash dist = 3`)

### 2.2 Water Leakage (`237` source groups & `34` `dhash <= 4` pairs crossing splits)
Roboflow v1 (`dataset/1`) pre-augmented images (including 90°/270° rotations, flips, and mosaics that change raw `dHash` while keeping identical pixels) and split `.mp4` frames across all three sets:
- **`train–test` (`98` shared source groups, `18` `dhash <= 4`):**
  - `train/images/test_333_mp4-20_jpg.rf.89fb42f082e4c5d1a03fa8d6a50ea203.jpg` ↔ `test/images/train_images-8-_jpeg_jpg.rf.a4d8c8740ace0e31b5ff8bd07ee4a654.jpg` (`dHash dist = 3`)
  - `train/images/valid_images-5-_jpeg_jpg.rf.f352d6eaf4e4ca8ccfe899d69658c6c1.jpg` ↔ `test/images/train_images-5-_jpeg_jpg.rf.54601a33946fd2bc30b1fb8f88e90d72.jpg` (`dHash dist = 2`)
  - Same video prefix `74_mp4`, `90_mp4`, `333_mp4`, `WhatsApp-Video-2023-07-13-at-15_03_34_mp4` appear in BOTH `train` and `test` (verified visually in `D:\civiclens_runs\water_yolo11s_v2_final_test\val_batch0_pred.jpg`, showing identical tabletop and motorbike puddle clips).
- **`train–val` (`100` shared source groups, `12` `dhash <= 4`):**
  - `train/images/test_74_mp4-8_jpg.rf.7a9c0b27c5785d63b1504dba525b3b24.jpg` ↔ `val/images/train_74_mp4-8_jpg.rf.515d684e4f7ea890722c34540bf26a4d.jpg` (`dHash dist = 3`)
- **`val–test` (`83` shared source groups, `4` `dhash <= 4`):**
  - `val/images/train_images-21-_jpeg_jpg.rf.3eaa252a5685b545ec55901532f913ab.jpg` ↔ `test/images/train_WhatsApp-Video-2023-07-13-at-15_03_34_mp4-5_jpg.rf.1222d4073118770da278ca6f52a9c933.jpg` (`dHash dist = 2`)

### 2.3 Garbage (`garbage_fixed`) — Clean Split Isolation (`0` Cross-Split Leaks)
`0` exact `SHA256`, `0` cross-split `dHash <= 4`, `0` shared stems across `train`/`val`/`test`. Only `5` in-split near-duplicates exist (`4` inside `train`, e.g., `batch_7_000000_id1173.jpg` ↔ `batch_8_000005_id1305.jpg` with `dhash=0`; `1` inside `test`: `batch_6_000069_id1110.jpg` ↔ `batch_6_000100_id1081.jpg` with `dhash=3`). Note: `train_oversampled.txt` intentionally repeats `151` `train` images `2×` inside `train` only, never touching `val` or `test`.
