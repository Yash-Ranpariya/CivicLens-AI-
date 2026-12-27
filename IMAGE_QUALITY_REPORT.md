# CivicLens AI — Image Quality & Visual Annotation Audit Report

**Audit Method:** Read-only full scan of all **`35,158` images** (`1,500` Garbage, `30,223` Road Damage, `3,435` Water Leakage). Brightness (`mean uint8`) and blur (`Laplacian` variance) were computed on `ImageOps.exif_transpose`-normalized frames capped at `640px` max side so metrics remain resolution-comparable across smartphones, dashcams, and UAV imagery.

---

## 1. Signal Quality, Resolution & Partial/Overlapping Box Summary

| Dataset & Split | Images | Corrupt | EXIF Orientation Tags (`!=1`) | Min / Med / Max Width | Low-Res (`<600px`) | Blurry (`Laplacian <30`) | Very Dark (`<55`) | Overexposed (`>205`) | Multi-Object Images (`>=2` boxes) | Overlapping Boxes (`IoU >=0.30` / `>=0.50`) | Border-Clipped Boxes (`<=0.5%` edge) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|---:|
| **`garbage_fixed` train** | `1,051` | `0` | `389` | `842 / 2815 / 6000` | `1` (`<480px`) | `0` | `15` | `1` | `890` total (`59.3%` across all splits) | `67` (`>=0.30`) / `26` (`>=0.50`) | `292` (`6.1%`) |
| **`garbage_fixed` val** | `224` | `0` | `87` | `1200 / 2448 / 6000` | `0` | `1` | `1` | `0` | *(included above)* | *(included above)* | *(included above)* |
| **`garbage_fixed` test** | `225` | `0` | `84` | `1200 / 2624 / 6000` | `0` | `0` | `7` | `0` | *(included above)* | *(included above)* | *(included above)* |
| **`road_damage` train** | `21,634` | `0` | `0` | `512 / 600 / 1080` | `3,209` (`512px`) | `134` | `31` | `0` | `11,448` total (`37.9%` across all splits) | `283` (`>=0.30`) / `117` (`>=0.50`) | `13,284` (`30.35%`) |
| **`road_damage` val** | `4,356` | `0` | `0` | `512 / 600 / 1080` | `695` (`512px`) | `60` | `4` | `0` | *(included above)* | *(included above)* | *(included above)* |
| **`road_damage` test** | `4,233` | `0` | `0` | `512 / 600 / 1080` | `598` (`512px`) | `28` | `4` | `0` | *(included above)* | *(included above)* | *(included above)* |
| **`water_leakage` train** | `2,487` | `0` | `0` | `640 / 640 / 640` | `0` | `42` | `86` | `61` | `1,284` total (`37.4%` across all splits) | `0` / `0` | `3,057` (`48.6%`) |
| **`water_leakage` val** | `491` | `0` | `0` | `640 / 640 / 640` | `0` | `9` | `14` | `16` | *(included above)* | *(included above)* | *(included above)* |
| **`water_leakage` test** | `457` | `0` | `0` | `640 / 640 / 640` | `0` | `17` | `10` | `14` | *(included above)* | *(included above)* | *(included above)* |

---

## 2. Dataset-by-Dataset Visual & Signal Findings

### 2.1 TACO Fixed Garbage (`garbage_fixed`)
- **Confirmed High-Resolution Downscale Loss (`<16px` at `640px`):** Photos are ultra-high resolution (`median 2815×3264 px`), causing tiny objects to shrink below detection thresholds at `640px`: **`1,188` (`36.09%`) train boxes**, **`299` (`40.74%`) val boxes**, and **`346` (`45.65%`) test boxes** become `< 16×16 px`. Visual proof in [class_8_cigarette.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/garbage_fixed/class_8_cigarette.jpg) (`batch_7_000047_id1211.jpg`, `0.01%` frame) and [class_6_glass.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/garbage_fixed/class_6_glass.jpg) (`batch_10_000096_id197.jpg`, `0.04%` frame).
- **EXIF Orientation Alignment:** `560 / 1,500` images store pixel bytes rotated with `EXIF Orientation=6` (e.g., `data/processed/garbage_fixed/train/images/batch_11_000029_id230.jpg`). Visual checks confirm YOLO boxes align accurately when `ImageOps.exif_transpose` is used (as done by Ultralytics and `CivicLensPredictor`), but any tool reading raw `(W, H)` without EXIF transpose would misalign `37.3%` of images.
- **Confusing Cluttered Backgrounds & Overlapping Items:** `67` images have `IoU >= 0.30` overlaps, led by `plastic_bag_wrapper (0) ↔ paper_cardboard (5)` (`12` overlaps), `plastic_container_utensil (2) ↔ cap_lid_tab (3)` (`12`), and `plastic_bag_wrapper (0) ↔ plastic_container_utensil (2)` (`11`) — e.g., `data/processed/garbage_fixed/train/images/batch_10_000098_id199.jpg` (`max_iou = 0.849`, `3` overlapping items). Backgrounds range from beaches, soil, and pebbles (`batch_11_000019_id220.jpg`) to indoor tabletops/hands (`batch_1_000056_id14.jpg`, `41.97%`).
- **Low-Quality Outliers:** `1` blurry image (`batch_12_000065_id366.jpg` in val), `23` dark (`<55` brightness, e.g., `test/images/batch_7_000031_id1199.jpg`), `1` low-res image `<480px` (`height=474`), and `1` overexposed image (`>205`).

