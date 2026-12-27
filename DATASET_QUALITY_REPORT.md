# CivicLens AI — Dataset Quality Report (Resolution, Blur, Brightness, EXIF & Noise)

**Scope:** Per-image signal and geometric quality metrics computed across all `35,158` images (`garbage_fixed`: `1,500`, `road_damage`: `30,223`, `water_leakage`: `3,435`). Blur variance (`Laplacian` variance) and brightness (`mean uint8`) are normalized at max width `640 px` for fair cross-dataset comparison.

---

## 1. Signal Quality & Resolution Distribution by Split

| Dataset & Split | Images | Corrupt | EXIF Orientation Mismatch | Resolution W `[min / med / max]` | Resolution H `[min / med / max]` | Blur Var `[P5 / Med / P95]` | Blurry (`<30`) | Dark (`<55`) | Bright (`>205`) | Empty `.txt` (`%`) |
|---|---:|---:|---:|---|---|---|---:|---:|---:|---:|
| **`garbage_fixed` train** | `1,051` | `0` | `389` | `842 / 2815 / 6000` | `474 / 3264 / 5312` | `229.4 / 2877.1 / 10488.0` | `0` | `15` | `1` | `0` (`0.0%`) |
| **`garbage_fixed` val** | `224` | `0` | `87` | `1200 / 2448 / 6000` | `960 / 3264 / 5312` | `260.7 / 2729.3 / 9574.0` | `1` | `1` | `0` | `0` (`0.0%`) |
| **`garbage_fixed` test** | `225` | `0` | `84` | `1200 / 2624 / 6000` | `1408 / 3264 / 5312` | `261.5 / 2417.1 / 11283.3` | `0` | `7` | `0` | `0` (`0.0%`) |
| **`road_damage` train** | `21,634` | `0` | `0` | `512 / 600 / 1080` | `512 / 600 / 1080` | `92.4 / 2159.0 / 6569.8` | `134` | `31` | `0` | **`6,750` (`31.2%`)** |
| **`road_damage` val** | `4,356` | `0` | `0` | `512 / 600 / 1080` | `512 / 600 / 1080` | `74.2 / 2242.5 / 6568.3` | `60` | `4` | `0` | **`1,325` (`30.4%`)** |
| **`road_damage` test** | `4,233` | `0` | `0` | `512 / 600 / 1080` | `512 / 600 / 1080` | `95.6 / 2329.6 / 6348.6` | `28` | `4` | `0` | **`1,296` (`30.6%`)** |
| **`water_leakage` train** | `2,487` | `0` | `0` | `640 / 640 / 640` | `640 / 640 / 640` | `46.7 / 215.0 / 745.8` | `42` | `86` | `61` | `0` (`0.0%`) |
| **`water_leakage` val** | `491` | `0` | `0` | `640 / 640 / 640` | `640 / 640 / 640` | `41.9 / 205.1 / 731.1` | `9` | `14` | `16` | `0` (`0.0%`) |
| **`water_leakage` test** | `457` | `0` | `0` | `640 / 640 / 640` | `640 / 640 / 640` | `42.4 / 224.2 / 747.8` | `17` | `10` | `14` | `0` (`0.0%`) |

---

## 2. Scale Extinction Analysis (`< 0.25%` Box Area & `< 16×16 px` at `640px`)

| Dataset | Split | Total Boxes | Boxes `< 0.25%` Frame Area | Boxes `< 16×16 px` when Resized to `640px` | Impact on YOLO11 Neck / P3 Stride-8 Head |
|---|---|---:|---:|---:|---|
| **`garbage_fixed`** | `train` | `3,292` | **`1,434` (`43.56%`)** | **`1,188` (`36.09%`)** | Smallest stride (`P3 = stride 8`) creates `8px` grid cells; `<16px` boxes span `<= 2×2` grid cells -> severe feature loss. |
| **`garbage_fixed`** | `val` | `734` | **`341` (`46.46%`)** | **`299` (`40.74%`)** | Nearly half of validation targets vanish at `640px`. |
| **`garbage_fixed`** | `test` | `758` | **`386` (`50.92%`)** | **`346` (`45.65%`)** | Over half of test boxes fall below the reliable `P3` detection floor. |
| **`road_damage`** | `test` | `6,199` | `334` (`5.39%`) | `127` (`2.05%`) | Concentrates in `D40` (`18.96%` `<0.25%` test, `21.39%` train) + thin hairline `D00/D10` boxes (`aspect > 20`). |
| **`water_leakage`** | `test` | `884` | `13` (`1.47%`) | `10` (`1.13%`) | `98.5%` of targets are large, clean regions (`median = 12.26%` area). |

