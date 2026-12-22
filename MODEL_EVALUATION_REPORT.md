# CivicLens AI — Model Evaluation Report (Phase 3)

**Evaluation Date:** `2026-12-22`  
**Device:** `CUDA:0` (`NVIDIA GeForce RTX 3050 Laptop GPU`), `imgsz=640`  
**Models Evaluated:** `models/pothole/best.pt`, `models/garbage/best.pt`, `models/water_leakage/best.pt`

---

## 1. Overall Performance Comparison

| Model | Split | Images | Boxes | Precision | Recall | F1 Score | mAP@50 | mAP@50-95 | Inference Speed |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Pothole / Road Damage** (`4` classes) | `val` | `4,356` | `6,403` | `0.5433` | `0.4752` | `0.5070` | `0.4886` | `0.2360` | ~`2.9 ms/img` |
| **Pothole / Road Damage** (`4` classes) | **`test`** | `4,233` | `6,199` | **`0.5654`** | **`0.4895`** | **`0.5247`** | **`0.5091`** | **`0.2512`** | `4.6 ms/img` |
| **Garbage Detection** (`10` classes) | `val` | `224` | `734` | `0.2870` | `0.3000` | `0.2934` | `0.2498` | `0.1617` | ~`5.8 ms/img` |
| **Garbage Detection** (`10` classes) | **`test`** | `225` | `758` | **`0.2428`** | **`0.2513`** | **`0.2470`** | **`0.1930`** | **`0.1207`** | `6.0 ms/img` |
| **Water Leakage** (`1` class `'0'`) | `val` | `491` | `925` | `0.9139` | `0.7578` | `0.8286` | `0.8532` | `0.7038` | ~`4.7 ms/img` |
| **Water Leakage** (`1` class `'0'`) | **`test`** | `457` | `884` | **`0.9149`** | **`0.7873`** | **`0.8464`** | **`0.8683`** | **`0.7158`** | `4.8 ms/img` |

---

## 2. Model A — Pothole / Road Damage (`models/pothole/best.pt`)

### Held-Out Test Split Per-Class Breakdown (`4,233` images, `6,199` instances)
| Class | Description | Precision | Recall | F1 Score | mAP@50 | mAP@50-95 |
|---|---|---:|---:|---:|---:|---:|
| `D00` | Longitudinal Crack | `0.5775` | `0.5709` | `0.5742` | `0.5720` | `0.2970` |
| `D10` | Transverse Crack | `0.5186` | `0.5124` | `0.5155` | `0.5118` | `0.2355` |
| `D20` | Alligator Crack | `0.6333` | `0.5451` | `0.5859` | `0.6021` | `0.3280` |
| `D40` | Pothole | `0.5321` | `0.3296` | `0.4071` | `0.3503` | `0.1444` |

- **Artifacts:** [test_per_class_metrics.png](models/pothole/test_per_class_metrics.png), [test_confusion_matrix_normalized.png](models/pothole/test_confusion_matrix_normalized.png), [test_BoxPR_curve.png](models/pothole/test_BoxPR_curve.png), [evaluation_test.json](models/pothole/evaluation_test.json).

---

## 3. Model B — Garbage Detection (`models/garbage/best.pt`)