### 2.2 Road Damage (`road_damage`)
- **Windshield Blur, Reflections & Shadows:** **`222` severely blurry images (`Laplacian < 30`)** (`134` train, `60` val, `28` test) concentrated heavily in India dashcam captures—verified visually in [low_quality_blur_dark_bright.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/diagnostics/low_quality_blur_dark_bright.jpg) (`India_India_006523.jpg`, `India_India_004677.jpg`). Empty India frames such as `test/images/India_India_000036.jpg` and `India_India_000074.jpg` ([rdd_india_empty_test_samples.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/diagnostics/rdd_india_empty_test_samples.jpg)) contain severe windshield dashboard glare and tree shadows masking road texture.
- **Partial & Edge-Clipped Damage (`30.35%` of boxes):** `13,284` boxes touch `<= 0.5%` of frame borders because fast-moving car/motorbike cameras cut potholes and cracks off at the lower/side frame edge.
- **Multi-Label Overlap Confusion (`283` images `IoU >= 0.30`):** Cross-class crack overlaps (`D00 ↔ D20`: `118`, `D20 ↔ D40`: `40`, `D00 ↔ D10`: `29`) and **`4` near-identical same-class duplicates (`IoU >= 0.85`)** (e.g., `train/labels/China_Drone_China_Drone_000599.txt` `IoU = 0.938`, `train/labels/Japan_Japan_007903.txt` `IoU = 0.865`).
- **Low-Resolution Camera Mix:** `4,502` images (`14.9%`) are `512×512` overhead drone (`China_Drone`) or steep motorbike (`China_MotorBike`) frames mixed with `600×600` (`Japan`), `640×640` (`United_States`), and `720×720`/`1080px` (`India`) views.

### 2.3 Water Leakage (`water_leakage`)
- **Synthetic/Stock Media & Mosaic Artifacts Inside Real Splits:** Across `3,435` images, filename and visual forensic checks confirm **`1,701` (`49.5%`) video-extracted frames (`mp4-`)**, **`1,455` (`42.4%`) web images**, **`108` (`3.1%`) screenshots**, and **`90` (`2.6%`) watermarked stock images** (`istockphoto`, `shutterstock`, `dreamstime`). Visual grids ([class_0_0.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/water_leakage/class_0_0.jpg), [cross_split_near_duplicate_pairs.jpg](file:///c:/Users/yashr/Downloads/civil/reports/forensic_samples/diagnostics/cross_split_near_duplicate_pairs.jpg)) show plain cyan/white splash clipart (`train_istockphoto-1310324509-612x612`), 90°-rotated indoor tabletop streaks (`val_batch0_pred.jpg`), and `18` near-full-image boxes (`area = 0.908–0.942`).
- **Blur & Exposure:** `68` blurry (`<30`), `110` dark (`<55`), and `91` bright/white-backdrop (`>205`) frames; `0` overlapping boxes; `3,057` border-touching puddle boxes (`48.6%`).

---

## 3. Visual Annotation Samples Generated (Untouched Originals Preserved)

- **Garbage (`10` classes):** `reports/forensic_samples/garbage_fixed/class_0_plastic_bag_wrapper.jpg` .. `class_9_other_litter.jpg`
- **Road Damage (`4` classes):** `reports/forensic_samples/road_damage/class_0_D00.jpg`, `class_1_D10.jpg`, `class_2_D20.jpg`, `class_3_D40.jpg`
- **Water Leakage (`1` class):** `reports/forensic_samples/water_leakage/class_0_0.jpg`
- **Diagnostics:** `reports/forensic_samples/diagnostics/{rdd_india_empty_test_samples,rdd_czech_empty_test_samples,cross_split_near_duplicate_pairs,low_quality_blur_dark_bright}.jpg`