---

## 3. Flagged Image & Annotation Examples (Confirmed Disk Paths)

### Blurry / Degraded / Dark Examples
- **Garbage blurry/dark:**
  - `data/processed/garbage_fixed/val/images/batch_12_000065_id366.jpg` *(lowest blur score, plastic in reflection)*
  - `data/processed/garbage_fixed/test/images/batch_7_000031_id1199.jpg` *(blurry + dark)*
  - `data/processed/garbage_fixed/train/images/batch_3_IMG_4916_id841.jpg`
- **Road Damage blurry (`222` `< 30` var frames — predominantly India dashcams):**
  - `data/processed/road_damage/train/images/India_India_006523.jpg` *(heavy windshield defocus blur)*
  - `data/processed/road_damage/test/images/India_India_004677.jpg` *(out-of-focus dashcam motion blur)*
  - `data/processed/road_damage/val/images/India_India_001886.jpg`
- **Road Damage Empty-Label India Glare Samples:**
  - `data/processed/road_damage/test/images/India_India_000036.jpg` & `India_India_000074.jpg` *(strong dashboard glare across lower road plane, `0` boxes)*
- **Water Leakage synthetic/stock/watermarked noise:**
  - `data/processed/water_leakage/train/images/train_istockphoto-1310324509-612x612_jpg.rf.95f3ee9b6b547eb4f5da86fdfb3ee7ca.jpg` *(studio cyan splash)*
  - `data/processed/water_leakage/train/images/test_images-9-_jpeg_jpg.rf.45318a65ab4c6bd4326afcb53103c6ab.jpg` *(white-background `shutterstock-1727314222` clipart)*
  - `data/processed/water_leakage/train/images/valid_download-1-_jpeg_jpg.rf...` & `val/images/train_images-5-_jpeg_jpg.rf...` (`dreamstime` / `shutterstock` watermarks)

### Duplicate & Cross-Split Near-Duplicate Examples (`dhash <= 4`)
- **Garbage (In-split only, `0` cross-split):**
  - `dhash=0`: `data/processed/garbage_fixed/train/images/batch_7_000000_id1173.jpg` ↔ `batch_8_000005_id1305.jpg`
  - `dhash=1`: `data/processed/garbage_fixed/train/images/batch_6_000019_id1157.jpg` ↔ `batch_6_000047_id1131.jpg`
- **Road Damage (`179` cross-split pairs):**
  - `dhash=2`: `train/images/China_Drone_China_Drone_000514.jpg` ↔ `test/images/China_Drone_China_Drone_002025.jpg`
  - `dhash=2`: `train/images/China_Drone_China_Drone_000537.jpg` ↔ `test/images/China_Drone_China_Drone_001150.jpg`
  - `dhash=3`: `train/images/India_India_007654.jpg` ↔ `test/images/India_India_009467.jpg`
- **Water Leakage (`34` cross-split `dhash<=4` pairs + `237` shared video/image stems):**
  - `dhash=2`: `val/images/train_images-21-_jpeg_jpg.rf.3eaa252a5685b545ec55901532f913ab.jpg` ↔ `test/images/train_WhatsApp-Video-2023-07-13-at-15_03_34_mp4-5_jpg.rf.1222d4073118770da278ca6f52a9c933.jpg`
  - `dhash=2`: `train/images/valid_images-5-_jpeg_jpg.rf.f352d6eaf4e4ca8ccfe899d69658c6c1.jpg` ↔ `test/images/train_images-5-_jpeg_jpg.rf.54601a33946fd2bc30b1fb8f88e90d72.jpg`

### EXIF Orientation Note
- `560` of `1,500` `garbage_fixed` photos store pixel arrays unrotated with EXIF `Orientation=6` (`389` train / `87` val / `84` test, e.g., `batch_11_000029_id230.jpg`). Visual inspection confirms normalized YOLO coordinates were generated **after** EXIF rotation — any loader MUST apply `ImageOps.exif_transpose` (which Ultralytics and `CivicLensPredictor` both perform cleanly). Raw `PIL.Image.size` without transpose would disagree with boxes!