### Held-Out Test Split Per-Class Breakdown (`225` images, `758` instances)
| Class ID | Class Name | Precision | Recall | F1 Score | mAP@50 | mAP@50-95 |
|---:|---|---:|---:|---:|---:|---:|
| `0` | `plastic_bag_wrapper` | `0.3804` | `0.3873` | `0.3838` | `0.3012` | `0.1864` |
| `1` | `plastic_bottle` | `0.3688` | `0.5294` | `0.4347` | `0.4768` | `0.3158` |
| `2` | `plastic_container_utensil` | `0.2977` | `0.1735` | `0.2192` | `0.1665` | `0.1041` |
| `3` | `cap_lid_tab` | `0.3196` | `0.3014` | `0.3102` | `0.2470` | `0.1371` |
| `4` | `metal_can` | `0.3572` | `0.4464` | `0.3968` | `0.2908` | `0.1828` |
| `5` | `paper_cardboard` | `0.2616` | `0.4211` | `0.3227` | `0.2863` | `0.1853` |
| `6` | `glass` | `0.0000` | `0.0000` | `0.0000` | `0.0015` | `0.0004` |
| `7` | `styrofoam_foam` | `0.1862` | `0.1429` | `0.1617` | `0.0825` | `0.0524` |
| `8` | `cigarette` | `0.1107` | `0.0294` | `0.0465` | `0.0223` | `0.0082` |
| `9` | `other_litter` | `0.1459` | `0.0814` | `0.1045` | `0.0545` | `0.0341` |

- **Key Diagnostic Findings:**
  - Common macro objects (`plastic_bottle` `mAP50=0.4768`, `plastic_bag_wrapper` `0.3012`, `metal_can` `0.2908`, `paper_cardboard` `0.2863`) detect reliably given only `1,051` training images.
  - `glass` scored near-zero on `test` (`0.0015`) because `53` `Broken glass` shard boxes in `test` came from a single image (`1` image with `53` tiny shards) while `val` also had mostly clustered broken glass (`val` `glass mAP50=0.0152`).
  - `cigarette` (`mAP50=0.0223`) suffers at `imgsz=640` because tiny cigarette butts (`~10–25 px` in `3000×4000` photos) shrink below `3–5 px` after downscaling. Higher resolution (`imgsz=960`/`1280`) or `YOLO11s`/`m` on Colab GPU is recommended for tiny litter.
- **Artifacts:** [test_per_class_metrics.png](models/garbage/test_per_class_metrics.png), [test_confusion_matrix_normalized.png](models/garbage/test_confusion_matrix_normalized.png), [test_BoxPR_curve.png](models/garbage/test_BoxPR_curve.png), [evaluation_test.json](models/garbage/evaluation_test.json).

---

## 4. Model C — Water Leakage (`models/water_leakage/best.pt`)

### Held-Out Test Split (`457` images, `884` instances)
| Class | Description | Precision | Recall | F1 Score | mAP@50 | mAP@50-95 |
|---|---|---:|---:|---:|---:|---:|
| `'0'` | Water Leakage / Spill | **`0.9149`** | **`0.7873`** | **`0.8464`** | **`0.8683`** | **`0.7158`** |

- **Confusion Matrix (`test`):** `852` true positive detections (`96.4%` of matched detections vs `32` missed instances in `test`), `21,249` low-threshold candidate background entries (see [test_confusion_matrix_normalized.png](models/water_leakage/test_confusion_matrix_normalized.png)).
- **Artifacts:** [test_per_class_metrics.png](models/water_leakage/test_per_class_metrics.png), [test_confusion_matrix_normalized.png](models/water_leakage/test_confusion_matrix_normalized.png), [test_BoxPR_curve.png](models/water_leakage/test_BoxPR_curve.png), [evaluation_test.json](models/water_leakage/evaluation_test.json).

---

## 5. End-to-End 3-Model Prediction API Verification (`inference/predictor.py`)

Verified `CivicLensPredictor` with all 3 models loaded (`unavailable_models: {}`):
- `pothole` (`India_India_000027.jpg`): `2` `D40` pothole detections (`conf=0.4788`, `0.3925`).
- `garbage` (`batch_10_000009_id110.jpg`): `1` `plastic_bag_wrapper` detection (`conf=0.2521`).
- `water_leakage` (`test_11_mp4-0_jpg.rf.f845f2fd7eef3dc45649af26a5984e56.jpg`): `1` `'0'` water leakage detection (`conf=0.9137`).
- Invalid/corrupted inputs (`missing` file, `0`-byte payload, corrupt bytes): all cleanly returned `ok: false` with descriptive error messages and zero exceptions.
