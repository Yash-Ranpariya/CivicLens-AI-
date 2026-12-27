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
| **Garbage Detection (`YOLO11s` `v2`)** (`10` classes) | `val` | `224` | `734` | `0.3780` | `0.2804` | `0.3219` | `0.2716` | `0.1739` | ~`9 ms/img` |
| **Garbage Detection (`YOLO11s` `v2`)** (`10` classes) | **`test`** | `225` | `758` | **`0.2799`** | **`0.2911`** | **`0.2854`** | **`0.2272`** | **`0.1477`** | ~`9 ms/img` |
| **Water Leakage (`YOLO11s` v2)** (`1` class `'0'`) | `val` | `491` | `925` | `0.9322` | `0.7877` | `0.8539` | `0.8815` | `0.7469` | ~`9.9 ms/img` |
| **Water Leakage (`YOLO11s` v2)** (`1` class `'0'`) | **`test`** | `457` | `884` | **`0.9570`** | **`0.8100`** | **`0.8774`** | **`0.8885`** | **`0.7656`** | `9.9 ms/img` |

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

## 3. Model B — Garbage Detection (`models/garbage/best.pt`, Upgraded `YOLO11s` `v2`)

### Held-Out Test Split Per-Class Breakdown (`225` untouched `garbage_v2` test images, `758` instances)
| Class ID | Class Name | Precision | Recall | F1 Score | mAP@50 | mAP@50-95 | `v1` -> `v2` mAP@50 |
|---:|---|---:|---:|---:|---:|---:|---:|
| `0` | `plastic_bag_wrapper` | `0.3905` | `0.4648` | `0.4244` | `0.3502` | `0.2122` | `+0.0480` |
| `1` | `plastic_bottle` | `0.4386` | `0.6275` | `0.5163` | `0.5266` | `0.3450` | `+0.0505` |
| `2` | `plastic_container_utensil` | `0.2716` | `0.2245` | `0.2458` | `0.1451` | `0.0906` | `-0.0209` |
| `3` | `cap_lid_tab` | `0.4663` | `0.3425` | `0.3949` | `0.2971` | `0.1950` | `+0.0497` |
| `4` | `metal_can` | `0.4109` | `0.4643` | `0.4360` | `0.3930` | `0.2786` | `+0.1172` |
| `5` | `paper_cardboard` | `0.2733` | `0.3613` | `0.3112` | `0.2897` | `0.1894` | `+0.0030` |
| `6` | `glass` | `0.0000` | `0.0000` | `0.0000` | `0.0113` | `0.0049` | `+0.0098` |
| `7` | `styrofoam_foam` | `0.1973` | `0.2381` | `0.2158` | `0.1505` | `0.1068` | `+0.0689` |
| `8` | `cigarette` | `0.1679` | `0.0490` | `0.0759` | `0.0355` | `0.0132` | `+0.0132` |
| `9` | `other_litter` | `0.1832` | `0.1395` | `0.1584` | `0.0731` | `0.0410` | `+0.0186` |

- **Key Diagnostic Findings:**
  - `9` out of `10` classes improved `mAP@50` on the identical held-out test split, led by `metal_can` (`+0.1172` to `0.3930`), `styrofoam_foam` (`+0.0689` to `0.1505`), `plastic_bottle` (`+0.0505` to `0.5266`), `cap_lid_tab` (`+0.0497` to `0.2971`), and `plastic_bag_wrapper` (`+0.0480` to `0.3502`).
  - `glass` (`mAP@50=0.0113`) and `cigarette` (`0.0355`) remain bottlenecked by tiny broken-glass shards (`53` instances in a single test image) and micro cigarette butts, so mandatory UI confirmation remains enabled for garbage predictions.
- **Artifacts:** [results.png](models/garbage/results.png), [test_confusion_matrix_normalized.png](models/garbage/test_confusion_matrix_normalized.png), [test_BoxPR_curve.png](models/garbage/test_BoxPR_curve.png), [evaluation_test.json](models/garbage/evaluation_test.json).

---

## 4. Model C — Water Leakage (`models/water_leakage/best.pt`, Upgraded `YOLO11s` v2)

### Held-Out Test Split (`457` images, `884` instances)
| Model Variant | Precision | Recall | F1 Score | mAP@50 | mAP@50-95 |
|---|---:|---:|---:|---:|---:|
| v1 `YOLO11n` (25 epochs, backed up) | `0.9149` | `0.7873` | `0.8464` | `0.8683` | `0.7158` |
| **v2 `YOLO11s` (45 epochs, active `best.pt`)** | **`0.9570`** | **`0.8100`** | **`0.8774`** | **`0.8885`** | **`0.7656`** |

- **Artifacts:** [test_confusion_matrix_normalized.png](models/water_leakage/test_confusion_matrix_normalized.png), [test_BoxPR_curve.png](models/water_leakage/test_BoxPR_curve.png), [test_BoxF1_curve.png](models/water_leakage/test_BoxF1_curve.png), [evaluation_test.json](models/water_leakage/evaluation_test.json).

---

## 5. End-to-End 3-Model Prediction API Verification (`inference/predictor.py`)

Verified `CivicLensPredictor` with all 3 models loaded (`unavailable_models: {}`):
- `pothole` (`India_India_000027.jpg`): `2` `D40` pothole detections (`conf=0.4788`, `0.3925`).
- `garbage` (`batch_10_000009_id110.jpg`): `1` `plastic_bag_wrapper` detection (`conf=0.2521`).
- `water_leakage` (`test_11_mp4-0_jpg.rf.f845f2fd7eef3dc45649af26a5984e56.jpg`): `1` `'0'` water leakage detection (`conf=0.9137`).
- Invalid/corrupted inputs (`missing` file, `0`-byte payload, corrupt bytes): all cleanly returned `ok: false` with descriptive error messages and zero exceptions.
