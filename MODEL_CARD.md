# Model Cards — CivicLens AI Vision Detection Suite

All three CivicLens AI vision models are trained independently on audited, leak-free datasets using PyTorch `2.14.1+cu126` and Ultralytics `8.4.182` on an NVIDIA GeForce RTX 3050 Laptop GPU (`4 GB` VRAM):
- `models/pothole/best.pt`: `YOLO11n` (`~2.59M` params, `5.51 MB`)
- `models/garbage/best.pt`: `YOLO11s` (`v2`, `19.15 MB`; `v1` `YOLO11n` preserved as `best_v1_yolo11n_backup.pt`)
- `models/water_leakage/best.pt`: `YOLO11s` (`v2`, `19.18 MB`; `v1` `YOLO11n` preserved as `best_yolo11n_v1_backup.pt`)

---

## 1. Road Damage / Pothole Detector (`models/pothole/best.pt`)
- **Classes (`4`):** `D00` (Longitudinal Crack), `D10` (Transverse Crack), `D20` (Alligator Crack), `D40` (Pothole).
- **Dataset:** RDD2022 (`CC BY-SA 4.0`, 6 countries: Japan, India, US, Czech, China_Drone, China_MotorBike; `21,634` train / `4,356` val / `4,233` test; cleaned & D40-balanced `pothole_v2` dataset prepared and validated for next GPU run).
- **Test Metrics (`4,233` images):** Precision `0.5654` | Recall `0.4895` | F1 `0.5247` | mAP@50 `0.5091` | mAP@50-95 `0.2512` (`4.6 ms/img`).
- **Limitations:** Trained `12` epochs locally (losses still improving at Epoch 12); `D40` pothole recall (`0.3296`) is lower than cracks (`0.51–0.57`) and benefits from `pothole_v2` training on Colab GPU + local Pune road samples.

---

## 2. Garbage / Litter Detector (`models/garbage/best.pt`)
- **Classes (`10` consolidated from TACO `59` non-zero classes):** `plastic_bag_wrapper`, `plastic_bottle`, `plastic_container_utensil`, `cap_lid_tab`, `metal_can`, `paper_cardboard`, `glass`, `styrofoam_foam`, `cigarette`, `other_litter`. (`Plastified paper bag` removed due to `0` raw instances; full mapping in `data/metadata/garbage_class_mapping.json`.)
- **Dataset:** `garbage_v2` (TACO EXIF-normalized + `2×2` tiled + minority-augmented; Zenodo `CC BY 4.0`, codebase `MIT`, per-image `ODbL`/`CC`; `3,814` train / `224` val / `225` untouched `SHA256`-identical test).
- **Test Metrics (`225` images, `758` instances):** Precision `0.2799` | Recall `0.2911` | F1 `0.2854` | mAP@50 `0.2272` | mAP@50-95 `0.1477` (`+18.7%` relative `mAP@50` over `v1` `0.1914`). Strongest on `plastic_bottle` (`mAP@50=0.5266`), `metal_can` (`0.3930`), and `plastic_bag_wrapper` (`0.3502`).
- **Limitations:** Tiny `cigarette` (`0.0355`) and dense `glass` shards (`0.0113`, concentrated in a single test image) still require mandatory human category confirmation in UI intake (`needs_human_confirmation=true`) and benefit from Pune street-garbage fine-tuning.

---

## 3. Water Leakage Detector (`models/water_leakage/best.pt`)
- **Classes (`1`):** `'0'` (water leakage / spill; mapped under `task="water_leakage"` in `CivicLensPredictor`).
- **Dataset:** Roboflow Universe `water-leakage-detection/water-leakage` v1 (`CC BY 4.0`; `2,487` train / `491` val / `457` test grouped by `2,783` dHash clusters).
- **Test Metrics (`457` images, `884` instances):** Precision `0.9570` | Recall `0.8100` | F1 `0.8774` | mAP@50 `0.8885` | mAP@50-95 `0.7656` (`9.9 ms/img`).
- **Limitations:** Roboflow source images are pre-stretched to `640×640` and predominantly depict indoor/surface spills; field validation on Pune outdoor burst pipes, road puddles vs active leaks, and shadows is recommended before production alerting.

---

## Intended Use & Safety Notice
- **Intended Use:** Assisted civic issue triage and bounding-box pre-labeling via `inference.CivicLensPredictor`.
- **Out-of-Scope:** Autonomous driving, structural safety certification, or unreviewed enforcement actions without human verification.
